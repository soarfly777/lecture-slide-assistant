import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from lsa.search import Searcher  # noqa: E402


def plan_usage() -> int:
    resp = requests.get(
        "https://api.tavily.com/usage",
        headers={"Authorization": "Bearer " + os.environ["TAVILY_API_KEY"]},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["account"]["plan_usage"]


def main() -> None:
    load_dotenv()
    before = plan_usage()
    searcher = Searcher.from_env(
        ["git-scm.com", "docs.github.com"],
        url_rewrites=[(r"/docs/([^/]+)/\d+\.\d+(?:\.\d+)?/?$", r"/docs/\1")],
    )
    tag = f"smoke-{int(time.time())}"
    for i in (1, 2):
        hits = searcher.search("git branch command official documentation", max_results=3, cache_tag=tag)
        print(f"[{i}] hits={len(hits)}")
        for h in hits:
            print(f"    {h.title} | {h.url}")
    print(f"local_used={searcher.guard.used()} limit={searcher.guard.limit}")
    print(f"tavily plan_usage: before={before} after={plan_usage()}")


if __name__ == "__main__":
    main()
    