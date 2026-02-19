from __future__ import annotations

import re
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


CANONICAL_LABEL_MAPPING = {
    "PER": "PERSON",
    "PERS": "PERSON",
    "PERSON": "PERSON",
    "B-PER": "PERSON",
    "I-PER": "PERSON",
    "LOC": "ADDRESS",
    "LOCATION": "ADDRESS",
    "GPE": "ADDRESS",
    "ADDRESS": "ADDRESS",
    "B-LOC": "ADDRESS",
    "I-LOC": "ADDRESS",
    "ORG": "ORG",
    "ORGANIZATION": "ORG",
    "B-ORG": "ORG",
    "I-ORG": "ORG",
    "DATE": "DATE",
    "DATE_TIME": "DATE",
    "PHONE_NUMBER": "PHONE",
    "PHONE": "PHONE",
    "EMAIL": "EMAIL",
    "EMAIL_ADDRESS": "EMAIL",
    "IBAN": "IBAN",
    "IBAN_CODE": "IBAN",
}


COMMON_PATTERNS = {
    "EMAIL": re.compile(r"\b[\w.%-]+@[\w.-]+\.[A-Za-z]{2,}\b"),
    "DATE": re.compile(
        r"\b(?:\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}[./-]\d{1,2}[./-]\d{1,2}|\d{1,2}\s(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s\d{2,4})\b",
        re.IGNORECASE,
    ),
    "PHONE": re.compile(
        r"(?!\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b)(?:\+49|0)\s?(?:\(?\d{2,5}\)?[\s/-]?)?\d(?:[\s/-]?\d){5,}"
    ),
}


def normalize_label(label: str) -> str:
    return CANONICAL_LABEL_MAPPING.get(label.upper(), label)


def _overlaps(a: EntitySpan, b: EntitySpan) -> bool:
    return a.start < b.end and b.start < a.end


def normalize_entities(entities: list[EntitySpan]) -> list[EntitySpan]:
    normalized: list[EntitySpan] = []
    for entity in entities:
        normalized.append(
            EntitySpan(
                start=entity.start,
                end=entity.end,
                label=normalize_label(entity.label),
                text=entity.text,
            )
        )
    return normalized


def enrich_with_common_patterns(text: str, entities: list[EntitySpan]) -> list[EntitySpan]:
    enriched = list(entities)
    for label, pattern in COMMON_PATTERNS.items():
        for match in pattern.finditer(text):
            candidate = EntitySpan(start=match.start(), end=match.end(), label=label, text=match.group(0))
            if any(_overlaps(candidate, existing) for existing in enriched):
                continue
            enriched.append(candidate)
    return enriched
