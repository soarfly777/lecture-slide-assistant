import argparse
import importlib
import time
from datetime import date
from pathlib import Path

from lsa.budget import BudgetGuard
from lsa.config import load_topic
from lsa.outline import RESULTS_DIR
from lsa.research import MODES

STAGES = [
    "research", "sources", "refdoc", "evidence", "outline", "write",
    "diagram", "factcheck", "review_report", "build_pptx", "compliance",
]
CLI_STAGES = {"research", "sources", "refdoc", "evidence", "outline", "write"}
TEMPLATE_STAGES = {"build_pptx", "compliance"}
ENTRY = {name: ("lsa.cli" if name in CLI_STAGES else f"lsa.{name}") for name in STAGES}
TARGET_SECONDS, TARGET_USD, TARGET_REQUESTS = 1800, 1.0, 150


def select_stages(first: str, last: str) -> list[str]:
    start, end = STAGES.index(first), STAGES.index(last)
    if start > end:
        raise ValueError("--from は --to より前の段階にしてください")
    return STAGES[start : end + 1]


def stage_args(name: str, topic: str, template, mode: str, subtitle: str, cache_tag: str) -> list[str]:
    arguments = ["--topic", topic]
    if name == "research":
        arguments += ["--mode", mode]
    elif name in ("outline", "write", "factcheck"):
        arguments += ["--cache-tag", cache_tag]
    elif name in TEMPLATE_STAGES:
        arguments += ["--template", str(template)]
        if name == "build_pptx" and subtitle:
            arguments += ["--subtitle", subtitle]
    return [name] + arguments if name in CLI_STAGES else arguments


def ledger_stats(guard) -> tuple[int, float]:
    path = Path(guard.ledger_path)
    count = len(path.read_text(encoding="utf-8").splitlines()) if path.exists() else 0
    return count, guard.spent()


def run_stages(plan: list[str], runner, stats, clock=time.monotonic) -> list[dict]:
    rows = []
    for number, name in enumerate(plan, start=1):
        requests, cost = stats()
        started = clock()
        code = runner(name)
        seconds = clock() - started
        requests_after, cost_after = stats()
        row = {
            "stage": name,
            "seconds": seconds,
            "requests": requests_after - requests,
            "cost": cost_after - cost,
            "ok": code == 0,
        }
        rows.append(row)
        print(
            f"[{number}/{len(plan)}] {name} {'ok' if row['ok'] else 'FAILED'} {seconds:.1f}s "
            f"requests={row['requests']} cost={row['cost']:.6f}"
        )
        if not row["ok"]:
            break
    return rows


def run_metrics_path(topic_id: str) -> Path:
    return RESULTS_DIR / topic_id / "run_metrics.md"


def write_run_metrics(path, title: str, rows: list[dict], info: dict, today: date) -> None:
    seconds = sum(row["seconds"] for row in rows)
    requests = sum(row["requests"] for row in rows)
    cost = sum(row["cost"] for row in rows)

    def verdict(passed: bool) -> str:
        return "達成" if passed else "未達"

    lines = [
        f"# 一連の実行の所要時間・費用: {title}",
        "",
        f"- 出力日: {today.isoformat()}",
        f"- 範囲: {info['first']} 〜 {info['last']} / 調査の方式: {info['mode']} / 応答キャッシュの識別子: {info['cache_tag']}",
        "- 本ファイルは、秒数・件数・費用のみを含む",
        "- 応答キャッシュが効く段階は、時間・費用が小さく出る(outline・write・factcheck は識別子で区別できるが、research・diagram は区別できない)",
        "- 台帳の費用は、判定を2027年の単価で数えるため、2026年中は実請求の約2倍",
        "",
        "| 段階 | 秒 | LLMリクエスト数 | 費用(台帳 USD) | 結果 |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['stage']} | {row['seconds']:.1f} | {row['requests']} | {row['cost']:.4f} | "
            f"{'成功' if row['ok'] else '失敗'} |"
        )
    lines += [
        "",
        f"- 合計: {seconds:.1f} 秒({seconds / 60:.1f} 分)・LLMリクエスト {requests} 件・費用 {cost:.4f} USD(台帳)",
        f"- 所要時間 {TARGET_SECONDS // 60} 分以内: {verdict(seconds <= TARGET_SECONDS)}",
        f"- LLM 費用 {TARGET_USD} USD以下: {verdict(cost <= TARGET_USD)}",
        f"- リクエスト数 {TARGET_REQUESTS} 件以内: {verdict(requests <= TARGET_REQUESTS)}",
    ]
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")


def main(argv=None) -> int:
    from dotenv import load_dotenv

    load_dotenv()
    parser = argparse.ArgumentParser(prog="lsa run")
    parser.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    parser.add_argument("--template", default=None, help="配布テンプレートの pptx のパス(build_pptx・compliance に必要)")
    parser.add_argument("--mode", choices=MODES, default="online", help="調査の方式")
    parser.add_argument("--from", dest="first", choices=STAGES, default=STAGES[0])
    parser.add_argument("--to", dest="last", choices=STAGES, default=STAGES[-1])
    parser.add_argument("--subtitle", default="", help="表紙のサブタイトル(約8字まで)")
    parser.add_argument("--cache-tag", default="default", help="outline・write・factcheck の応答キャッシュの区別")
    parser.add_argument("--dry-run", action="store_true", help="実行せず、各段階の引数を表示")
    args = parser.parse_args(argv)
    try:
        plan = select_stages(args.first, args.last)
    except ValueError as error:
        print(error)
        return 2
    if TEMPLATE_STAGES & set(plan) and not (args.template and Path(args.template).exists()):
        print("--template に配布テンプレートの pptx のパスを指定してください(build_pptx・compliance に必要)")
        return 2
    topic = load_topic(args.topic)
    subtitle = args.subtitle or topic.subtitle

    def arguments_for(name: str) -> list[str]:
        return stage_args(name, args.topic, args.template, args.mode, subtitle, args.cache_tag)
        
    def runner(name: str) -> int:
        module = importlib.import_module(ENTRY[name])
        try:
            return int(module.main(arguments_for(name)) or 0)
        except SystemExit as error:
            return 0 if error.code in (None, 0) else 1
        except Exception as error:
            print(f"{name} で例外: {type(error).__name__}: {error}")
            return 1

    if args.dry_run:
        for name in plan:
            print(f"{name}: {arguments_for(name)}")
        return 0
    guard = BudgetGuard.from_env()
    print(f"topic={topic.id} stages={len(plan)} spent_before={guard.spent():.6f}")
    rows = run_stages(plan, runner, lambda: ledger_stats(guard))
    ok = len(rows) == len(plan) and all(row["ok"] for row in rows)
    print(
        f"total seconds={sum(r['seconds'] for r in rows):.1f} requests={sum(r['requests'] for r in rows)} "
        f"cost={sum(r['cost'] for r in rows):.6f} ok={ok}"
    )
    if ok and args.first == STAGES[0] and args.last == STAGES[-1]:
        info = {"first": args.first, "last": args.last, "mode": args.mode, "cache_tag": args.cache_tag}
        write_run_metrics(run_metrics_path(topic.id), topic.title, rows, info, date.today())
        print(f"wrote {run_metrics_path(topic.id)}")
    elif ok:
        print("一部の段階のみの実行のため、run_metrics.md は書きません")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
