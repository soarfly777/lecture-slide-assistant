import argparse
import json
from datetime import date
from pathlib import Path

from lsa.config import load_topic
from lsa.evalcompare import _ratio, detection_metrics
from lsa.evalset import build_cases, evalset_json_path, pseudo_spec, select_controls
from lsa.evidence import build_topic_evidence, load_web_texts
from lsa.factcheck import factcheck_json_path, make_judge, run_factcheck
from lsa.outline import OUTPUT_DIR, RESULTS_DIR


class TaggedGen:
    def __init__(self, gen, tag: str):
        self.gen = gen
        self.tag = tag

    def generate(self, prompt, **kwargs):
        kwargs["cache_tag"] = f"{self.tag}-{kwargs.get('cache_tag', '')}"
        return self.gen.generate(prompt, **kwargs)


def select_new_controls(rows: list[dict], existing_cids: set[str]) -> list[dict]:
    return [row for row in select_controls(rows, 0) if row["cid"] not in existing_cids]


def extended_json_path(topic_id: str) -> Path:
    return OUTPUT_DIR / f"evalset_extended_{topic_id}.json"


def extended_metrics_path(topic_id: str) -> Path:
    return RESULTS_DIR / topic_id / "evalset_extended_metrics.md"


def write_extended_metrics(path, topic_title: str, counts: dict, groups: list[tuple[str, dict]], calls: int, today: date) -> None:
    lines = [
        f"# 誤り注入の評価の拡張: {topic_title}",
        "",
        f"- 出力日: {today.isoformat()}",
        "- 書き換えを得られなかった主張と、選ばれなかった主張を、1件ずつ書き換え直した(再試行)。本ファイルは件数のみを含む",
        f"- 既存の事例: {counts['existing']} 組 / 再試行で追加できた事例: {counts['added']} 組 / 依然として得られない主張: {counts['skipped']} 件",
        f"- 追加分の検出のうち、字句チェックによる下げ: {counts['downgraded']} 件",
        f"- LLMの呼び出し回数(書き換え+判定): {calls}",
        "",
        "| 事例 | 組数 | 再現率 | 不支持のみの再現率 | 誤検出率 | 不支持のみの誤検出率 |",
        "|---|---|---|---|---|---|",
    ]
    for name, item in groups:
        total = item["cases"]
        lines.append(
            f"| {name} | {total} | {_ratio(item['detected'], total)} | {_ratio(item['detected_strict'], total)} "
            f"| {_ratio(item['false_alarm'], total)} | {_ratio(item['false_alarm_strict'], total)} |"
        )
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")


def main(argv=None) -> int:
    from dotenv import load_dotenv

    from lsa.llm import LLMClient
    from lsa.refdoc import load_reference_pages
    from lsa.research import records_path
    from lsa.sources import SourceStore

    load_dotenv()
    parser = argparse.ArgumentParser(prog="lsa.evalextend")
    parser.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    args = parser.parse_args(argv)
    topic = load_topic(args.topic)
    source, facts = evalset_json_path(topic.id), factcheck_json_path(topic.id)
    for path in (source, facts):
        if not path.exists():
            print(f"ファイルがありません。先に lsa.factcheck と lsa.evalset を実行してください: {path}")
            return 1
    existing = json.loads(source.read_text(encoding="utf-8"))["cases"]
    rows = json.loads(facts.read_text(encoding="utf-8"))["claims"]
    records = list(SourceStore(records_path(topic.id)).load().values())
    try:
        pages = load_reference_pages(topic.reference_files)
    except (FileNotFoundError, ValueError) as error:
        print(f"参考資料を読み込めません: {error}")
        return 1
    web_texts = load_web_texts()
    items, _ = build_topic_evidence(topic.id, pages, records, web_texts)
    items_by_id = {item.id: item for item in items}
    gen = LLMClient.from_env()
    judge = make_judge(None)
    added: list[dict] = []
    skipped = calls = 0
    for claim in select_new_controls(rows, {case["cid"] for case in existing}):
        cases, miss, used = build_cases(topic, [claim], items_by_id, TaggedGen(gen, f"retry-{claim['cid']}"))
        added += cases
        skipped += miss
        calls += used
    added.sort(key=lambda case: (case["slide_no"], case["claim_no"]))
    new_rows: list[dict] = []
    downgraded = 0
    if added:
        injected_claims = [{"text": c["injected"], "kind": c["kind"], "evidence_ids": c["evidence_ids"]} for c in added]
        control_claims = [{"text": c["text"], "kind": c["kind"], "evidence_ids": c["evidence_ids"]} for c in added]
        injected = run_factcheck(topic, pseudo_spec(injected_claims), pages, records, judge, web_texts=web_texts, cache_tag="eval-ext-injected")
        controls = run_factcheck(topic, pseudo_spec(control_claims), pages, records, judge, web_texts=web_texts, cache_tag="eval-ext-control")
        calls += injected.calls + controls.calls
        for case, inj, ctl in zip(added, injected.verdicts, controls.verdicts):
            new_rows.append({**case, "injected_verdict": inj.verdict, "control_verdict": ctl.verdict})
            if inj.downgraded and inj.verdict != "supported":
                downgraded += 1

    def metrics(group: list[dict]) -> dict:
        return detection_metrics(
            [c["injected_verdict"] for c in group], [c["control_verdict"] for c in group], [c["kind"] for c in group]
        )

    everything = existing + new_rows
    counts = {"existing": len(existing), "added": len(new_rows), "skipped": skipped, "downgraded": downgraded}
    groups = [("既存", metrics(existing)), ("追加", metrics(new_rows)), ("合計", metrics(everything))]
    total = groups[2][1]
    print(
        f"topic={topic.id} existing={len(existing)} added={len(new_rows)} skipped={skipped} "
        f"recall={total['detected']}/{total['cases']} strict={total['detected_strict']}/{total['cases']} "
        f"fpr={total['false_alarm']}/{total['cases']} calls={calls}"
    )
    json_path = extended_json_path(topic.id)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    with open(json_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({"topic": topic.id, "cases": everything}, ensure_ascii=False, indent=2) + "\n")
    write_extended_metrics(extended_metrics_path(topic.id), topic.title, counts, groups, calls, date.today())
    print(f"wrote {json_path} (コミットしない)")
    print(f"wrote {extended_metrics_path(topic.id)}")
    print(f"llm_spent_usd={judge.guard.spent():.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
    