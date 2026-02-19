$ErrorActionPreference = 'Stop'

function Get-PythonCommand {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        try {
            & py -3.11 -c "import sys" | Out-Null
            return @{ Exe = 'py'; PrefixArgs = @('-3.11') }
        } catch {
            Write-Host 'Hinweis: py -3.11 nicht verfügbar, versuche Python-Launcher-Fallback.'
        }

        try {
            & py -3 -c "import sys" | Out-Null
            return @{ Exe = 'py'; PrefixArgs = @('-3') }
        } catch {
            Write-Host 'Hinweis: Python-Launcher (py) gefunden, aber kein passender 3.x-Interpreter auswählbar.'
        }
    }

    if (Get-Command python -ErrorAction SilentlyContinue) {
        return @{ Exe = 'python'; PrefixArgs = @() }
    }

    throw 'Kein Python gefunden. Installiere Python 3.10+ und stelle sicher, dass py oder python in PATH ist.'
}

function Invoke-Python([hashtable]$PythonCmd, [string[]]$PythonArgs) {
    $allArgs = @($PythonCmd.PrefixArgs + $PythonArgs)
    $output = & $PythonCmd.Exe @allArgs

    if ($LASTEXITCODE -ne 0) {
        throw "Python-Aufruf fehlgeschlagen: $($PythonCmd.Exe) $($allArgs -join ' ')"
    }

    return $output
}

function Get-PythonVersion([hashtable]$PythonCmd) {
    $versionOutput = Invoke-Python -PythonCmd $PythonCmd -PythonArgs @('-c', "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    if ($null -eq $versionOutput) {
        throw 'Konnte Python-Version nicht ermitteln (keine Ausgabe).'
    }

    $version = ($versionOutput | Select-Object -First 1).ToString().Trim()
    if (-not $version) {
        throw 'Konnte Python-Version nicht ermitteln.'
    }
    return $version
}

function Ensure-MinimumPythonVersion([string]$Version) {
    $parts = $Version.Split('.')
    $major = [int]$parts[0]
    $minor = [int]$parts[1]

    if (($major -lt 3) -or (($major -eq 3) -and ($minor -lt 10))) {
        throw "Dieses Projekt benötigt Python >= 3.10 (gefunden: $Version). Bitte verwende in PyCharm einen 3.10+/3.11-Interpreter und erstelle die .venv neu."
    }
}


function Initialize-CudaPath {
    if ($env:CUDA_PATH) {
        Write-Host "CUDA_PATH bereits gesetzt: $env:CUDA_PATH"
        return
    }

    if (Get-Command nvcc -ErrorAction SilentlyContinue) {
        $nvccPath = (Get-Command nvcc).Source
        $cudaBin = Split-Path -Parent $nvccPath
        $cudaRoot = Split-Path -Parent $cudaBin
        if (Test-Path $cudaRoot) {
            $env:CUDA_PATH = $cudaRoot
            Write-Host "CUDA_PATH automatisch gesetzt auf: $env:CUDA_PATH"
            return
        }
    }

    Write-Host 'Hinweis: CUDA_PATH ist nicht gesetzt. Wenn CuPy/spaCy GPU nicht startet, setze CUDA_PATH auf deinen CUDA-Installationsordner (z. B. C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1).'
}

function Remove-VenvIfRequested {
    if ((Test-Path .venv) -and ($env:FORCE_RECREATE_VENV -eq '1')) {
        Write-Host 'FORCE_RECREATE_VENV=1 erkannt: entferne bestehende .venv'
        Remove-Item -Recurse -Force .venv
    }
}

$pythonCmd = Get-PythonCommand
$pythonVersion = Get-PythonVersion -PythonCmd $pythonCmd
Ensure-MinimumPythonVersion -Version $pythonVersion

Remove-VenvIfRequested

if (-not (Test-Path .venv\Scripts\python.exe)) {
    Write-Host "Erstelle virtuelle Umgebung mit Python $pythonVersion"
    Invoke-Python -PythonCmd $pythonCmd -PythonArgs @('-m', 'venv', '.venv')
}

.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip setuptools wheel
pip install -e '.[dev,spacy,flair,presidio]'
python -m spacy download de_core_news_sm
python -m spacy download en_core_web_sm

Initialize-CudaPath

if ($env:INSTALL_GPU -eq '1') {
    Write-Host 'INSTALL_GPU=1 erkannt: installiere optionale GPU-Abhängigkeiten'
    $cupyPackage = if ($env:CUPY_PACKAGE) { $env:CUPY_PACKAGE } else { 'cupy-cuda12x' }
    $torchIndexUrl = if ($env:TORCH_CUDA_INDEX_URL) { $env:TORCH_CUDA_INDEX_URL } else { 'https://download.pytorch.org/whl/cu121' }

    pip install $cupyPackage
    pip install --upgrade --index-url $torchIndexUrl torch torchvision torchaudio

    python -c "import spacy, warnings; warnings.filterwarnings('ignore', message='CUDA path could not be detected'); ok=spacy.prefer_gpu(); print('spacy.prefer_gpu()=', ok)"
    python -c "import torch; print('torch.cuda.is_available()=', torch.cuda.is_available()); print('device_count=', torch.cuda.device_count()); print('device0=', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'n/a')"
}

Write-Host "Installation abgeschlossen. Benchmark mit: `$env:PYTHONPATH='src'; python -m anonymization.cli --texts 250"
Write-Host 'Hinweis: Bei NumPy-Fehlern mit cp311/cp39-Mix setze FORCE_RECREATE_VENV=1 und starte das Skript erneut.'
