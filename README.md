# Anonymization Benchmark (DE-first)

Dieses Projekt erzeugt synthetische **deutsche Freitexte mit PII/Named Entities** und benchmarkt mehrere Anonymisierungs-Engines unter einem einheitlichen Interface.

## Ziele

- Generierung von Testtexten (10–100 Wörter) mit Gold-Annotationen (Spans)
- Einheitliches Interface für mehrere Engines
- CPU-first (Windows geeignet), mit GPU-Hinweis pro Engine
- Performance-/Qualitätsvergleich über 250 Texte

## Architektur

- `anonymization.textgen.GermanPIITextGenerator`: Generator für deutsche Freitexte + Gold-Spans
- `anonymization.engines.*`: Adapter pro Engine
- `anonymization.registry`: Engine-Infos + dynamischer Build verfügbarer Engines
- `anonymization.benchmark`: Laufzeit- und Qualitätsmetriken
- `anonymization.cli`: CLI zum Ausführen des Benchmarks

## Unterstützte Engines

Der Framework-Adapter ist enthalten für:

- ✅ `regex_baseline` (immer verfügbar)
- ⚙️ `spacy_de` (benötigt `spacy` + `de_core_news_sm`)
- ⚙️ `flair_ner_de` (benötigt `flair`, Modell-Download beim ersten Run)
- ⚙️ `presidio` (benötigt `presidio-analyzer` + `presidio-anonymizer`; DE-Qualität modellabhängig)
- ⚙️ `tide` (optional per Docker Compose, oder eigener `TIDE_CLI`-Wrapper)
- ⚙️ `philter` (optional per Docker Compose/CLI)

> Wenn eine Engine nicht verfügbar ist, wird sie automatisch übersprungen und der Grund angezeigt.

## Installation

### Schnellstart Linux/macOS

```bash
./scripts/install_linux.sh
```

### Schnellstart Windows (PowerShell)

```powershell
./scripts/install_windows.ps1
```

### Manuell

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .[dev]
# optional:
pip install -e .[spacy,flair,presidio]
python -m spacy download de_core_news_sm
```

Optional Docker-Engines starten (Tide + Philter):

```bash
docker compose up -d tide philter
```

Oder via Makefile:

```bash
make install
make install-all
make engines-up
```

## Textgenerierung

- Deutsche Testdaten mit typischen und "exotischeren" Namen/Straßen.
- Erweiterbar über lokale Wortlisten oder URL-Korpus (`extra_wordlist_path`, `extra_wordlist_url`).
- Enthält Labels: `PERSON`, `EMAIL`, `PHONE`, `ADDRESS`, `DATE`, `ORG`, `IBAN`, `INSURANCE_ID`.

## Platzhalter-Format

Anonymisierte Treffer werden explizit dekoriert als:

- `__ANON_<LABEL>__`, z. B. `__ANON_PERSON__`

Damit lassen sie sich robust per Regex finden.

## Benchmark ausführen

```bash
python -m anonymization.cli --texts 250
```

JSON-Ausgabe:

```bash
python -m anonymization.cli --texts 250 --json
```

Hinweis für Windows: Der Aufruf funktioniert direkt aus dem Projekt-Root, sofern du das Paket wie oben mit `pip install -e .[dev]` (optional mit Extras) installiert hast.

## Metriken

- `runtime_sec`: Gesamtzeit pro Engine für alle Texte
- `precision`, `recall`, `f1`: Entity-Span-Matching gegen Generator-Goldstandard

## Hinweise zu Windows/CPU/GPU

- Der Code läuft CPU-only ohne GPU-Abhängigkeit.
- GPU ist optional und wird im Info-Status gemeldet (z. B. Flair via Torch CUDA).
- Das Interface ist engine-agnostisch und kann GPU-fähige Backends nutzen, sobald installiert/konfiguriert.
