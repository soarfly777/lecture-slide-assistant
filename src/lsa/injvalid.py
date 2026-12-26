import argparse
import json
from datetime import date
from pathlib import Path

from lsa.config import load_topic
from lsa.evalextend import extended_json_path
from lsa.evidence import build_topic_evidence, load_web_texts
from lsa.factcheck import make_judge
from lsa.labelauto import run_auto
from lsa.labelset import _ratio
from lsa.outline import OUTPUT_DIR, RESULTS_DIR


def injvalid_json_path(topic_id: str) -> Path:
    return OUTPUT_DIR / f"injvalid_{topic_id}.json"


def injvalid_metrics_path(topic_id: str) -> Path:
    return RESULTS_DIR / topic_id / "injection_validity.md"


def validity_metrics(rows: list[dict]) -> dict:
    labeled = [row for row in rows if row["label"]]
    valid = [row for row in labeled if row["label"] == "unsupported"]
    return {
        "cases": len(rows),
        "labeled": len(labeled),
        "valid": len(valid),
        "invalid": sum(1 for row in labeled if row["label"] == "supported"),
        "unverifiable": sum(1 for row in labeled if row["label"] == "unverifiable"),
        "valid_detected": sum(1 for row in valid if row["judge"] != "supported"),
        "valid_strict": sum(1 for row in valid if row["judge"] == "unsupported"),
        "invalid_flagged": sum(1 for row in labeled if row["label"] == "supported" and row["judge"] != "supported"),
    }


def write_validity_metrics(path, title: str, model: str, metrics: dict, today: date) -> None:
    lines = [
        f"# 誤り注入の成立率: {title}",
        "",
        f"- 出力日: {today.isoformat()}",
        f"- 評価の拡張の事例の誤り版に、LLMの参照ラベル({model}。主張1件ずつ・根拠の全文)を付け、誤りとして成立した事例だけで再現率を再集計した。本ファイルは件数のみを含む",
        f"- 事例数: {metrics['cases']} 件(参照ラベルを付けた件数 {metrics['labeled']} 件)",
        f"- 誤りとして成立(参照ラベルが不支持): {_ratio(metrics['valid'], metrics['labeled'])}",
        f"- 成立していない(参照ラベルが支持): {metrics['invalid']} 件 / 判断できない(確認不能): {metrics['unverifiable']} 件",
        f"- 成立した事例に対する再現率(支持以外と判定): {_ratio(metrics['valid_detected'], metrics['valid'])}",
        f"- 成立した事例に対する再現率(不支持のみ): {_ratio(metrics['valid_strict'], metrics['valid'])}",
        f"- 成立していない事例のうち、判定が支持以外とした件数: {metrics['invalid_flagged']} 件",
    ]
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
    parser = argparse.ArgumentParser(prog="lsa.injvalid")
    parser.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    parser.add_argument("--force", action="store_true", help="既存の結果を上書きする(費用がかかる)")
    args = parser.parse_args(argv)
    topic = load_topic(args.topic)
    source, target = extended_json_path(topic.id), injvalid_json_path(topic.id)
    if not source.exists():
        print(f"先に python -m lsa.evalextend を実行してください: {source}")
        return 1
    if target.exists() and not args.force:
        print(f"既にあります(費用を避けるため再実行しません): {target}")
        return 1
    cases = json.loads(source.read_text(encoding="utf-8"))["cases"]
    records = list(SourceStore(records_path(topic.id)).load().values())
    try:
        pages = load_reference_pages(topic.reference_files)
    except (FileNotFoundError, ValueError) as error:
        print(f"参考資料を読み込めません: {error}")
        return 1
    items, _ = build_topic_evidence(topic.id, pages, records, load_web_texts())
    judge = make_judge(None)
    key_items = [
        {"no": number, "cid": case["cid"], "which": "injected", "judge": case["injected_verdict"]}
        for number, case in enumerate(cases, start=1)
    ]
    rows = run_auto(topic, key_items, {case["cid"]: case for case in cases}, {item.id: item for item in items}, judge)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({"topic": topic.id, "model": judge.model, "items": rows}, ensure_ascii=False, indent=2) + "\n")
    metrics = validity_metrics(rows)
    print(
        f"topic={topic.id} cases={metrics['cases']} labeled={metrics['labeled']} valid={metrics['valid']} "
        f"invalid={metrics['invalid']} unverifiable={metrics['unverifiable']} "
        f"recall_valid={metrics['valid_detected']}/{metrics['valid']} strict={metrics['valid_strict']}/{metrics['valid']} "
        f"invalid_flagged={metrics['invalid_flagged']}"
    )
    write_validity_metrics(injvalid_metrics_path(topic.id), topic.title, judge.model, metrics, date.today())
    print(f"wrote {injvalid_metrics_path(topic.id)}")
    print(f"llm_spent_usd={judge.guard.spent():.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
