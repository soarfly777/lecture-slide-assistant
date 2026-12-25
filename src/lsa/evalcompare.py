import argparse
import json
from datetime import date
from pathlib import Path

from lsa.agreement import SECOND_MODEL
from lsa.config import load_topic
from lsa.evalset import evalset_json_path, pseudo_spec
from lsa.factcheck import JUDGE_MODEL, make_judge, run_factcheck
from lsa.outline import RESULTS_DIR


def detection_metrics(injected: list[str], controls: list[str], kinds: list[str]) -> dict:
    by_kind = {}
    for kind in sorted(set(kinds)):
        verdicts = [v for v, k in zip(injected, kinds) if k == kind]
        by_kind[kind] = (sum(1 for v in verdicts if v != "supported"), len(verdicts))
    return {
        "cases": len(injected),
        "detected": sum(1 for v in injected if v != "supported"),
        "detected_strict": sum(1 for v in injected if v == "unsupported"),
        "false_alarm": sum(1 for v in controls if v != "supported"),
        "false_alarm_strict": sum(1 for v in controls if v == "unsupported"),
        "by_kind": by_kind,
    }


def compare_detection(reference: list[str], other: list[str]) -> dict:
    return {
        "missed_by_other": sum(1 for a, b in zip(reference, other) if a != "supported" and b == "supported"),
        "extra_by_other": sum(1 for a, b in zip(reference, other) if a == "supported" and b != "supported"),
    }


def _ratio(count: int, total: int) -> str:
    return "0/0" if total == 0 else f"{count}/{total} ({count / total * 100:.1f}%)"


def evalcompare_metrics_path(topic_id: str) -> Path:
    return RESULTS_DIR / topic_id / "evalset_lite_metrics.md"


def write_evalcompare_metrics(path, topic_title: str, models: tuple[str, str], reference: dict, other: dict, diff: dict, calls: int, today: date) -> None:
    lines = [
        f"# 誤り検出の比較(2モデル): {topic_title}",
        "",
        f"- 出力日: {today.isoformat()}",
        "- 同じ誤り注入の事例(output/evalset_<題材ID>.json)を、2つのモデルで判定。本ファイルは件数のみを含む",
        f"- 事例数: {reference['cases']} 組 / 再判定のLLM呼び出し回数: {calls}",
        "",
        "| モデル | 再現率 | 不支持のみの再現率 | 誤検出率 | 不支持のみの誤検出率 |",
        "|---|---|---|---|---|",
    ]
    for name, item in ((models[0], reference), (models[1], other)):
        total = item["cases"]
        lines.append(
            f"| {name} | {_ratio(item['detected'], total)} | {_ratio(item['detected_strict'], total)} "
            f"| {_ratio(item['false_alarm'], total)} | {_ratio(item['false_alarm_strict'], total)} |"
        )
    lines += [
        "",
        f"- {models[0]} は検出したが、{models[1]} は見逃した誤り: {diff['missed_by_other']} 件",
        f"- {models[1]} だけが検出した誤り: {diff['extra_by_other']} 件",
    ]
    for kind in sorted(reference["by_kind"]):
        found, total = reference["by_kind"][kind]
        other_found, _ = other["by_kind"][kind]
        lines.append(f"- 種類別の再現率 {kind}: {models[0]} {found}/{total}・{models[1]} {other_found}/{total}")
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
    parser = argparse.ArgumentParser(prog="lsa.evalcompare")
    parser.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    parser.add_argument("--model", default=SECOND_MODEL, help="比べるモデル")
    args = parser.parse_args(argv)
    topic = load_topic(args.topic)
    source = evalset_json_path(topic.id)
    if not source.exists():
        print(f"評価セットの結果がありません。先に python -m lsa.evalset を実行してください: {source}")
        return 1
    cases = json.loads(source.read_text(encoding="utf-8"))["cases"]
    records = list(SourceStore(records_path(topic.id)).load().values())
    try:
        pages = load_reference_pages(topic.reference_files)
    except (FileNotFoundError, ValueError) as error:
        print(f"参考資料を読み込めません: {error}")
        return 1
    injected_claims = [{"text": c["injected"], "kind": c["kind"], "evidence_ids": c["evidence_ids"]} for c in cases]
    control_claims = [{"text": c["text"], "kind": c["kind"], "evidence_ids": c["evidence_ids"]} for c in cases]
    judge = make_judge(args.model)
    injected = run_factcheck(topic, pseudo_spec(injected_claims), pages, records, judge, cache_tag="eval-lite-injected")
    controls = run_factcheck(topic, pseudo_spec(control_claims), pages, records, judge, cache_tag="eval-lite-control")
    if len(injected.verdicts) != len(cases) or len(controls.verdicts) != len(cases):
        print("判定の件数が事例数と合いません。")
        return 1
    kinds = [c["kind"] for c in cases]
    reference_inj = [c["injected_verdict"] for c in cases]
    reference_ctl = [c["control_verdict"] for c in cases]
    other_inj = [v.verdict for v in injected.verdicts]
    other_ctl = [v.verdict for v in controls.verdicts]
    reference = detection_metrics(reference_inj, reference_ctl, kinds)
    other = detection_metrics(other_inj, other_ctl, kinds)
    diff = compare_detection(reference_inj, other_inj)
    calls = injected.calls + controls.calls
    models = (JUDGE_MODEL, judge.model)
    print(
        f"topic={topic.id} cases={reference['cases']} recall={reference['detected']}/{other['detected']} "
        f"fpr={reference['false_alarm']}/{other['false_alarm']} missed_by_other={diff['missed_by_other']} "
        f"extra_by_other={diff['extra_by_other']} calls={calls}"
    )
    write_evalcompare_metrics(evalcompare_metrics_path(topic.id), topic.title, models, reference, other, diff, calls, date.today())
    print(f"wrote {evalcompare_metrics_path(topic.id)}")
    print(f"llm_spent_usd={judge.guard.spent():.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
