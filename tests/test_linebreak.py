import pytest
from pptx import Presentation
from pptx.util import Cm, Pt

from lsa.linebreak import (
    WRAP_MARGIN,
    apply_phrase_wrap,
    heuristic_phrases,
    phrases,
    wrap_lines,
)
from lsa.template_lib import set_shape_lines
from lsa.textfit import box_capacity, text_units

SENTENCE = "git commit でスナップショットを記録する"


def test_phrase_splitters_keep_the_text():
    assert heuristic_phrases(SENTENCE) == ["git commit で", "スナップショットを", "記録する"]
    assert "".join(phrases(SENTENCE)) == SENTENCE


def test_wrap_lines_breaks_between_phrases():
    assert wrap_lines(SENTENCE, 12.0, chunker=heuristic_phrases) == [
        "git commit で",
        "スナップショットを",
        "記録する",
    ]
    assert wrap_lines(SENTENCE, 16.0, chunker=heuristic_phrases) == [
        "git commit でスナップショットを",
        "記録する",
    ]


def test_wrap_lines_splits_a_too_long_phrase_and_rejects_bad_width():
    lines = wrap_lines("あ" * 30, 12.0, chunker=lambda text: [text])
    assert [len(line) for line in lines] == [12, 12, 6]
    with pytest.raises(ValueError):
        wrap_lines("あ", 0)


def test_set_shape_lines_inserts_breaks_keeping_format():
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    box = slide.shapes.add_textbox(Cm(1), Cm(1), Cm(8), Cm(4))
    run = box.text_frame.paragraphs[0].add_run()
    run.text = "元"
    run.font.size = Pt(14)
    set_shape_lines(box, ["一行目", "二行目", "三行目"])
    paragraph = box.text_frame.paragraphs[0]
    assert box.text_frame.text == "一行目\v二行目\v三行目"
    assert len(box.text_frame.paragraphs) == 1
    assert [item.font.size for item in paragraph.runs] == [Pt(14)] * 3
    assert len(paragraph._p.xpath("./a:br")) == 2


def _box(slide, name, text):
    box = slide.shapes.add_textbox(Cm(1), Cm(1), Cm(8), Cm(4))
    box.name = name
    run = box.text_frame.paragraphs[0].add_run()
    run.text = text
    run.font.size = Pt(16)
    return box


def test_apply_phrase_wrap_breaks_only_named_long_text(tmp_path):
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    long_box = _box(slide, "文字", "設定ファイルを作成してリポジトリに追加する")
    short_box = _box(slide, "文字", "短い")
    other_box = _box(slide, "他", "設定ファイルを作成してリポジトリに追加する")
    count = apply_phrase_wrap(prs, 0, {"文字"})
    assert count == 1
    assert "\v" in long_box.text_frame.text
    units, _ = box_capacity(8.0, 4.0, 16)
    for line in long_box.text_frame.text.split("\v"):
        assert text_units(line) <= units * WRAP_MARGIN + 1e-9
    assert "\v" not in short_box.text_frame.text
    assert "\v" not in other_box.text_frame.text
    