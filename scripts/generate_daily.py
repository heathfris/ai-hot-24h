#!/usr/bin/env python3
"""Generate fixed 12-hour morning/evening AI HOT Markdown reports."""

import argparse
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

SELECTED_API = (
    "https://aihot.virxact.com/api/v1/items"
    "?mode=selected&window=24h&limit=100"
)
ALL_API = (
    "https://aihot.virxact.com/api/v1/items"
    "?mode=all&window=24h&limit=100"
)
UA = "aihot-skill/1.2.3 (+https://aihot.virxact.com/aihot-skill/)"
SKILL_ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_OUT = SKILL_ROOT / "reports"
BJ = timezone(timedelta(hours=8))
RETRY_DELAYS = (5, 30, 120)
MINIMUM_ITEMS = 20
SLOTS = {
    "morning": (8, 30, "0830", "早", "早报"),
    "evening": (20, 30, "2030", "晚", "晚报"),
}


def window_for_slot(slot, now):
    hour, minute, marker, label, _ = SLOTS[slot]
    current = now.astimezone(BJ)
    end = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if current < end:
        end -= timedelta(days=1)
    if current - end > timedelta(hours=12):
        raise RuntimeError("补跑延迟超过 12 小时，无法保证完整窗口")
    return end - timedelta(hours=12), end, marker, label


def item_time(item):
    return to_bj(item.get("publishedAt")) or to_bj(item.get("discoveredAt"))


def filter_window(items, start, end):
    return [
        item for item in items
        if (timestamp := item_time(item)) is not None and start < timestamp <= end
    ]


def report_filename(end, marker, label):
    return f"AI_{end.year:04d}-{end.month:02d}-{end.day:02d}_{marker}_{label}.md"


