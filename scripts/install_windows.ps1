python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e '.[dev,spacy,flair,presidio]'
python -m spacy download de_core_news_sm


if ($env:INSTALL_GPU -eq '1') {
    Write-Host "INSTALL_GPU=1 erkannt: installiere optionale GPU-Abhängigkeiten"
    $cupyPackage = if ($env:CUPY_PACKAGE) { $env:CUPY_PACKAGE } else { 'cupy-cuda12x' }
    $torchIndexUrl = if ($env:TORCH_CUDA_INDEX_URL) { $env:TORCH_CUDA_INDEX_URL } else { 'https://download.pytorch.org/whl/cu121' }

    pip install $cupyPackage
    pip install --upgrade --index-url $torchIndexUrl torch torchvision torchaudio

    python -c "import spacy; ok=spacy.prefer_gpu(); print('spacy.prefer_gpu()=', ok)"
    python -c "import torch; print('torch.cuda.is_available()=', torch.cuda.is_available()); print('device_count=', torch.cuda.device_count())"
}

# Optional: Docker Desktop muss laufen
# docker compose up -d tide philter

Write-Host "Installation abgeschlossen. Benchmark mit: $env:PYTHONPATH='src'; python -m anonymization.cli --texts 250"
