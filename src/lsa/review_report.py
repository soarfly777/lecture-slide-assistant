import argparse
import json
from datetime import date
from pathlib import Path

from lsa.config import load_topic
from lsa.evidence import load_web_texts
from lsa.factcheck import (
    ClaimVerdict,
    _cell,
    _sources_cell,
    factcheck_json_path,
    source_label,
    spec_json_path,
)
from lsa.guard import mask_copied_claims
from lsa.outline import RESULTS_DIR

NAMES = {"supported": "支持", "unsupported": "不支持", "unverifiable": "確認不能"}


def review_report_path(topic_id: str) -> Path:
    return RESULTS_DIR / topic_id / "review_report.md"


def load_verdicts(rows: list[dict]) -> list[ClaimVerdict]:
    return [ClaimVerdict(**{key: value for key, value in row.items() if key != "review"}) for row in rows]


def source_line(entry: dict, records_by_id: dict) -> str:
    if entry.get("kind") == "ref":
        return source_label(entry["id"], records_by_id)
    prefix, _, _ = entry["id"].partition("#")
    record = records_by_id.get(prefix)
    if record is None:
        return f"{entry.get('title') or ''} {entry.get('url') or entry['id']}".strip()
    title = record.title or entry.get("title") or record.url
    updated = record.modified_at or record.content_date or "不明"
    dates = f"公開 {record.published_at or '不明'}・更新 {updated}・取得 {record.retrieved_at[:10]}"
    old = "・旧版" if record.is_archived_version else ""
    return f"{record.publisher}「{title}」 {record.url}({dates}{old})"


def review_points(item) -> str:
    points = []
    if item.verdict == "unsupported":
        points.append("出典の記述と食い違う可能性があります。出典の該当箇所を開いて見比べてください")
    if item.verdict == "unverifiable":
        points.append("根拠が見つかりません。出典を探して追記するか、主張を削ってください")
    if any(reason.startswith("出典の鮮度") for reason in item.review_reasons):
        points.append("出典に公開日・更新日がない、または古いため、公式ページで最新の内容か確認してください")
    if item.downgraded and item.reason.startswith("字句が根拠にない"):
        _, _, words = item.reason.partition(": ")
        if words:
            points.append("根拠に現れない語: " + words)
    return "。".join(points)


def _slide_section(slide: dict, claims: list[ClaimVerdict], records_by_id: dict) -> list[str]:
    flagged = [item for item in claims if item.review]
    lines = [f"### スライド {slide['no']}: {_cell(slide['title'])}", ""]
    lines.append(f"- 主張 {len(claims)} 件(確認要 {len(flagged)} 件)")
    for entry in slide.get("sources") or []:
        lines.append(f"- 出典: {_cell(source_line(entry, records_by_id))}")
    if claims:
        lines += ["", "| 主張 | 判定 | 確認 | 理由 |", "|---|---|---|---|"]
        for item in claims:
            mark = "要確認" if item.review else ""
            reason = "、".join(item.review_reasons)
            lines.append(f"| {_cell(item.text)} | {NAMES[item.verdict]} | {mark} | {_cell(reason)} |")
    return lines + [""]


def build_report(
    topic_title: str,
    model: str,
    spec_slides: list[dict],
    verdicts: list[ClaimVerdict],
    records_by_id: dict,
    hidden: int,
    today: date,
) -> str:
    by_slide: dict[int, list[ClaimVerdict]] = {}
    for item in verdicts:
        by_slide.setdefault(item.slide_no, []).append(item)
    count = {name: sum(1 for item in verdicts if item.verdict == name) for name in NAMES}
    flagged = [item for item in verdicts if item.review]
    slides = sorted(spec_slides, key=lambda slide: slide["no"])
    titles = {slide["no"]: slide["title"] for slide in slides}
    lines = [
        f"# 講師向け確認レポート: {topic_title}",
        "",
        f"- 出力日: {today.isoformat()}",
        f"- 判定モデル: {model}",
        "- 本ファイルは、主張の短い文・判定・出典のみを含み、根拠の抜粋やスライド本文は含まない",
        f"- 主張 {len(verdicts)} 件: 支持 {count['supported']} / 不支持 {count['unsupported']}"
        f" / 確認不能 {count['unverifiable']}(確認要箇所 {len(flagged)} 件)",
        f"- 配布資料・出典と30字以上一致するため非掲載にした主張: {hidden} 件",
        "",
        "## 確認が必要なスライド",
        "",
        "| スライド | 題名 | 確認要 |",
        "|---|---|---|",
    ]
    for no in sorted({item.slide_no for item in flagged}):
        number = sum(1 for item in flagged if item.slide_no == no)
        lines.append(f"| {no} | {_cell(titles.get(no, ''))} | {number} 件 |")
    if not flagged:
        lines.append("| - | なし | - |")
    lines += [
        "",
        "## 確認が必要な箇所",
        "",
        "| スライド | 主張 | 判定 | 理由 | 確認のポイント | 出典 |",
        "|---|---|---|---|---|---|",
    ]
    for item in flagged:
        lines.append(
            f"| {item.slide_no} | {_cell(item.text)} | {NAMES[item.verdict]} | "
            f"{_cell('、'.join(item.review_reasons))} | {_cell(review_points(item))} | "
            f"{_sources_cell(item, records_by_id)} |"
        )
    if not flagged:
        lines.append("| - | なし | - | - | - | - |")
    lines += ["", "## スライドごとの出典と判定", ""]
    for slide in slides:
        claims = by_slide.get(slide["no"], [])
        if claims or slide.get("sources"):
            lines += _slide_section(slide, claims, records_by_id)
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    from dotenv import load_dotenv

    from lsa.refdoc import load_reference_pages
    from lsa.research import records_path
    from lsa.sources import SourceStore

    load_dotenv()
    parser = argparse.ArgumentParser(prog="lsa.review_report")
    parser.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    args = parser.parse_args(argv)
    topic = load_topic(args.topic)
    spec_path, facts_path = spec_json_path(topic.id), factcheck_json_path(topic.id)
    for path in (spec_path, facts_path):
        if not path.exists():
            print(f"ファイルがありません。先に lsa write と lsa.factcheck を実行してください: {path}")
            return 1
    spec_slides = json.loads(spec_path.read_text(encoding="utf-8"))["slides"]
    data = json.loads(facts_path.read_text(encoding="utf-8"))
    records = list(SourceStore(records_path(topic.id)).load().values())
    try:
        pages = load_reference_pages(topic.reference_files)
    except (FileNotFoundError, ValueError) as error:
        print(f"参考資料を読み込めません: {error}")
        return 1
    source_texts = [page.text for page in pages] + list(load_web_texts().values())
    masked, hidden = mask_copied_claims(load_verdicts(data["claims"]), source_texts)
    records_by_id = {record.id: record for record in records}
    text = build_report(topic.title, str(data.get("model", "")), spec_slides, masked, records_by_id, hidden, date.today())
    target = review_report_path(topic.id)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    flagged = sum(1 for item in masked if item.review)
    print(f"topic={topic.id} claims={len(masked)} review={flagged} hidden={hidden}")
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
