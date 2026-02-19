#!/usr/bin/env bash
set -euo pipefail

python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev,spacy,flair,presidio]'
python -m spacy download de_core_news_sm

docker compose up -d tide philter

echo "Installation abgeschlossen. Benchmark mit: PYTHONPATH=src python -m anonymization.cli --texts 250"
