from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from anonymization.engines.base import AnonymizationEngine
from anonymization.models import EntitySpan
from anonymization.textgen import GermanPIITextGenerator


@dataclass(slots=True)
class EngineMetrics:
    engine: str
    runtime_sec: float
    runtime_per_text_ms: float
    texts: int
    precision: float
    recall: float
    f1: float


@dataclass(slots=True)
class SampleBenchmarkResult:
    input_text: str
    anonymized_text: str
    precision: float
    recall: float
    f1: float


@dataclass(slots=True)
class EngineBenchmarkResult:
    metrics: EngineMetrics
    samples: list[SampleBenchmarkResult]


def _overlap(a: EntitySpan, b: EntitySpan) -> int:
    return max(0, min(a.end, b.end) - max(a.start, b.start))


def _score(pred: list[EntitySpan], gold: list[EntitySpan]) -> tuple[float, float, float]:
    matched_gold: set[int] = set()
    tp = 0
    for p in pred:
        best = None
        best_overlap = 0
        for i, g in enumerate(gold):
            if i in matched_gold:
                continue
            ov = _overlap(p, g)
            if ov > best_overlap:
                best_overlap = ov
                best = i
        if best is not None and best_overlap > 0:
            matched_gold.add(best)
            tp += 1

    fp = max(0, len(pred) - tp)
    fn = max(0, len(gold) - tp)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0
    return precision, recall, f1


def run_performance_benchmark(
    engines: list[AnonymizationEngine],
    n_texts: int = 250,
    progress_callback: Callable[[str, int, int, int, int], None] | None = None,
) -> list[EngineMetrics]:
    generator = GermanPIITextGenerator()
    samples = generator.generate_batch(n_texts, min_words=10, max_words=100)

    rows: list[EngineMetrics] = []
    total_engines = len(engines)

    for engine_idx, engine in enumerate(engines, start=1):
        if progress_callback is not None:
            progress_callback(engine.name, engine_idx, total_engines, 0, n_texts)

        t0 = time.perf_counter()
        p_sum = r_sum = f_sum = 0.0

        for text_idx, sample in enumerate(samples, start=1):
            result = engine.anonymize(sample.text)
            p, r, f1 = _score(result.entities, sample.entities)
            p_sum += p
            r_sum += r
            f_sum += f1

            if progress_callback is not None:
                progress_callback(engine.name, engine_idx, total_engines, text_idx, n_texts)

        runtime = time.perf_counter() - t0
        rows.append(
            EngineMetrics(
                engine=engine.name,
                runtime_sec=runtime,
                runtime_per_text_ms=(runtime / n_texts * 1000) if n_texts else 0.0,
                texts=n_texts,
                precision=p_sum / n_texts,
                recall=r_sum / n_texts,
                f1=f_sum / n_texts,
            )
        )

    return sorted(rows, key=lambda x: x.runtime_sec)


def run_performance_benchmark_detailed(
    engines: list[AnonymizationEngine],
    n_texts: int = 250,
    progress_callback: Callable[[str, int, int, int, int], None] | None = None,
) -> list[EngineBenchmarkResult]:
    generator = GermanPIITextGenerator()
    samples = generator.generate_batch(n_texts, min_words=10, max_words=100)

    results: list[EngineBenchmarkResult] = []
    total_engines = len(engines)

    for engine_idx, engine in enumerate(engines, start=1):
        if progress_callback is not None:
            progress_callback(engine.name, engine_idx, total_engines, 0, n_texts)

        t0 = time.perf_counter()
        p_sum = r_sum = f_sum = 0.0
        sample_results: list[SampleBenchmarkResult] = []

        for text_idx, sample in enumerate(samples, start=1):
            result = engine.anonymize(sample.text)
            p, r, f1 = _score(result.entities, sample.entities)
            p_sum += p
            r_sum += r
            f_sum += f1
            sample_results.append(
                SampleBenchmarkResult(
                    input_text=sample.text,
                    anonymized_text=result.anonymized_text,
                    precision=p,
                    recall=r,
                    f1=f1,
                )
            )

            if progress_callback is not None:
                progress_callback(engine.name, engine_idx, total_engines, text_idx, n_texts)

        runtime = time.perf_counter() - t0
        metrics = EngineMetrics(
            engine=engine.name,
            runtime_sec=runtime,
            runtime_per_text_ms=(runtime / n_texts * 1000) if n_texts else 0.0,
            texts=n_texts,
            precision=p_sum / n_texts,
            recall=r_sum / n_texts,
            f1=f_sum / n_texts,
        )
        results.append(EngineBenchmarkResult(metrics=metrics, samples=sample_results))

    return sorted(results, key=lambda x: x.metrics.runtime_sec)
