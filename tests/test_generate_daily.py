import importlib.util
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

GENERATOR = Path(__file__).resolve().parents[1] / "scripts" / "generate_daily.py"
SPEC = importlib.util.spec_from_file_location("generate_daily", GENERATOR)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


def bj(year, month, day, hour, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=module.BJ)


def item(item_id, published=None, discovered=None, score=None, selected=False):
    value = {
        "id": item_id,
        "publishedAt": published,
        "discoveredAt": discovered,
        "title": item_id,
        "source": {"name": "source"},
        "links": {"aihot": "https://aihot.virxact.com"},
        "summary": "summary",
    }
    if score is not None:
        value["score"] = score
    if selected:
        value["selected"] = True
    return value


def iso(value):
    return value.isoformat()


def fix_now(monkeypatch, value):
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return value.astimezone(tz) if tz is not None else value.replace(tzinfo=None)

    monkeypatch.setattr(module, "datetime", FixedDateTime)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return self.payload


def test_morning_uses_fixed_cross_day_window_when_run_late():
    start, end, marker, label = module.window_for_slot(
        "morning", bj(2026, 8, 17, 10, 0)
    )
    assert start == bj(2026, 8, 16, 20, 30)
    assert end == bj(2026, 8, 17, 8, 30)
    assert (marker, label) == ("0830", "早")


def test_evening_uses_fixed_same_day_window_when_run_late():
    start, end, marker, label = module.window_for_slot(
        "evening", bj(2026, 8, 17, 21, 0)
    )
    assert start == bj(2026, 8, 17, 8, 30)
    assert end == bj(2026, 8, 17, 20, 30)
    assert (marker, label) == ("2030", "晚")


def test_slot_before_scheduled_time_is_rejected_as_too_late():
    with pytest.raises(RuntimeError, match="补跑延迟超过 12 小时"):
        module.window_for_slot("morning", bj(2026, 8, 17, 7, 0))
    with pytest.raises(RuntimeError, match="补跑延迟超过 12 小时"):
        module.window_for_slot("evening", bj(2026, 8, 17, 19, 0))


def test_filter_excludes_start_includes_end_and_falls_back_to_discovered():
    start = bj(2026, 8, 17, 8, 30)
    end = bj(2026, 8, 17, 20, 30)
    values = [
        item("start", iso(start)),
        item("inside", iso(start + timedelta(seconds=1))),
        item("fallback", None, iso(end)),
        item("after", iso(end + timedelta(seconds=1))),
        item("unknown"),
    ]
    assert [entry["id"] for entry in module.filter_window(values, start, end)] == [
        "inside",
        "fallback",
    ]


def test_delay_over_twelve_hours_is_rejected():
    with pytest.raises(RuntimeError, match="补跑延迟超过 12 小时"):
        module.window_for_slot("morning", bj(2026, 8, 17, 21, 0))


def test_exactly_twelve_hours_delay_is_allowed_but_one_second_more_is_rejected():
    start, end, marker, label = module.window_for_slot(
        "morning", bj(2026, 8, 17, 20, 30)
    )
    assert start == bj(2026, 8, 16, 20, 30)
    assert end == bj(2026, 8, 17, 8, 30)
    assert (marker, label) == ("0830", "早")

    with pytest.raises(RuntimeError, match="补跑延迟超过 12 小时"):
        module.window_for_slot(
            "morning", bj(2026, 8, 17, 20, 30) + timedelta(seconds=1)
        )


def test_report_filename_contains_slot_marker_and_chinese_label():
    assert module.report_filename(bj(2026, 8, 17, 8, 30), "0830", "早") == (
        "AI_2026-08-17_0830_早.md"
    )


def test_build_identifies_twelve_hour_window_and_slot():
    start = bj(2026, 8, 16, 20, 30)
    end = bj(2026, 8, 17, 8, 30)
    report = module.build([], [], {}, "早报", start, end, bj(2026, 8, 17, 10, 0))
    assert "AI HOT 12小时日报" in report
    assert "早报" in report
    assert "2026年8月16日 20:30 至 2026年8月17日 08:30" in report


def test_selected_order_and_ordinary_exclusions_are_preserved():
    selected = [item("selected-b"), item("selected-a")]
    all_items = [
        item("selected-a", score=100),
        item("ordinary-high", score=20),
        item("ordinary-high", score=999),
        item("selected-flag", score=50, selected=True),
        item("ordinary-low", score=10),
    ]

    kept_selected, ordinary = module.select_for_report(selected, all_items, minimum=5)

    assert [entry["id"] for entry in kept_selected] == ["selected-b", "selected-a"]
    assert [entry["id"] for entry in ordinary] == ["ordinary-high", "ordinary-low"]


def test_ordinary_items_sort_by_descending_score_with_null_last():
    all_items = [
        item("null-score"),
        item("low-score", score=1),
        item("high-score", score=9),
    ]

    _, ordinary = module.select_for_report([], all_items)

    assert [entry["id"] for entry in ordinary] == [
        "high-score",
        "low-score",
        "null-score",
    ]


def test_ordinary_items_supplement_exactly_to_twenty():
    selected = [item(f"selected-{index}") for index in range(3)]
    all_items = [item(f"ordinary-{index}", score=index) for index in range(30)]

    kept_selected, ordinary = module.select_for_report(selected, all_items)

    assert len(kept_selected) == 3
    assert len(ordinary) == 17
    assert len(kept_selected) + len(ordinary) == 20


