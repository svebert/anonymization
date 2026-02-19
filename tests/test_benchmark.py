from anonymization.benchmark import run_performance_benchmark
from anonymization.engines.base import apply_mask
from anonymization.engines.regex_baseline import RegexBaselineEngine
from anonymization.models import EntitySpan


def test_benchmark_runs_for_single_engine() -> None:
    rows = run_performance_benchmark([RegexBaselineEngine()], n_texts=5)
    assert len(rows) == 1
    assert rows[0].texts == 5
    assert rows[0].runtime_sec >= 0
    assert rows[0].runtime_per_text_ms >= 0
    assert 0 <= rows[0].precision <= 1
    assert 0 <= rows[0].recall <= 1
    assert 0 <= rows[0].f1 <= 1


def test_apply_mask_decorates_placeholders() -> None:
    text = "Max Mustermann erreichte uns am 01.01.2024"
    entities = [
        EntitySpan(start=0, end=14, label="PERSON", text="Max Mustermann"),
        EntitySpan(start=32, end=42, label="DATE", text="01.01.2024"),
    ]

    anonymized = apply_mask(text, entities)
    assert "__ANON_PERSON__" in anonymized
    assert "__ANON_DATE__" in anonymized
