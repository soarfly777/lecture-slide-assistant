import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lsa.fetch import FetchBlocked, Fetcher  # noqa: E402
from lsa.llm import LLMClient  # noqa: E402
from lsa.sources import SourceStore, build_record, freshness_label  # noqa: E402

ALLOW = ["git-scm.com", "docs.github.com"]
ARCHIVED_PATTERNS = [r"/docs/[^/]+/\d+\.\d+(\.\d+)?/?$"]

URLS = [
    "https://git-scm.com/docs/git-branch",
    "https://git-scm.com/docs/git-branch/2.36.0",
]


def main() -> None:
    fetcher = Fetcher(ALLOW)
    llm = LLMClient.from_env()
    store = SourceStore(Path("output") / "sources_smoke.jsonl")
    for url in URLS:
        print(f"URL: {url}")
        try:
            page = fetcher.fetch(url)
        except FetchBlocked as exc:
            print(f"  BLOCKED reason={exc.reason}")
            continue
        rec = build_record(
            page, llm, ALLOW, "Gitのブランチ操作", archived_url_patterns=ARCHIVED_PATTERNS
        )        
        store.upsert(rec)
        print(
            f"  id={rec.id} type={rec.source_type} archived={rec.is_archived_version} "
            f"freshness={freshness_label(rec, date.today())}"
        )
        print(f"  version_hint={rec.version_hint!r} content_date={rec.content_date} flags={rec.injection_flags}")
        for point in rec.key_points:
            print(f"  - {point}")
    print(f"spent_usd={llm.guard.spent():.6f}")


if __name__ == "__main__":
    main()
    