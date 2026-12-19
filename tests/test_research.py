import json

import pytest

from lsa.budget import BudgetGuard, Price
from lsa.config import TopicConfig
from lsa.fetch import FetchBlocked, FetchedPage
from lsa.llm import LLMClient, LLMResult
from lsa.research import collect_urls, run_research
from lsa.search import SearchHit
from lsa.sources import SourceRecord, SourceStore

SEED = "https://git-scm.com/docs/git-branch"
MERGE = "https://git-scm.com/docs/git-merge"
COMMIT = "https://git-scm.com/docs/git-commit"
ARCHIVED = "https://git-scm.com/docs/git-branch/2.36.0"
PAYLOAD = {
    "key_points": ["ブランチは履歴上のコミットを指すポインタである"],
    "version_hint": None,
    "is_archived_version": False,
    "injection_suspected": False,
}


class FakeBackend:
    def __init__(self, payload):
        self.payload = payload
        self.prompts = []

    def generate(self, *, model, prompt, system, json_mode, temperature):
        self.prompts.append(prompt)
        item = self.payload.pop(0) if isinstance(self.payload, list) else self.payload
        text = item if isinstance(item, str) else json.dumps(item, ensure_ascii=False)
        return LLMResult(text, 100, 50)
    

def make_llm(tmp_path, payload=PAYLOAD):
    backend = FakeBackend(payload)
    guard = BudgetGuard(limit_usd=100.0, ledger_path=tmp_path / "ledger.jsonl")
    llm = LLMClient(
        backend,
        "m",
        Price(1.0, 2.0),
        guard,
        cache_dir=tmp_path / "cache",
        rpm=600,
        clock=lambda: 0.0,
        sleep=lambda seconds: None,
    )
    return llm, backend


def make_topic(**kw):
    base = dict(
        id="demo",
        title="Git",
        audience="a",
        keywords=["k"],
        allowlist=["git-scm.com"],
        primary_domains=["git-scm.com"],
        seed_urls=[SEED],
        queries=["q"],
        url_rewrites=[],
        archived_url_patterns=[],
        reference_files=[],
        slide_count=30,
        max_sources=20,
        search_results_per_query=5,
    )
    base.update(kw)
    return TopicConfig(**base)


def make_page(url, text="x" * 300):
    return FetchedPage(
        url=url,
        final_url=url,
        title="t",
        text=text,
        published_at=None,
        modified_at=None,
        retrieved_at="2026-12-13T00:00:00+00:00",
    )


def make_record(record_id):
    return SourceRecord(
        id=record_id,
        url=f"https://git-scm.com/docs/{record_id}",
        title=None,
        publisher="git-scm.com",
        source_type="primary",
        published_at=None,
        modified_at=None,
        modified_source=None,
        retrieved_at="2026-12-13T00:00:00+00:00",
        version_hint=None,
        is_archived_version=False,
        key_points=[],
        injection_flags=[],
        content_sha256="0" * 64,
    )


class FakeFetcher:
    def __init__(self, pages=None, blocked=None):
        self.pages = pages or {}
        self.blocked = blocked or {}
        self.calls = []

    def fetch(self, url):
        self.calls.append(url)
        if url in self.blocked:
            value = self.blocked[url]
            reason, target = value if isinstance(value, tuple) else (value, url)
            raise FetchBlocked(reason, target)
        return self.pages[url]

class FakeSearcher:
    def __init__(self, urls):
        self.urls = urls
        self.calls = []

    def search(self, query, max_results=5):
        self.calls.append(query)
        return [SearchHit("t", u, "", None, query, "2026-12-13T00:00:00+00:00") for u in self.urls]


class ExplodingSearcher:
    def search(self, *args, **kwargs):
        raise AssertionError("fallback では検索しない")


