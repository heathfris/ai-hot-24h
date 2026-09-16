param(
    [switch]$WhatIf
)

$ErrorActionPreference = "Stop"
$definitions = @(
    [pscustomobject]@{ Name = "AI_HOT_12h_Morning"; Time = "08:30"; Slot = "morning"; Window = "previous day 20:30 to current day 08:30" },
    [pscustomobject]@{ Name = "AI_HOT_12h_Evening"; Time = "20:30"; Slot = "evening"; Window = "current day 08:30 to 20:30" }
)
$oldTaskName = "AI_HOT_24h_Daily"
$skillRoot = Split-Path -Parent $PSScriptRoot
$launcher = Join-Path $PSScriptRoot "run_daily_hidden.vbs"
$wscript = Join-Path $env:SystemRoot "System32\wscript.exe"

if (-not (Test-Path -LiteralPath $launcher)) { throw "Hidden launcher is missing: $launcher" }

if ($WhatIf) {
    foreach ($definition in $definitions) {
        Write-Output "TASK: $($definition.Name)"
        Write-Output "SCHEDULE: daily $($definition.Time)"
        Write-Output "SLOT: $($definition.Slot)"
        Write-Output "WINDOW: $($definition.Window)"
        Write-Output "EXECUTE: $wscript"
        Write-Output "LAUNCHER: $launcher"
        Write-Output "OUTPUT: $(Join-Path $skillRoot 'reports')"
        Write-Output "RETRIES: 3 every 5 minutes"
        Write-Output "START_WHEN_AVAILABLE: True"
        Write-Output "ALLOW_BATTERY: True"
        Write-Output "TIME_LIMIT: 00:15:00"
        Write-Output "MULTIPLE_INSTANCES: IgnoreNew"
    }
    Write-Output "RETIRE_AFTER_SUCCESS: $oldTaskName"
    exit 0
}

$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5) -ExecutionTimeLimit (New-TimeSpan -Minutes 15) -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited

foreach ($definition in $definitions) {
    $action = New-ScheduledTaskAction -Execute $wscript -Argument ('"{0}" {1}' -f $launcher, $definition.Slot) -WorkingDirectory $skillRoot
    $trigger = New-ScheduledTaskTrigger -Daily -At $definition.Time
    Register-ScheduledTask -TaskName $definition.Name -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description "Generate the AI HOT 12-hour $($definition.Slot) report for the $($definition.Window) window" -Force | Out-Null
    Write-Output "REGISTERED: $($definition.Name)"
}

if (Get-ScheduledTask -TaskName $oldTaskName -ErrorAction SilentlyContinue) {
    Unregister-ScheduledTask -TaskName $oldTaskName -Confirm:$false
    Write-Output "REMOVED: $oldTaskName"
}
