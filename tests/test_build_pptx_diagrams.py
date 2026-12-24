from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Cm, Pt

from lsa.build_pptx import build_presentation, check_map
from lsa.template_lib import TemplateLibrary

CFG = {
    "layouts": {"cover": "Title Slide", "chapter": "Section Header", "body": "Title Only", "closing": "Blank"},
    "cover": {"subtitle_idx": 1, "remove_idx": [], "notice": {"slide": 1, "shape": "注意書き"}},
    "list": {"rows": [{"slide": 2, "number": f"番号{i}", "text": f"文字{i}"} for i in range(1, 6)]},
    "slide_number": {"enabled": False, "slide": 2, "shape": "番号の枠"},
    "source": {"slide": 2, "shape": "出典欄", "max_width_cm": 11.4},
    "flow": {
        "box": {"slide": 2, "shape": "箱"},
        "last_box": {"slide": 2, "shape": "最後の箱"},
        "arrow": {"slide": 2, "shape": "矢印"},
        "gap_cm": 1.6,
        "grid_gap_cm": 0.8,
        "top_cm": 2.4,
    },
    "table": {"slide": 2, "shape": "表", "top_cm": 2.4},
}


def _make_template(tmp_path):
    prs = Presentation()
    first = prs.slides.add_slide(prs.slide_layouts[6])
    notice = first.shapes.add_textbox(Cm(20), Cm(15), Cm(5), Cm(2))
    notice.name = "注意書き"
    second = prs.slides.add_slide(prs.slide_layouts[6])
    for index in range(1, 6):
        top = Cm(4.6 + 2.3 * (index - 1))
        number = second.shapes.add_textbox(Cm(8.3), top, Cm(1.3), Cm(1.3))
        number.name = f"番号{index}"
        number.text_frame.text = str(index)
        text = second.shapes.add_textbox(Cm(9.9), top, Cm(14.0), Cm(1.3))
        text.name = f"文字{index}"
        run = text.text_frame.paragraphs[0].add_run()
        run.text = "あ"
        run.font.size = Pt(16)
    source = second.shapes.add_textbox(Cm(0.5), Cm(18.1), Cm(8.5), Cm(0.8))
    source.name = "出典欄"
    run = source.text_frame.paragraphs[0].add_run()
    run.text = "出典）x"
    run.font.size = Pt(10)
    for name in ("箱", "最後の箱"):
        box = second.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(16), Cm(2.5), Cm(6.5), Cm(3.3))
        box.name = name
        run = box.text_frame.paragraphs[0].add_run()
        run.text = "あ"
        run.font.size = Pt(18)
    arrow = second.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, Cm(22.7), Cm(3.9), Cm(2.6), Cm(0.6))
    arrow.name = "矢印"
    frame = second.shapes.add_table(3, 3, Cm(15.6), Cm(6.7), Cm(8.3), Cm(3.3))
    frame.name = "表"
    for row in frame.table.rows:
        for cell in row.cells:
            run = cell.text_frame.paragraphs[0].add_run()
            run.text = "あ"
            run.font.size = Pt(12)
    path = tmp_path / "t.pptx"
    prs.save(str(path))
    return path


def _build(tmp_path, slide, diagrams=None):
    spec = {"topic": "t", "slides": [{"no": 1, "title": "題", "notes": "", "sources": [], **slide}]}
    library = TemplateLibrary(_make_template(tmp_path))
    assert check_map(library, CFG) == []
    result = build_presentation(spec, library, CFG, fallback_title="題材", diagrams=diagrams)
    return list(library.prs.slides[0].shapes), result


def test_flow_diagram_places_boxes_arrows_and_list_below(tmp_path):
    slide = {"role": "body", "blocks": ["一", "二", "三"]}
    diagrams = {"1": {"type": "flow", "steps": ["手順一", "手順二", "手順三"]}}
    shapes, result = _build(tmp_path, slide, diagrams)
    names = [shape.name for shape in shapes]
    assert names.count("矢印") == 2
    assert names.count("箱") == 2 and names.count("最後の箱") == 1
    boxes = [shape for shape in shapes if shape.name in ("箱", "最後の箱")]
    lefts = [shape.left for shape in boxes]
    assert lefts == sorted(lefts)
    bottom = max(shape.top + shape.height for shape in boxes)
    rows = [shape for shape in shapes if shape.name.startswith("文字")]
    assert min(shape.top for shape in rows) >= bottom
    assert result.warnings == []


def test_table_diagram_resizes_and_sits_above_the_list(tmp_path):
    slide = {"role": "body", "blocks": ["一", "二"]}
    data = {"type": "table", "header": ["観点", "内容A", "内容B", "内容C"], "rows": [["a", "b", "c", "d"], ["e", "f", "g", "h"]]}
    shapes, result = _build(tmp_path, slide, {"1": data})
    frames = [shape for shape in shapes if shape.has_table]
    assert len(frames) == 1
    table = frames[0].table
    assert len(table.rows) == 3 and len(table.columns) == 4
    assert table.cell(0, 0).text_frame.text == "観点"
    assert table.cell(2, 3).text_frame.text == "h"
    rows = [shape for shape in shapes if shape.name.startswith("文字")]
    assert min(shape.top for shape in rows) >= frames[0].top + frames[0].height
    assert result.warnings == []


def test_summary_with_six_items_becomes_a_grid(tmp_path):
    slide = {"role": "summary", "blocks": ["一", "二", "三", "四", "五", "六"]}
    shapes, result = _build(tmp_path, slide)
    names = [shape.name for shape in shapes]
    assert names.count("箱") == 6
    assert not any(name.startswith("文字") for name in names)
    assert result.warnings == []
    