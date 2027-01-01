from lsa.outline import SlideOutline, ensure_assigned


def make_slide(number, ids):
    return SlideOutline(number, "body", "題名", "目的", "メッセージ", ids, "low")


def test_ensure_assigned_adds_every_missing_page():
    slides = [make_slide(1, ["ref:t:p1"]), make_slide(2, ["S1#k1"])]
    assigned = [["ref:t:p1", "ref:t:p2"], ["ref:t:p3", "ref:t:p4"]]
    fixed = ensure_assigned(slides, assigned)
    assert fixed[0].evidence_ids == ["ref:t:p2", "ref:t:p1"]
    assert fixed[1].evidence_ids == ["ref:t:p3", "ref:t:p4", "S1#k1"]


def test_ensure_assigned_keeps_complete_slides():
    slide = make_slide(1, ["ref:t:p2", "ref:t:p1"])
    fixed = ensure_assigned([slide], [["ref:t:p1", "ref:t:p2"]])
    assert fixed[0].evidence_ids == ["ref:t:p2", "ref:t:p1"]


def test_ensure_assigned_handles_missing_groups():
    slide = make_slide(1, ["S1#k1"])
    fixed = ensure_assigned([slide], [])
    assert fixed[0].evidence_ids == ["S1#k1"]
    