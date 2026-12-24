import argparse
import json
from collections import Counter
from dataclasses import asdict
from datetime import date
from pathlib import Path

from lsa.config import load_topic
from lsa.factcheck import (
    VERDICTS,
    factcheck_json_path,
    make_judge,
    run_factcheck,
    spec_json_path,
)
from lsa.outline import OUTPUT_DIR, RESULTS_DIR

SECOND_MODEL = "gemini-3.1-flash-lite"


def raw_verdicts(rows: list[dict]) -> dict[str, str]:
    return {row["cid"]: "supported" if row.get("downgraded") else row["verdict"] for row in rows}


def cohen_kappa(pairs: list[tuple[str, str]]) -> float | None:
    total = len(pairs)
    if total == 0:
        return None
    observed = sum(1 for a, b in pairs if a == b) / total
    expected = 0.0
    for verdict in VERDICTS:
        share_a = sum(1 for a, _ in pairs if a == verdict) / total
        share_b = sum(1 for _, b in pairs if b == verdict) / total
        expected += share_a * share_b
    if expected >= 1.0:
        return None
    return (observed - expected) / (1.0 - expected)


def compute_agreement(first: dict[str, str], second: dict[str, str]) -> dict:
    common = sorted(set(first) & set(second))
    pairs = [(first[cid], second[cid]) for cid in common]
    matrix = Counter(pairs)
    return {
        "claims": len(pairs),
        "only_first": len(set(first) - set(second)),
        "only_second": len(set(second) - set(first)),
        "agree": sum(1 for a, b in pairs if a == b),
        "agree_binary": sum(1 for a, b in pairs if (a == "supported") == (b == "supported")),
        "kappa": cohen_kappa(pairs),
        "matrix": {f"{a}|{b}": matrix[(a, b)] for a in VERDICTS for b in VERDICTS},
    }


def _ratio(count: int, total: int) -> str:
    if total == 0:
        return "0/0"
    return f"{count}/{total} ({count / total * 100:.1f}%)"


def agreement_json_path(topic_id: str, label: str = "agreement") -> Path:
    return OUTPUT_DIR / f"{label}_{topic_id}.json"


def agreement_metrics_path(topic_id: str, label: str = "agreement") -> Path:
    return RESULTS_DIR / topic_id / f"{label}_metrics.md"


def write_agreement_metrics(path, topic_title: str, models: tuple[str, str], metrics: dict, calls: int, today: date) -> None:
    total = metrics["claims"]
    kappa = metrics["kappa"]
    kappa_text = "算出不能(判定が1種類のみ)" if kappa is None else f"{kappa:.2f}"
    lines = [
        f"# {'2モデルの判定の一致率' if models[0] != models[1] else '同じモデルの再判定の一致率(判定の安定性)'}: {topic_title}",
        "",
        f"- 出力日: {today.isoformat()}",
        f"- 判定モデル: {models[0]}(既存の判定) / {models[1]}(再判定)",
        "- 比較対象: 字句チェックで下げる前のモデルの判定。本ファイルは件数のみを含む",
        f"- 比較した主張: {total} 件(片方にのみある主張: {metrics['only_first']} / {metrics['only_second']})",
        f"- 3段階の一致: {_ratio(metrics['agree'], total)}",
        f"- 支持かそれ以外かの一致: {_ratio(metrics['agree_binary'], total)}",
        f"- コーエンのカッパ: {kappa_text}",
        f"- 再判定のLLM呼び出し回数: {calls}",
        "",
        "| 既存 \\ 再判定 | supported | unsupported | unverifiable |",
        "|---|---|---|---|",
    ]
    for a in VERDICTS:
        cells = " | ".join(str(metrics["matrix"][f"{a}|{b}"]) for b in VERDICTS)
        lines.append(f"| {a} | {cells} |")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")


def main(argv=None) -> int:
    from dotenv import load_dotenv

    from lsa.refdoc import load_reference_pages
    from lsa.research import records_path
    from lsa.sources import SourceStore

    load_dotenv()
    parser = argparse.ArgumentParser(prog="lsa.agreement")
    parser.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    parser.add_argument("--model", default=SECOND_MODEL, help="再判定のモデル")
    parser.add_argument("--label", default="agreement", help="出力ファイル名の識別子")
    parser.add_argument("--cache-tag", default="agreement", help="応答キャッシュの識別子(同じモデルで再判定するときは変える)")
    args = parser.parse_args(argv)
    topic = load_topic(args.topic)
    first_path = factcheck_json_path(topic.id)
    spec_path = spec_json_path(topic.id)
    for path in (first_path, spec_path):
        if not path.exists():
            print(f"ファイルがありません。先に lsa write と lsa.factcheck を実行してください: {path}")
            return 1
    first_data = json.loads(first_path.read_text(encoding="utf-8"))
    spec_slides = json.loads(spec_path.read_text(encoding="utf-8"))["slides"]
    records = list(SourceStore(records_path(topic.id)).load().values())
    try:
        pages = load_reference_pages(topic.reference_files)
    except (FileNotFoundError, ValueError) as error:
        print(f"参考資料を読み込めません: {error}")
        return 1
    judge = make_judge(args.model)
    result = run_factcheck(topic, spec_slides, pages, records, judge, cache_tag=args.cache_tag)
    first = raw_verdicts(first_data["claims"])
    second = raw_verdicts([asdict(item) for item in result.verdicts])
    metrics = compute_agreement(first, second)
    print(
        f"topic={topic.id} models={first_data.get('model', '')}/{result.model} claims={metrics['claims']} "
        f"agree={metrics['agree']} agree_binary={metrics['agree_binary']} kappa={metrics['kappa']} "
        f"failed_chapters={result.failed_chapters} calls={result.calls}"
    )
    rows = [{"cid": cid, "first": first.get(cid), "second": second.get(cid)} for cid in sorted(set(first) | set(second))]
    json_path = agreement_json_path(topic.id, args.label)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    with open(json_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({"topic": topic.id, "rows": rows}, ensure_ascii=False, indent=2) + "\n")
    models = (str(first_data.get("model", "")), result.model)
    write_agreement_metrics(agreement_metrics_path(topic.id, args.label), topic.title, models, metrics, result.calls, date.today())
    print(f"wrote {json_path} (コミットしない)")
    print(f"wrote {agreement_metrics_path(topic.id, args.label)}")
    print(f"llm_spent_usd={judge.guard.spent():.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
