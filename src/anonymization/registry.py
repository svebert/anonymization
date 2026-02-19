from __future__ import annotations

import os

from anonymization.engines.base import AnonymizationEngine, EngineInfo
from anonymization.engines.external_engine import PhilterEngine, TideEngine
from anonymization.engines.flair_engine import FlairEngine
from anonymization.engines.presidio_engine import PresidioEngine
from anonymization.engines.regex_baseline import RegexBaselineEngine
from anonymization.engines.spacy_engine import SpacyEngine

ENGINE_TYPES: dict[str, type[AnonymizationEngine]] = {
    RegexBaselineEngine.name: RegexBaselineEngine,
    SpacyEngine.name: SpacyEngine,
    FlairEngine.name: FlairEngine,
    PresidioEngine.name: PresidioEngine,
    TideEngine.name: TideEngine,
    PhilterEngine.name: PhilterEngine,
}


def get_engine_infos() -> list[EngineInfo]:
    return [engine_type.info() for engine_type in ENGINE_TYPES.values()]


def probe_engines() -> list[EngineInfo]:
    """Backward-compatible alias."""
    return get_engine_infos()


def _resolve_gpu_preference(gpu_mode: str) -> bool:
    if gpu_mode == "on":
        return True
    if gpu_mode == "off":
        return False
    env_value = os.getenv("ANONYMIZATION_USE_GPU", "").strip().lower()
    return env_value in {"1", "true", "yes", "on"}


def build_available_engines(gpu_mode: str = "auto") -> list[AnonymizationEngine]:
    engines: list[AnonymizationEngine] = []
    use_gpu = _resolve_gpu_preference(gpu_mode)

    gpu_aware_engines = {SpacyEngine.name, FlairEngine.name, PresidioEngine.name}

    for name, engine_type in ENGINE_TYPES.items():
        info = engine_type.info()
        if not info.available:
            continue
        if use_gpu and name in gpu_aware_engines and not info.supports_gpu:
            print(f"[WARN] --gpu on aktiv, aber Engine {name} kann hier keine GPU nutzen; nutze CPU.")
        try:
            if engine_type in {SpacyEngine, FlairEngine, PresidioEngine}:
                engines.append(engine_type(use_gpu=use_gpu))
            else:
                engines.append(engine_type())
        except Exception as exc:
            print(f"[WARN] Engine {name} konnte nicht initialisiert werden: {exc}")
    return engines
