import io

import pytest
from PIL import Image
from pptx import Presentation
from pptx.util import Emu, Pt

from lsa.template_lib import (
    TemplateLibrary,
    clone_shape,
    remove_shape,
    set_shape_text,
)


def _make_template(tmp_path, with_picture=False):
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    box = slide.shapes.add_textbox(Emu(1000000), Emu(2000000), Emu(3000000), Emu(500000))
    box.name = "部品A"
    run = box.text_frame.paragraphs[0].add_run()
    run.text = "元の文字"
    run.font.size = Pt(14)
    box.text_frame.add_paragraph().text = "二段落目"
    if with_picture:
        buffer = io.BytesIO()
        Image.new("RGB", (4, 4), "red").save(buffer, format="PNG")
        buffer.seek(0)
        picture = slide.shapes.add_picture(buffer, Emu(0), Emu(0), Emu(100000), Emu(100000))
        picture.name = "絵"
    prs.slides.add_slide(prs.slide_layouts[6])
    path = tmp_path / "t.pptx"
    prs.save(str(path))
    return path


def test_clone_shape_keeps_name_offsets_and_unique_ids(tmp_path):
    library = TemplateLibrary(_make_template(tmp_path))
    target = library.prs.slides[1]
    clone = clone_shape(target, library.component(1, "部品A"), dx=100000, dy=0)
    assert clone.name == "部品A"
    assert clone.left == 1100000
    assert clone.top == 2000000
    ids = [shape.shape_id for shape in target.shapes]
    assert len(set(ids)) == len(ids)


def test_set_shape_text_keeps_first_run_format(tmp_path):
    library = TemplateLibrary(_make_template(tmp_path))
    clone = clone_shape(library.prs.slides[1], library.component(1, "部品A"))
    set_shape_text(clone, "新しい文字")
    assert len(clone.text_frame.paragraphs) == 1
    assert len(clone.text_frame.paragraphs[0].runs) == 1
    assert clone.text_frame.text == "新しい文字"
    assert clone.text_frame.paragraphs[0].runs[0].font.size == Pt(14)


def test_remove_samples_leaves_a_valid_file(tmp_path):
    library = TemplateLibrary(_make_template(tmp_path))
    assert len(library.prs.slides) == 2
    library.remove_samples()
    assert len(library.prs.slides) == 0
    out = tmp_path / "out.pptx"
    library.prs.save(str(out))
    assert len(Presentation(str(out)).slides) == 0


def test_clone_shape_rejects_shapes_with_relationships(tmp_path):
    library = TemplateLibrary(_make_template(tmp_path, with_picture=True))
    with pytest.raises(ValueError):
        clone_shape(library.prs.slides[1], library.component(1, "絵"))


def test_layout_and_component_lookup_errors(tmp_path):
    library = TemplateLibrary(_make_template(tmp_path))
    assert library.layout("Blank").name == "Blank"
    with pytest.raises(KeyError):
        library.layout("存在しない")
    with pytest.raises(KeyError):
        library.component(1, "存在しない")


def test_remove_shape(tmp_path):
    library = TemplateLibrary(_make_template(tmp_path))
    clone = clone_shape(library.prs.slides[1], library.component(1, "部品A"))
    remove_shape(clone)
    assert len(library.prs.slides[1].shapes) == 0
    