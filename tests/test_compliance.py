from datetime import date

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Cm, Pt

from lsa.compliance import (
    compute_compliance,
    layout_match,
    observations,
    slide_stats,
    write_pptx_metrics,
)


def _box(slide, text, size, fill=(0xFF, 0xF2, 0xCC)):
    box = slide.shapes.add_textbox(Cm(1), Cm(1), Cm(8), Cm(2))
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(*fill)
    run = box.text_frame.paragraphs[0].add_run()
    run.text = text
    run.font.name = "Meiryo"
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    return box


def _decks():
    template = Presentation()
    _box(template.slides.add_slide(template.slide_layouts[6]), "あ", 16)
    generated = Presentation()
    slide = generated.slides.add_slide(generated.slide_layouts[6])
    _box(slide, "あいうえ", 16)
    _box(slide, "お", 20)
    return template, generated


def test_compliance_counts_values_outside_the_template_set():
    template, generated = _decks()
    result = compute_compliance(observations(template), observations(generated))
    assert result["font"] == {"total": 2, "matched": 2, "outside": {}}
    assert result["size"] == {"total": 2, "matched": 1, "outside": {"20": 1}}
    assert result["text_color"]["matched"] == 2
    assert result["fill"]["matched"] == 2


def test_slide_stats_and_layout_match():
    template, generated = _decks()
    assert slide_stats(generated) == [5]
    assert layout_match(template, generated) == (1, 1)


def test_write_pptx_metrics_has_rates_and_outside_values(tmp_path):
    template, generated = _decks()
    result = compute_compliance(observations(template), observations(generated))
    path = tmp_path / "docs" / "pptx_metrics.md"
    write_pptx_metrics(path, "題材", slide_stats(generated), layout_match(template, generated), result, date(2026, 12, 25))
    text = path.read_text(encoding="utf-8")
    assert "1/2 (50.0%)" in text
    assert "20×1" in text
    assert "平均 5.0 / 最大 5" in text
    