import argparse
import sys
from datetime import date

from lsa.config import load_topic
from lsa.report import write_sources_report
from lsa.research import MODES, fetch_log_path, records_path, run_research
from lsa.sources import SourceStore, freshness_label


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

        searcher = Searcher.from_env(
            topic.allowlist,
            exclude_patterns=topic.exclude_url_patterns,
            url_rewrites=topic.url_rewrites,
        )
    result = run_research(
        topic,
        args.mode,
        fetcher=fetcher,
        llm=llm,
        searcher=searcher,
        log_path=fetch_log_path(topic.id),
    )
    today = date.today()
    print(
        f"topic={topic.id} mode={args.mode} "
        f"records={len(result.records)} skipped={len(result.skipped)}"
    )
    for record in sorted(result.records, key=lambda r: r.url):
        print(
            f"  OK {freshness_label(record, today)} {record.source_type} "
            f"rel={record.relevance} points={len(record.key_points)} {record.url}"
        )
    for url, reason in result.skipped:
        print(f"  SKIP {reason}: {url}")
    if llm is not None:
        print(f"llm_spent_usd={llm.guard.spent():.6f}")
    if searcher is not None:
        print(f"tavily_credits_used={searcher.guard.used()}/{searcher.guard.limit}")
    return 0


def cmd_sources(args) -> int:
    topic = load_topic(args.topic)
    items = SourceStore(records_path(topic.id)).load()
    if not items:
        print(f"保存済みの出典記録がありません: {records_path(topic.id)}")
        return 1
    path = write_sources_report(topic, list(items.values()), date.today())
    print(f"wrote {path} ({len(items)} sources)")
    return 0


def cmd_refdoc(args) -> int:
    from dotenv import load_dotenv

    from lsa.refdoc import SPARSE_CHARS, load_reference_pages, summarize

    load_dotenv()
    topic = load_topic(args.topic)
    if not topic.reference_files:
        print("この題材には reference_files が設定されていません")
        return 1
    pages = load_reference_pages(topic.reference_files)
    for doc, info in summarize(pages).items():
        sparse = ", ".join(str(n) for n in info["sparse"]) or "なし"
        print(
            f"{doc}: pages={info['pages']} chars={info['chars']} "
            f"文字が少ないページ({SPARSE_CHARS}字未満)={sparse}"
        )
    return 0


def cmd_evidence(args) -> int:
    from dotenv import load_dotenv

    from lsa.evidence import build_topic_evidence, index_path, load_web_texts, write_index
    from lsa.refdoc import load_reference_pages

    load_dotenv()
    topic = load_topic(args.topic)
    records = list(SourceStore(records_path(topic.id)).load().values())
    if not records:
        print(f"保存済みの出典記録がありません: {records_path(topic.id)}")
        return 1
    pages = []
    if topic.reference_files:
        try:
            pages = load_reference_pages(topic.reference_files)
        except (FileNotFoundError, ValueError) as error:
            print(f"参考資料を読み込めません: {error}")
            return 1
    items, stats = build_topic_evidence(topic.id, pages, records, load_web_texts())
    print(
        f"topic={topic.id} ref={stats.ref} section={stats.section} "
        f"point={stats.point} total={len(items)}"
    )
    for url in stats.without_text:
        print(f"  本文なし(要点のみ): {url}")
    if args.dry_run:
        print("dry-run: 索引は書き出していません")
        return 0
    path = index_path(topic.id)
    write_index(path, items)
    print(f"wrote {path}")
    return 0


def cmd_outline(args) -> int:
    from dotenv import load_dotenv

    from lsa.llm import LLMClient
    from lsa.outline import (
        compute_metrics,
        generate_outline,
        metrics_path,
        outline_json_path,
        write_metrics_report,
        write_outline_json,
    )
    from lsa.refdoc import load_reference_pages

    load_dotenv()
    topic = load_topic(args.topic)
    records = list(SourceStore(records_path(topic.id)).load().values())
    if not records:
        print(f"保存済みの出典記録がありません: {records_path(topic.id)}")
        return 1
    if not topic.reference_files:
        print("この題材には reference_files が設定されていません")
        return 1
    try:
        pages = load_reference_pages(topic.reference_files)
    except (FileNotFoundError, ValueError) as error:
        print(f"参考資料を読み込めません: {error}")
        return 1
    llm = LLMClient.from_env()
    try:
        result = generate_outline(topic, pages, records, llm, cache_tag=args.cache_tag)
    except ValueError as error:
        print(f"失敗: {error}")
        return 1
    metrics = compute_metrics(result.outline, result.ref_ids)
    print(
        f"topic={topic.id} slides={metrics['slides']} attempts={result.attempts} "
        f"problems={len(result.problems)} ref_coverage={metrics['ref_coverage']:.1%}"
    )
    for problem in result.problems:
        print(f"  PROBLEM {problem}")
    if args.show:
        for slide in result.outline.slides:
            print(f"  {slide.no:>2} {slide.role:<8} {slide.title}")
    json_path = outline_json_path(topic.id)
    write_outline_json(json_path, result.outline)
    report_path = metrics_path(topic.id)
    write_metrics_report(report_path, topic, result, date.today())
    print(f"wrote {json_path} (コミットしない)")
    print(f"wrote {report_path}")
    print(f"llm_spent_usd={llm.guard.spent():.6f}")
    return 0


