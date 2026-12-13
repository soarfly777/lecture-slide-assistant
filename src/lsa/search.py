import hashlib
import json
import os
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

from dotenv import load_dotenv

from lsa.fetch import host_allowed

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / "data" / "cache" / "search"
LEDGER_PATH = ROOT / "output" / "tavily_ledger.jsonl"
CREDITS_PER_DEPTH = {"basic": 1, "advanced": 2}


class CreditExceeded(RuntimeError):
    pass


@dataclass(frozen=True)
class SearchHit:
    title: str
    url: str
    snippet: str
    score: float | None
    query: str
    retrieved_at: str


def _month_key() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


class CreditGuard:
    def __init__(self, limit: int, ledger_path: Path) -> None:
        if limit <= 0:
            raise ValueError("limit は正の整数にしてください")
        self.limit = limit
        self.ledger_path = Path(ledger_path)

    def used(self) -> int:
        if not self.ledger_path.exists():
            return 0
        month = _month_key()
        total = 0
        for line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec.get("month") == month:
                total += int(rec["credits"])
        return total

    def check(self, needed: int) -> None:
        used = self.used()
        if used + needed > self.limit:
            raise CreditExceeded(
                f"今月の使用 {used} + 今回 {needed} クレジットが上限 {self.limit} を超えます。"
                "続ける場合は LSA_TAVILY_CREDITS を手動で引き上げてください。"
            )

    def record(self, query: str, credits: int) -> None:
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        rec = {
            "month": _month_key(),
            "ts": datetime.now(timezone.utc).isoformat(),
            "query": query,
            "credits": credits,
        }
        with self.ledger_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


class Searcher:
    def __init__(
        self,
        allowlist: list[str],
        client,
        guard: CreditGuard,
        cache_dir: Path = CACHE_DIR,
        now: Callable[[], str] | None = None,
        exclude_patterns: list[str] | None = None,
        url_rewrites: list[tuple[str, str]] | None = None,
    ) -> None:
        self.allowlist = list(allowlist)
        self.client = client
        self.guard = guard
        self.cache_dir = Path(cache_dir)
        self.now = now or (lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
        self.exclude = [re.compile(p) for p in (exclude_patterns or [])]
        self.rewrites = [(re.compile(p), r) for p, r in (url_rewrites or [])]

    @classmethod
    def from_env(
        cls,
        allowlist: list[str],
        exclude_patterns: list[str] | None = None,
        url_rewrites: list[tuple[str, str]] | None = None,
    ) -> "Searcher":
        load_dotenv()
        from tavily import TavilyClient

        client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
        limit = int(os.getenv("LSA_TAVILY_CREDITS") or "700")
        return cls(
            allowlist,
            client,
            CreditGuard(limit, LEDGER_PATH),
            exclude_patterns=exclude_patterns,
            url_rewrites=url_rewrites,
        )
        
    def _key(self, query: str, depth: str, max_results: int, cache_tag: str) -> str:
        payload = json.dumps(
            [
                query,
                depth,
                max_results,
                sorted(self.allowlist),
                [p.pattern for p in self.exclude],
                [[p.pattern, r] for p, r in self.rewrites],
                cache_tag,
            ],
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
    
    def _read_cache(self, key: str) -> list[SearchHit] | None:
        path = self.cache_dir / f"{key}.json"
        if not path.exists():
            return None
        return [SearchHit(**d) for d in json.loads(path.read_text(encoding="utf-8"))]

    def _write_cache(self, key: str, hits: list[SearchHit]) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path = self.cache_dir / f"{key}.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps([asdict(h) for h in hits], ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    def _rewrite(self, url: str) -> str:
        for pattern, replacement in self.rewrites:
            url = pattern.sub(replacement, url)
        return url
    
    def _to_hits(self, query: str, response: dict) -> list[SearchHit]:
        hits: list[SearchHit] = []
        seen: set[str] = set()
        for item in response.get("results", []):
            original = item.get("url") or ""
            url = self._rewrite(original)
            parsed = urlparse(url)
            if parsed.scheme != "https" or not host_allowed(parsed.hostname or "", self.allowlist):
                continue
            if any(p.search(url) for p in self.exclude):
                continue
            if url in seen:
                continue
            seen.add(url)
            rewritten = url != original
            hits.append(
                SearchHit(
                    title=item.get("title") or "",
                    url=url,
                    snippet="" if rewritten else (item.get("content") or ""),
                    score=item.get("score"),
                    query=query,
                    retrieved_at=self.now(),
                )
            )
        return hits
    
    def search(
        self,
        query: str,
        *,
        max_results: int = 5,
        depth: str = "basic",
        cache_tag: str = "default",
    ) -> list[SearchHit]:
        if depth not in CREDITS_PER_DEPTH:
            raise ValueError(f"depth は {sorted(CREDITS_PER_DEPTH)} のいずれかです")
        key = self._key(query, depth, max_results, cache_tag)
        cached = self._read_cache(key)
        if cached is not None:
            return cached
        cost = CREDITS_PER_DEPTH[depth]
        self.guard.check(cost)
        response = self.client.search(
            query=query,
            search_depth=depth,
            max_results=max_results,
            include_domains=self.allowlist,
            include_answer=False,
            include_raw_content=False,
        )
        self.guard.record(query, cost)
        hits = self._to_hits(query, response)
        self._write_cache(key, hits)
        return hits
    