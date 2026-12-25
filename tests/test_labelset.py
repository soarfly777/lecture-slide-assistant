from datetime import date

from lsa.labelset import (
    parse_label,
    pick_cases,
    read_label_rows,
    score_labels,
    write_label_files,
    write_label_metrics,
)


def _cases():
    return [
        {
            "cid": f"C{i}-1",
            "slide_no": i,
            "kind": "spec",
            "text": f"元{i}",
            "injected": f"誤{i}",
            "evidence_ids": ["ref:t:p1"],
            "injected_verdict": "unsupported",
            "control_verdict": "supported",
        }
        for i in range(1, 6)
    ]


def test_pick_cases_is_deterministic_and_matches_versions():
    picks = pick_cases(_cases(), 3, 1)
    assert picks == pick_cases(_cases(), 3, 1)
    assert len({pick["cid"] for pick in picks}) == 3
    for pick in picks:
        if pick["which"] == "injected":
            assert pick["text"].startswith("誤") and pick["judge"] == "unsupported"
        else:
            assert pick["text"].startswith("元") and pick["judge"] == "supported"


def test_parse_label_accepts_words_and_marks():
    assert parse_label(" ○ ") == "supported"
    assert parse_label("不支持") == "unsupported"
    assert parse_label("△") == "unverifiable"
    assert parse_label("") is None
    assert parse_label("？") is None


def test_score_labels_counts_and_kappa():
    pairs = [
        ("original", "supported", "supported"),
        ("original", "supported", "unverifiable"),
        ("injected", "unsupported", "unsupported"),
        ("injected", "supported", "supported"),
    ]
    metrics = score_labels(pairs)
    assert metrics["agree3"] == 3 and metrics["agree2"] == 3
    assert (metrics["detected"], metrics["human_bad"]) == (1, 1)
    assert (metrics["false_alarm"], metrics["human_ok"]) == (1, 3)
    assert round(metrics["kappa"], 3) == 0.556
    assert metrics["by_which"]["injected"] == {"unsupported": 1, "supported": 1}


def test_files_roundtrip_and_metrics_text(tmp_path):
    picks = pick_cases(_cases(), 2, 1)
    csv_path, key_path = tmp_path / "set.csv", tmp_path / "key.json"
    write_label_files(csv_path, key_path, "t", picks, {})
    rows = read_label_rows(csv_path)
    assert [row["no"] for row in rows] == ["1", "2"]
    assert rows[0]["evidence"] == "なし" and rows[0]["label"] == ""
    metrics = score_labels([("original", "supported", "supported")])
    out = tmp_path / "docs" / "labelset_metrics.md"
    write_label_metrics(out, "題材", metrics, 1, date(2026, 12, 25))
    text = out.read_text(encoding="utf-8")
    assert "ラベルを付けた件数: 1 件(未記入 1 件)" in text
    assert "判定モデルとの一致(3段階): 1/1 (100.0%)" in text
    