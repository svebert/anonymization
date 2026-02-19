from __future__ import annotations

import random
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

from .models import EntitySpan, GeneratedText


@dataclass(slots=True)
class TextGeneratorConfig:
    seed: int = 42
    min_words: int = 10
    max_words: int = 100
    extra_wordlist_path: str | None = None
    extra_wordlist_url: str | None = None


class GermanPIITextGenerator:
    """Generiert deutsche Freitexte mit kontrollierten PII-/NER-Spans."""

    FIRST_NAMES = [
        "Anna", "Lukas", "Sophie", "Murat", "Fatima", "Jonas", "Leonie", "Mehmet", "Paul", "Mia",
        "Saoirse", "Krzysztof", "Ngọc", "Aylin", "Eren", "Oğuz", "Chinedu", "Xiomara",
    ]
    LAST_NAMES = [
        "Müller", "Schmidt", "Kaya", "Schneider", "Fischer", "Weber", "Yılmaz", "Hoffmann",
        "Nowak", "N'Diaye", "Papadopoulos", "Al-Hassan", "Dvořák", "Åkesson",
    ]
    STREETS = [
        "Hauptstraße", "Bahnhofstraße", "Lindenweg", "Gartenweg", "Schillerstraße",
        "Jean-Paul-Sartre-Allee", "Am-Weißen-See", "Frédéric-Chopin-Platz", "İnönü-Straße",
    ]
    CITIES = ["Berlin", "Hamburg", "München", "Köln", "Leipzig", "Stuttgart", "Freiburg", "Dresden"]
    ORGS = ["Charité", "Techniker Krankenkasse", "Uniklinik Köln", "AOK", "Bundesagentur für Arbeit"]
    FILLER = [
        "berichtete", "dass", "heute", "eine", "klinische", "Nachkontrolle", "stattfand", "und", "die", "Dokumentation",
        "vollständig", "war", "bei", "der", "ambulanten", "Vorstellung", "mit", "weiteren", "Hinweisen", "zum",
        "Therapieplan", "im", "Kontext", "einer", "früheren", "Diagnose", "ohne", "akute", "Beschwerden",
    ]

    def __init__(self, config: TextGeneratorConfig | None = None) -> None:
        self.config = config or TextGeneratorConfig()
        self.rng = random.Random(self.config.seed)
        self._filler_pool = list(self.FILLER)
        self._extend_filler_pool()

    @staticmethod
    def _tokenize_words(raw_text: str) -> list[str]:
        return [w for w in re.findall(r"[A-Za-zÄÖÜäöüß][\wÄÖÜäöüß-]{2,}", raw_text) if len(w) >= 3]

    def _extend_filler_pool(self) -> None:
        if self.config.extra_wordlist_path:
            p = Path(self.config.extra_wordlist_path)
            if p.exists():
                self._filler_pool.extend(self._tokenize_words(p.read_text(encoding="utf-8")))
        if self.config.extra_wordlist_url:
            with urlopen(self.config.extra_wordlist_url, timeout=10) as response:  # noqa: S310
                body = response.read().decode("utf-8", errors="ignore")
                self._filler_pool.extend(self._tokenize_words(body))

    def _entity(self, text: str, label: str, source: str) -> EntitySpan:
        start = text.index(source)
        return EntitySpan(start=start, end=start + len(source), label=label, text=source)

    def generate_one(self, target_words: int | None = None) -> GeneratedText:
        words = target_words or self.rng.randint(self.config.min_words, self.config.max_words)

        person = f"{self.rng.choice(self.FIRST_NAMES)} {self.rng.choice(self.LAST_NAMES)}"
        city = self.rng.choice(self.CITIES)
        org = self.rng.choice(self.ORGS)
        street_number = self.rng.randint(1, 180)
        street = f"{self.rng.choice(self.STREETS)} {street_number}, {city}"
        phone = f"+49 17{self.rng.randint(0,9)} {self.rng.randint(1000000, 9999999)}"
        email = f"{person.lower().replace(' ', '.').replace('ü', 'ue').replace('ö', 'oe').replace('ä', 'ae')}@beispiel.de"
        date = f"{self.rng.randint(1,28):02d}.{self.rng.randint(1,12):02d}.202{self.rng.randint(0,4)}"
        iban = f"DE{self.rng.randint(10,99)}{self.rng.randint(10**18, 10**19-1)}"
        insurance = f"KV-{self.rng.randint(1000,9999)}-{self.rng.randint(100000,999999)}"

        template = (
            f"Patient {person} erschien am {date} in {org}. "
            f"Kontakt: {email}, Telefon {phone}. "
            f"Adresse: {street}. IBAN: {iban}. Versicherungsnr: {insurance}. "
        )

        filler_words = [self.rng.choice(self._filler_pool) for _ in range(max(0, words - len(template.split())))]
        text = (template + " ".join(filler_words)).strip()

        entities = [
            self._entity(text, "PERSON", person),
            self._entity(text, "DATE", date),
            self._entity(text, "ORG", org),
            self._entity(text, "EMAIL", email),
            self._entity(text, "PHONE", phone),
            self._entity(text, "ADDRESS", street),
            self._entity(text, "IBAN", iban),
            self._entity(text, "INSURANCE_ID", insurance),
        ]
        return GeneratedText(text=text, entities=entities)

    def generate_batch(self, n: int, min_words: int | None = None, max_words: int | None = None) -> list[GeneratedText]:
        local_min = min_words or self.config.min_words
        local_max = max_words or self.config.max_words
        return [self.generate_one(self.rng.randint(local_min, local_max)) for _ in range(n)]
