from pptx import Presentation

from lsa.inspect_template import describe_template


def test_describe_template_shows_structure_but_no_text(tmp_path):
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "秘密のタイトル"
    slide.placeholders[1].text = "秘密の本文です"
    path = tmp_path / "t.pptx"
    prs.save(str(path))
    text = "\n".join(describe_template(path))
    assert "秘密" not in text
    assert "Title and Content" in text
    assert "文字数=7" in text
    assert "Calibri" in text
    assert "accent1=" in text
    