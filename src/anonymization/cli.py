from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from anonymization.benchmark import run_performance_benchmark
from anonymization.registry import build_available_engines, probe_engines


def _print_progress(engine: str, engine_idx: int, total_engines: int, done: int, total: int) -> None:
    if done == 0:
        print(f"\n[Engine {engine_idx}/{total_engines}] {engine} gestartet")
        return

    should_print = done in {1, total} or done % 10 == 0
    if should_print:
        pct = (done / total) * 100 if total else 100.0
        print(f"  - {engine}: {done:4d}/{total} Texte ({pct:5.1f}%)")


def main() -> None:
    parser = argparse.ArgumentParser(description="PII-Anonymisierungsbenchmark")
    parser.add_argument("--texts", type=int, default=250, help="Anzahl generierter Texte")
    parser.add_argument("--json", action="store_true", help="JSON statt Tabelle")
    parser.add_argument(
        "--gpu",
        choices=["auto", "on", "off"],
        default="auto",
        help="GPU-Nutzung steuern: auto (ENV), on (erzwingen), off (deaktivieren)",
    )
    args = parser.parse_args()

    print(f"== Engine Probe (gpu={args.gpu}) ==")
    for info in probe_engines():
        status = "OK" if info.available else "SKIP"
        gpu = "GPU" if info.supports_gpu else "CPU"
        print(f"[{status}] {info.name:15s} ({gpu}) - {info.reason}")

    engines = build_available_engines(gpu_mode=args.gpu)
    if not engines:
        print("Keine Engine verfügbar.")
        return

    print(f"\nBenchmark läuft mit {len(engines)} Engines und {args.texts} Texten...")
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