def fetch(url):
    last = None
    for delay in (None, *RETRY_DELAYS):
        if delay is not None:
            time.sleep(delay)
        req = urllib.request.Request(
            url, headers={"User-Agent": UA, "Accept": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            last = exc
    raise RuntimeError(f"AI HOT API 请求失败: {last}")


def fetch_items(url):
    items = []
    cursor = None
    while True:
        page_url = url
        if cursor:
            page_url += "&" + urllib.parse.urlencode({"cursor": cursor})
        data = fetch(page_url)
        items.extend(data.get("items") or [])
        page = data.get("page") or {}
        if not page.get("hasMore"):
            return items
        cursor = page.get("nextCursor")
        if not cursor:
            raise RuntimeError("AI HOT 分页标记缺失")


def score_value(item):
    score = item.get("score")
    return float(score) if score is not None else float("-inf")


def select_for_report(selected, all_items, minimum=MINIMUM_ITEMS):
    selected_ids = {item["id"] for item in selected}
    needed = max(0, minimum - len(selected))
    candidates = []
    seen = set(selected_ids)
    for item in all_items:
        item_id = item.get("id")
        if not item_id or item_id in seen or item.get("selected"):
            continue
        seen.add(item_id)
        candidates.append(item)
    candidates.sort(key=score_value, reverse=True)
    return list(selected), candidates[:needed]


def to_bj(iso):
    if not iso:
        return None
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return dt.astimezone(BJ)


def fmt_time(dt):
    if dt is None:
        return "时间未知"
    if dt.hour == 0 and dt.minute == 0:
        return f"{dt.month}月{dt.day}日"
    return f"{dt.month}月{dt.day}日 {dt.hour:02d}:{dt.minute:02d}"


def clean_summary(summary):
    if not summary:
        return "（无摘要）"
    text = " ".join(summary.split())
    text = re.sub(r"\s*https?://\S+", "", text)
    text = text.replace(
        "curl -fsSL https://openrouter.ai/skills/spawn-ori-eval", ""
    )
    return " ".join(text.split())


def append_item(lines, index, item, item_type, note=None):
    dt = to_bj(item.get("publishedAt")) or to_bj(item.get("discoveredAt"))
    score = item.get("score")
    score_text = f" · 热度 {score}" if score is not None else ""
    source = (item.get("source") or {}).get("name") or "未知来源"
    link = (item.get("links") or {}).get("aihot") or ""
    title = item.get("title") or "无标题"
    linked_title = f"[{title}]({link})" if link else title
    lines.append(f"{index}. **{linked_title}**")
    lines.append(f"   - 类型：{item_type}")
    lines.append(f"   - {source} · {fmt_time(dt)}（北京时间）{score_text}")
    lines.append(f"   - {clean_summary(item.get('summary'))}")
    if note:
        lines.append(f"   - 值得关注：{note}")
    lines.append("")


def build(selected, ordinary, why, slot_label, start, end, generated_at):
    total = len(selected) + len(ordinary)
    window_text = (
        f"{start.year}年{start.month}月{start.day}日 {start.hour:02d}:{start.minute:02d} 至 "
        f"{end.year}年{end.month}月{end.day}日 {end.hour:02d}:{end.minute:02d}"
    )
    lines = [
        f"# AI HOT 12小时日报 · {end.year}年{end.month}月{end.day}日 · {slot_label}",
        "",
        f"> 数据来源：[AI HOT](https://aihot.virxact.com) · "
        f"时间窗：{window_text}（北京时间） · "
        f"精选 {len(selected)} 条 · 普通动态补充 {len(ordinary)} 条 · "
        f"共 {total} 条 · 生成：{generated_at.month}月{generated_at.day}日 "
        f"{generated_at.hour:02d}:{generated_at.minute:02d}（北京时间）",
        "",
    ]
    if total < MINIMUM_ITEMS:
        lines.extend(
            [
                f"> 数据不足：目标 12 小时窗口公开数据池不足 20 条，实际可用 {total} 条。",
                "",
            ]
        )
    lines.extend(["## 今日精选", ""])
    if not selected:
        lines.extend(["（目标 12 小时窗口暂无精选）", ""])
    for index, item in enumerate(selected, 1):
        append_item(lines, index, item, "AI HOT 精选", why.get(item["id"]))

    lines.extend(["## 普通动态补充（按热度从高到低）", ""])
    if not ordinary:
        if len(selected) >= MINIMUM_ITEMS:
            lines.extend(["（精选已达到 20 条，无需补充普通动态）", ""])
        else:
            lines.extend(["（目标 12 小时窗口无可补充普通动态）", ""])
    start = len(selected) + 1
    for index, item in enumerate(ordinary, start):
        append_item(
            lines,
            index,
            item,
            "普通动态（未进入精选）",
            why.get(item["id"]),
        )

    lines.extend(
        [
            "---",
            "",
            "> 数据来源：AI HOT · 精选保持 API 原顺序 · "
            "普通动态仅用于补足数量并按热度降序排列 · 引用数字建议回原文核对",
        ]
    )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="生成 AI HOT 12小时早晚日报")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="输出目录")
    parser.add_argument("--slot", choices=sorted(SLOTS), required=True, help="报告时段")
    parser.add_argument("--why", action="append", default=[], help='格式 "id:点评"')
    args = parser.parse_args()

    generated_at = datetime.now(BJ)
    start, end, marker, label = window_for_slot(args.slot, generated_at)
    slot_label = SLOTS[args.slot][4]

    why = {}
    for value in args.why:
        if ":" in value:
            key, _, note = value.partition(":")
            why[key.strip()] = note.strip()

    selected = filter_window(fetch_items(SELECTED_API), start, end)
    all_items = (
        filter_window(fetch_items(ALL_API), start, end)
        if len(selected) < MINIMUM_ITEMS
        else []
    )
    selected, ordinary = select_for_report(selected, all_items)

    report = build(selected, ordinary, why, slot_label, start, end, generated_at)
    out_dir = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / report_filename(end, marker, label)
    out_file.write_text(report, encoding="utf-8")
    print(f"WINDOW: {start.isoformat()} -> {end.isoformat()}")
    print(f"SLOT: {args.slot}")
    print(f"WROTE: {out_file}")
    print(f"SELECTED: {len(selected)}")
    print(f"ORDINARY: {len(ordinary)}")
    print(f"ITEMS: {len(selected) + len(ordinary)}")


if __name__ == "__main__":
    main()