def test_replay_returns_saved_records_without_network(tmp_path):
    store = SourceStore(tmp_path / "sources.jsonl")
    store.upsert(make_record("S1"))
    store.upsert(make_record("S2"))
    result = run_research(make_topic(), "replay", store=store)
    assert sorted(r.id for r in result.records) == ["S1", "S2"]
    assert result.skipped == []


def test_replay_without_records_raises(tmp_path):
    with pytest.raises(ValueError):
        run_research(make_topic(), "replay", store=SourceStore(tmp_path / "none.jsonl"))


def test_fallback_never_searches(tmp_path):
    llm, _ = make_llm(tmp_path)
    store = SourceStore(tmp_path / "s.jsonl")
    fetcher = FakeFetcher(pages={SEED: make_page(SEED)})
    result = run_research(
        make_topic(), "fallback", fetcher=fetcher, llm=llm, searcher=ExplodingSearcher(), store=store
    )
    assert [r.url for r in result.records] == [SEED]


def test_online_merges_dedupes_and_caps(tmp_path):
    llm, _ = make_llm(tmp_path)
    store = SourceStore(tmp_path / "s.jsonl")
    pages = {u: make_page(u) for u in (SEED, MERGE, COMMIT)}
    fetcher = FakeFetcher(pages=pages)
    searcher = FakeSearcher([SEED, MERGE, COMMIT])
    topic = make_topic(max_sources=2)
    result = run_research(topic, "online", fetcher=fetcher, llm=llm, searcher=searcher, store=store)
    assert fetcher.calls == [SEED, MERGE]
    assert len(result.records) == 2


def test_online_requires_searcher(tmp_path):
    llm, _ = make_llm(tmp_path)
    with pytest.raises(ValueError):
        run_research(
            make_topic(),
            "online",
            fetcher=FakeFetcher(),
            llm=llm,
            store=SourceStore(tmp_path / "s.jsonl"),
        )


def test_blocked_fetch_is_skipped(tmp_path):
    llm, _ = make_llm(tmp_path)
    fetcher = FakeFetcher(blocked={SEED: "robots_disallowed"})
    result = run_research(
        make_topic(), "fallback", fetcher=fetcher, llm=llm, store=SourceStore(tmp_path / "s.jsonl")
    )
    assert result.records == []
    assert result.skipped == [(SEED, "robots_disallowed")]


def test_archived_page_is_skipped_without_llm_call(tmp_path):
    llm, backend = make_llm(tmp_path)
    store = SourceStore(tmp_path / "s.jsonl")
    topic = make_topic(
        seed_urls=[ARCHIVED], archived_url_patterns=[r"/docs/[^/]+/\d+\.\d+(\.\d+)?/?$"]
    )
    fetcher = FakeFetcher(pages={ARCHIVED: make_page(ARCHIVED)})
    result = run_research(topic, "fallback", fetcher=fetcher, llm=llm, store=store)
    assert result.skipped == [(ARCHIVED, "archived_version")]
    assert backend.prompts == []
    assert store.load() == {}


def test_empty_text_is_skipped(tmp_path):
    llm, backend = make_llm(tmp_path)
    fetcher = FakeFetcher(pages={SEED: make_page(SEED, text="short")})
    result = run_research(
        make_topic(), "fallback", fetcher=fetcher, llm=llm, store=SourceStore(tmp_path / "s.jsonl")
    )
    assert result.skipped == [(SEED, "empty_text")]
    assert backend.prompts == []


def test_invalid_llm_output_is_skipped(tmp_path):
    llm, _ = make_llm(tmp_path, payload="not json")
    fetcher = FakeFetcher(pages={SEED: make_page(SEED)})
    result = run_research(
        make_topic(), "fallback", fetcher=fetcher, llm=llm, store=SourceStore(tmp_path / "s.jsonl")
    )
    (skipped_url, reason), = result.skipped
    assert skipped_url == SEED and reason.startswith("llm_invalid_output")

