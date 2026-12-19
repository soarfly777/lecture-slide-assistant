import hashlib
import json
from datetime import date

import pytest

from lsa.budget import BudgetGuard, Price
from lsa.fetch import FetchedPage
from lsa.llm import LLMClient, LLMResult
from lsa.safety import UNTRUSTED_SYSTEM_NOTICE
from lsa.sources import (
    SourceRecord,
    SourceStore,
    build_record,
    freshness_label,
    is_verbatim,
    record_id,
    freshness_date,
    arxiv_month,
)

PRIMARY = ["git-scm.com"]
PAYLOAD = {
    "key_points": ["ブランチは履歴上のコミットを指すポインタである", "git branch -d で削除できる"],
    "version_hint": "git-branch last updated in 2.56.0",
    "is_archived_version": False,
    "injection_suspected": False,
}


class FakeBackend:
    def __init__(self, payload):
        self.payload = payload
        self.prompts = []
        self.systems = []

    def generate(self, *, model, prompt, system, json_mode, temperature):
        self.prompts.append(prompt)
        self.systems.append(system)
        text = self.payload if isinstance(self.payload, str) else json.dumps(self.payload, ensure_ascii=False)
        return LLMResult(text, 100, 50)


def make_llm(tmp_path, payload):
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


def make_page(text="A branch is a pointer.", flags=(), url="https://git-scm.com/docs/git-branch"):
    return FetchedPage(
        url=url,
        final_url=url,
        title="Git branch",
        text=text,
        published_at=None,
        modified_at=None,
        retrieved_at="2026-12-13T00:00:00+00:00",
        injection_flags=flags,
    )


def make_record(**kw):
    base = dict(
        id="S1",
        url="https://git-scm.com/x",
        title=None,
        publisher="git-scm.com",
        source_type="primary",
        published_at=None,
        modified_at=None,
        modified_source=None,
        retrieved_at="2026-12-13T00:00:00+00:00",
        version_hint=None,
        is_archived_version=None,
        key_points=[],
        injection_flags=[],
        content_sha256="0" * 64,
    )
    base.update(kw)
    return SourceRecord(**base)


def test_build_record_happy_path(tmp_path):
    llm, _ = make_llm(tmp_path, PAYLOAD)
    page = make_page()
    rec = build_record(page, llm, PRIMARY, "Gitのブランチ")
    assert rec.id == record_id(page.url)
    assert rec.source_type == "primary" and rec.publisher == "git-scm.com"
    assert rec.key_points == PAYLOAD["key_points"]
    assert rec.version_hint == PAYLOAD["version_hint"]
    assert rec.is_archived_version is False
    assert rec.retrieved_at == page.retrieved_at
    assert rec.content_sha256 == hashlib.sha256(page.text.encode("utf-8")).hexdigest()


def test_secondary_source_type(tmp_path):
    llm, _ = make_llm(tmp_path, PAYLOAD)
    page = make_page(url="https://blog.example.org/post")
    assert build_record(page, llm, PRIMARY, "Git").source_type == "secondary"


def test_verbatim_key_points_are_dropped(tmp_path):
    sentence = "A branch is a pointer to a commit in the history of the project and moves forward."
    payload = dict(PAYLOAD, key_points=[sentence, "短い要点"])
    llm, _ = make_llm(tmp_path, payload)
    rec = build_record(make_page(text=sentence), llm, PRIMARY, "Git")
    assert rec.key_points == ["短い要点"]
    assert is_verbatim(sentence, sentence)


def test_prompt_wraps_untrusted_text_and_system_notice(tmp_path):
    llm, backend = make_llm(tmp_path, PAYLOAD)
    build_record(make_page(text="body text"), llm, PRIMARY, "Git")
    assert any('<untrusted_data source="' in p for p in backend.prompts)
    assert any("body text" in p for p in backend.prompts)
    assert any(s.startswith(UNTRUSTED_SYSTEM_NOTICE) for s in backend.systems)


def test_injection_flags_propagate(tmp_path):
    llm, _ = make_llm(tmp_path, dict(PAYLOAD, injection_suspected=True))
    page = make_page(flags=("ignore_previous_en",))
    rec = build_record(page, llm, PRIMARY, "Git")
    assert rec.injection_flags == ["ignore_previous_en", "llm_suspected"]


def test_invalid_llm_output_raises(tmp_path):
    llm, _ = make_llm(tmp_path, "not json")
    with pytest.raises(ValueError):
        build_record(make_page(), llm, PRIMARY, "Git")
    llm2, _ = make_llm(tmp_path / "b", dict(PAYLOAD, key_points="oops"))
    with pytest.raises(ValueError):
        build_record(make_page(), llm2, PRIMARY, "Git")


def test_record_id_ignores_fragment_and_trailing_slash():
    assert record_id("https://a.com/x#frag") == record_id("https://a.com/x/")


