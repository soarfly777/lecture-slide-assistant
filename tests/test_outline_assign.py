from lsa.outline import SlideOutline, assign_pages, ensure_assigned


def _slide(ids):
    return SlideOutline(1, "body", "題", "目的", "メッセージ", ids, "low")


def test_assign_pages_splits_by_weight_in_order():
    assert assign_pages([100] * 4, 2) == [[0, 1], [2, 3]]
    assert assign_pages([300, 100, 100, 100], 2) == [[0], [1, 2, 3]]


def test_assign_pages_gives_every_slide_a_page():
    groups = assign_pages([100, 100], 3)
    assert len(groups) == 3
    assert all(groups)
    assert {index for group in groups for index in group} == {0, 1}


def test_assign_pages_keeps_page_order():
    groups = assign_pages(list(range(1, 11)), 4)
    assert all(groups)
    assert [index for group in groups for index in group] == list(range(10))


def test_ensure_assigned_prepends_missing_assigned_page():
    slides = [_slide(["ref:t:p2"]), _slide(["ref:t:p3", "ref:t:p4"]), _slide(["ref:t:p9"])]
    fixed = ensure_assigned(slides, [["ref:t:p1"], ["ref:t:p4"]])
    assert fixed[0].evidence_ids == ["ref:t:p1", "ref:t:p2"]
    assert fixed[1].evidence_ids == ["ref:t:p3", "ref:t:p4"]
    assert fixed[2].evidence_ids == ["ref:t:p9"]
    