import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from lsa.fetch import host_allowed

ID_PATTERN = re.compile(r"[a-z0-9_]+")


@dataclass(frozen=True)
class TopicConfig:
    id: str
    title: str
    audience: str
    keywords: list[str]
    allowlist: list[str]
    primary_domains: list[str]
    seed_urls: list[str]
    queries: list[str]
    url_rewrites: list[tuple[str, str]]
    archived_url_patterns: list[str]
    reference_files: list[str]
    slide_count: int
    max_sources: int
    search_results_per_query: int
    exclude_url_patterns: list[str] = field(default_factory=list)
    subtitle: str = ""


def _list_of_str(data: dict, key: str, required: bool = False) -> list[str]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ValueError(f"{key} は文字列の配列にしてください")
    if required and not value:
        raise ValueError(f"{key} は必須です")
    return value


def _check_regex(pattern: str) -> None:
    try:
        re.compile(pattern)
    except re.error as exc:
        raise ValueError(f"正規表現が不正です: {pattern}") from exc


def load_topic(path) -> TopicConfig:
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    topic_id = data.get("id")
    if not isinstance(topic_id, str) or not ID_PATTERN.fullmatch(topic_id):
        raise ValueError("id は英小文字・数字・アンダースコアにしてください")
    for key in ("title", "audience"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"{key} は必須です")
    allowlist = _list_of_str(data, "allowlist", required=True)
    seeds = _list_of_str(data, "seed_urls", required=True)
    for url in seeds:
        if not host_allowed(urlparse(url).hostname or "", allowlist):
            raise ValueError(f"seed_urls が allowlist の外です: {url}")
    rewrites: list[tuple[str, str]] = []
    for item in data.get("url_rewrites", []):
        if not isinstance(item, dict) or "pattern" not in item or "replacement" not in item:
            raise ValueError("url_rewrites には pattern と replacement が必要です")
        _check_regex(item["pattern"])
        rewrites.append((item["pattern"], item["replacement"]))
    patterns = _list_of_str(data, "archived_url_patterns")
    for pattern in patterns:
        _check_regex(pattern)
    excludes = _list_of_str(data, "exclude_url_patterns")
    for pattern in excludes:
        _check_regex(pattern)
    subtitle = data.get("subtitle", "")
    if not isinstance(subtitle, str) or len(subtitle) > 8:
        raise ValueError("subtitle は8文字以内の文字列にしてください")
    return TopicConfig(
        id=topic_id,
        title=data["title"],
        audience=data["audience"],
        keywords=_list_of_str(data, "keywords"),
        allowlist=allowlist,
        primary_domains=_list_of_str(data, "primary_domains"),
        seed_urls=seeds,
        queries=_list_of_str(data, "queries"),
        url_rewrites=rewrites,
        archived_url_patterns=patterns,
        reference_files=_list_of_str(data, "reference_files"),
        slide_count=int(data.get("slide_count", 30)),
        max_sources=int(data.get("max_sources", 20)),
        search_results_per_query=int(data.get("search_results_per_query", 5)),
        exclude_url_patterns=excludes,
        subtitle=subtitle,
    )

