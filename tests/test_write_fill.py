from types import SimpleNamespace

from lsa.write import Claim, SlideSpec, fill_missing_evidence


class FakeIndex:
    def __init__(self, hits):
        self.items = {item.id: item for item, _ in hits}
        self._hits = hits

    def search(self, query, k=5):
        return self._hits[:k]


def item(item_id):
    return SimpleNamespace(id=item_id)


def make_spec(claims):
    return SlideSpec(1, "body", "題名", ["項目"], claims, "", "none", "low", [], [])


def test_fill_uses_best_allowed_hit():
    index = FakeIndex([(item("web:a#s1"), 3.0), (item("ref:t:p2"), 2.0)])
    spec = make_spec([Claim("git add でステージする", "command", [])])
    result, filled = fill_missing_evidence(spec, index, {"ref:t:p2"})
    assert filled == 1
    assert result.claims[0].evidence_ids == ["ref:t:p2"]


def test_fill_keeps_existing_ids():
    index = FakeIndex([(item("ref:t:p2"), 2.0)])
    spec = make_spec([Claim("付与済み", "other", ["ref:t:p9"])])
    result, filled = fill_missing_evidence(spec, index, {"ref:t:p2", "ref:t:p9"})
    assert filled == 0
    assert result is spec


def test_fill_leaves_claim_without_allowed_hit():
    index = FakeIndex([(item("web:a#s1"), 3.0)])
    spec = make_spec([Claim("該当なし", "other", [])])
    result, filled = fill_missing_evidence(spec, index, {"ref:t:p2"})
    assert filled == 0
    assert result.claims[0].evidence_ids == []


def test_fill_ignores_zero_score():
    index = FakeIndex([(item("ref:t:p2"), 0.0)])
    spec = make_spec([Claim("無関係", "other", [])])
    result, filled = fill_missing_evidence(spec, index, {"ref:t:p2"})
    assert filled == 0
    