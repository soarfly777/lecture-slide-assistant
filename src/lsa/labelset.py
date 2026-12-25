import argparse
import csv
import io
import json
import random
from datetime import date
from pathlib import Path

from lsa.config import load_topic
from lsa.evalextend import extended_json_path
from lsa.evidence import build_topic_evidence, load_web_texts
from lsa.outline import OUTPUT_DIR, RESULTS_DIR

LABELS = {
    "支持": "supported",
    "不支持": "unsupported",
    "確認不能": "unverifiable",
    "○": "supported",
    "×": "unsupported",
    "△": "unverifiable",
}
NAMES = {"supported": "支持", "unsupported": "不支持", "unverifiable": "確認不能"}
EXCERPT = 400
FIELDS = ["no", "slide_no", "kind", "claim", "evidence", "label"]


def labelset_csv_path(topic_id: str) -> Path:
    return OUTPUT_DIR / f"labelset_{topic_id}.csv"


def labelset_key_path(topic_id: str) -> Path:
    return OUTPUT_DIR / f"labelset_key_{topic_id}.json"


def labelset_metrics_path(topic_id: str) -> Path:
    return RESULTS_DIR / topic_id / "labelset_metrics.md"


def parse_label(value) -> str | None:
    return LABELS.get(str(value or "").strip())


