from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from anonymization.benchmark import run_performance_benchmark, run_performance_benchmark_detailed
from anonymization.registry import build_available_engines, probe_engines


def _print_progress(engine: str, engine_idx: int, total_engines: int, done: int, total: int) -> None:
    if done == 0:
        print(f"\n[Engine {engine_idx}/{total_engines}] {engine} gestartet")
        return

    should_print = done in {1, total} or done % 10 == 0
    if should_print:
        pct = (done / total) * 100 if total else 100.0
        print(f"  - {engine}: {done:4d}/{total} Texte ({pct:5.1f}%)")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PII-Anonymisierungsbenchmark")
    parser.add_argument("--texts", type=int, default=250, help="Anzahl generierter Texte")
    parser.add_argument("--json", action="store_true", help="JSON statt Tabelle")
    parser.add_argument(
        "--gpu",
        choices=["auto", "on", "off"],
        default="auto",
        help="GPU-Nutzung steuern: auto (ENV), on (erzwingen), off (deaktivieren)",
    )
    parser.add_argument(
        "--engine",
        help="Nur diese Engine ausführen (Name aus der Probe-Ausgabe); ohne Parameter laufen alle verfügbaren Engines",
    )
    parser.add_argument("--text", help="Eigener Input-Text für direkten Engine-Lauf (ohne Benchmark)")
    parser.add_argument("--textfile-in", help="Pfad zu einer UTF-8 Textdatei als Input für direkten Engine-Lauf")
    parser.add_argument(
        "--textfile-out",
        help="Pfad für den Output eines direkten Engine-Laufs. Bei mehreren Engines wird JSON geschrieben.",
    )
    parser.add_argument(
        "--benchmark-resultfile",
        help="Optionaler JSON-Pfad für Benchmark-Einzelergebnisse je Engine (Input, anonymisierter Text, Precision/Recall/F1)",
    )
    return parser.parse_args()


def _select_engines(gpu_mode: str, single_engine: str | None) -> list:
    engines = build_available_engines(gpu_mode=gpu_mode)
    if single_engine is None:
        return engines
    return [engine for engine in engines if engine.name == single_engine]


def _run_single_text_mode(args: argparse.Namespace, engines: list) -> None:
    if args.text and args.textfile_in:
        raise SystemExit("Bitte entweder --text oder --textfile-in verwenden, nicht beides.")

    if args.textfile_in:
        text = Path(args.textfile_in).read_text(encoding="utf-8")
    else:
        text = args.text

    if text is None:
        raise SystemExit("Für direkten Lauf bitte --text oder --textfile-in setzen.")

    outputs: list[dict[str, str]] = []
    for engine in engines:
        result = engine.anonymize(text)
        print(f"\n== {engine.name} ==")
        print(result.anonymized_text)
        outputs.append({"engine": engine.name, "input_text": text, "anonymized_text": result.anonymized_text})

    if args.textfile_out:
        out_path = Path(args.textfile_out)
        if len(outputs) == 1:
            out_path.write_text(outputs[0]["anonymized_text"], encoding="utf-8")
        else:
            out_path.write_text(json.dumps(outputs, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nOutput geschrieben nach: {out_path}")


def main() -> None:
    args = _parse_args()

    print(f"== Engine Probe (gpu={args.gpu}) ==")
    for info in probe_engines():
        status = "OK" if info.available else "SKIP"
        gpu = "GPU" if info.supports_gpu else "CPU"
        print(f"[{status}] {info.name:15s} ({gpu}) - {info.reason}")

    engines = _select_engines(gpu_mode=args.gpu, single_engine=args.engine)
    if not engines:
        if args.engine:
            print(f"Keine verfügbare Engine mit Namen '{args.engine}'.")
        else:
            print("Keine Engine verfügbar.")
        return

    single_text_mode = args.text is not None or args.textfile_in is not None
    if single_text_mode:
        _run_single_text_mode(args, engines)
        return

    print(f"\nBenchmark läuft mit {len(engines)} Engines und {args.texts} Texten...")

    if args.benchmark_resultfile:
        detailed_rows = run_performance_benchmark_detailed(engines, n_texts=args.texts, progress_callback=_print_progress)
        rows = [entry.metrics for entry in detailed_rows]
        payload = [
            {
                "engine": entry.metrics.engine,
                "runtime_sec": entry.metrics.runtime_sec,
                "runtime_per_text_ms": entry.metrics.runtime_per_text_ms,
                "precision": entry.metrics.precision,
                "recall": entry.metrics.recall,
                "f1": entry.metrics.f1,
                "samples": [asdict(sample) for sample in entry.samples],
            }
            for entry in detailed_rows
        ]
        Path(args.benchmark_resultfile).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Detaillierte Benchmark-Ergebnisse geschrieben nach: {args.benchmark_resultfile}")
    else:
        rows = run_performance_benchmark(engines, n_texts=args.texts, progress_callback=_print_progress)

    if args.json:
        print(json.dumps([asdict(r) for r in rows], indent=2, ensure_ascii=False))
        return

    print("\n== Results ==")
    print(f"{'engine':16s} {'runtime_s':>10s} {'ms/text':>10s} {'precision':>10s} {'recall':>10s} {'f1':>10s}")
    for row in rows:
        print(
            f"{row.engine:16s} {row.runtime_sec:10.3f} {row.runtime_per_text_ms:10.2f}"
            f" {row.precision:10.3f} {row.recall:10.3f} {row.f1:10.3f}"
        )


if __name__ == "__main__":
    main()
