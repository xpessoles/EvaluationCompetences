[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$ScriptDir = $PSScriptRoot
$venv = Join-Path $ScriptDir ".venv"

if (-not (Test-Path $venv)) {
    python -m venv $venv
    if ($LASTEXITCODE -ne 0) {
        throw "Impossible de creer l'environnement virtuel Python."
    }
}

$python = Join-Path $venv "Scripts\python.exe"
& $python -m pip install --upgrade pip
& $python -m pip install -r (Join-Path $ScriptDir "requirements.txt")
if ($LASTEXITCODE -ne 0) {
    throw "Installation des dependances impossible."
}

Write-Host "Installation terminee."
