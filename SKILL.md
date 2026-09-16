---
name: ai-hot-24h
description: Use when generating, checking, or scheduling AI HOT 12-hour morning or evening Markdown reports from the anonymous read-only AI HOT API.
---

# AI HOT 12小时早晚日报

这个 Skill 负责生成固定时间窗的 AI HOT 早报和晚报，也可以在 Windows 上注册每天 08:30 与 20:30 的自动任务。Skill 根目录就是当前仓库目录，不依赖任何用户专属路径。

## 何时使用

- 生成北京时间 08:30 早报或 20:30 晚报。
- 检查日报的时间窗、精选/普通动态数量和排序。
- 在另一台 Windows 电脑迁移并注册自动任务。

## 数据规则

- 只请求 `https://aihot.virxact.com/api/v1/items` 的匿名只读 API。
- API 使用 `window=24h`，本地按固定 12 小时窗口过滤。
- 早报：前一天 20:30（不含）至当天 08:30（含）。
- 晚报：当天 08:30（不含）至当天 20:30（含）。
- 时间优先使用 `publishedAt`，缺失时使用 `discoveredAt`。
- 精选保持 API 原顺序；精选不足 20 条时，普通动态按 `score` 降序补足。
- 目标窗口公开数据不足 20 条时如实输出，不跨窗口补数据、不虚构内容。
- 运行距固定窗口终点超过 12 小时时拒绝生成。

## 快速使用

在 Skill 根目录打开 PowerShell：

```powershell
.scriptssetup.ps1
.scriptsun_daily.ps1 -Slot morning
.scriptsun_daily.ps1 -Slot evening
.scriptserify.ps1
```

日报默认写入 `reports/`。若要写入其他目录：

```powershell
.scriptsun_daily.ps1 -Slot morning -OutputDirectory D:\AI-HOT\reports
```

## Windows 自动任务

先预览，不修改系统：

```powershell
.scriptsegister_task.ps1 -WhatIf
```

确认后注册：

```powershell
.scripts\register_task.ps1
```

任务名为 `AI_HOT_12h_Morning` 和 `AI_HOT_12h_Evening`。注册脚本会保留电池运行、错过后补跑、失败重试 3 次、最长运行 15 分钟和忽略重叠实例等设置，并在成功注册后移除旧的 `AI_HOT_24h_Daily` 任务。

## 验收标准

`scripts/verify.ps1` 必须完成：

1. Python 测试通过。
2. 两个 Windows 任务预览存在且时间正确。
3. Skill 文件和脚本不包含原机器的绝对路径。
4. 生成器、PowerShell 启动器和 VBS 启动器都位于仓库内。

API 请求失败时按 5 秒、30 秒、120 秒重试；仍失败时保留真实错误，不写出部分日报。
