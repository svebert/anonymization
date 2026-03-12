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
# optional mit GPU-Paketen (spaCy + Flair/PyTorch):
INSTALL_GPU=1 TORCH_CUDA_INDEX_URL=https://download.pytorch.org/whl/cu121 ./scripts/install_linux.sh
```

### Schnellstart Windows (PowerShell)

```powershell
./scripts/install_windows.ps1
# optional mit GPU-Paketen (spaCy + Flair/PyTorch):
$env:INSTALL_GPU='1'; $env:TORCH_CUDA_INDEX_URL='https://download.pytorch.org/whl/cu121'; ./scripts/install_windows.ps1
```


#### Typische Windows-Fehler (PyCharm/PowerShell)

Wenn in der Ausgabe so etwas wie `Python 3.9`, `requires-python >=3.10`, `dataclass(..., slots=True)` oder NumPy-Dateien mit `cp311` bei einem `cp39`-Interpreter auftauchen, ist die virtuelle Umgebung mit der falschen Python-Version erstellt worden.

Empfohlener Fix:

```powershell
# im Projektroot
$env:FORCE_RECREATE_VENV='1'
./scripts/install_windows.ps1
```

Danach in PyCharm als Interpreter **`.venv\Scripts\python.exe`** auswählen (nicht globales `Python39`).

Das Skript nutzt unter Windows bevorzugt `py -3.11`, fällt aber auf `py -3` bzw. `python` zurück, falls 3.11 nicht installiert ist.

### Manuell

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .[dev]
# optional:
pip install -e .[spacy,flair,presidio]
python -m spacy download de_core_news_sm
python -m spacy download en_core_web_sm  # für Presidio EN-Fallback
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
- Engine-spezifische NER-Labels (z. B. `PER`, `LOC`, `DATE_TIME`) werden auf Framework-Labels normalisiert, damit alle Engines dieselben Platzhalter erzeugen.

## Platzhalter-Format

Anonymisierte Treffer werden explizit dekoriert als:

- `__ANON_<LABEL>__`, z. B. `__ANON_PERSON__`

Damit lassen sie sich robust per Regex finden.

## CLI nutzen (Benchmark + eigener Text)

### Benchmark ausführen

```bash
python -m anonymization.cli --texts 250
python -m anonymization.cli --texts 250 --gpu on
```

Nur eine bestimmte Engine benchmarken:

```bash
python -m anonymization.cli --texts 250 --engine regex_baseline
```

JSON-Ausgabe der aggregierten Metriken:

```bash
python -m anonymization.cli --texts 250 --json
```

Optionales detailliertes Benchmark-Resultfile (pro Engine inkl. Input-Text, anonymisiertem Text und Precision/Recall/F1 je Sample):

```bash
python -m anonymization.cli --texts 250 --benchmark-resultfile benchmark_details.json
```

### Eigenen Text anonymisieren (ohne Benchmark)

Eigenen Text direkt per Argument über **alle verfügbaren Engines** laufen lassen:

```bash
python -m anonymization.cli --text "Max Mustermann, max@example.com, +49 30 123456"
```

Eigenen Text nur über **eine bestimmte Engine** laufen lassen:

```bash
python -m anonymization.cli --engine regex_baseline --text "Max Mustermann, max@example.com"
```

Input/Output per Datei:

```bash
python -m anonymization.cli --engine regex_baseline --textfile-in input.txt --textfile-out output.txt
```

Wenn kein `--engine` gesetzt ist und mehrere Engines aktiv sind, schreibt `--textfile-out` eine JSON-Datei mit den Ergebnissen aller Engines.

Hinweis für Windows: Der Aufruf funktioniert direkt aus dem Projekt-Root, sofern du das Paket wie oben mit `pip install -e .[dev]` (optional mit Extras) installiert hast.

## Metriken

- `runtime_sec`: Gesamtzeit pro Engine für alle Texte
- `runtime_per_text_ms`: Normierte Laufzeit in Millisekunden pro Text
- `precision`, `recall`, `f1`: Entity-Span-Matching gegen Generator-Goldstandard

## Hinweise zu Windows/CPU/GPU

- Standardmäßig läuft alles auf CPU.
- GPU kann aktiviert werden mit `--gpu on` oder über `ANONYMIZATION_USE_GPU=1` (bei `--gpu auto`).
- `spacy_de` und `presidio` nutzen bei aktivierter GPU `spacy.prefer_gpu()` (dafür muss CuPy zur CUDA-Version passen).
- `flair_ner_de` nutzt bei aktivierter GPU automatisch `cuda:0`, wenn CUDA via PyTorch verfügbar ist (`torch.cuda.is_available() == True`).
- Wenn `--gpu on` gesetzt ist, aber eine Engine keine GPU verwenden kann, wird explizit ein Warnhinweis geloggt und auf CPU zurückgefallen.

### GPU-Aktivierung für spaCy (CuPy)

Für spaCy-GPU wird ein passendes CuPy-Paket benötigt (je nach CUDA-Major-Version):

```bash
# CUDA 12.x
pip install cupy-cuda12x
# oder CUDA 11.x
pip install cupy-cuda11x
python -c "import spacy; import cupy; ok=spacy.prefer_gpu(); print('spacy.prefer_gpu()=', ok); print('CuPy=', cupy.__version__)"
```

Wenn `spacy.prefer_gpu()` `False` bleibt, passen i. d. R. CUDA-Treiber, CuPy-Build und installierte CUDA-Runtime nicht zueinander.

### GPU-Aktivierung für Flair (PyTorch/CUDA)

Flair verwendet PyTorch; entscheidend ist also ein CUDA-fähiges Torch-Build. Beispiel (Windows/Linux, CUDA 12.1 Wheels):

```powershell
pip install --index-url https://download.pytorch.org/whl/cu121 torch torchvision torchaudio
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

Zusatzcheck für Flair:

```bash
python -c "import torch; from flair import device; print('cuda:', torch.cuda.is_available()); print('flair device:', device)"
```

Wenn `torch.cuda.is_available()` `False` liefert, prüfe NVIDIA-Treiber, CUDA-Toolkit/Runtime und ob die installierte Torch-Version zur CUDA-Version passt.

## Embedding-Privacy-Experimente (Deutsch)

Für die angefragten Embedding/Decoding-Experimente gibt es eine dedizierte Pipeline:

- Testdaten (10 deutsche Texte mit Namen, Adressen, Kreditkarten, Telefonen, Versicherungsnummern): `data/pii_test_texts_de.csv`
- Pipeline-Skript: `python -m anonymization.embedding_experiments`
- Ergebnis-Readme: `EMBEDDING_EXPERIMENT_README.md`
- Ergebnis-CSV: `artifacts/embedding_experiment_results.csv`
- GitHub Action: `.github/workflows/embedding-privacy-experiments.yml`

Die Action führt vier Verfahren aus:
1. Baseline (encode/decode ohne Rauschen)
2. Encode + Decode mit `epsilon=0.5`
3. Encode + Decode mit `epsilon=2`
4. Encode + Decode mit `epsilon=5`

Zusätzlich werden Startzeit, Endzeit und gesamte Pipeline-Laufzeit protokolliert.
Bei Epsilon-Experimenten wird der jeweilige Originaltext beim kNN-Decoding ausgeschlossen, damit starke Perturbationen nicht trivial zum identischen Self-Match führen.
