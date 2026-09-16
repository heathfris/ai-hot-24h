$scriptRoot = Join-Path (Split-Path -Parent $PSScriptRoot) "scripts"

Describe "portable AI HOT scheduled runner" {
    It "derives its generator from the Skill directory" {
        $runner = Get-Content -Raw -Encoding UTF8 (Join-Path $scriptRoot "run_daily.ps1")
        $runner | Should Match '\$generator = Join-Path \$skillRoot "scripts\\generate_daily\.py"'
        $runner | Should Not Match 'C:\\Users\\15269'
    }

    It "passes slots through the hidden launcher" {
        $launcher = Get-Content -Raw -Encoding UTF8 (Join-Path $scriptRoot "run_daily_hidden.vbs")
        $launcher | Should Match 'WScript\.Arguments\.Count <> 1'
        $launcher | Should Match 'run_daily\.ps1'
        $launcher | Should Match 'shell\.Run\(command, 0, True\)'
    }

    It "previews both fixed Beijing-time tasks" {
        $preview = & (Join-Path $scriptRoot "register_task.ps1") -WhatIf | Out-String
        $preview | Should Match '(?m)^TASK: AI_HOT_12h_Morning'
        $preview | Should Match '(?m)^SCHEDULE: daily 08:30'
        $preview | Should Match '(?m)^TASK: AI_HOT_12h_Evening'
        $preview | Should Match '(?m)^SCHEDULE: daily 20:30'
        $preview | Should Match '(?m)^RETIRE_AFTER_SUCCESS: AI_HOT_24h_Daily'
    }
}
