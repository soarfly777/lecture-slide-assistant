import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from lsa.config import TopicConfig
from lsa.fetch import FetchBlocked, normalize_url
from lsa.sources import (
    SourceRecord,
    SourceStore,
    build_record,
    detect_archived_version,
    record_id,
)

ROOT = Path(__file__).resolve().parents[2]
MODES = ("online", "fallback", "replay")
MIN_TEXT_CHARS = 200
MIN_RELEVANCE = 3


@dataclass
class ResearchResult:
    records: list[SourceRecord] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)
    log: list[dict] = field(default_factory=list)


def records_path(topic_id: str) -> Path:
    return ROOT / "data" / "records" / topic_id / "sources.jsonl"


def fetch_log_path(topic_id: str) -> Path:
    return ROOT / "data" / "records" / topic_id / "fetch_log.jsonl"


def topic_hint(topic: TopicConfig) -> str:
    return f"{topic.title}(キーワード: {'、'.join(topic.keywords)})"


def collect_urls(topic: TopicConfig, mode: str, searcher) -> list[str]:
    urls = [normalize_url(u) for u in topic.seed_urls]
    if mode == "online":
        if searcher is None:
            raise ValueError("online モードには searcher が必要です")
        for query in topic.queries:
            for hit in searcher.search(query, max_results=topic.search_results_per_query):
                urls.append(normalize_url(hit.url))
    excluded = [re.compile(p) for p in topic.exclude_url_patterns]
    kept = [u for u in urls if not any(p.search(u) for p in excluded)]
    unique = list(dict.fromkeys(kept))
    return unique[: topic.max_sources]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_fetch_log(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(entries, key=lambda e: e["url"])
    lines = [json.dumps(e, ensure_ascii=False, sort_keys=True) for e in ordered]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_research(
    topic: TopicConfig,
    mode: str,
    *,
    fetcher=None,
    llm=None,
    searcher=None,
    store: SourceStore | None = None,
    log_path: Path | None = None,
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

    def note(url, outcome, *, fetched, robots, final_url=None, retrieved_at=None):
        result.log.append(
            {
                "url": url,
                "final_url": final_url,
                "fetched": fetched,
                "robots": robots,
                "result": outcome,
                "logged_at": retrieved_at or _now(),
            }
        )

    seen_ids: set[str] = set()
    for url in collect_urls(topic, mode, searcher):
        try:
            page = fetcher.fetch(url)
        except FetchBlocked as exc:
            reason = exc.reason if exc.url == url else f"{exc.reason} -> {exc.url}"
            result.skipped.append((url, reason))
            robots = "disallowed" if exc.reason == "robots_disallowed" else "unknown"
            note(url, reason, fetched=False, robots=robots)
            continue

        def skip(reason: str) -> None:
            result.skipped.append((url, reason))
            note(
                url,
                reason,
                fetched=True,
                robots="allowed",
                final_url=page.final_url,
                retrieved_at=page.retrieved_at,
            )

        rid = record_id(page.final_url)
        if rid in seen_ids:
            skip("duplicate_final_url")
            continue
        seen_ids.add(rid)
        if detect_archived_version(page.final_url, page.text, topic.archived_url_patterns):
            skip("archived_version")
            continue
        if len(page.text.strip()) < MIN_TEXT_CHARS:
            skip("empty_text")
            continue
        record = None
        last_error: ValueError | None = None
        for tag, temperature in (("default", 0.0), ("retry", 0.3)):
            try:
                record = build_record(
                    page,
                    llm,
                    topic.primary_domains,
                    topic_hint(topic),
                    archived_url_patterns=topic.archived_url_patterns,
                    cache_tag=tag,
                    temperature=temperature,
                )
                break
            except ValueError as exc:
                last_error = exc
        if record is None:
            skip(f"llm_invalid_output: {last_error}")
            continue
        if record.is_archived_version:
            skip("archived_version")
            continue
        if record.relevance is not None and record.relevance < MIN_RELEVANCE:
            skip("low_relevance")
            continue
        store.upsert(record)
        result.records.append(record)
        note(
            url,
            "recorded",
            fetched=True,
            robots="allowed",
            final_url=page.final_url,
            retrieved_at=page.retrieved_at,
        )
    if log_path is not None and result.log:
        write_fetch_log(log_path, result.log)
    return result
