import argparse
import sys
from datetime import date

from lsa.config import load_topic
from lsa.research import MODES, run_research
from lsa.sources import freshness_label


def cmd_research(args) -> int:
    topic = load_topic(args.topic)
    fetcher = llm = searcher = None
    if args.mode != "replay":
        from lsa.fetch import Fetcher
        from lsa.llm import LLMClient

        fetcher = Fetcher(topic.allowlist)
        llm = LLMClient.from_env()
    if args.mode == "online":
        from lsa.search import Searcher

        searcher = Searcher.from_env(topic.allowlist, url_rewrites=topic.url_rewrites)
    result = run_research(topic, args.mode, fetcher=fetcher, llm=llm, searcher=searcher)
    today = date.today()
    print(
        f"topic={topic.id} mode={args.mode} "
        f"records={len(result.records)} skipped={len(result.skipped)}"
    )
    for record in sorted(result.records, key=lambda r: r.url):
        print(
            f"  OK {freshness_label(record, today)} {record.source_type} "
            f"points={len(record.key_points)} {record.url}"
        )
    for url, reason in result.skipped:
        print(f"  SKIP {reason}: {url}")
    if llm is not None:
        print(f"llm_spent_usd={llm.guard.spent():.6f}")
    if searcher is not None:
        print(f"tavily_credits_used={searcher.guard.used()}/{searcher.guard.limit}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="lsa")
    sub = parser.add_subparsers(dest="command", required=True)
    research = sub.add_parser("research", help="調査と出典記録")
    research.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    research.add_argument("--mode", choices=MODES, default="online")
    research.set_defaults(func=cmd_research)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
    