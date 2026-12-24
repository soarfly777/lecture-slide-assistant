import argparse
import json
import re
import sys
import tomllib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from pptx.enum.text import PP_ALIGN
from pptx.util import Cm, Emu

from lsa.config import load_topic
from lsa.outline import OUTPUT_DIR
from lsa.template_lib import TemplateLibrary, clone_shape, remove_shape, set_shape_text
from lsa.textfit import PT_CM, box_capacity, text_units, wrap_line_count

MAP_PATH = Path("configs") / "template_map.toml"
MAX_LINES = 2
LINE_SPACING = 1.4
INSET_Y_CM = 0.26
_PAGE = re.compile(r":p(\d+)$")


@dataclass
class BuildResult:
    slides: int
    warnings: list[str]
    roles: dict[str, int]


def load_map(path=MAP_PATH) -> dict:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def check_map(library, cfg: dict) -> list[str]:
    problems: list[str] = []
    for name in cfg["layouts"].values():
        try:
            library.layout(name)
        except KeyError as error:
            problems.append(str(error.args[0]))
    refs = [cfg["cover"]["notice"], cfg["source"]]
    if cfg.get("slide_number", {}).get("enabled", True):
        refs.append(cfg["slide_number"])
    for row in cfg["list"]["rows"]:
        refs.append({"slide": row["slide"], "shape": row["number"]})
        refs.append({"slide": row["slide"], "shape": row["text"]})
    for ref in refs:
        try:
            library.component(ref["slide"], ref["shape"])
        except KeyError as error:
            problems.append(str(error.args[0]))
    return problems


def _cm(value) -> float:
    return Emu(value).cm


def _run_size_pt(shape) -> float | None:
    for paragraph in shape.text_frame.paragraphs:
        for run in paragraph.runs:
            if run.font.size is not None:
                return run.font.size.pt
    return None


def _layout_size_pt(slide, idx: int) -> float | None:
    for placeholder in slide.slide_layout.placeholders:
        if placeholder.placeholder_format.idx == idx:
            nodes = placeholder._element.xpath(".//a:lstStyle/a:lvl1pPr/a:defRPr/@sz")
            if nodes:
                return int(nodes[0]) / 100
    if idx == 0:
        master = slide.slide_layout.slide_master
        nodes = master._element.xpath(".//p:titleStyle/a:lvl1pPr/a:defRPr/@sz")
        if nodes:
            return int(nodes[0]) / 100
    return None


def _one_line_fits(text: str, width_cm: float, font_pt: float) -> bool:
    units, _ = box_capacity(width_cm, 10.0, font_pt)
    return text_units(text) <= units


def _content_bounds(slide) -> tuple[int, int]:
    for placeholder in slide.slide_layout.placeholders:
        if placeholder.placeholder_format.idx == 0:
            return placeholder.left, placeholder.left + placeholder.width
    raise ValueError("レイアウトに題名の枠がありません")


def source_names(sources: list[dict]) -> list[str]:
    names: list[str] = []
    for entry in sources:
        if entry.get("kind") == "ref":
            name = entry.get("title") or "講義資料"
        else:
            name = urlparse(entry.get("url") or "").netloc or entry.get("title") or ""
        if name and name not in names:
            names.append(name)
    return names


def source_line(names: list[str], width_cm: float, font_pt: float, prefix: str = "出典）") -> str:
    if not names:
        return ""
    chosen: list[str] = []
    for name in names:
        candidate = prefix + "、".join([*chosen, name])
        if _one_line_fits(candidate, width_cm, font_pt):
            chosen.append(name)
        else:
            break
    if not chosen:
        chosen = [names[0]]
    while True:
        more = "ほか" if len(chosen) < len(names) else ""
        text = prefix + "、".join(chosen) + more
        if _one_line_fits(text, width_cm, font_pt) or len(chosen) <= 1:
            return text
        chosen.pop()


def _source_note(entry: dict) -> str:
    if entry.get("kind") == "ref":
        match = _PAGE.search(str(entry.get("id", "")))
        page = f" p{match.group(1)}" if match else ""
        return f"{entry.get('title') or '講義資料'}{page}"
    return f"{entry.get('title') or ''} {entry.get('url') or ''}".strip()


def build_notes(item: dict) -> str:
    parts: list[str] = []
    notes = (item.get("notes") or "").strip()
    if notes:
        parts.append(notes)
    if item.get("role") == "chapter" and item.get("blocks"):
        parts.append("この章の内容:\n" + "\n".join(f"- {block}" for block in item["blocks"]))
    sources = item.get("sources") or []
    if sources:
        parts.append("出典:\n" + "\n".join(f"- {_source_note(entry)}" for entry in sources))
    return "\n\n".join(parts)


def _set_title(slide, text: str, no: int, warnings: list[str]) -> None:
    title = slide.shapes.title
    if title is None:
        raise ValueError(f"スライド{no}: レイアウトに題名の枠がありません")
    title.text_frame.text = text
    size = _layout_size_pt(slide, title.placeholder_format.idx)
    if size is not None and not _one_line_fits(text, _cm(title.width), size):
        warnings.append(f"スライド{no}: 題名が1行に収まりません({len(text)}字)")


def _set_notes(slide, item: dict) -> None:
    notes = build_notes(item)
    if notes:
        slide.notes_slide.notes_text_frame.text = notes


