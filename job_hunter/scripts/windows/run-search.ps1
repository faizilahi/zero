# One-shot search. Uses the project venv if present.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path))

$python = "python"
if (Test-Path .\.venv\Scripts\python.exe) {
    $python = ".\.venv\Scripts\python.exe"
}

& $python -m app.main search @args
