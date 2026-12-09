[CmdletBinding()]
param(
    [Parameter()]
    [string]$InputDirectory = (Get-Location).Path,

    [Parameter()]
    [string]$OutputDirectory,

    [ValidateRange(72, 600)]
    [int]$Dpi = 200
)

$ErrorActionPreference = "Stop"
$ScriptDir = $PSScriptRoot
$venvPython = Join-Path $ScriptDir ".venv\Scripts\python.exe"

if (Test-Path $venvPython) {
    $python = $venvPython
} else {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $pythonCommand) {
        throw "Python est requis. Executez d'abord .\setup.ps1."
    }
    $python = $pythonCommand.Source
}

if (-not (Test-Path -LiteralPath $InputDirectory -PathType Container)) {
    throw "Le dossier d'entree est introuvable: $InputDirectory"
}
$InputDirectory = (Resolve-Path -LiteralPath $InputDirectory).Path

if (-not $OutputDirectory) {
    $OutputDirectory = Join-Path $InputDirectory "output"
}
$arguments = @(
    (Join-Path $ScriptDir "parsing_pipeline.py")
    "--input"
    $InputDirectory
    "--output"
    $OutputDirectory
    "--dpi"
    $Dpi
)

& $python @arguments
if ($LASTEXITCODE -ne 0) {
    throw "Le traitement PDF a echoue."
}