def test_duplicate_final_url_is_skipped(tmp_path):
    llm, _ = make_llm(tmp_path)
    store = SourceStore(tmp_path / "s.jsonl")
    page = make_page(SEED)
    fetcher = FakeFetcher(pages={MERGE: page, COMMIT: page})
    topic = make_topic(seed_urls=[MERGE, COMMIT])
    result = run_research(topic, "fallback", fetcher=fetcher, llm=llm, store=store)
    assert len(result.records) == 1
    assert result.skipped == [(COMMIT, "duplicate_final_url")]


def test_low_relevance_is_skipped_and_not_stored(tmp_path):
    llm, _ = make_llm(tmp_path, dict(PAYLOAD, relevance=1))
    store = SourceStore(tmp_path / "s.jsonl")
    fetcher = FakeFetcher(pages={SEED: make_page(SEED)})
    result = run_research(make_topic(), "fallback", fetcher=fetcher, llm=llm, store=store)
    assert result.skipped == [(SEED, "low_relevance")]
    assert store.load() == {}


def test_redirect_target_is_shown_in_skip_reason(tmp_path):
    llm, _ = make_llm(tmp_path)
    blocked = {SEED: ("domain_not_allowed", "https://other.example/x")}
    result = run_research(
        make_topic(),
        "fallback",
        fetcher=FakeFetcher(blocked=blocked),
        llm=llm,
        store=SourceStore(tmp_path / "s.jsonl"),
    )
    assert result.skipped == [(SEED, "domain_not_allowed -> https://other.example/x")]


def test_collect_urls_normalizes_and_dedupes():
    topic = make_topic(seed_urls=[SEED + "?ref=cms&x=1"], max_sources=10)
    urls = collect_urls(topic, "online", FakeSearcher([SEED + "?x=1", MERGE]))
    assert urls == [SEED + "?x=1", MERGE]

def test_collect_urls_applies_exclude_patterns():
    topic = make_topic(seed_urls=[SEED, MERGE], exclude_url_patterns=["git-merge"], max_sources=10)
    assert collect_urls(topic, "fallback", None) == [SEED]


def test_llm_flagged_archived_page_is_skipped_and_not_stored(tmp_path):
    llm, _ = make_llm(tmp_path, dict(PAYLOAD, is_archived_version=True))
    store = SourceStore(tmp_path / "s.jsonl")
    fetcher = FakeFetcher(pages={SEED: make_page(SEED)})
    result = run_research(make_topic(), "fallback", fetcher=fetcher, llm=llm, store=store)
    assert result.skipped == [(SEED, "archived_version")]
    assert store.load() == {}

def test_invalid_output_is_retried_once(tmp_path):
    llm, backend = make_llm(tmp_path, payload=["not json", PAYLOAD])
    store = SourceStore(tmp_path / "s.jsonl")
    fetcher = FakeFetcher(pages={SEED: make_page(SEED)})
    result = run_research(make_topic(), "fallback", fetcher=fetcher, llm=llm, store=store)
    assert len(result.records) == 1
    assert len(backend.prompts) == 2

def test_fetch_log_records_outcomes(tmp_path):
    llm, _ = make_llm(tmp_path)
    store = SourceStore(tmp_path / "s.jsonl")
    fetcher = FakeFetcher(pages={SEED: make_page(SEED)}, blocked={MERGE: "robots_disallowed"})
    topic = make_topic(seed_urls=[SEED, MERGE])
    log_path = tmp_path / "fetch_log.jsonl"
    run_research(topic, "fallback", fetcher=fetcher, llm=llm, store=store, log_path=log_path)
    entries = [json.loads(ln) for ln in log_path.read_text(encoding="utf-8").splitlines()]
    by_url = {e["url"]: e for e in entries}
    assert by_url[SEED]["result"] == "recorded" and by_url[SEED]["robots"] == "allowed"
    assert by_url[MERGE]["result"] == "robots_disallowed" and by_url[MERGE]["robots"] == "disallowed"
           