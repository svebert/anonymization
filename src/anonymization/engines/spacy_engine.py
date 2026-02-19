from __future__ import annotations

from anonymization.engines.base import (
    AnonymizationEngine,
    EngineInfo,
    apply_mask,
    enrich_with_common_patterns,
    normalize_entities,
)
from anonymization.engines.gpu_support import detect_thinc_gpu_support
from anonymization.models import AnonymizationResult, EntitySpan


class SpacyEngine(AnonymizationEngine):
    name = "spacy_de"
    MODEL_NAME = "de_core_news_sm"

    def __init__(self, model: str = MODEL_NAME, use_gpu: bool = False) -> None:
        import spacy

        self._model_name = model
        if use_gpu and not spacy.prefer_gpu():
            print("[WARN] spaCy GPU angefordert, aber keine kompatible GPU/CuPy-Umgebung gefunden. Nutze CPU.")
        self._nlp = spacy.load(self._model_name)

    def anonymize(self, text: str) -> AnonymizationResult:
        doc = self._nlp(text)
        entities = [EntitySpan(start=e.start_char, end=e.end_char, label=e.label_, text=e.text) for e in doc.ents]
        entities = normalize_entities(entities)
        entities = enrich_with_common_patterns(text, entities)
        return AnonymizationResult(text, apply_mask(text, entities), entities, self.name)

    @staticmethod
    def info() -> EngineInfo:
        try:
            import spacy

            spacy.load(SpacyEngine.MODEL_NAME)
            return EngineInfo(
                name=SpacyEngine.name,
                available=True,
                reason=f"spaCy + {SpacyEngine.MODEL_NAME} verfügbar",
                supports_gpu=detect_thinc_gpu_support(),
            )
        except Exception as exc:
            return EngineInfo(name=SpacyEngine.name, available=False, reason=str(exc))