def pick_cases(cases: list[dict], n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    chosen = rng.sample(range(len(cases)), min(n, len(cases)))
    picks = []
    for index in sorted(chosen):
        case = cases[index]
        injected = rng.random() < 0.5
        picks.append(
            {
                "cid": case["cid"],
                "which": "injected" if injected else "original",
                "text": case["injected"] if injected else case["text"],
                "judge": case["injected_verdict"] if injected else case["control_verdict"],
                "kind": case["kind"],
                "slide_no": case["slide_no"],
                "evidence_ids": case["evidence_ids"],
            }
        )
    rng.shuffle(picks)
    return picks


def evidence_cell(evidence_ids: list[str], items_by_id: dict) -> str:
    parts = []
    for value in evidence_ids:
        item = items_by_id.get(value)
        if item is not None:
            parts.append(f"[{value}] " + " ".join(item.text[:EXCERPT].split()))
    return " / ".join(parts) or "なし"


def write_label_files(csv_path, key_path, topic_id: str, picks: list[dict], items_by_id: dict) -> None:
    Path(csv_path).parent.mkdir(parents=True, exist_ok=True)
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for number, pick in enumerate(picks, start=1):
            writer.writerow(
                {
                    "no": number,
                    "slide_no": pick["slide_no"],
                    "kind": pick["kind"],
                    "claim": pick["text"],
                    "evidence": evidence_cell(pick["evidence_ids"], items_by_id),
                    "label": "",
                }
            )
    items = [
        {"no": number, "cid": pick["cid"], "which": pick["which"], "judge": pick["judge"]}
        for number, pick in enumerate(picks, start=1)
    ]
    with open(key_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({"topic": topic_id, "items": items}, ensure_ascii=False, indent=2) + "\n")


def read_label_rows(path) -> list[dict]:
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp932")
    return list(csv.DictReader(io.StringIO(text)))


def score_labels(pairs: list[tuple[str, str, str]]) -> dict:
    total = len(pairs)
    classes = ("supported", "unsupported", "unverifiable")
    agree3 = sum(1 for _, human, judge in pairs if human == judge)
    agree2 = sum(1 for _, human, judge in pairs if (human == "supported") == (judge == "supported"))
    bad = [judge for _, human, judge in pairs if human != "supported"]
    good = [judge for _, human, judge in pairs if human == "supported"]
    expected = 0.0
    if total:
        expected = sum(
            sum(1 for _, human, _ in pairs if human == name) * sum(1 for _, _, judge in pairs if judge == name)
            for name in classes
        ) / (total * total)
    kappa = None if total == 0 or expected >= 1 else (agree3 / total - expected) / (1 - expected)
    by_which: dict[str, dict[str, int]] = {}
    for which, human, _ in pairs:
        counts = by_which.setdefault(which, {})
        counts[human] = counts.get(human, 0) + 1
    return {
        "cases": total,
        "agree3": agree3,
        "agree2": agree2,
        "human_bad": len(bad),
        "detected": sum(1 for judge in bad if judge != "supported"),
        "human_ok": len(good),
        "false_alarm": sum(1 for judge in good if judge != "supported"),
        "kappa": kappa,
        "by_which": by_which,
    }


def _ratio(count: int, total: int) -> str:
    return "0/0" if total == 0 else f"{count}/{total} ({count / total * 100:.1f}%)"


def write_label_metrics(path, topic_title: str, metrics: dict, unlabeled: int, today: date) -> None:
    kappa = "算出不能" if metrics["kappa"] is None else f"{metrics['kappa']:.2f}"
    lines = [
        f"# 自分で正誤を付けた評価セット: {topic_title}",
        "",
        f"- 出力日: {today.isoformat()}",
        "- 元の主張と誤りを入れた主張を、どちらか分からない状態で混ぜ、人が根拠を見て正誤を付けた(盲検)。本ファイルは件数のみを含む",
        f"- ラベルを付けた件数: {metrics['cases']} 件(未記入 {unlabeled} 件)",
        f"- 判定モデルとの一致(3段階): {_ratio(metrics['agree3'], metrics['cases'])}",
        f"- 判定モデルとの一致(支持かそれ以外か): {_ratio(metrics['agree2'], metrics['cases'])}",
        f"- コーエンのカッパ(3段階): {kappa}",
        f"- 人が「支持以外」とした主張を判定モデルが見つけた割合: {_ratio(metrics['detected'], metrics['human_bad'])}",
        f"- 人が「支持」とした主張を判定モデルが支持以外とした割合(誤検出): {_ratio(metrics['false_alarm'], metrics['human_ok'])}",
    ]
    for which, label in (("original", "元の主張"), ("injected", "誤りを入れた主張")):
        counts = metrics["by_which"].get(which, {})
        text = "・".join(f"{NAMES[name]} {counts.get(name, 0)}" for name in NAMES)
        lines.append(f"- {label}に対する人のラベル: {text}")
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
    parser = argparse.ArgumentParser(prog="lsa.labelset")
    parser.add_argument("mode", choices=["make", "score"])
    parser.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    parser.add_argument("--n", type=int, default=20, help="選ぶ事例の数")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--force", action="store_true", help="既存のCSVを上書きする(記入済みのラベルが消える)")
    args = parser.parse_args(argv)
    topic = load_topic(args.topic)
    csv_path, key_path = labelset_csv_path(topic.id), labelset_key_path(topic.id)
    if args.mode == "make":
        source = extended_json_path(topic.id)
        if not source.exists():
            print(f"先に python -m lsa.evalextend を実行してください: {source}")
            return 1
        if csv_path.exists() and not args.force:
            print(f"既にあります(記入済みのラベルを守るため上書きしません): {csv_path}")
            return 1
        cases = json.loads(source.read_text(encoding="utf-8"))["cases"]
        records = list(SourceStore(records_path(topic.id)).load().values())
        try:
            pages = load_reference_pages(topic.reference_files)
        except (FileNotFoundError, ValueError) as error:
            print(f"参考資料を読み込めません: {error}")
            return 1
        items, _ = build_topic_evidence(topic.id, pages, records, load_web_texts())
        picks = pick_cases(cases, args.n, args.seed)
        write_label_files(csv_path, key_path, topic.id, picks, {item.id: item for item in items})
        print(f"topic={topic.id} items={len(picks)}")
        print(f"wrote {csv_path} (コミットしない・貼らない)")
        print(f"wrote {key_path} (答え合わせ用。見ない・コミットしない)")
        return 0
    for path in (csv_path, key_path):
        if not path.exists():
            print(f"ファイルがありません: {path}")
            return 1
    labels = {}
    for row in read_label_rows(csv_path):
        labels[int(row["no"])] = parse_label(row.get("label"))
    key = json.loads(key_path.read_text(encoding="utf-8"))["items"]
    pairs = [(item["which"], labels[item["no"]], item["judge"]) for item in key if labels.get(item["no"])]
    unlabeled = len(key) - len(pairs)
    if not pairs:
        print("ラベルが1件も記入されていません。")
        return 1
    metrics = score_labels(pairs)
    kappa = "n/a" if metrics["kappa"] is None else f"{metrics['kappa']:.2f}"
    print(
        f"topic={topic.id} labeled={metrics['cases']} unlabeled={unlabeled} agree3={metrics['agree3']} "
        f"agree2={metrics['agree2']} kappa={kappa} detected={metrics['detected']}/{metrics['human_bad']} "
        f"false_alarm={metrics['false_alarm']}/{metrics['human_ok']}"
    )
    write_label_metrics(labelset_metrics_path(topic.id), topic.title, metrics, unlabeled, date.today())
    print(f"wrote {labelset_metrics_path(topic.id)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
