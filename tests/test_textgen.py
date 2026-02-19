from pathlib import Path

from anonymization.textgen import GermanPIITextGenerator, TextGeneratorConfig


def test_generator_creates_entities_and_word_range() -> None:
    generator = GermanPIITextGenerator()
    sample = generator.generate_one(20)

    assert 18 <= len(sample.text.split()) <= 40
    assert len(sample.entities) == 8
    for entity in sample.entities:
        assert sample.text[entity.start : entity.end] == entity.text


def test_generator_can_extend_filler_from_local_wordlist(tmp_path: Path) -> None:
    words_file = tmp_path / "words.txt"
    words_file.write_text("Hyperkoagulabilität\nTelematik-Infrastruktur\nVersorgungsforschung", encoding="utf-8")

    generator = GermanPIITextGenerator(TextGeneratorConfig(extra_wordlist_path=str(words_file), seed=7))
    sample = generator.generate_one(80)

    assert any(token in sample.text for token in ["Hyperkoagulabilität", "Telematik-Infrastruktur", "Versorgungsforschung"])