def cmd_write(args) -> int:
    import json

    from dotenv import load_dotenv

    from lsa.llm import LLMClient
    from lsa.outline import outline_json_path
    from lsa.refdoc import load_reference_pages
    from lsa.write import (
        compute_spec_metrics,
        generate_spec,
        slide_chars,
        spec_json_path,
        spec_metrics_path,
        write_spec_json,
        write_spec_report,
    )

    load_dotenv()
    topic = load_topic(args.topic)
    outline_path = outline_json_path(topic.id)
    if not outline_path.exists():
        print(f"構成案がありません。先に lsa outline を実行してください: {outline_path}")
        return 1
    outline_slides = json.loads(outline_path.read_text(encoding="utf-8"))["slides"]
    records = list(SourceStore(records_path(topic.id)).load().values())
    if not records:
        print(f"保存済みの出典記録がありません: {records_path(topic.id)}")
        return 1
    try:
        pages = load_reference_pages(topic.reference_files)
    except (FileNotFoundError, ValueError) as error:
        print(f"参考資料を読み込めません: {error}")
        return 1
    llm = LLMClient.from_env()
    try:
        result = generate_spec(
            topic, outline_slides, pages, records, llm, cache_tag=args.cache_tag
        )
    except ValueError as error:
        print(f"失敗: {error}")
        return 1
    metrics = compute_spec_metrics(result)
    print(
        f"topic={topic.id} body={metrics['body']} calls={metrics['calls']} "
        f"claims={metrics['claims']} cited_rate={metrics['cited_rate']:.1%} "
        f"over_limit={metrics['over_limit']} trimmed={metrics['trimmed']} "
        f"retitled={metrics['retitled']} problems={len(result.problems)}"
    )
    for problem in result.problems:
        print(f"  PROBLEM {problem}")
    if args.show:
        for slide in result.slides:
            print(
                f"  {slide.no:>2} {slide.role:<8} {slide_chars(slide):>3}字 "
                f"主張{len(slide.claims)} {slide.diagram:<8} {slide.title}"
            )
    json_path = spec_json_path(topic.id)
    write_spec_json(json_path, topic.id, result.slides)
    report_path = spec_metrics_path(topic.id)
    write_spec_report(report_path, topic, result, date.today())
    print(f"wrote {json_path} (コミットしない)")
    print(f"wrote {report_path}")
    print(f"llm_spent_usd={llm.guard.spent():.6f}")
    return 0


def main(argv=None) -> int:
    given = sys.argv[1:] if argv is None else list(argv)
    if given[:1] == ["run"]:
        from lsa.run import main as run_main

        return run_main(given[1:])
    parser = argparse.ArgumentParser(prog="lsa")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="調査からpptx生成までを一連で実行(段階ごとの時間・リクエスト数・費用)")
    research = sub.add_parser("research", help="調査と出典記録")
    research.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    research.add_argument("--mode", choices=MODES, default="online")
    research.set_defaults(func=cmd_research)
    sources = sub.add_parser("sources", help="出典一覧(Markdown)の出力")
    sources.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    sources.set_defaults(func=cmd_sources)
    refdoc = sub.add_parser("refdoc", help="参考資料PDFの読み込みと診断(本文は出力しない)")
    refdoc.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    refdoc.set_defaults(func=cmd_refdoc)
    evidence = sub.add_parser("evidence", help="根拠の索引の生成(ID・文字数・SHA-256のみ。本文は出力しない)")
    evidence.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    evidence.add_argument("--dry-run", action="store_true", help="索引を書き出さず、件数だけ表示")
    evidence.set_defaults(func=cmd_evidence)
    outline = sub.add_parser("outline", help="構成案の生成と機械検証(本体は output/ に出力。指標のみコミット)")
    outline.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    outline.add_argument("--show", action="store_true", help="タイトル一覧を手元の画面に表示")
    outline.add_argument("--cache-tag", default="default", help="LLMの応答キャッシュの区別(再現性の評価用)")
    outline.set_defaults(func=cmd_outline)
    write = sub.add_parser("write", help="スライド仕様の生成と機械検証(本体は output/ に出力。指標のみコミット)")
    write.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    write.add_argument("--show", action="store_true", help="スライドごとの文字数・主張数を手元の画面に表示")
    write.add_argument("--cache-tag", default="default", help="LLMの応答キャッシュの区別(再現性の評価用)")
    write.set_defaults(func=cmd_write)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
    