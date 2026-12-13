import json

import pytest

from lsa.search import CreditExceeded, CreditGuard, Searcher


class FakeClient:
    def __init__(self):
        self.calls = []

    def search(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "results": [
                {"title": "Git branch", "url": "https://git-scm.com/docs/git-branch", "content": "s", "score": 0.9},
                {"title": "Evil", "url": "https://evil.example/x", "content": "x", "score": 0.5},
                {"title": "Http", "url": "http://git-scm.com/x", "content": "x", "score": 0.4},
            ]
        }


def make_searcher(tmp_path, limit=10):
    client = FakeClient()
    guard = CreditGuard(limit, tmp_path / "ledger.jsonl")
    searcher = Searcher(
        ["git-scm.com"],
        client,
        guard,
        cache_dir=tmp_path / "cache",
        now=lambda: "2026-12-12T00:00:00+00:00",
    )
    return searcher, client, guard


def test_filters_results_and_passes_include_domains(tmp_path):
    searcher, client, _ = make_searcher(tmp_path)
    hits = searcher.search("git branch")
    assert [h.url for h in hits] == ["https://git-scm.com/docs/git-branch"]
    assert client.calls[0]["include_domains"] == ["git-scm.com"]
    assert client.calls[0]["search_depth"] == "basic"


def test_cache_hit_consumes_no_credit(tmp_path):
    searcher, client, guard = make_searcher(tmp_path)
    searcher.search("git branch")
    searcher.search("git branch")
    assert len(client.calls) == 1
    assert guard.used() == 1


def test_advanced_costs_two_credits(tmp_path):
    searcher, _, guard = make_searcher(tmp_path)
    searcher.search("git branch", depth="advanced")
    assert guard.used() == 2


def test_credit_limit_blocks_call(tmp_path):
    searcher, client, _ = make_searcher(tmp_path, limit=1)
    searcher.search("q1")
    with pytest.raises(CreditExceeded):
        searcher.search("q2")
    assert len(client.calls) == 1


def test_previous_month_is_ignored(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text(json.dumps({"month": "2000-01", "credits": 999}) + "\n", encoding="utf-8")
    assert CreditGuard(10, ledger).used() == 0


def test_invalid_depth_is_rejected(tmp_path):
    searcher, _, _ = make_searcher(tmp_path)
    with pytest.raises(ValueError):
        searcher.search("q", depth="deep")

class FakeVersionedClient:
    def search(self, **kwargs):
        return {
            "results": [
                {"title": "latest", "url": "https://git-scm.com/docs/git-branch", "content": "s", "score": 0.9},
                {"title": "old", "url": "https://git-scm.com/docs/git-branch/2.36.0", "content": "s", "score": 0.8},
                {"title": "old2", "url": "https://git-scm.com/docs/user-manual/2.1.4", "content": "s", "score": 0.7},
            ]
        }

def test_exclude_patterns_drop_archived_version_urls(tmp_path):
    guard = CreditGuard(10, tmp_path / "ledger.jsonl")
    searcher = Searcher(
        ["git-scm.com"],
        FakeVersionedClient(),
        guard,
        cache_dir=tmp_path / "cache",
        now=lambda: "2026-12-13T00:00:00+00:00",
        exclude_patterns=[r"/docs/[^/]+/\d+\.\d+(\.\d+)?/?$"],
    )
    hits = searcher.search("git branch")
    assert [h.url for h in hits] == ["https://git-scm.com/docs/git-branch"]

def test_url_rewrites_canonicalize_and_dedupe(tmp_path):
    guard = CreditGuard(10, tmp_path / "ledger.jsonl")
    searcher = Searcher(
        ["git-scm.com"],
        FakeVersionedClient(),
        guard,
        cache_dir=tmp_path / "cache",
        now=lambda: "2026-12-13T00:00:00+00:00",
        url_rewrites=[(r"/docs/([^/]+)/\d+\.\d+(?:\.\d+)?/?$", r"/docs/\1")],
    )
    hits = searcher.search("git branch")
    assert [h.url for h in hits] == [
        "https://git-scm.com/docs/git-branch",
        "https://git-scm.com/docs/user-manual",
    ]
    assert [h.snippet for h in hits] == ["s", ""]
    