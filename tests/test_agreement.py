from datetime import date

from lsa.agreement import (
    cohen_kappa,
    compute_agreement,
    raw_verdicts,
    write_agreement_metrics,
)


def test_raw_verdicts_restores_downgraded_supported():
    rows = [
        {"cid": "a", "verdict": "unverifiable", "downgraded": True},
        {"cid": "b", "verdict": "unsupported", "downgraded": False},
    ]
    assert raw_verdicts(rows) == {"a": "supported", "b": "unsupported"}


def test_cohen_kappa_known_value_and_undefined_case():
    pairs = [("supported", "supported"), ("supported", "unsupported"), ("unsupported", "unsupported"), ("supported", "supported")]
    assert abs(cohen_kappa(pairs) - 0.5) < 1e-9
    assert cohen_kappa([("supported", "supported")] * 3) is None
    assert cohen_kappa([]) is None


def test_compute_agreement_counts_and_missing_claims():
    first = {"a": "supported", "b": "supported", "c": "unsupported", "d": "supported", "x": "supported"}
    second = {"a": "supported", "b": "unsupported", "c": "unsupported", "d": "supported", "y": "supported"}
    metrics = compute_agreement(first, second)
    assert metrics["claims"] == 4
    assert metrics["only_first"] == 1 and metrics["only_second"] == 1
    assert metrics["agree"] == 3
    assert metrics["agree_binary"] == 3
    assert metrics["matrix"]["supported|unsupported"] == 1
    assert abs(metrics["kappa"] - 0.5) < 1e-9


def test_write_agreement_metrics_has_rates_and_matrix(tmp_path):
    first = {"a": "supported", "b": "supported", "c": "unsupported", "d": "supported"}
    second = {"a": "supported", "b": "unsupported", "c": "unsupported", "d": "supported"}
    metrics = compute_agreement(first, second)
    path = tmp_path / "docs" / "agreement_metrics.md"
    write_agreement_metrics(path, "題材", ("m1", "m2"), metrics, 4, date(2026, 12, 25))
    text = path.read_text(encoding="utf-8")
    assert "3/4 (75.0%)" in text
    assert "0.50" in text
    assert "| supported | 2 | 1 | 0 |" in text
    