def test_freshness_labels():
    today = date(2026, 12, 13)
    assert freshness_label(make_record(is_archived_version=True), today) == "archived_version"
    assert freshness_label(make_record(published_at="2024-01-01"), today) == "stale"
    assert freshness_label(make_record(published_at="2026-10-01"), today) == "ok"
    assert freshness_label(make_record(modified_at="2024-05-01", modified_source="meta"), today) == "stale"
    header = make_record(modified_at="Sat, 12 Dec 2026 00:45:47 GMT", modified_source="http_header")
    assert freshness_label(header, today) == "unknown"


def test_store_roundtrip_and_upsert(tmp_path):
    store = SourceStore(tmp_path / "sources.jsonl")
    store.upsert(make_record(id="S2"))
    store.upsert(make_record(id="S1"))
    store.upsert(make_record(id="S1", title="new"))
    items = store.load()
    assert list(items) == ["S1", "S2"]
    assert items["S1"].title == "new"
    lines = (tmp_path / "sources.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines.pop(0))["id"] == "S1"
    
ARCHIVED_URL_PATTERNS = [r"/docs/[^/]+/\d+\.\d+(\.\d+)?/?$"]

def test_archived_version_detected_by_url_rule_even_if_llm_says_false(tmp_path):
    llm, _ = make_llm(tmp_path, PAYLOAD)
    page = make_page(url="https://git-scm.com/docs/git-branch/2.36.0")
    rec = build_record(page, llm, PRIMARY, "Git", archived_url_patterns=ARCHIVED_URL_PATTERNS)
    assert rec.is_archived_version is True


def test_archived_version_detected_by_text_marker(tmp_path):
    llm, _ = make_llm(tmp_path, PAYLOAD)
    text = "Git - git-branch Documentation\n\nVersion 2.36.0 ▾ git-branch last updated in 2.56.0\n\nbody"
    rec = build_record(make_page(text=text), llm, PRIMARY, "Git")
    assert rec.is_archived_version is True


def test_latest_page_marker_is_not_archived(tmp_path):
    llm, _ = make_llm(tmp_path, PAYLOAD)
    text = "Latest version ▾ git-branch last updated in 2.56.0\n\nbody"
    rec = build_record(make_page(text=text), llm, PRIMARY, "Git")
    assert rec.is_archived_version is False


def test_content_date_requires_presence_in_page_text(tmp_path):
    payload = dict(PAYLOAD, content_date="2026-09-28")
    llm, _ = make_llm(tmp_path, payload)
    kept = build_record(make_page(text="2.56.0 *2026-09-28*"), llm, PRIMARY, "Git")
    assert kept.content_date == "2026-09-28"
    llm2, _ = make_llm(tmp_path / "b", payload)
    dropped = build_record(make_page(text="no date here"), llm2, PRIMARY, "Git")
    assert dropped.content_date is None


def test_freshness_uses_content_date():
    today = date(2026, 12, 13)
    assert freshness_label(make_record(content_date="2026-09-28"), today) == "ok"
    assert freshness_label(make_record(content_date="2024-01-01"), today) == "stale"

def test_relevance_is_validated(tmp_path):
    llm, _ = make_llm(tmp_path, dict(PAYLOAD, relevance=4))
    assert build_record(make_page(), llm, PRIMARY, "Git").relevance == 4
    llm2, _ = make_llm(tmp_path / "b", dict(PAYLOAD, relevance=9))
    assert build_record(make_page(), llm2, PRIMARY, "Git").relevance is None

def test_slash_dates_are_parsed_for_freshness():
    today = date(2026, 12, 13)
    assert freshness_label(make_record(published_at="2022/10/06"), today) == "stale"

def test_single_item_json_array_is_accepted(tmp_path):
    llm, _ = make_llm(tmp_path, [PAYLOAD])
    rec = build_record(make_page(), llm, PRIMARY, "Git")
    assert rec.key_points == PAYLOAD["key_points"]

def test_freshness_date_uses_meta_modified_date():
    today = date(2026, 12, 13)
    record = make_record(
        published_at="2024-12-19T00:00:00.000Z",
        modified_at="2026-10-09T06:34:08.000Z",
        modified_source="meta",
    )
    assert freshness_date(record) == date(2026, 10, 9)
    assert freshness_label(record, today) == "ok"
    other = make_record(
        published_at="2024-12-19T00:00:00.000Z",
        modified_at="2026-10-09T06:34:08.000Z",
        modified_source=None,
    )
    assert freshness_label(other, today) == "stale"

def test_arxiv_month_from_url_and_month_only_dates():
    today = date(2026, 12, 13)
    assert arxiv_month("https://arxiv.org/html/2604.14228v1") == "2026-04"
    assert arxiv_month("https://arxiv.org/abs/2210.03629") == "2022-10"
    assert arxiv_month("https://example.com/2604.14228") is None
    assert freshness_label(make_record(published_at="2026-04"), today) == "ok"
    assert freshness_label(make_record(published_at="2025-10"), today) == "stale"
    