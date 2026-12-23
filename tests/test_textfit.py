import pytest

from lsa.textfit import box_capacity, char_units, fits, text_units, wrap_line_count


def test_char_units_distinguishes_wide_and_narrow():
    assert char_units("あ") == 1.0
    assert char_units("a") == 0.55
    assert char_units(" ") == 0.3
    assert text_units("あaあ") == pytest.approx(2.55)


def test_wrap_line_count_wraps_by_units():
    assert wrap_line_count("あ" * 16, 16.2) == 1
    assert wrap_line_count("あ" * 17, 16.2) == 2
    assert wrap_line_count("a" * 29, 16.2) == 1
    assert wrap_line_count("a" * 30, 16.2) == 2


def test_wrap_line_count_counts_each_paragraph():
    assert wrap_line_count("あ\nあ\nあ", 10.0) == 3
    assert wrap_line_count("", 10.0) == 1


def test_wrap_line_count_rejects_non_positive_width():
    with pytest.raises(ValueError):
        wrap_line_count("あ", 0)


def test_box_capacity_and_fits_for_a_card_body():
    units, lines = box_capacity(8.5, 2.1, 14)
    assert int(units) == 16
    assert lines == 2
    assert fits("あ" * 32, 8.5, 2.1, 14) is True
    assert fits("あ" * 33, 8.5, 2.1, 14) is False
    assert fits("あ", 0.4, 2.1, 14) is False
    