#!/usr/bin/env bash
set -euo pipefail

python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev,spacy,flair,presidio]'
python -m spacy download de_core_news_sm

if [[ "${INSTALL_GPU:-0}" == "1" ]]; then
  echo "INSTALL_GPU=1 erkannt: installiere optionale GPU-Abhängigkeiten"
  CUPY_PACKAGE="${CUPY_PACKAGE:-cupy-cuda12x}"
  TORCH_CUDA_INDEX_URL="${TORCH_CUDA_INDEX_URL:-https://download.pytorch.org/whl/cu121}"

  pip install "${CUPY_PACKAGE}"
  pip install --upgrade --index-url "${TORCH_CUDA_INDEX_URL}" torch torchvision torchaudio

  python -c "import spacy; ok=spacy.prefer_gpu(); print('spacy.prefer_gpu()=', ok)"
  python -c "import torch; print('torch.cuda.is_available()=', torch.cuda.is_available()); print('device_count=', torch.cuda.device_count())"
fi

docker compose up -d tide philter

echo "Installation abgeschlossen. Benchmark mit: PYTHONPATH=src python -m anonymization.cli --texts 250"
