from datetime import date

from lsa.evalcompare import detection_metrics
from lsa.evalextend import TaggedGen, select_new_controls, write_extended_metrics


def _row(cid, slide_no, verdict="supported", downgraded=False, evidence=("ref:t:p1",)):
    return {
        "cid": cid,
        "slide_no": slide_no,
        "claim_no": 1,
        "verdict": verdict,
        "downgraded": downgraded,
        "evidence_ids": list(evidence),
    }


def test_select_new_controls_skips_existing_and_unusable_claims():
    rows = [
        _row("C1-1", 1),
        _row("C2-1", 2),
        _row("C3-1", 3, verdict="unsupported"),
        _row("C4-1", 4, downgraded=True),
        _row("C5-1", 5, evidence=()),
        _row("C6-1", 6),
    ]
    assert [row["cid"] for row in select_new_controls(rows, {"C1-1"})] == ["C2-1", "C6-1"]


def test_tagged_gen_prefixes_the_cache_tag():
    seen = {}

    class Gen:
        def generate(self, prompt, **kwargs):
            seen.update(kwargs)
            return "ok"

    result = TaggedGen(Gen(), "retry-C1-1").generate("p", cache_tag="inject-0", temperature=0.4)
    assert result == "ok"
    assert seen["cache_tag"] == "retry-C1-1-inject-0"
    assert seen["temperature"] == 0.4


def test_write_extended_metrics_has_counts_and_groups(tmp_path):
    group = detection_metrics(["unsupported", "supported"], ["supported", "supported"], ["spec", "spec"])
    counts = {"existing": 17, "added": 2, "skipped": 1, "downgraded": 0}
    path = tmp_path / "docs" / "evalset_extended_metrics.md"
    write_extended_metrics(path, "題材", counts, [("既存", group), ("合計", group)], 7, date(2026, 12, 25))
    text = path.read_text(encoding="utf-8")
    assert "既存の事例: 17 組 / 再試行で追加できた事例: 2 組 / 依然として得られない主張: 1 件" in text
    assert "| 合計 | 2 | 1/2 (50.0%) | 1/2 (50.0%) | 0/2 (0.0%) | 0/2 (0.0%) |" in text
    