from datetime import date

from lsa.injvalid import validity_metrics, write_validity_metrics


def _rows():
    return [
        {"label": "unsupported", "judge": "unsupported"},
        {"label": "unsupported", "judge": "supported"},
        {"label": "supported", "judge": "unverifiable"},
        {"label": "unverifiable", "judge": "unsupported"},
        {"label": None, "judge": "supported"},
    ]


def test_validity_metrics_counts_valid_invalid_and_recall():
    metrics = validity_metrics(_rows())
    assert (metrics["cases"], metrics["labeled"]) == (5, 4)
    assert (metrics["valid"], metrics["invalid"], metrics["unverifiable"]) == (2, 1, 1)
    assert (metrics["valid_detected"], metrics["valid_strict"], metrics["invalid_flagged"]) == (1, 1, 1)


def test_write_validity_metrics_reports_counts(tmp_path):
    path = tmp_path / "docs" / "injection_validity.md"
    write_validity_metrics(path, "題材", "m", validity_metrics(_rows()), date(2026, 12, 26))
    text = path.read_text(encoding="utf-8")
    assert "誤りとして成立(参照ラベルが不支持): 2/4 (50.0%)" in text
    assert "成立した事例に対する再現率(支持以外と判定): 1/2 (50.0%)" in text
    assert "判断できない(確認不能): 1 件" in text
    