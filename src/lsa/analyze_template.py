import json
import os
from pathlib import Path

from dotenv import load_dotenv
from pptx import Presentation

load_dotenv()


def shape_info(sh) -> dict:
    info = {
        "name": sh.name,
        "is_placeholder": sh.is_placeholder,
        "left": sh.left,
        "top": sh.top,
        "width": sh.width,
        "height": sh.height,
        "has_text_frame": sh.has_text_frame,
    }
    try:
        info["shape_type"] = str(sh.shape_type)
    except Exception:
        info["shape_type"] = "unknown"
    if sh.is_placeholder:
        info["ph_idx"] = sh.placeholder_format.idx
        info["ph_type"] = str(sh.placeholder_format.type)
    return info


def main() -> None:
    materials = Path(os.environ["LSA_MATERIALS_DIR"])
    path = next(materials.glob("PJT05_*.pptx"))
    prs = Presentation(path)

    result = {
        "slide_width": prs.slide_width,
        "slide_height": prs.slide_height,
        "layouts": [],
        "slides": [],
    }

    for i, layout in enumerate(prs.slide_layouts):
        result["layouts"].append(
            {
                "index": i,
                "name": layout.name,
                "shapes": [shape_info(s) for s in layout.shapes],
            }
        )

    for n, slide in enumerate(prs.slides, start=1):
        result["slides"].append(
            {
                "number": n,
                "layout": slide.slide_layout.name,
                "shapes": [shape_info(s) for s in slide.shapes],
            }
        )

    out_dir = Path("output")
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / "template_analysis.json"
    out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"slide size: {prs.slide_width} x {prs.slide_height} EMU")
    print(f"layouts: {len(result['layouts'])} / slides: {len(result['slides'])}")
    for lay in result["layouts"]:
        phs = [s for s in lay["shapes"] if s["is_placeholder"]]
        print(f"[layout {lay['index']}] {lay['name']} placeholders={len(phs)}")
    for s in result["slides"]:
        print(f"[slide {s['number']}] layout={s['layout']} shapes={len(s['shapes'])}")
    print(f"saved: {out_file}")


if __name__ == "__main__":
    main()
    