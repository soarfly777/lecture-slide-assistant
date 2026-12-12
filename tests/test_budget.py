import json

import pytest

from lsa.budget import BudgetExceeded, BudgetGuard, Price, load_price


def test_guard_stops_at_stop_line(tmp_path):
    guard = BudgetGuard(limit_usd=1.0, ledger_path=tmp_path / "ledger.jsonl", stop_ratio=0.8)
    price = Price(input_per_m=1.0, output_per_m=2.0)
    guard.check()
    cost = guard.record("m", 500_000, 100_000, price)
    assert cost == pytest.approx(0.7)
    guard.check()
    guard.record("m", 200_000, 0, price)
    with pytest.raises(BudgetExceeded):
        guard.check()


def test_previous_month_is_ignored(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text(json.dumps({"month": "2000-01", "cost_usd": 100.0}) + "\n", encoding="utf-8")
    guard = BudgetGuard(limit_usd=1.0, ledger_path=ledger)
    assert guard.spent() == 0.0
    guard.check()


def test_missing_price_is_rejected(tmp_path):
    path = tmp_path / "pricing.json"
    path.write_text(
        json.dumps({"models": {"m": {"input_per_m": None, "output_per_m": None}}}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        load_price(path, "m")

def test_from_env_requires_budget(monkeypatch):
    monkeypatch.delenv("LSA_BUDGET_USD", raising=False)
    with pytest.raises(RuntimeError):
        BudgetGuard.from_env()      
          