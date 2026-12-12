import pytest

from lsa.budget import BudgetExceeded, BudgetGuard, Price
from lsa.llm import LLMClient, LLMResult


class FakeAPIError(Exception):
    def __init__(self, code: int) -> None:
        super().__init__(f"error {code}")
        self.code = code


class FakeBackend:
    def __init__(self, errors=None) -> None:
        self.calls = 0
        self.errors = list(errors or [])

    def generate(self, *, model, prompt, system, json_mode, temperature):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return LLMResult("hello", 100, 50)


class FakeTime:
    def __init__(self) -> None:
        self.t = 0.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.t += seconds


def make_client(tmp_path, backend, fake, limit=100.0, rpm=60):
    guard = BudgetGuard(limit_usd=limit, ledger_path=tmp_path / "ledger.jsonl")
    client = LLMClient(
        backend,
        "m",
        Price(1.0, 2.0),
        guard,
        cache_dir=tmp_path / "cache",
        rpm=rpm,
        clock=fake.clock,
        sleep=fake.sleep,
    )
    return client, guard


def test_cache_hit_skips_backend_and_cost(tmp_path):
    backend, fake = FakeBackend(), FakeTime()
    client, guard = make_client(tmp_path, backend, fake)
    first = client.generate("q")
    spent = guard.spent()
    second = client.generate("q")
    assert not first.cached and second.cached
    assert backend.calls == 1
    assert guard.spent() == spent
    assert spent == pytest.approx(0.0002)


def test_cache_tag_separates_entries(tmp_path):
    backend, fake = FakeBackend(), FakeTime()
    client, _ = make_client(tmp_path, backend, fake)
    client.generate("q", cache_tag="a")
    client.generate("q", cache_tag="b")
    assert backend.calls == 2


def test_retry_on_429_then_success(tmp_path):
    backend, fake = FakeBackend([FakeAPIError(429)]), FakeTime()
    client, _ = make_client(tmp_path, backend, fake)
    result = client.generate("q")
    assert result.text == "hello"
    assert backend.calls == 2
    assert fake.sleeps == [2.0]


def test_non_retriable_error_raises_immediately(tmp_path):
    backend, fake = FakeBackend([FakeAPIError(400)]), FakeTime()
    client, _ = make_client(tmp_path, backend, fake)
    with pytest.raises(FakeAPIError):
        client.generate("q")
    assert backend.calls == 1


def test_rate_limit_spaces_requests(tmp_path):
    backend, fake = FakeBackend(), FakeTime()
    client, _ = make_client(tmp_path, backend, fake, rpm=60)
    client.generate("q1")
    client.generate("q2")
    assert fake.sleeps == [1.0]


def test_budget_stop_blocks_backend_call(tmp_path):
    backend, fake = FakeBackend(), FakeTime()
    client, guard = make_client(tmp_path, backend, fake, limit=1.0)
    guard.record("m", 1_000_000, 0, Price(0.9, 0.0))
    with pytest.raises(BudgetExceeded):
        client.generate("q")
    assert backend.calls == 0
    