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


def test_enrich_prefers_date_for_numeric_date_strings() -> None:
    text = "Termin: 01/01/2024"

    enriched = enrich_with_common_patterns(text, [])

    date_matches = [e for e in enriched if e.label == "DATE"]
    phone_matches = [e for e in enriched if e.label == "PHONE"]
    assert len(date_matches) == 1
    assert not phone_matches


def test_enrich_detects_us_style_and_iso_dates() -> None:
    text = "US: 12-31-2024, ISO: 2024-12-31"

    enriched = enrich_with_common_patterns(text, [])

    dates = [e.text for e in enriched if e.label == "DATE"]
    assert "12-31-2024" in dates
    assert "2024-12-31" in dates
