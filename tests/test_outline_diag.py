import pytest

from lsa.outline_diag import (
    chapter_stats,
    overlapping_chapters,
    ref_page_key,
    unused_pages,
)

SLIDES = [
    {"role": "cover", "evidence_ids": []},
    {"role": "chapter", "evidence_ids": []},
    {"role": "body", "evidence_ids": ["ref:t:p3", "S1#k1"]},
    {"role": "body", "evidence_ids": ["ref:t:p9"]},
    {"role": "body", "evidence_ids": ["ref:t:p4"]},
    {"role": "chapter", "evidence_ids": []},
    {"role": "body", "evidence_ids": ["ref:t:p5"]},
    {"role": "summary", "evidence_ids": []},
]


@pytest.mark.parametrize(
    "value, expected",
    [
        ("ref:t:p12", ("", 12)),
        ("ref:t:d2:p3", ("d2", 3)),
        ("S1#k1", None),
        ("ref:t:p1x", None),
    ],
)
def test_ref_page_key(value, expected):
    assert ref_page_key(value) == expected


def test_chapter_stats_counts_pages_and_order_reversals():
    stats = chapter_stats(SLIDES)
    assert [item["body"] for item in stats] == [3, 1]
    assert stats[0]["pages"] == [("", 3), ("", 4), ("", 9)]
    assert stats[0]["unordered"] == 1
    assert stats[1]["unordered"] == 0


def test_overlapping_chapters_detects_page_range_overlap():
    assert overlapping_chapters(chapter_stats(SLIDES)) == [(1, 2)]


def test_unused_pages_lists_pages_without_slides():
    ref_ids = {"ref:t:p1", "ref:t:p3", "ref:t:d2:p3"}
    assert unused_pages(SLIDES, ref_ids) == [("", 1), ("d2", 3)]
    