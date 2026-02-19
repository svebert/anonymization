from __future__ import annotations

import re

from anonymization.engines.base import AnonymizationEngine, EngineInfo, apply_mask
from anonymization.models import AnonymizationResult, EntitySpan


class RegexBaselineEngine(AnonymizationEngine):
    name = "regex_baseline"

    EMAIL = re.compile(r"\b[\w.%-]+@[\w.-]+\.[A-Za-z]{2,}\b")
    PHONE = re.compile(r"\+49\s?\d{2,4}\s?\d{6,8}")
    DATE = re.compile(r"\b\d{2}\.\d{2}\.\d{4}\b")

    def anonymize(self, text: str) -> AnonymizationResult:
        entities: list[EntitySpan] = []
        for label, pattern in (("EMAIL", self.EMAIL), ("PHONE", self.PHONE), ("DATE", self.DATE)):
            for m in pattern.finditer(text):
                entities.append(EntitySpan(start=m.start(), end=m.end(), label=label, text=m.group(0)))

        anonymized = apply_mask(text, entities)
        return AnonymizationResult(text, anonymized, entities, self.name)

    @staticmethod
    def info() -> EngineInfo:
        return EngineInfo(name=RegexBaselineEngine.name, available=True, reason="Built-in fallback engine")
