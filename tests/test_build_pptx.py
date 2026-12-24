from pptx import Presentation
from pptx.util import Cm, Pt

from lsa.build_pptx import (
    build_presentation,
    check_map,
    source_line,
    source_names,
)
from lsa.template_lib import TemplateLibrary

CFG = {
    "layouts": {
        "cover": "Title Slide",
        "chapter": "Section Header",
        "body": "Title Only",
        "closing": "Blank",
    },
    "cover": {"subtitle_idx": 1, "remove_idx": [], "notice": {"slide": 1, "shape": "注意書き"}},
    "list": {
        "rows": [{"slide": 2, "number": f"番号{i}", "text": f"文字{i}"} for i in range(1, 6)]
    },
    "slide_number": {"slide": 2, "shape": "番号の枠"},
    "source": {"slide": 2, "shape": "出典欄", "max_width_cm": 11.4},
}

SPEC = {
    "topic": "t",
    "slides": [
        {"no": 1, "role": "cover", "title": "題材のタイトル", "blocks": [], "notes": "", "sources": []},
        {"no": 2, "role": "chapter", "title": "章1", "blocks": ["内容A", "内容B"], "notes": "章の説明", "sources": []},
        {
            "no": 3,
            "role": "body",
            "title": "本文の題名",
            "blocks": ["一つ目", "二つ目", "三つ目"],
            "notes": "話す内容",
            "sources": [
                {"id": "ref:t:p10", "kind": "ref", "title": "講義資料", "url": None},
                {"id": "S1", "kind": "web", "title": "About forks", "url": "https://docs.github.com/en/x"},
            ],
        },
        {"no": 4, "role": "summary", "title": "まとめ", "blocks": ["要点1", "要点2"], "notes": "", "sources": []},
    ],
}


def _make_template(tmp_path):
    prs = Presentation()
    first = prs.slides.add_slide(prs.slide_layouts[6])
    notice = first.shapes.add_textbox(Cm(20), Cm(15), Cm(5), Cm(2))
    notice.name = "注意書き"
    notice.text_frame.text = "注意"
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
    for name, left, top, width, height in (
        ("番号の枠", 24.0, 18.5, 1.6, 0.6),
        ("出典欄", 0.5, 18.1, 8.5, 0.8),
    ):
        box = second.shapes.add_textbox(Cm(left), Cm(top), Cm(width), Cm(height))
        box.name = name
        run = box.text_frame.paragraphs[0].add_run()
        run.text = "出典）x"
        run.font.size = Pt(10)
    path = tmp_path / "t.pptx"
    prs.save(str(path))
    return path


def _build(tmp_path, spec, subtitle=""):
    library = TemplateLibrary(_make_template(tmp_path))
    assert check_map(library, CFG) == []
    result = build_presentation(spec, library, CFG, subtitle=subtitle, fallback_title="題材")
    return library, result


def test_build_creates_slides_by_role_and_removes_samples(tmp_path):
    library, result = _build(tmp_path, SPEC, subtitle="プレ講座")
    assert result.slides == 5
    assert result.roles == {"body": 1, "chapter": 1, "closing": 1, "cover": 1, "summary": 1}
    assert result.warnings == []
    cover = library.prs.slides[0]
    assert "注意書き" in [shape.name for shape in cover.shapes]
    assert cover.shapes.title.text_frame.text == "題材のタイトル"
    subtitles = [item for item in cover.placeholders if item.placeholder_format.idx == 1]
    assert subtitles[0].text_frame.text == "プレ講座"


def test_body_slide_has_list_source_number_and_notes(tmp_path):
    library, _ = _build(tmp_path, SPEC)
    body = library.prs.slides[2]
    by_name = {shape.name: shape for shape in body.shapes}
    for name in ("文字1", "文字2", "文字3", "出典欄", "番号の枠"):
        assert name in by_name
    assert "文字4" not in by_name
    assert by_name["文字1"].text_frame.text == "一つ目"
    title = body.shapes.title
    assert by_name["文字2"].left + by_name["文字2"].width == title.left + title.width
    assert by_name["番号2"].left == title.left
    assert by_name["出典欄"].text_frame.text.startswith("出典）講義資料")
    notes = body.notes_slide.notes_text_frame.text
    assert "話す内容" in notes
    assert "講義資料 p10" in notes
    assert "https://docs.github.com/en/x" in notes


def test_chapter_slide_keeps_agenda_in_notes(tmp_path):
    library, _ = _build(tmp_path, SPEC)
    notes = library.prs.slides[1].notes_slide.notes_text_frame.text
    assert "章の説明" in notes
    assert "内容A" in notes


def test_overflow_is_reported_not_hidden(tmp_path):
    spec = {
        "topic": "t",
        "slides": [
            {"no": 1, "role": "body", "title": "題" * 60, "blocks": ["長" * 200, "短い"], "notes": "", "sources": []},
            {"no": 2, "role": "body", "title": "題", "blocks": ["a", "b", "c", "d", "e", "f"], "notes": "", "sources": []},
        ],
    }
    _, result = _build(tmp_path, spec)
    text = "\n".join(result.warnings)
    assert "スライド1: 題名が1行に収まりません" in text
    assert "スライド1: 項目1が収まりません" in text
    assert "スライド2: 項目が5個を超える" in text


def test_two_line_item_grows_the_row(tmp_path):
    spec = {
        "topic": "t",
        "slides": [
            {"no": 1, "role": "body", "title": "題", "blocks": ["あ" * 50, "短い"], "notes": "", "sources": []}
        ],
    }
    library, result = _build(tmp_path, spec)
    shapes = {shape.name: shape for shape in library.prs.slides[0].shapes}
    assert result.warnings == []
    assert shapes["文字1"].height > shapes["文字2"].height


def test_check_map_reports_missing_parts(tmp_path):
    library = TemplateLibrary(_make_template(tmp_path))
    broken = {
        **CFG,
        "layouts": {**CFG["layouts"], "body": "無いレイアウト"},
        "source": {**CFG["source"], "shape": "無い図形"},
    }
    assert len(check_map(library, broken)) == 2


def test_source_line_drops_names_and_adds_hoka():
    names = ["講義資料", "docs.github.com", "git-scm.com", "arxiv.org"]
    line = source_line(names, 5.0, 10)
    assert line.startswith("出典）")
    assert line.endswith("ほか")
    assert source_line([], 5.0, 10) == ""


def test_source_names_use_hosts_and_dedupe():
    sources = [
        {"kind": "ref", "title": "講義資料", "id": "ref:t:p1", "url": None},
        {"kind": "web", "title": "a", "url": "https://docs.github.com/x"},
        {"kind": "web", "title": "b", "url": "https://docs.github.com/y"},
    ]
    assert source_names(sources) == ["講義資料", "docs.github.com"]

def test_slide_number_can_be_disabled(tmp_path):
    library = TemplateLibrary(_make_template(tmp_path))
    cfg = {**CFG, "slide_number": {**CFG["slide_number"], "enabled": False}}
    build_presentation(SPEC, library, cfg, fallback_title="題材")
    names = [shape.name for shape in library.prs.slides[2].shapes]
    assert "番号の枠" not in names
      