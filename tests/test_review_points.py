from types import SimpleNamespace

from lsa.review_report import review_points


def make(verdict, reasons, downgraded=False, reason=""):
    return SimpleNamespace(
        verdict=verdict, review_reasons=reasons, downgraded=downgraded, reason=reason
    )


def test_unsupported_with_unknown_freshness():
    text = review_points(make("unsupported", ["不支持", "出典の鮮度: unknown"]))
    assert "見比べて" in text
    assert "公式ページ" in text


def test_unverifiable_points_to_missing_source():
    assert "出典を探して" in review_points(make("unverifiable", ["確認不能"]))


def test_downgraded_words_are_listed():
    text = review_points(
        make("unverifiable", ["確認不能"], True, "字句が根拠にない: --amend, HEAD~1")
    )
    assert "--amend, HEAD~1" in text


def test_clean_claim_has_no_points():
    assert review_points(make("supported", [])) == ""
    