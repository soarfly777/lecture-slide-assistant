import os
from pathlib import Path

from dotenv import load_dotenv
from pptx import Presentation

load_dotenv()
CM = 360000


def cm(v) -> str:
    return "-" if v is None else f"{v / CM:.1f}"


def text_info(sh) -> tuple[str, int]:
    if not sh.has_text_frame:
        return "", 0
    t = sh.text_frame.text.replace("\n", "/").replace("\r", "")
    return t[:10], len(t)


def font_info(sh) -> str:
    if not sh.has_text_frame:
        return "-"
    for p in sh.text_frame.paragraphs:
        for r in p.runs:
            f = r.font
            size = f.size.pt if f.size else None
            try:
                color = str(f.color.rgb)
            except Exception:
                try:
                    color = f"theme:{f.color.theme_color}"
                except Exception:
                    color = "-"
            return f"{f.name or '-'}/{size}/bold={f.bold}/{color}"
    return "-"


def fill_info(sh) -> str:
    try:
        if sh.fill.type == 1:
            try:
                return str(sh.fill.fore_color.rgb)
            except Exception:
                return f"theme:{sh.fill.fore_color.theme_color}"
    except Exception:
        pass
    return "-"


def describe(sh, idx: int) -> str:
    head, n = text_info(sh)
    ph = sh.placeholder_format.idx if sh.is_placeholder else "-"
    extra = ""
    if getattr(sh, "has_table", False) and sh.has_table:
        extra = f" table={len(sh.table.rows)}x{len(sh.table.columns)}"
    if sh.shape_type is not None and "GROUP" in str(sh.shape_type):
        extra = f" group_children={len(sh.shapes)}"
    return (
        f"  #{idx} {sh.name} | {str(sh.shape_type).split(' ')[0]} | ph={ph} | "
        f"pos=({cm(sh.left)},{cm(sh.top)}) size=({cm(sh.width)},{cm(sh.height)}) | "
        f"text={head!r} len={n} | font={font_info(sh)} | fill={fill_info(sh)}{extra}"
    )


def main() -> None:
    path = next(Path(os.environ["LSA_MATERIALS_DIR"]).glob("PJT05_*.pptx"))
    prs = Presentation(path)
    lines: list[str] = []

    for i, layout in enumerate(prs.slide_layouts):
        lines.append(f"[layout {i}] {layout.name}")
        for ph in layout.placeholders:
            lines.append(
                f"  ph idx={ph.placeholder_format.idx} type={ph.placeholder_format.type} "
                f"pos=({cm(ph.left)},{cm(ph.top)}) size=({cm(ph.width)},{cm(ph.height)})"
            )

    for n, slide in enumerate(prs.slides, start=1):
        notes = slide.has_notes_slide
        lines.append(f"[slide {n}] layout={slide.slide_layout.name} notes={notes}")
        for idx, sh in enumerate(slide.shapes):
            lines.append(describe(sh, idx))

    out = Path("output")
    out.mkdir(exist_ok=True)
    (out / "template_detail.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
    