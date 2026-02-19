from __future__ import annotations

from anonymization.engines.base import (
    AnonymizationEngine,
    EngineInfo,
    apply_mask,
    enrich_with_common_patterns,
    normalize_entities,
)
from anonymization.models import AnonymizationResult, EntitySpan


class FlairEngine(AnonymizationEngine):
    name = "flair_ner_de"

    def __init__(self, model_name: str = "flair/ner-german-large", use_gpu: bool = False) -> None:
        import flair
        import torch
        from flair.data import Sentence
        from flair.models import SequenceTagger

        if use_gpu:
            if torch.cuda.is_available():
                flair.device = torch.device("cuda:0")
            else:
                print("[WARN] Flair GPU angefordert, aber torch.cuda.is_available() ist False. Nutze CPU.")
        self._sentence_cls = Sentence
        self._tagger = SequenceTagger.load(model_name)

    def anonymize(self, text: str) -> AnonymizationResult:
        sentence = self._sentence_cls(text)
        self._tagger.predict(sentence)
        entities = [
            EntitySpan(start=span.start_position, end=span.end_position, label=span.tag, text=span.text)
            for span in sentence.get_spans("ner")
        ]
        entities = normalize_entities(entities)
        entities = enrich_with_common_patterns(text, entities)
        return AnonymizationResult(text, apply_mask(text, entities), entities, self.name)

    @staticmethod
    def info() -> EngineInfo:
        try:
            import flair
            import torch

            _ = flair.__version__
            return EngineInfo(
                name=FlairEngine.name,
                available=True,
                reason="flair importierbar (Model wird lazy beim ersten Run geladen)",
                supports_gpu=torch.cuda.is_available(),
            )
        except Exception as exc:
            return EngineInfo(name=FlairEngine.name, available=False, reason=str(exc))
