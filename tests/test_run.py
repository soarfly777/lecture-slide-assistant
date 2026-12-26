from datetime import date

import pytest

from lsa.run import run_stages, select_stages, stage_args, write_run_metrics


def test_select_stages_keeps_order_and_rejects_reverse_range():
    assert select_stages("evidence", "write") == ["evidence", "outline", "write"]
    with pytest.raises(ValueError):
        select_stages("write", "evidence")


def test_stage_args_for_cli_and_module_stages():
    assert stage_args("research", "t.toml", None, "replay", "", "x") == ["research", "--topic", "t.toml", "--mode", "replay"]
    assert stage_args("outline", "t.toml", None, "online", "", "run1") == ["outline", "--topic", "t.toml", "--cache-tag", "run1"]
    assert stage_args("diagram", "t.toml", None, "online", "", "x") == ["--topic", "t.toml"]
    assert stage_args("build_pptx", "t.toml", "tpl.pptx", "online", "入門", "x") == [
        "--topic", "t.toml", "--template", "tpl.pptx", "--subtitle", "入門",
    ]
    assert stage_args("compliance", "t.toml", "tpl.pptx", "online", "入門", "x") == ["--topic", "t.toml", "--template", "tpl.pptx"]


def test_run_stages_measures_each_stage_and_stops_on_failure():
    counter = {"requests": 0}

    def runner(name):
        counter["requests"] += 2
        return 1 if name == "write" else 0

    def stats():
        return counter["requests"], counter["requests"] * 0.01

    ticks = iter(range(0, 100, 5))
    rows = run_stages(["outline", "write", "diagram"], runner, stats, clock=lambda: next(ticks))
    assert [row["stage"] for row in rows] == ["outline", "write"]
    assert rows[0]["requests"] == 2 and round(rows[0]["cost"], 2) == 0.02 and rows[0]["seconds"] == 5
    assert rows[0]["ok"] and not rows[1]["ok"]


def test_write_run_metrics_reports_totals_and_targets(tmp_path):
    rows = [
        {"stage": "research", "seconds": 60.0, "requests": 10, "cost": 0.05, "ok": True},
        {"stage": "write", "seconds": 90.0, "requests": 20, "cost": 0.15, "ok": True},
    ]
    info = {"first": "research", "last": "compliance", "mode": "replay", "cache_tag": "run1"}
    path = tmp_path / "docs" / "run_metrics.md"
    write_run_metrics(path, "題材", rows, info, date(2026, 12, 25))
    text = path.read_text(encoding="utf-8")
    assert "| research | 60.0 | 10 | 0.0500 | 成功 |" in text
    assert "合計: 150.0 秒(2.5 分)・LLMリクエスト 30 件・費用 0.2000 USD" in text
    assert "所要時間 30 分以内: 達成" in text and "リクエスト数 150 件以内: 達成" in text
    