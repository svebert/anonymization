from types import SimpleNamespace

from anonymization.engines.presidio_engine import PresidioEngine


def test_presidio_uses_framework_placeholders_for_known_labels() -> None:
    engine = object.__new__(PresidioEngine)
    engine._analyzer = SimpleNamespace(
        analyze=lambda text, language: [
            SimpleNamespace(start=0, end=3, entity_type="PERSON"),
            SimpleNamespace(start=14, end=22, entity_type="LOCATION"),
            SimpleNamespace(start=27, end=37, entity_type="DATE_TIME"),
        ]
    )

    text = "Max wohnt in Hamburg am 01.01.2024"
    result = engine.anonymize(text)

    assert "__ANON_PERSON__" in result.anonymized_text
    assert "__ANON_ADDRESS__" in result.anonymized_text
    assert "__ANON_DATE__" in result.anonymized_text


def test_presidio_keeps_unknown_labels() -> None:
    engine = object.__new__(PresidioEngine)
    engine._analyzer = SimpleNamespace(
        analyze=lambda text, language: [SimpleNamespace(start=0, end=3, entity_type="CUSTOM_LABEL")]
    )

    text = "XYZ"
    result = engine.anonymize(text)

    assert result.anonymized_text == "__ANON_CUSTOM_LABEL__"
