from lsa.write import Claim, SlideSpec, SpecResult, compute_spec_metrics


def make_body(claims):
    return SlideSpec(2, "body", "題名", ["項目"], claims, "", "none", "low", [], [])


def test_metrics_separate_llm_and_filled_claims():
    claims = [
        Claim("a", "other", ["ref:t:p1"]),
        Claim("b", "other", ["ref:t:p2"]),
        Claim("c", "other", []),
    ]
    result = SpecResult([make_body(claims)], [], 1, 300, 0, 0, 0, 1)
    metrics = compute_spec_metrics(result)
    assert metrics["claims"] == 3
    assert metrics["claims_cited"] == 2
    assert metrics["claims_filled"] == 1
    assert metrics["llm_cited_rate"] == 0.333


def test_metrics_without_claims():
    result = SpecResult([make_body([])], [], 1, 300, 0, 0, 0)
    metrics = compute_spec_metrics(result)
    assert metrics["claims_filled"] == 0
    assert metrics["llm_cited_rate"] == 0.0
    