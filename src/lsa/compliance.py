import argparse
from collections import Counter
from datetime import date
from pathlib import Path

from pptx import Presentation
from pptx.enum.dml import MSO_COLOR_TYPE, MSO_FILL
from pptx.enum.shapes import MSO_SHAPE_TYPE

from lsa.config import load_topic
from lsa.outline import OUTPUT_DIR, RESULTS_DIR

ATTRIBUTES = {"font": "フォント", "size": "文字サイズ", "text_color": "文字色", "fill": "塗りの色"}


def _color(color):
    if color is None or color.type is None:
        return None
    if color.type == MSO_COLOR_TYPE.RGB:
        return f"rgb:{color.rgb}"
    if color.type == MSO_COLOR_TYPE.SCHEME:
        return f"theme:{color.theme_color}"
    return None


def _is_group(shape) -> bool:
    try:
        return shape.shape_type == MSO_SHAPE_TYPE.GROUP
    except NotImplementedError:
        return False


def _walk(shapes):
    for shape in shapes:
        if _is_group(shape):
            yield from _walk(shape.shapes)
        else:
            yield shape


def _fill_value(owner):
    try:
        fill = owner.fill
        if fill.type == MSO_FILL.SOLID:
            return _color(fill.fore_color)
    except (AttributeError, TypeError):
        return None
    return None


def _frames(shape):
    if shape.has_text_frame:
        yield shape.text_frame, None
    if shape.has_table:
        for row in shape.table.rows:
            for cell in row.cells:
                yield cell.text_frame, cell


def observations(prs) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for slide in prs.slides:
        for shape in _walk(slide.shapes):
            if not shape.has_table:
                value = _fill_value(shape)
                if value:
                    found.append(("fill", value))
            for frame, cell in _frames(shape):
                cell_fill = _fill_value(cell) if cell is not None else None
                if cell_fill:
                    found.append(("fill", cell_fill))
                for paragraph in frame.paragraphs:
                    for run in paragraph.runs:
                        if run.font.name:
                            found.append(("font", run.font.name))
                        if run.font.size is not None:
                            found.append(("size", f"{run.font.size.pt:g}"))
                        color = _color(run.font.color)
                        if color:
                            found.append(("text_color", color))
    return found


def compute_compliance(template_obs, generated_obs) -> dict:
    result = {}
    for key in ATTRIBUTES:
        allowed = {value for name, value in template_obs if name == key}
        values = [value for name, value in generated_obs if name == key]
        outside = Counter(value for value in values if value not in allowed)
        result[key] = {"total": len(values), "matched": len(values) - sum(outside.values()), "outside": dict(outside)}
    return result


def layout_match(template, generated) -> tuple[int, int]:
    names = {layout.name for layout in template.slide_layouts}
    used = [slide.slide_layout.name for slide in generated.slides]
    return sum(1 for name in used if name in names), len(used)


def slide_stats(prs) -> list[int]:
    counts = []
    for slide in prs.slides:
        total = 0
        for shape in _walk(slide.shapes):
            for frame, _ in _frames(shape):
                total += len(frame.text)
        counts.append(total)
    return counts


def _ratio(count: int, total: int) -> str:
    return "0/0" if total == 0 else f"{count}/{total} ({count / total * 100:.1f}%)"


def pptx_metrics_path(topic_id: str) -> Path:
    return RESULTS_DIR / topic_id / "pptx_metrics.md"


def write_pptx_metrics(path, topic_title: str, chars: list[int], layouts: tuple[int, int], compliance: dict, today: date) -> None:
    average = sum(chars) / len(chars) if chars else 0.0
    lines = [
        f"# pptx の指標: {topic_title}",
        "",
        f"- 出力日: {today.isoformat()}",
        "- 本ファイルは件数・割合のみを含む",
        f"- スライド枚数: {len(chars)}(目標 30±3)",
        f"- 1枚あたり文字数(図形の文字の合計): 平均 {average:.1f} / 最大 {max(chars) if chars else 0}",
        f"- レイアウトがテンプレートのもの: {_ratio(layouts[0], layouts[1])}",
    ]
    for key, label in ATTRIBUTES.items():
        item = compliance[key]
        lines.append(f"- {label}がテンプレートの値の集合に含まれる: {_ratio(item['matched'], item['total'])}")
        if item["outside"]:
            top = sorted(item["outside"].items(), key=lambda pair: -pair[1])[:5]
            lines.append("  - 集合にない値: " + "、".join(f"{value}×{count}" for value, count in top))
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="lsa.compliance")
    parser.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    parser.add_argument("--template", required=True, help="配布テンプレートの pptx のパス")
    parser.add_argument("--pptx", default=None, help="生成した pptx(既定 output/<題材ID>.pptx)")
    args = parser.parse_args(argv)
    topic = load_topic(args.topic)
    pptx_path = Path(args.pptx) if args.pptx else OUTPUT_DIR / f"{topic.id}.pptx"
    if not pptx_path.exists():
        print(f"pptx がありません。先に lsa.build_pptx を実行してください: {pptx_path}")
        return 1
    template = Presentation(args.template)
    generated = Presentation(str(pptx_path))
    compliance = compute_compliance(observations(template), observations(generated))
    layouts = layout_match(template, generated)
    chars = slide_stats(generated)
    write_pptx_metrics(pptx_metrics_path(topic.id), topic.title, chars, layouts, compliance, date.today())
    rates = " ".join(f"{key}={item['matched']}/{item['total']}" for key, item in compliance.items())
    average = sum(chars) / len(chars) if chars else 0.0
    print(f"topic={topic.id} slides={len(chars)} chars_avg={average:.1f} chars_max={max(chars) if chars else 0} layout={layouts[0]}/{layouts[1]} {rates}")
    print(f"wrote {pptx_metrics_path(topic.id)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
