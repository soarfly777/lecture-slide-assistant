from dataclasses import dataclass, field
from pathlib import Path

from lsa.config import TopicConfig
from lsa.fetch import FetchBlocked
from lsa.sources import SourceRecord, SourceStore, build_record, detect_archived_version

ROOT = Path(__file__).resolve().parents[2]
MODES = ("online", "fallback", "replay")
MIN_TEXT_CHARS = 200


@dataclass
class ResearchResult:
    records: list[SourceRecord] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)


def records_path(topic_id: str) -> Path:
    return ROOT / "data" / "records" / topic_id / "sources.jsonl"


def topic_hint(topic: TopicConfig) -> str:
    return f"{topic.title}(キーワード: {'、'.join(topic.keywords)})"


def collect_urls(topic: TopicConfig, mode: str, searcher) -> list[str]:
    urls = list(topic.seed_urls)
    if mode == "online":
        if searcher is None:
            raise ValueError("online モードには searcher が必要です")
        for query in topic.queries:
            for hit in searcher.search(query, max_results=topic.search_results_per_query):
                urls.append(hit.url)
    unique = list(dict.fromkeys(urls))
    return unique[: topic.max_sources]


def run_research(
    topic: TopicConfig,
    mode: str,
    *,
    fetcher=None,
    llm=None,
    searcher=None,
    store: SourceStore | None = None,
) -> ResearchResult:
    if mode not in MODES:
        raise ValueError(f"mode は {MODES} のいずれかです")
    store = store or SourceStore(records_path(topic.id))
    result = ResearchResult()
    if mode == "replay":
        items = store.load()
        if not items:
            raise ValueError(f"保存済みの出典記録がありません: {store.path}")
        result.records = list(items.values())
        return result
    if fetcher is None or llm is None:
        raise ValueError("online/fallback モードには fetcher と llm が必要です")
    for url in collect_urls(topic, mode, searcher):
        try:
            page = fetcher.fetch(url)
        except FetchBlocked as exc:
            result.skipped.append((url, exc.reason))
            continue
        if detect_archived_version(page.final_url, page.text, topic.archived_url_patterns):
            result.skipped.append((url, "archived_version"))
            continue
        if len(page.text.strip()) < MIN_TEXT_CHARS:
            result.skipped.append((url, "empty_text"))
            continue
        try:
            record = build_record(
                page,
                llm,
                topic.primary_domains,
                topic_hint(topic),
                archived_url_patterns=topic.archived_url_patterns,
            )
        except ValueError:
            result.skipped.append((url, "llm_invalid_output"))
            continue
        store.upsert(record)
        result.records.append(record)
    return result
