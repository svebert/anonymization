python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e '.[dev,spacy,flair,presidio]'
python -m spacy download de_core_news_sm

# Optional: Docker Desktop muss laufen
# docker compose up -d tide philter

Write-Host "Installation abgeschlossen. Benchmark mit: $env:PYTHONPATH='src'; python -m anonymization.cli --texts 250"
