import argparse
import re
import sys
import zipfile
from pathlib import Path

from pptx import Presentation
from pptx.enum.dml import MSO_COLOR_TYPE
from pptx.util import Emu

_SCHEME = ("dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink")
_COLOR_RE = re.compile(
    r'<a:(\w+)>\s*<a:(?:srgbClr val|sysClr val="[^"]*" lastClr)="([0-9A-Fa-f]{6})"'
)


def cm(value) -> str:
    return "-" if value is None else f"{Emu(value).cm:.1f}"


def enum_name(value) -> str:
    head, _, _ = str(value).partition(" ")
    return head


def color_text(color) -> str:
    try:
        kind = color.type
        if kind is None:
            return "継承"
        if kind == MSO_COLOR_TYPE.RGB:
            return str(color.rgb)
        if kind == MSO_COLOR_TYPE.SCHEME:
            return "theme:" + enum_name(color.theme_color)
    except (AttributeError, TypeError, ValueError):
        return "?"
    return enum_name(kind)


def fill_text(shape) -> str:
    try:
        fill = shape.fill
        kind = fill.type
        if kind is None:
            return "継承"
        if enum_name(kind) == "SOLID":
            return "SOLID " + color_text(fill.fore_color)
        return enum_name(kind)
    except (AttributeError, NotImplementedError, TypeError, ValueError):
        return "-"


def run_font(shape) -> str:
    if not shape.has_text_frame:
        return ""
    for paragraph in shape.text_frame.paragraphs:
        for run in paragraph.runs:
            font = run.font
            size = f"{font.size.pt:.0f}pt" if font.size is not None else "継承"
            return (
                f"font={font.name or '継承'} {size} bold={font.bold} "
                f"color={color_text(font.color)} align={enum_name(paragraph.alignment)}"
            )
    return ""


def list_style_font(shape) -> str:
    try:
        nodes = shape._element.xpath(".//a:lstStyle/a:lvl1pPr/a:defRPr")
    except (AttributeError, KeyError):
        return ""
    if not nodes:
        return ""
    size = nodes[0].get("sz")
    return f"既定{int(size) / 100:.0f}pt" if size else ""


def describe_shape(shape, detail: bool = False) -> str:
    try:
        kind = enum_name(shape.shape_type)
    except NotImplementedError:
        kind = "UNKNOWN"
    if shape.is_placeholder:
        fmt = shape.placeholder_format
        kind += f" ph(idx={fmt.idx}, type={enum_name(fmt.type)})"
    parts = [
        f"{shape.name} | {kind}",
        f"x={cm(shape.left)} y={cm(shape.top)} w={cm(shape.width)} h={cm(shape.height)}",
    ]
    if shape.has_text_frame:
        parts.append(f"文字数={len(shape.text_frame.text)}")
    if getattr(shape, "has_table", False) and shape.has_table:
        parts.append(f"表={len(shape.table.rows)}x{len(shape.table.columns)}")
    if shape.shape_type is not None and enum_name(shape.shape_type) == "GROUP":
        parts.append(f"子={len(shape.shapes)}")
    if detail:
        extras = []
        try:
            extras.append("図形=" + enum_name(shape.auto_shape_type))
        except (AttributeError, ValueError, NotImplementedError):
            pass
        extras.append("塗り=" + fill_text(shape))
        extras.append(run_font(shape))
        extras.append(list_style_font(shape))
        if shape.has_text_frame:
            frame = shape.text_frame
            extras.append(
                f"wrap={frame.word_wrap} auto={enum_name(frame.auto_size)} "
                f"anchor={enum_name(frame.vertical_anchor)}"
            )
        parts += [item for item in extras if item]
    return " | ".join(parts)


def theme_lines(path: Path) -> list[str]:
    lines: list[str] = []
    with zipfile.ZipFile(path) as archive:
        names = sorted(
            name
            for name in archive.namelist()
            if name.startswith("ppt/theme/theme") and name.endswith(".xml")
        )
        for name in names:
            xml = archive.read(name).decode("utf-8", errors="replace")
            for label, tag in (("major", "majorFont"), ("minor", "minorFont")):
                block = re.search(rf"<a:{tag}>(.*?)</a:{tag}>", xml, re.S)
                if block is None:
                    continue
                latin = re.search(r'<a:latin typeface="([^"]*)"', block.group(1))
                east = re.search(r'<a:ea typeface="([^"]*)"', block.group(1))
                lines.append(
                    f"theme {name}: {label} latin={latin.group(1) if latin else '-'} "
                    f"ea={east.group(1) if east else '-'}"
                )
            colors = [f"{key}={value}" for key, value in _COLOR_RE.findall(xml) if key in _SCHEME]
            lines.append(f"theme {name}: colors " + " ".join(colors))
    return lines


def notes_length(slide) -> int:
    if not slide.has_notes_slide:
        return 0
    frame = slide.notes_slide.notes_text_frame
    return len(frame.text) if frame is not None else 0


def describe_template(path, detail: bool = False, slides: list[int] | None = None) -> list[str]:
    target = Path(path)
    prs = Presentation(str(target))
    lines = [f"slide_size={cm(prs.slide_width)}x{cm(prs.slide_height)}cm slides={len(prs.slides)}"]
    lines += theme_lines(target)
    for m_index, master in enumerate(prs.slide_masters):
        lines.append(f"## master {m_index}: layouts={len(master.slide_layouts)}")
        for shape in master.shapes:
            lines.append("  [master] " + describe_shape(shape, detail))
        for l_index, layout in enumerate(master.slide_layouts):
            lines.append(f"### layout {m_index}-{l_index}: {layout.name}")
            for shape in layout.shapes:
                lines.append("  " + describe_shape(shape, detail))
    for number, slide in enumerate(prs.slides, start=1):
        if slides is not None and number not in slides:
            continue
        lines.append(
            f"## slide {number}: layout={slide.slide_layout.name} notes文字数={notes_length(slide)}"
        )
        for shape in slide.shapes:
            lines.append("  " + describe_shape(shape, detail))
    return lines


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="lsa.inspect_template")
    parser.add_argument("--template", required=True, help="テンプレートの pptx のパス")
    parser.add_argument("--out", default=None, help="結果を書き出すファイル(output/ 以下を推奨)")
    parser.add_argument("--detail", action="store_true", help="図形の種類・塗り・フォントなどを出す")
    parser.add_argument("--slides", default=None, help="出力するスライド番号(例: 1,2,4)")
    args = parser.parse_args(argv)
    path = Path(args.template)
    if not path.exists():
        print(f"ファイルがありません: {path}")
        return 1
    chosen = None
    if args.slides:
        chosen = [int(value) for value in args.slides.split(",") if value.strip()]
    text = "\n".join(describe_template(path, args.detail, chosen)) + "\n"
    if args.out:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print(f"wrote {target} ({len(text.splitlines())} 行。コミットしない)")
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
    