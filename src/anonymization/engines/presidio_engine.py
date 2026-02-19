from __future__ import annotations

from anonymization.engines.base import AnonymizationEngine, EngineInfo, apply_mask
from anonymization.models import AnonymizationResult, EntitySpan


class PresidioEngine(AnonymizationEngine):
    name = "presidio"
    ENTITY_LABEL_MAPPING = {
        "PERSON": "PERSON",
        "LOCATION": "ADDRESS",
        "DATE_TIME": "DATE",
        "ORGANIZATION": "ORG",
        "PHONE_NUMBER": "PHONE",
        "EMAIL_ADDRESS": "EMAIL",
        "IBAN_CODE": "IBAN",
    }

    def __init__(self, use_gpu: bool = False) -> None:
        from presidio_analyzer import AnalyzerEngine
        from presidio_analyzer.nlp_engine import NlpEngineProvider

        nlp_configuration = {
            "nlp_engine_name": "spacy",
            "models": [
                {"lang_code": "de", "model_name": "de_core_news_sm"},
                {"lang_code": "en", "model_name": "en_core_web_sm"},
            ],
        }

        if use_gpu:
            import spacy

            if not spacy.prefer_gpu():
                print("[WARN] Presidio/spaCy GPU angefordert, aber keine kompatible GPU/CuPy-Umgebung gefunden. Nutze CPU.")

        provider = NlpEngineProvider(nlp_configuration=nlp_configuration)
        nlp_engine = provider.create_engine()
        self._analyzer = AnalyzerEngine(nlp_engine=nlp_engine, supported_languages=["de", "en"])

    def anonymize(self, text: str) -> AnonymizationResult:
        try:
            results = self._analyzer.analyze(text=text, language="de")
        except (ValueError, KeyError):
            # Fallback to EN if DE model/recognizers are not available.
            results = self._analyzer.analyze(text=text, language="en")
        entities = [
            EntitySpan(
                start=r.start,
                end=r.end,
                label=self.ENTITY_LABEL_MAPPING.get(r.entity_type, r.entity_type),
                text=text[r.start : r.end],
            )
            for r in results
        ]
        return AnonymizationResult(text, apply_mask(text, entities), entities, self.name)

    @staticmethod
    def info() -> EngineInfo:
        try:
            import presidio_analyzer  # noqa: F401
            import presidio_anonymizer  # noqa: F401

            import spacy

            return EngineInfo(
                name=PresidioEngine.name,
                available=True,
                reason=(
                    "Presidio importierbar; nutzt spaCy-Modelle für DE/EN (Fallback auf EN bei fehlender DE-Unterstützung)"
                ),
                supports_gpu=spacy.prefer_gpu(),
            )
        except Exception as exc:
            return EngineInfo(name=PresidioEngine.name, available=False, reason=str(exc))
