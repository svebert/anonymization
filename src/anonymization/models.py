from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class EntityLabel(str, Enum):
    PERSON = "PERSON"
    EMAIL = "EMAIL"
    PHONE = "PHONE"
    ADDRESS = "ADDRESS"
    DATE = "DATE"
    ORG = "ORG"
    IBAN = "IBAN"
    INSURANCE_ID = "INSURANCE_ID"


PLACEHOLDER_PREFIX = "__ANON_"
PLACEHOLDER_SUFFIX = "__"


@dataclass(slots=True)
class EntitySpan:
    start: int
    end: int
    label: str
    text: str

    @property
    def placeholder(self) -> str:
        return f"{PLACEHOLDER_PREFIX}{self.label}{PLACEHOLDER_SUFFIX}"


@dataclass(slots=True)
class GeneratedText:
    text: str
    entities: list[EntitySpan]


@dataclass(slots=True)
class AnonymizationResult:
    original_text: str
    anonymized_text: str
    entities: list[EntitySpan]
    engine_name: str
