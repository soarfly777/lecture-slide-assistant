from collections import Counter
from datetime import date
from pathlib import Path

from lsa.config import TopicConfig
from lsa.sources import SourceRecord, freshness_date, freshness_label, parse_date

ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = ROOT / "docs" / "results"
MAX_AGE_DAYS = 365


def _cell(value: str | None) -> str:
    return (value or "-").replace("|", "\\|").replace("\n", " ")


def _day(value: str | None) -> str:
    return value[:10].replace("/", "-") if value else "-"

def _notes(record: SourceRecord, label: str, today: date) -> str:
    notes: list[str] = []
    if label == "unknown":
        notes.append("日付不明のため講師が確認")
    if label == "stale":
        notes.append("1年以上前の情報")
    if label == "ok":
        published = parse_date(record.published_at or record.content_date)
        if published and (today - published).days > MAX_AGE_DAYS:
            notes.append("公開は1年以上前(更新日メタで ok と判定。講師が確認)")
    if record.published_at and len(record.published_at) == 7:
        notes.append("公開日は年月のみ(arXiv IDから推定)")
    notes.extend(record.injection_flags)
    return "、".join(notes) if notes else "-"


def render_sources_markdown(topic: TopicConfig, records: list[SourceRecord], today: date) -> str:
    items = sorted(records, key=lambda r: r.url)
    labels = {r.id: freshness_label(r, today) for r in items}
    counts = Counter(labels.values())
    total = len(items)
    primary = sum(1 for r in items if r.source_type == "primary")
    ratio = f"{primary}/{total} ({primary * 100 // total}%)" if total else "0/0"
    flagged = sum(1 for r in items if r.injection_flags)
    lines = [
        f"# 出典一覧: {topic.title}",
        "",
        f"- 出力日: {today.isoformat()}",
        "- 本ファイルは出典のメタデータと言い換えた要点のみを含み、情報源の本文は含まない",
        "- 鮮度の判定: 公開日・内容の日付・更新日(metaのみ)のうち最も新しい日から365日以内なら ok、超えれば stale、日付がなければ unknown",
        "",
        "## 集計",
        "",
        f"- 出典数: {total}",
        f"- 一次情報の割合: {ratio}",
        f"- 鮮度: ok {counts['ok']} / stale {counts['stale']} / unknown {counts['unknown']} / archived_version {counts['archived_version']}",
        f"- 指示らしい文面を検出した出典: {flagged}",
        "",
        "## 一覧",
        "",
        "| ID | タイトル | URL | 種別 | 鮮度 | 公開日 | 更新日 | 判定の基準日 | 取得日時(UTC) | 関連度 | 注意 |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for record in items:
        label = labels[record.id]
        relevance = "-" if record.relevance is None else str(record.relevance)
        published = record.published_at or record.content_date
        modified = record.modified_at if record.modified_source == "meta" else None
        basis = freshness_date(record)
        cells = [
            record.id,
            _cell(record.title),
            _cell(record.url),
            record.source_type,
            label,
            _day(published),
            _day(modified),
            basis.isoformat() if basis else "-",
            record.retrieved_at,
            relevance,
            _cell(_notes(record, label, today)),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "## 要点(言い換え)"]
    for record in items:
        lines += ["", f"### {record.id} {_cell(record.title)}", ""]
        lines += [f"- {point}" for point in record.key_points]
    return "\n".join(lines) + "\n"


def write_sources_report(
    topic: TopicConfig,
    records: list[SourceRecord],
    today: date,
    out_dir: Path = RESULTS_DIR,
) -> Path:
    path = Path(out_dir) / topic.id / "sources.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_sources_markdown(topic, records, today), encoding="utf-8")
    return path
    