import json
import re
import uuid
import logging

from src.llm.client import LLMClient
from src.llm.types import LLMMessage
from src.safety.rules import SAFETY_DENY_LIST
from src.safety.validator import SafetyValidator, HookResult
from src.telemetry.span import SpanKind

logger = logging.getLogger("hotel.coordinator")

FILLER_WORDS = {
    "zh": ["嗯", "呃", "啊", "哦", "唔", "那个", "这个", "就是", "反正", "怎么说呢", "然后呢"],
    "yue": ["嗯", "呃", "呀", "啦", "咯", "啫", "㗎", "咋", "喎", "囉", "嘛", "呢", "咩"],
    "en": ["um", "uh", "well", "like", "you know", "i mean"],
}

SPLIT_PATTERNS = [
    re.compile(r"然后|顺便|还有|接着|再|加上"),
    re.compile(r"and then|also|\band\b", re.IGNORECASE),
    re.compile(r"同时|一起"),
]

STUTTER_PATTERN = re.compile(r"(\S)\1+")

SELF_CORRECT_PATTERN = re.compile(r"不对|不是|算了|no,?|wait,?|actually", re.IGNORECASE)


class Coordinator:
    def __init__(self, llm_client: LLMClient, skill_registry):
        self._llm = llm_client
        self._registry = skill_registry
        self._safety = SafetyValidator(SAFETY_DENY_LIST)

    def _get_safety(self) -> SafetyValidator:
        if not hasattr(self, "_safety"):
            self._safety = SafetyValidator(SAFETY_DENY_LIST)
        return self._safety

    async def plan(self, user_text: str, session: dict, request_id: str = "", tracer=None) -> dict:
        normalized = self._normalize(user_text)
        logger.debug("req=%s | original=%s | normalized=%s", request_id, user_text, normalized)
        if not normalized.strip():
            return self._reject_plan("empty_input")

        safety = self._safety_precheck(normalized)
        if safety.exit_code == 2:
            logger.warning("req=%s | empty_plan | reason=safety_precheck_rejected | text=%s", request_id, user_text)
            return self._reject_plan(safety.message)

        segments = self._split_compound(normalized)
        logger.debug("req=%s | segments=%s", request_id, segments)
        if not segments or all(not s.strip() for s in segments):
            logger.warning("req=%s | empty_plan | reason=no_segments_after_normalize | original=%s", request_id, user_text)
            return self._reject_plan("empty_input")
        plan = await self._generate_plan(segments, session, request_id, tracer=tracer)
        if "plan_id" not in plan or not plan["plan_id"]:
            plan["plan_id"] = f"p-{uuid.uuid4().hex[:12]}"

        return plan

    def _normalize(self, text: str) -> str:
        for word in FILLER_WORDS["zh"] + FILLER_WORDS["yue"] + FILLER_WORDS["en"]:
            text = text.replace(word, "")
        text = STUTTER_PATTERN.sub(r"\1", text)
        match = SELF_CORRECT_PATTERN.search(text)
        if match:
            text = text[match.end():].strip(",， ")
        # Strip leftover punctuation/dots left behind after filler removal
        text = re.sub(r"[.…。，,、]+", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text if text else ""

    def _split_compound(self, text: str) -> list[str]:
        for pattern in SPLIT_PATTERNS:
            parts = pattern.split(text)
            if len(parts) > 1:
                return [p.strip() for p in parts if p.strip()]
        return [text.strip()] if text.strip() else []

    def _safety_precheck(self, text: str) -> HookResult:
        return self._get_safety().validate_safety("user_input", {"text": text})

    @staticmethod
    def _detect_lang(text: str) -> str | None:
        """Detect language from text characters. Returns None if uncertain."""
        has_cjk = any('一' <= c <= '鿿' or '㐀' <= c <= '䶿' for c in text)
        has_alpha = any(c.isalpha() for c in text)
        if has_cjk:
            return "zh"
        if has_alpha and not has_cjk:
            return "en"
        return None

    async def _generate_plan(self, segments: list[str], session: dict, request_id: str = "", tracer=None) -> dict:
        session_lang = session.get("lang", "zh")
        detected = self._detect_lang(" ".join(segments))
        lang = detected or session_lang
        skill_descriptions = self._registry.descriptions_for_prompt()

        prompts = {
            "zh": "你是酒店语音助手的前置理解模块。解析住客的语音转写文本，生成结构化执行计划。",
            "yue": "你係酒店語音助手嘅前置理解模塊。解析住客嘅語音轉寫文本，生成結構化執行計劃。",
            "en": "You are the pre-processing module of a hotel voice assistant. Parse guest speech-to-text into structured execution plan.",
        }
        rules = {
            "zh": ["没说位置=当前房间", "没说数量=1", "太热/太冷=调节温度", "设备故障→报修",
                   "晚安/我要睡了/睡觉→激活夜间场景(skill=device-control, intent=activate_scene, target=night_mode)",
                   "设备名用英文: light/ac/curtain/tv/fan/speaker/fan_light/projector",
                   "lang字段必须匹配住客输入的语言，不能沿用session的lang"],
            "en": ["No location=current room", "No quantity=1", "Too hot/cold=adjust temp", "Device fault→repair",
                   "good night/goodnight/sleep→activate night_mode scene (skill=device-control, intent=activate_scene, target=night_mode)",
                   "Device names in English: light/ac/curtain/tv/fan/speaker/fan_light/projector",
                   "lang field MUST match the language of guest input, NOT session lang"],
            "yue": ["冇講位置=當前房間", "冇講數量=1", "太熱/太凍=調節溫度", "設備故障→報修",
                    "早唞/我瞓覺啦/瞓覺→激活夜間場景(skill=device-control, intent=activate_scene, target=night_mode)",
                    "設備名用英文: light/ac/curtain/tv/fan/speaker/fan_light/projector",
                    "lang字段必須匹配住客輸入的語言，不能沿用session的lang"],
        }
        lang_rules = rules.get(lang, rules["zh"])

        system_prompt = f"""{prompts.get(lang, prompts["zh"])}

# Skills
{skill_descriptions}

# Rules
{chr(10).join(f"{i+1}. {r}" for i, r in enumerate(lang_rules))}

# Output
JSON: {{"lang": "{lang}", "tasks": [{{"skill": "...", "intent": "...", "target": "...", "params": {{}}}}]}}"""

        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=f"Session: {json.dumps(session, ensure_ascii=False)}\nGuest: {'; '.join(segments)}"),
        ]
        if tracer:
            with tracer.span("llm:intent_planning", SpanKind.LLM) as llm_span:
                llm_span.set_attribute("model", getattr(self._llm._adapter, 'model', 'unknown'))
                try:
                    response = await self._llm.complete(messages, request_id=request_id)
                except RuntimeError as e:
                    logger.error("req=%s | llm_call_failed | error=%s", request_id, str(e))
                    return self._reject_plan("LLM service unavailable")
                llm_span.set_attribute("prompt_tokens", response.usage.prompt_tokens)
                llm_span.set_attribute("completion_tokens", response.usage.completion_tokens)
        else:
            try:
                response = await self._llm.complete(messages, request_id=request_id)
            except RuntimeError as e:
                logger.error("req=%s | llm_call_failed | error=%s", request_id, str(e))
                return self._reject_plan("LLM service unavailable")

        # Accumulate metrics after LLM call
        if tracer is not None and hasattr(tracer, 'accumulate_metric'):
            root = getattr(tracer, 'current_trace', None)
            if root:
                tracer.accumulate_metric(root.trace_id, "total_llm_calls", 1)
                tracer.accumulate_metric(root.trace_id, "total_prompt_tokens", response.usage.prompt_tokens)
                tracer.accumulate_metric(root.trace_id, "total_completion_tokens", response.usage.completion_tokens)
        try:
            plan = json.loads(response.content)
            logger.info("req=%s | plan_generated | lang=%s | plan_id=%s | tasks=%s",
                        request_id, plan.get("lang",""), plan.get("plan_id",""),
                        json.dumps(plan.get("tasks",[]), ensure_ascii=False))
            logger.debug("req=%s | plan_json=%s", request_id, json.dumps(plan, ensure_ascii=False))
            if not self._validate_plan_schema(plan):
                logger.warning("req=%s | empty_plan | reason=plan_schema_validation_failed | plan_json=%s",
                               request_id, json.dumps(plan, ensure_ascii=False)[:500])
                return self._reject_plan("Plan schema validation failed")
            return plan
        except json.JSONDecodeError:
            logger.warning("req=%s | plan_parse_failed | raw_response=%s", request_id, response.content[:500])
            return self._reject_plan("Unable to parse intent")

    def _validate_plan_schema(self, plan: dict) -> bool:
        if "tasks" not in plan or not isinstance(plan["tasks"], list):
            return False
        for task in plan["tasks"]:
            if not isinstance(task, dict):
                return False
            if "skill" not in task or "intent" not in task:
                return False
        if "lang" in plan and plan["lang"] not in ("zh", "yue", "en"):
            return False
        return True

    def _reject_plan(self, reason: str) -> dict:
        return {"plan_id": "", "lang": "zh", "tasks": [], "error": reason}
