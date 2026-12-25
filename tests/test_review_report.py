from dataclasses import asdict
from datetime import date

from lsa.review_report import build_report, load_verdicts, source_line
from lsa.factcheck import ClaimVerdict
from lsa.sources import SourceRecord


def _record():
    return SourceRecord(
        id="Sabcd1234",
        url="https://example.com/doc",
        title="ドキュメント",
        publisher="Example",
        source_type="official",
        published_at="2025-01-01",
        modified_at=None,
        modified_source=None,
        retrieved_at="2026-12-20T01:02:03+00:00",
        version_hint=None,
        is_archived_version=True,
        key_points=[],
        injection_flags=[],
        content_sha256="x",
    )


def _claim(cid, slide_no, verdict, reasons):
    return ClaimVerdict(
        cid=cid,
        slide_no=slide_no,
        claim_no=1,
        text=f"主張{cid}",
        kind="spec",
        verdict=verdict,
        evidence_ids=["Sabcd1234#s1"],
        reason="",
        downgraded=False,
        freshness=["unknown"],
        review_reasons=reasons,
    )


def test_source_line_formats_ref_and_web():
    records = {"Sabcd1234": _record()}
    web = source_line({"id": "Sabcd1234#s1", "kind": "web", "title": "t", "url": "u"}, records)
    assert web.startswith("Example「ドキュメント」 https://example.com/doc(")
    assert "公開 2025-01-01・更新 不明・取得 2026-12-20・旧版" in web
    ref = source_line({"id": "ref:t:p12", "kind": "ref", "title": "資料", "url": ""}, records)
    assert ref == "講義資料 p12"


def test_build_report_lists_review_items_and_sections():
    spec = [
        {"no": 1, "role": "chapter", "title": "章の扉", "sources": []},
        {"no": 2, "role": "body", "title": "本文", "sources": [{"id": "Sabcd1234#s1", "kind": "web", "title": "t", "url": "u"}]},
    ]
    verdicts = [_claim("C2-1", 2, "supported", []), _claim("C2-2", 2, "unverifiable", ["鮮度が不明"])]
    text = build_report("題材", "m", spec, verdicts, {"Sabcd1234": _record()}, 0, date(2026, 12, 25))
    assert "主張 2 件: 支持 1 / 不支持 0 / 確認不能 1(確認要箇所 1 件)" in text
    assert "| 2 | 本文 | 1 件 |" in text
    assert "### スライド 2: 本文" in text
    assert "### スライド 1" not in text
    assert "| 主張C2-2 | 確認不能 | 要確認 | 鮮度が不明 |" in text
    assert "https://example.com/doc" in text


def test_load_verdicts_roundtrips_saved_rows():
    original = _claim("C3-1", 3, "unsupported", ["不支持"])
    row = {**asdict(original), "review": original.review}
    assert load_verdicts([row]) == [original]
    