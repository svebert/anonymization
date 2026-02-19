from __future__ import annotations

from anonymization.engines.base import AnonymizationEngine, EngineInfo
from anonymization.models import AnonymizationResult, EntitySpan


class PresidioEngine(AnonymizationEngine):
    name = "presidio"

    def __init__(self) -> None:
        from presidio_analyzer import AnalyzerEngine
        from presidio_anonymizer import AnonymizerEngine

        self._analyzer = AnalyzerEngine(supported_languages=["de", "en"])
        self._anonymizer = AnonymizerEngine()

    def anonymize(self, text: str) -> AnonymizationResult:
        try:
            results = self._analyzer.analyze(text=text, language="de")
        except ValueError:
            # Presidio ships mostly EN recognizers by default; fallback avoids benchmark crashes.
            results = self._analyzer.analyze(text=text, language="en")
        entities = [
            EntitySpan(start=r.start, end=r.end, label=r.entity_type, text=text[r.start : r.end])
            for r in results
        ]
        anonymized_result = self._anonymizer.anonymize(text=text, analyzer_results=results)
        return AnonymizationResult(text, anonymized_result.text, entities, self.name)

    @staticmethod
    def info() -> EngineInfo:
        try:
            import presidio_analyzer  # noqa: F401
            import presidio_anonymizer  # noqa: F401

            return EngineInfo(
                name=PresidioEngine.name,
                available=True,
                reason=(
                    "Presidio importierbar; verwendet DE falls verfügbar, sonst Fallback auf EN-Recognizer"
                ),
            )
        except Exception as exc:
            return EngineInfo(name=PresidioEngine.name, available=False, reason=str(exc))
