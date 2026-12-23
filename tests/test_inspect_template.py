from pptx import Presentation
from pptx.util import Pt

from lsa.inspect_template import describe_template


def _make_template(tmp_path):
    prs = Presentation()
    first = prs.slides.add_slide(prs.slide_layouts[1])
    first.shapes.title.text = "秘密のタイトル"
    first.placeholders[1].text = "秘密の本文です"
    first.shapes.title.text_frame.paragraphs[0].runs[0].font.size = Pt(24)
    first.notes_slide.notes_text_frame.text = "秘密のノート"
    second = prs.slides.add_slide(prs.slide_layouts[0])
    second.shapes.title.text = "二枚目"
    path = tmp_path / "t.pptx"
    prs.save(str(path))
    return path


def test_describe_template_shows_structure_but_no_text(tmp_path):
    text = "\n".join(describe_template(_make_template(tmp_path)))
    assert "秘密" not in text
    assert "Title and Content" in text
    assert "文字数=7" in text
    assert "notes文字数=6" in text
    assert "Calibri" in text
    assert "accent1=" in text


def test_describe_template_detail_shows_fonts_but_no_text(tmp_path):
    text = "\n".join(describe_template(_make_template(tmp_path), detail=True))
    assert "秘密" not in text
    assert "24pt" in text
    assert "塗り=" in text


def test_describe_template_filters_slides(tmp_path):
    text = "\n".join(describe_template(_make_template(tmp_path), slides=[2]))
    assert "## slide 2" in text
    assert "## slide 1" not in text
    