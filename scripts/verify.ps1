$ErrorActionPreference = "Stop"
$skillRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $skillRoot ".venv\Scripts\python.exe"
$hasVenv = Test-Path $venvPython
$python = if ($hasVenv) { $venvPython } else { (Get-Command py.exe -ErrorAction Stop).Source }

Push-Location $skillRoot
try {
    if ($hasVenv) {
        & $python -m pytest -q tests/test_generate_daily.py tests/test_portability.py
    } else {
        & $python -3 -m pytest -q tests/test_generate_daily.py tests/test_portability.py
    }
    if ($LASTEXITCODE -ne 0) { throw "Python verification failed." }
    & $PSScriptRoot\register_task.ps1 -WhatIf | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "Task preview failed." }
    $forbidden = rg -n -S 'C:\\Users\\15269\\\.codex\\skills\\ai-hot-24h|D:\\project_codex\\260806_aihot_auto' SKILL.md README.md scripts tests 2>$null
    if ($LASTEXITCODE -eq 0) { throw "Found a machine-specific absolute path:`n$forbidden" }
    Write-Output "VERIFY_OK: portable Skill checks passed"
}
finally {
    Pop-Location
}
