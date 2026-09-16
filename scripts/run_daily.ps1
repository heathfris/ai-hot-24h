param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("morning", "evening")]
    [string]$Slot,
    [string]$OutputDirectory,
    [switch]$OpenReport
)

$ErrorActionPreference = "Stop"
$skillRoot = Split-Path -Parent $PSScriptRoot
$generator = Join-Path $skillRoot "scripts\generate_daily.py"
$outputRoot = if ($OutputDirectory) { $OutputDirectory } else { Join-Path $skillRoot "reports" }
$tempOut = Join-Path (Join-Path $outputRoot ".daily-tmp") $Slot
$logDir = Join-Path $outputRoot "logs"
$logPath = Join-Path $logDir "daily-task.log"
$python = $null
$pythonArgs = @()
$exitCode = 0

New-Item -ItemType Directory -Force -Path $logDir, $tempOut | Out-Null
Start-Transcript -Path $logPath -Append | Out-Null

try {
    Write-Output "STARTED: $(Get-Date -Format o)"
    Write-Output "SLOT: $Slot"

    $venvPython = Join-Path $skillRoot ".venv\Scripts\python.exe"
    if (Test-Path -LiteralPath $venvPython) {
        $python = $venvPython
    } else {
        $py = Get-Command py.exe -ErrorAction SilentlyContinue
        if (-not $py) { throw "Python 3 was not found. Install Python 3.10+ or create .venv in the Skill root." }
        $python = $py.Source
        $pythonArgs = @("-3")
    }

    if (-not (Test-Path -LiteralPath $generator)) {
        throw "AI HOT generator is missing: $generator"
    }
    & $python @pythonArgs --version *> $null
    if ($LASTEXITCODE -ne 0) { throw "Python is unusable: $python" }
    & $python @pythonArgs $generator --out $tempOut --slot $Slot
    if ($LASTEXITCODE -ne 0) { throw "AI HOT generator exited with code $LASTEXITCODE." }

    $file = Get-ChildItem -LiteralPath $tempOut -Filter "AI_????-??-??_????_?.md" |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $file) { throw "The generator did not create a daily Markdown file." }

    $destination = Join-Path $outputRoot $file.Name
    Copy-Item -LiteralPath $file.FullName -Destination $destination -Force
    Write-Output "WROTE: $destination"

    if ($OpenReport) {
        $code = Get-Command code.cmd -ErrorAction SilentlyContinue
        if ($code) {
            Start-Process -FilePath $code.Source -ArgumentList "--reuse-window", $destination
            Write-Output "OPENED: $destination"
        } else {
            Write-Output "OPEN_SKIPPED: VS Code command was not found"
        }
    }
}
catch {
    $exitCode = 1
    Write-Error $_
}
finally {
    Write-Output "FINISHED: $(Get-Date -Format o); EXIT_CODE: $exitCode"
    Stop-Transcript | Out-Null
}

exit $exitCode
