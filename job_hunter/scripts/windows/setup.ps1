# Creates venv and installs dependencies on Windows 11.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path))

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Python is not on PATH. Install Python 3.12+ from python.org and re-run."
}

python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\pip.exe install -r requirements.txt

if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    Write-Host "Created .env — edit it before enabling notifications."
}

& .\.venv\Scripts\python.exe -m app.main init
& .\.venv\Scripts\python.exe -m app.main parse-resume
Write-Host "Setup complete. Next: .\.venv\Scripts\python.exe -m app.main search --dry-run"
