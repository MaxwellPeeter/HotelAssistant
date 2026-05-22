import json
import logging

from src.safety.validator import SafetyValidator


logger = logging.getLogger("hotel.verifier")

class Verifier:
    def __init__(self, safety_validator: SafetyValidator):
        self._safety = safety_validator

    def verify(self, plan: dict, task_results: list, request_id: str = "") -> dict:
        logger.debug("req=%s | verifying | plan_id=%s | result_count=%d",
                     request_id, plan.get("plan_id",""), len(task_results))
        issues = []

        # Check 1: 冲突检测
        conflicts = self._detect_conflicts(task_results)
        logger.debug("req=%s | conflict_check | conflicts=%d", request_id, len(conflicts))
        issues.extend(conflicts)

        # 完整 task_results 快照
        logger.debug("req=%s | task_results_full | %s", request_id,
                     json.dumps([{"status": r.status, "reason": r.reason,
                                  "output": r.output} for r in task_results],
                                ensure_ascii=False))

        # Check 2: 完成度
        if not task_results:
            issues.append({"type": "missing", "severity": "block", "message": "没有任何执行结果"})
        blocked = [r for r in task_results if r.status == "blocked"]
        if len(blocked) == len(task_results) and len(task_results) > 0:
            logger.debug("req=%s | all_tasks_blocked | blocked_count=%d | reasons=%s",
                         request_id, len(blocked),
                         [r.reason for r in blocked])
            issues.append({"type": "missing", "severity": "block", "message": "所有 task 被阻止"})

        if any(i.get("severity") == "block" for i in issues):
            logger.warning("req=%s | verdict=fail | issues=%s", request_id, json.dumps(issues, ensure_ascii=False))
            return {"verdict": "fail", "issues": issues}

        # Check 3: 组装
        final_response = self._assemble(task_results)
        logger.info("req=%s | assembling | reply_count=%d | command_count=%d",
                    request_id,
                    len([r for r in task_results if r.status == "success" and r.output]),
                    len(final_response.get("commands", [])))

        # Check 4: 最终安全
        safety_issues = self._final_safety_check(final_response, request_id)
        if safety_issues:
            issues.extend(safety_issues)
            logger.warning("req=%s | verdict=fail | issues=%s", request_id, json.dumps(issues, ensure_ascii=False))
            return {"verdict": "fail", "issues": issues}

        logger.info("req=%s | verdict=pass | issues=%d", request_id, len(issues))
        return {
            "verdict": "pass",
            "issues": [i for i in issues if i.get("severity") == "warn"],
            "final_response": final_response,
        }

    def _detect_conflicts(self, results: list) -> list[dict]:
        issues = []
        commands_by_target: dict[str, list] = {}
        for r in results:
            if r.status != "success" or not r.output:
                continue
            for cmd in r.output.get("commands", []):
                action = cmd.get("action", "")
                parts = action.split("_")
                target = parts[-1] if len(parts) > 1 else action
                commands_by_target.setdefault(target, []).append(cmd)

        for target, cmds in commands_by_target.items():
            if len(cmds) < 2:
                continue
            # Check for conflicting actions on the same target
            sigs = {json.dumps(c, sort_keys=True, ensure_ascii=False) for c in cmds}
            actions = [c.get("action", "") for c in cmds]
            if len(set(actions)) > 1 or len(sigs) > 1:
                issues.append({
                    "type": "conflict", "severity": "block",
                    "message": f"设备 '{target}' 收到冲突指令: {actions}",
                })
        return issues

    def _assemble(self, results: list) -> dict:
        replies = []
        commands = []
        seen = set()

        for r in results:
            if r.status != "success" or not r.output:
                continue
            reply = r.output.get("reply_text", "")
            if reply and reply not in replies:
                replies.append(reply)
            for cmd in r.output.get("commands", []):
                sig = json.dumps(cmd, sort_keys=True, ensure_ascii=False)
                if sig not in seen:
                    seen.add(sig)
                    commands.append(cmd)

        if len(replies) == 0:
            combined = "好的"
        elif len(replies) == 1:
            combined = replies[0]
        else:
            combined = "，".join(replies)

        return {"reply": combined, "commands": commands}

    def _final_safety_check(self, response: dict, request_id: str = "") -> list[dict]:
        for cmd in response.get("commands", []):
            result = self._safety.validate_safety(
                cmd.get("action", ""),
                cmd.get("params", {}),
            )
            if result.exit_code == 2:
                logger.warning("req=%s | safety_gate_blocked | command=%s | reason=%s",
                               request_id, cmd.get("action",""), result.message)
                return [{"type": "safety", "severity": "block", "message": result.message}]
        return []
