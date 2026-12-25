from datetime import date
from types import SimpleNamespace

from lsa.labelauto import (
    build_label_prompt,
    disagreements,
    final_pairs,
    label_one,
    parse_label_response,
    rule_check,
    write_auto_metrics,
)
from lsa.labelset import score_labels


def _rows():
    return [
        {"no": 1, "cid": "C1", "which": "original", "method": "", "judge": "supported", "label": "supported", "note": ""},
        {"no": 2, "cid": "C2", "which": "injected", "method": "rule", "judge": "unsupported", "label": "unsupported", "note": ""},
        {"no": 3, "cid": "C3", "which": "injected", "method": "llm", "judge": "unsupported", "label": "supported", "note": ""},
        {"no": 4, "cid": "C4", "which": "original", "method": "", "judge": "supported", "label": None, "note": ""},
    ]


def test_parse_label_response_accepts_json_and_rejects_bad_labels():
    assert parse_label_response('前置き {"label": "unsupported", "note": " 数値が違う "} 後置き') == ("unsupported", "数値が違う")
    assert parse_label_response('{"label": "maybe"}') is None
    assert parse_label_response("JSONではない") is None


def test_build_label_prompt_separates_reference_and_web():
    evidence = [SimpleNamespace(id="ref:t:p1", text="資料の文"), SimpleNamespace(id="S1#s1", text="Webの文")]
    prompt = build_label_prompt("題材", "t", "C1", "主張の文", evidence)
    assert "主張: 主張の文" in prompt and "[ref:t:p1] 資料の文" in prompt and "[S1#s1] Webの文" in prompt


def test_label_one_retries_once_after_bad_output():
    outputs = iter(["壊れた出力", '{"label": "supported", "note": "一致"}'])
    calls = []

    class Judge:
        def generate(self, prompt, **kwargs):
            calls.append(kwargs["cache_tag"])
            return SimpleNamespace(text=next(outputs))

    assert label_one(Judge(), "p", "tag") == ("supported", "一致")
    assert calls == ["tag-0", "tag-1"]


def test_disagreements_rule_check_and_final_pairs():
    rows = _rows()
    assert [row["no"] for row in disagreements(rows)] == [3, 4]
    assert rule_check(rows) == (1, 1)
    pairs, adjudicated, overrides = final_pairs(rows, {3: "unsupported"})
    assert pairs == [
        ("original", "supported", "supported"),
        ("injected", "unsupported", "unsupported"),
        ("injected", "unsupported", "unsupported"),
    ]
    assert (adjudicated, overrides) == (1, 1)


def test_write_auto_metrics_reports_counts(tmp_path):
    pairs, _, _ = final_pairs(_rows(), {3: "unsupported"})
    extra = {
        "auto_labeled": 3, "unlabeled": 1, "auto_agree": 2, "disagreements": 2, "adjudicated": 1,
        "overrides": 1, "pending": 1, "rule_unsupported": 1, "rule_total": 1,
    }
    path = tmp_path / "docs" / "labelset_metrics.md"
    write_auto_metrics(path, "題材", "m", score_labels(pairs), extra, date(2026, 12, 25))
    text = path.read_text(encoding="utf-8")
    assert "参照ラベルと通常の判定の一致: 2/3 (66.7%)" in text
    assert "人が確認した件数: 1 件(人が参照ラベルを覆した件数: 1 件)" in text
    assert "不支持とした件数: 1/1 (100.0%)" in text
    