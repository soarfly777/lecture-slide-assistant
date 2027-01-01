from lsa.build_pptx import GRID_COLUMNS, GRID_ROWS
from lsa.outline import MAX_CHAPTERS, MIN_CHAPTERS, max_chapters


def test_chapter_cap_fits_summary_grid():
    assert MAX_CHAPTERS <= GRID_COLUMNS * GRID_ROWS


def test_max_chapters_is_capped():
    assert max_chapters(30) == MAX_CHAPTERS
    assert max_chapters(60) == MAX_CHAPTERS


def test_max_chapters_keeps_minimum():
    assert max_chapters(4) == MIN_CHAPTERS
    