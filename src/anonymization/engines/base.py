from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from anonymization.models import (
    PLACEHOLDER_PREFIX,
    PLACEHOLDER_SUFFIX,
    AnonymizationResult,
    EntitySpan,
)


@dataclass(slots=True)
class EngineInfo:
    name: str
    available: bool
    reason: str = ""
    supports_gpu: bool = False


class AnonymizationEngine(ABC):
    name: str
    supports_gpu: bool = False

    @abstractmethod
    def anonymize(self, text: str) -> AnonymizationResult:
        raise NotImplementedError

    @staticmethod
    @abstractmethod
    def info() -> EngineInfo:
        raise NotImplementedError

    @classmethod
    def probe(cls) -> EngineInfo:
        """Backward-compatible alias."""
        return cls.info()


def apply_mask(text: str, entities: list[EntitySpan]) -> str:
    result = text
    for e in sorted(entities, key=lambda x: x.start, reverse=True):
        result = result[: e.start] + f"{PLACEHOLDER_PREFIX}{e.label}{PLACEHOLDER_SUFFIX}" + result[e.end :]
    return result
