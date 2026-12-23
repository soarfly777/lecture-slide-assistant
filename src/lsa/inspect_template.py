import argparse
import re
import sys
import zipfile
from pathlib import Path

from pptx import Presentation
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


def describe_shape(shape) -> str:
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


def describe_template(path) -> list[str]:
    target = Path(path)
    prs = Presentation(str(target))
    lines = [f"slide_size={cm(prs.slide_width)}x{cm(prs.slide_height)}cm slides={len(prs.slides)}"]
    lines += theme_lines(target)
    for m_index, master in enumerate(prs.slide_masters):
        lines.append(f"## master {m_index}: layouts={len(master.slide_layouts)}")
        for shape in master.shapes:
            lines.append("  [master] " + describe_shape(shape))
        for l_index, layout in enumerate(master.slide_layouts):
            lines.append(f"### layout {m_index}-{l_index}: {layout.name}")
            for shape in layout.shapes:
                lines.append("  " + describe_shape(shape))
    for number, slide in enumerate(prs.slides, start=1):
        notes = "あり" if slide.has_notes_slide else "なし"
        lines.append(f"## slide {number}: layout={slide.slide_layout.name} notes={notes}")
        for shape in slide.shapes:
            lines.append("  " + describe_shape(shape))
    return lines


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="lsa.inspect_template")
    parser.add_argument("--template", required=True, help="テンプレートの pptx のパス")
    parser.add_argument("--out", default=None, help="結果を書き出すファイル(output/ 以下を推奨)")
    args = parser.parse_args(argv)
    path = Path(args.template)
    if not path.exists():
        print(f"ファイルがありません: {path}")
        return 1
    text = "\n".join(describe_template(path)) + "\n"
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
    