from __future__ import annotations

import os
import shutil
import subprocess

from anonymization.engines.base import AnonymizationEngine, EngineInfo
from anonymization.models import AnonymizationResult


class TideEngine(AnonymizationEngine):
    name = "tide"

    def __init__(self, executable: str | None = None) -> None:
        self.executable = executable or os.getenv("TIDE_CLI")
        if not self.executable:
            raise RuntimeError("TIDE_CLI ist nicht gesetzt.")

    def anonymize(self, text: str) -> AnonymizationResult:
        proc = subprocess.run([self.executable], input=text, text=True, capture_output=True, check=True)
        return AnonymizationResult(text, proc.stdout.strip(), [], self.name)

    @staticmethod
    def info() -> EngineInfo:
        exe = os.getenv("TIDE_CLI")
        if exe and os.path.exists(exe):
            return EngineInfo(name=TideEngine.name, available=True, reason=f"CLI gefunden: {exe}")
        return EngineInfo(
            name=TideEngine.name,
            available=False,
            reason="Tide wird hier per Docker-Service angebunden. Setze TIDE_CLI auf lokales Wrapper-Skript oder nutze docker compose.",
        )


class PhilterEngine(AnonymizationEngine):
    name = "philter"

    def __init__(self) -> None:
        if not shutil.which("philter"):
            raise RuntimeError("philter CLI nicht im PATH")

    def anonymize(self, text: str) -> AnonymizationResult:
        proc = subprocess.run(["philter"], input=text, text=True, capture_output=True, check=True)
        return AnonymizationResult(text, proc.stdout.strip(), [], self.name)

    @staticmethod
    def info() -> EngineInfo:
        if shutil.which("philter"):
            return EngineInfo(name=PhilterEngine.name, available=True, reason="philter CLI im PATH")
        return EngineInfo(
            name=PhilterEngine.name,
            available=False,
            reason="Philter per Docker/CLI nutzbar. Ohne laufenden Container oder lokale CLI wird diese Engine übersprungen.",
        )
