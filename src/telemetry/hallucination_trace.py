from dataclasses import dataclass, field


@dataclass
class AuditRecord:
    tool_name: str
    tool_args: dict
    tool_raw_output: dict
    llm_interpretation: str
    missing_facts: set = field(default_factory=set)
    fabricated_facts: set = field(default_factory=set)

    @property
    def is_accurate(self) -> bool:
        return len(self.missing_facts) == 0


class HallucinationTracer:
    def __init__(self, max_records: int = 200):
        self.records: list[AuditRecord] = []
        self.max_records = max_records

    def capture(
        self, tool_name: str, tool_args: dict,
        tool_raw_output: dict, llm_interpretation: str
    ) -> AuditRecord:
        raw_values = set(self._extract_values(tool_raw_output))
        interpreted_values = set(self._extract_values_from_text(llm_interpretation))
        missing = raw_values - interpreted_values
        fabricated = interpreted_values - raw_values

        record = AuditRecord(
            tool_name=tool_name, tool_args=tool_args,
            tool_raw_output=tool_raw_output, llm_interpretation=llm_interpretation,
            missing_facts=missing, fabricated_facts=fabricated,
        )
        self.records.append(record)
        if len(self.records) > self.max_records:
            self.records = self.records[-self.max_records:]
        return record

    def _extract_values(self, obj) -> set:
        vals = set()
        if isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, bool):
                    continue  # skip boolean status flags
                if isinstance(v, (int, float)):
                    vals.add(k.lower())  # key matters for numeric values
                vals.update(self._extract_values(v))
        elif isinstance(obj, list):
            for item in obj:
                vals.update(self._extract_values(item))
        elif isinstance(obj, (str, int, float)):
            vals.add(str(obj).lower())
        return vals

    def _extract_values_from_text(self, text: str) -> set:
        return set(text.lower().split())

    @property
    def accuracy_rate(self) -> float:
        if not self.records: return 1.0
        return sum(1 for r in self.records if r.is_accurate) / len(self.records)
