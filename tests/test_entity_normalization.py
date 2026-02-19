from anonymization.engines.base import enrich_with_common_patterns, normalize_entities
from anonymization.models import EntitySpan


def test_normalize_entities_maps_engine_specific_labels() -> None:
    entities = [
        EntitySpan(start=0, end=3, label="PER", text="Max"),
        EntitySpan(start=13, end=20, label="LOC", text="Hamburg"),
        EntitySpan(start=24, end=34, label="DATE_TIME", text="01.01.2024"),
    ]

    normalized = normalize_entities(entities)

    assert [e.label for e in normalized] == ["PERSON", "ADDRESS", "DATE"]


def test_enrich_adds_phone_and_date_without_overwriting_existing_spans() -> None:
    text = "Max wohnt in Hamburg. Ruf mich an: 0179 88134. Geburtstag: 17.12.86"
    existing = [EntitySpan(start=0, end=3, label="PERSON", text="Max")]

    enriched = enrich_with_common_patterns(text, existing)

    labels = {e.label for e in enriched}
    assert "PERSON" in labels
    assert "PHONE" in labels
    assert "DATE" in labels


def test_enrich_skips_overlapping_matches() -> None:
    text = "Kontakt: 0179 88134"
    existing = [EntitySpan(start=9, end=19, label="PHONE", text="0179 88134")]

    enriched = enrich_with_common_patterns(text, existing)

    phones = [e for e in enriched if e.label == "PHONE"]
    assert len(phones) == 1
