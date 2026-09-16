param(
    [switch]$SkipDevDependencies
)

$ErrorActionPreference = "Stop"
$skillRoot = Split-Path -Parent $PSScriptRoot
$venv = Join-Path $skillRoot ".venv"
$python = Get-Command py.exe -ErrorAction SilentlyContinue
if (-not $python) { throw "Python 3 was not found. Install Python 3.10+ first." }

& $python.Source -3 --version
if ($LASTEXITCODE -ne 0) { throw "Python 3.10+ is required." }
if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
    & $python.Source -3 -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create .venv." }
}

if (-not $SkipDevDependencies) {
    & (Join-Path $venv "Scripts\python.exe") -m pip install -r (Join-Path $skillRoot "requirements-dev.txt")
    if ($LASTEXITCODE -ne 0) { throw "Could not install development dependencies." }
}

New-Item -ItemType Directory -Force -Path (Join-Path $skillRoot "reports") | Out-Null
Write-Output "SETUP_OK: $skillRoot"
