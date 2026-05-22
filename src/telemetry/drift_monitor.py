from dataclasses import dataclass, field


@dataclass
class DriftRecord:
    user_intent: str
    agent_output: str
    score: float = 1.0


class DriftMonitor:
    def __init__(self, threshold: float = 0.7, max_history: int = 100):
        self.threshold = threshold
        self.max_history = max_history
        self.history: list[DriftRecord] = []

    def record(self, user_intent: str, agent_output: str):
        score = self._compare(user_intent, agent_output)
        self.history.append(DriftRecord(user_intent=user_intent, agent_output=agent_output, score=score))
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]

    def needs_correction(self, user_intent: str, agent_output: str) -> bool:
        return self._compare(user_intent, agent_output) < self.threshold

    def _compare(self, text1: str, text2: str) -> float:
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        if not words1 or not words2:
            return 0.0
        intersection = words1 & words2
        union = words1 | words2
        return len(intersection) / len(union)

    @property
    def average_score(self) -> float:
        if not self.history:
            return 1.0
        return sum(r.score for r in self.history) / len(self.history)

    @property
    def drift_rate(self) -> float:
        if not self.history:
            return 0.0
        return sum(1 for r in self.history if r.score < self.threshold) / len(self.history)
