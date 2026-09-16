# AI HOT 12h Skill

一个可复制、可转移的 AI HOT 12 小时早晚日报 Skill。它从 AI HOT 匿名只读 API 取数，在本地按北京时间固定窗口筛选，并生成 UTF-8 Markdown 报告。

## Requirements

- Windows 10/11（自动任务需要 Windows Task Scheduler）
- Python 3.10+
- PowerShell 5.1+
- `pytest` 仅用于开发验证；运行日报不需要第三方 Python 包

## Install on another computer

```powershell
git clone https://github.com/heathfris/ai-hot-24h.git
cd ai-hot-24h
.
scripts\setup.ps1
```

`setup.ps1` 会检查 Python、创建本地 `.venv`，并安装开发测试依赖。日报默认写入 `reports/`，不会修改仓库中的源文件。

## Generate manually

```powershell
.\scripts\run_daily.ps1 -Slot morning
.\scripts\run_daily.ps1 -Slot evening
```

## Register scheduled tasks

```powershell
.\scripts\register_task.ps1 -WhatIf
.\scripts\register_task.ps1
```

## Verify

```powershell
.\scripts\verify.ps1
```

历史日报、日志和临时文件不纳入 Skill 仓库；它们属于运行环境产物。
