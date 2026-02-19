from __future__ import annotations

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


def build_available_engines() -> list[AnonymizationEngine]:
    engines: list[AnonymizationEngine] = []
    for name, engine_type in ENGINE_TYPES.items():
        info = engine_type.info()
        if not info.available:
            continue
        try:
            engines.append(engine_type())
        except Exception as exc:
            print(f"[WARN] Engine {name} konnte nicht initialisiert werden: {exc}")
    return engines
