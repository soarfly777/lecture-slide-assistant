from datetime import date

from lsa.evalcompare import (
    compare_detection,
    detection_metrics,
    write_evalcompare_metrics,
)

INJECTED = ["unsupported", "unverifiable", "supported", "unsupported"]
CONTROLS = ["supported", "supported", "unverifiable", "supported"]
KINDS = ["command", "command", "number", "other"]


def test_detection_metrics_counts():
    metrics = detection_metrics(INJECTED, CONTROLS, KINDS)
    assert metrics["detected"] == 3 and metrics["detected_strict"] == 2
    assert metrics["false_alarm"] == 1 and metrics["false_alarm_strict"] == 0
    assert metrics["by_kind"] == {"command": (2, 2), "number": (0, 1), "other": (1, 1)}


def test_compare_detection_counts_misses_and_extras():
    reference = ["unsupported", "unsupported", "supported", "supported"]
    other = ["supported", "unsupported", "unverifiable", "supported"]
    assert compare_detection(reference, other) == {"missed_by_other": 1, "extra_by_other": 1}


def test_write_evalcompare_metrics_has_both_models(tmp_path):
    reference = detection_metrics(INJECTED, CONTROLS, KINDS)
    other = detection_metrics(["supported", "unverifiable", "supported", "unsupported"], CONTROLS, KINDS)
    path = tmp_path / "docs" / "evalset_lite_metrics.md"
    write_evalcompare_metrics(path, "題材", ("m1", "m2"), reference, other, {"missed_by_other": 1, "extra_by_other": 0}, 4, date(2026, 12, 25))
    text = path.read_text(encoding="utf-8")
    assert "| m1 | 3/4 (75.0%) | 2/4 (50.0%) | 1/4 (25.0%) | 0/4 (0.0%) |" in text
    assert "| m2 | 2/4 (50.0%) | 1/4 (25.0%) | 1/4 (25.0%) | 0/4 (0.0%) |" in text
    assert "見逃した誤り: 1 件" in text
    