def test_twenty_or_more_selected_items_are_all_kept_without_ordinary_items():
    selected = [item(f"selected-{index}") for index in range(21)]

    kept_selected, ordinary = module.select_for_report(
        selected, [item("ordinary", score=999)]
    )

    assert kept_selected == selected
    assert ordinary == []


@pytest.mark.parametrize(
    ("selected_count", "ordinary_count"),
    [(3, 0), (3, 2), (0, 0)],
)
def test_build_explicitly_reports_partial_and_zero_public_pool_shortages(
    selected_count, ordinary_count
):
    start = bj(2026, 8, 16, 20, 30)
    end = bj(2026, 8, 17, 8, 30)
    selected = [item(f"selected-{index}") for index in range(selected_count)]
    ordinary = [item(f"ordinary-{index}") for index in range(ordinary_count)]
    total = selected_count + ordinary_count

    report = module.build(
        selected, ordinary, {}, "早报", start, end, bj(2026, 8, 17, 10)
    )

    assert f"目标 12 小时窗口公开数据池不足 20 条，实际可用 {total} 条" in report
    assert "精选已达到 20 条，无需补充普通动态" not in report


def test_build_reserves_no_supplement_message_for_twenty_selected_items():
    start = bj(2026, 8, 16, 20, 30)
    end = bj(2026, 8, 17, 8, 30)
    selected = [item(f"selected-{index}") for index in range(20)]

    report = module.build(
        selected, [], {}, "早报", start, end, bj(2026, 8, 17, 10)
    )

    assert "精选已达到 20 条，无需补充普通动态" in report
    assert "公开数据池不足 20 条" not in report


def test_main_writes_a_zero_item_scheduled_report(monkeypatch, tmp_path, capsys):
    fix_now(monkeypatch, bj(2026, 8, 17, 10))
    monkeypatch.setattr(module, "fetch_items", lambda url: [])
    monkeypatch.setattr(
        sys, "argv", ["generate_daily.py", "--slot", "morning", "--out", str(tmp_path)]
    )

    module.main()

    report_path = tmp_path / "AI_2026-08-17_0830_早.md"
    assert report_path.is_file()
    assert "目标 12 小时窗口公开数据池不足 20 条，实际可用 0 条" in (
        report_path.read_text(encoding="utf-8")
    )
    assert "ITEMS: 0" in capsys.readouterr().out


def test_main_filters_selected_before_fallback_and_filters_both_datasets(
    monkeypatch, tmp_path, capsys
):
    now = bj(2026, 8, 17, 10)
    fix_now(monkeypatch, now)
    inside = bj(2026, 8, 17, 8)
    outside = bj(2026, 8, 16, 20, 30)
    selected_items = [item("selected-inside", iso(inside))] + [
        item(f"selected-outside-{index}", iso(outside)) for index in range(20)
    ]
    all_items = [
        item("selected-inside", iso(inside), score=999),
        item("ordinary-inside", iso(inside), score=10),
        item("ordinary-outside", iso(outside), score=1000),
    ]
    fetched = []

    def fake_fetch_items(url):
        fetched.append(url)
        return selected_items if url == module.SELECTED_API else all_items

    monkeypatch.setattr(module, "fetch_items", fake_fetch_items)
    monkeypatch.setattr(
        sys, "argv", ["generate_daily.py", "--slot", "morning", "--out", str(tmp_path)]
    )

    module.main()

    assert fetched == [module.SELECTED_API, module.ALL_API]
    report = (tmp_path / "AI_2026-08-17_0830_早.md").read_text(encoding="utf-8")
    assert "selected-inside" in report
    assert "ordinary-inside" in report
    assert "selected-outside" not in report
    assert "ordinary-outside" not in report
    output = capsys.readouterr().out
    assert "SELECTED: 1" in output
    assert "ORDINARY: 1" in output
    assert "ITEMS: 2" in output


def test_delay_rejection_happens_before_fetch_or_output(monkeypatch, tmp_path):
    fix_now(monkeypatch, bj(2026, 8, 17, 20, 30) + timedelta(seconds=1))
    fetched = []
    monkeypatch.setattr(module, "fetch_items", lambda url: fetched.append(url))
    output_dir = tmp_path / "reports"
    monkeypatch.setattr(
        sys,
        "argv",
        ["generate_daily.py", "--slot", "morning", "--out", str(output_dir)],
    )

    with pytest.raises(RuntimeError, match="补跑延迟超过 12 小时"):
        module.main()

    assert fetched == []
    assert not output_dir.exists()


def test_fetch_makes_four_attempts_with_documented_retry_delays(monkeypatch):
    attempted = []
    slept = []

    def failing_urlopen(request, timeout):
        attempted.append((request.full_url, timeout))
        raise OSError("offline")

    monkeypatch.setattr(module.urllib.request, "urlopen", failing_urlopen)
    monkeypatch.setattr(module.time, "sleep", slept.append)

    with pytest.raises(RuntimeError, match="AI HOT API 请求失败"):
        module.fetch("https://example.invalid/items")

    assert attempted == [("https://example.invalid/items", 60)] * 4
    assert slept == [5, 30, 120]


def test_fetch_stops_retrying_after_success(monkeypatch):
    attempts = 0
    slept = []

    def eventually_succeeds(request, timeout):
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise OSError("temporary")
        return FakeResponse(b'{"ok": true}')

    monkeypatch.setattr(module.urllib.request, "urlopen", eventually_succeeds)
    monkeypatch.setattr(module.time, "sleep", slept.append)

    assert module.fetch("https://example.invalid/items") == {"ok": True}
    assert attempts == 3
    assert slept == [5, 30]
