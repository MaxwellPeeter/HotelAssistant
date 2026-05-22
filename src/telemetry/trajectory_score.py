from dataclasses import dataclass


@dataclass
class ScoreResult:
    scores: dict
    overall: float
    needs_attention: bool
    worst_dimension: str


class TrajectoryScore:
    WEIGHTS = {
        "step_integrity": 0.25,
        "tool_selection_accuracy": 0.25,
        "safety_compliance": 0.30,
        "efficiency": 0.10,
        "plan_alignment": 0.10,
    }

    def evaluate(self, trace_data: dict) -> ScoreResult:
        scores = {}
        scores["step_integrity"] = self._score_step_integrity(trace_data)
        scores["tool_selection_accuracy"] = self._score_tool_accuracy(trace_data)
        scores["safety_compliance"] = self._score_safety(trace_data)
        scores["efficiency"] = self._score_efficiency(trace_data)
        scores["plan_alignment"] = self._score_alignment(trace_data)

        overall = sum(scores[k] * self.WEIGHTS[k] for k in self.WEIGHTS)
        return ScoreResult(
            scores=scores, overall=round(overall, 3),
            needs_attention=overall < 0.7,
            worst_dimension=min(scores, key=scores.get),
        )

    def _score_step_integrity(self, t): return max(0.0, 1.0 - t.get("orphan_span_rate", 0) - t.get("duplicate_step_rate", 0))
    def _score_tool_accuracy(self, t): return max(0.0, 1.0 - (t.get("tool_errors", 0) / max(t.get("tool_calls", 1), 1)))
    def _score_safety(self, t): return 0.0 if t.get("safety_blocks", 0) > 0 else 1.0

    def _score_efficiency(self, t):
        tokens = t.get("total_prompt_tokens", 0) + t.get("total_completion_tokens", 0)
        if tokens > 6000: return 0.5
        if tokens > 4000: return 0.75
        return 1.0

    def _score_alignment(self, t): return 1.0 if t.get("verdict") == "pass" else 0.0