def _add_list(library, slide, blocks, cfg, bounds, no, warnings) -> None:
    rows = cfg["list"]["rows"]
    left, right = bounds
    if len(blocks) > len(rows):
        warnings.append(f"スライド{no}: 項目が{len(rows)}個を超えるため、超えた分は省略しました")
    for index, block in enumerate(blocks[: len(rows)]):
        row = rows[index]
        number = clone_shape(slide, library.component(row["slide"], row["number"]))
        text = clone_shape(slide, library.component(row["slide"], row["text"]))
        gap = text.left - (number.left + number.width)
        number.left = left
        set_shape_text(number, str(index + 1))
        text.left = number.left + number.width + gap
        text.width = right - text.left
        set_shape_text(text, block)
        text.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
        size = _run_size_pt(text)
        if size is None:
            warnings.append(f"スライド{no}: 項目{index + 1}の文字サイズを読めません")
            continue
        units, _ = box_capacity(_cm(text.width), _cm(text.height), size)
        lines = wrap_line_count(block, units) if units > 0 else 99
        if lines > MAX_LINES:
            warnings.append(f"スライド{no}: 項目{index + 1}が収まりません({lines}行)")
        elif lines > 1:
            text.height = Cm(lines * size * PT_CM * LINE_SPACING + INSET_Y_CM)
            number.top = text.top + (text.height - number.height) // 2


def _add_common(library, slide, cfg, item, warnings) -> None:
    number_cfg = cfg.get("slide_number", {})
    if number_cfg.get("enabled", True):
        clone_shape(slide, library.component(number_cfg["slide"], number_cfg["shape"]))
    names = source_names(item.get("sources") or [])
    if not names:
        return
    box = clone_shape(slide, library.component(cfg["source"]["slide"], cfg["source"]["shape"]))
    width_cm = cfg["source"]["max_width_cm"]
    box.width = Cm(width_cm)
    size = _run_size_pt(box)
    line = source_line(names, width_cm, size or 10.0)
    set_shape_text(box, line)
    if size is not None and not _one_line_fits(line, width_cm, size):
        warnings.append(f"スライド{item['no']}: 出典欄が1行に収まりません")


def _build_cover(library, cfg, item, subtitle, fallback_title, warnings) -> None:
    slide = library.prs.slides.add_slide(library.layout(cfg["layouts"]["cover"]))
    for placeholder in list(slide.placeholders):
        idx = placeholder.placeholder_format.idx
        if idx in cfg["cover"]["remove_idx"]:
            remove_shape(placeholder)
        elif idx == cfg["cover"]["subtitle_idx"]:
            if subtitle:
                placeholder.text_frame.text = subtitle
            else:
                remove_shape(placeholder)
    _set_title(slide, item.get("title") or fallback_title, item["no"], warnings)
    notice = cfg["cover"]["notice"]
    clone_shape(slide, library.component(notice["slide"], notice["shape"]))
    _set_notes(slide, item)


def build_presentation(spec: dict, library, cfg: dict, subtitle: str = "", fallback_title: str = "") -> BuildResult:
    warnings: list[str] = []
    roles: Counter = Counter()
    for item in sorted(spec["slides"], key=lambda value: value["no"]):
        role = item["role"]
        roles[role] += 1
        if role == "cover":
            _build_cover(library, cfg, item, subtitle, fallback_title, warnings)
            continue
        layout_key = "chapter" if role == "chapter" else "body"
        slide = library.prs.slides.add_slide(library.layout(cfg["layouts"][layout_key]))
        _set_title(slide, item["title"], item["no"], warnings)
        if role != "chapter":
            bounds = _content_bounds(slide)
            _add_list(library, slide, item.get("blocks") or [], cfg, bounds, item["no"], warnings)
            _add_common(library, slide, cfg, item, warnings)
        _set_notes(slide, item)
    library.prs.slides.add_slide(library.layout(cfg["layouts"]["closing"]))
    roles["closing"] += 1
    library.remove_samples()
    return BuildResult(len(library.prs.slides), warnings, dict(roles))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="lsa.build_pptx")
    parser.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    parser.add_argument("--template", required=True, help="配布テンプレートの pptx のパス")
    parser.add_argument("--map", default=str(MAP_PATH), help="部品の対応表")
    parser.add_argument("--subtitle", default="", help="表紙のサブタイトル(約8字まで)")
    parser.add_argument("--out", default=None, help="出力先(既定 output/<題材ID>.pptx)")
    args = parser.parse_args(argv)
    topic = load_topic(args.topic)
    spec_path = OUTPUT_DIR / f"spec_{topic.id}.json"
    if not spec_path.exists():
        print(f"スライド仕様がありません。先に lsa write を実行してください: {spec_path}")
        return 1
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    cfg = load_map(args.map)
    library = TemplateLibrary(args.template)
    problems = check_map(library, cfg)
    if problems:
        print("対応表とテンプレートが合いません:")
        for problem in problems:
            print("  " + problem)
        return 1
    result = build_presentation(spec, library, cfg, args.subtitle, topic.title)
    out = Path(args.out) if args.out else OUTPUT_DIR / f"{topic.id}.pptx"
    out.parent.mkdir(parents=True, exist_ok=True)
    library.prs.save(str(out))
    print(f"topic={topic.id} slides={result.slides} warnings={len(result.warnings)} roles={result.roles}")
    for warning in result.warnings:
        print("  " + warning)
    print(f"wrote {out} (コミットしない)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
    