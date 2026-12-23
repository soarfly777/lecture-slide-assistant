from lsa.evidence import (
    EvidenceIndex,
    point_items,
    read_index,
    ref_items,
    section_items,
    split_sections,
    tokenize,
    write_index,
)
from lsa.refdoc import RefPage
from lsa.sources import SourceRecord


def _record(points):
    return SourceRecord(
        id="Sabc12345",
        url="https://example.com/a",
        title="t",
        publisher="example.com",
        source_type="primary",
        published_at=None,
        modified_at=None,
        modified_source=None,
        retrieved_at="2026-12-20T00:00:00+00:00",
        version_hint=None,
        is_archived_version=False,
        key_points=points,
        injection_flags=[],
        content_sha256="0" * 64,
    )


def test_ref_items_single_doc_ids():
    pages = [RefPage("a.pdf", 1, "本文A"), RefPage("a.pdf", 2, ""), RefPage("a.pdf", 3, "本文C")]
    items = ref_items("t", pages)
    assert [item.id for item in items] == ["ref:t:p1", "ref:t:p3"]


def test_ref_items_multi_doc_ids():
    pages = [RefPage("a.pdf", 1, "x"), RefPage("b.pdf", 1, "y")]
    items = ref_items("t", pages)
    assert [item.id for item in items] == ["ref:t:d1:p1", "ref:t:d2:p1"]


def test_split_sections_breaks_at_headings():
    text = "# 見出し1\n本文1\n# 見出し2\n本文2"
    assert split_sections(text) == ["# 見出し1\n本文1", "# 見出し2\n本文2"]


def test_split_sections_respects_max_chars():
    text = "\n".join(["あ" * 40] * 10)
    sections = split_sections(text, max_chars=100)
    assert len(sections) > 1
    assert all(len(section) <= 100 for section in sections)
    assert "\n".join(sections) == text


def test_split_sections_splits_long_line():
    sections = split_sections("x" * 250, max_chars=100)
    assert [len(section) for section in sections] == [100, 100, 50]


def test_section_items_ids():
    items = section_items("Sabc12345", "# a\n本文\n# b\n本文")
    assert [item.id for item in items] == ["Sabc12345#s1", "Sabc12345#s2"]
    assert all(item.kind == "section" for item in items)


def test_point_items_ids():
    items = point_items(_record(["要点1", "  ", "要点3"]))
    assert [item.id for item in items] == ["Sabc12345#k1", "Sabc12345#k3"]
    assert all(item.kind == "point" for item in items)


def test_index_file_excludes_text(tmp_path):
    items = ref_items("t", [RefPage("a.pdf", 1, "秘密の本文")])
    path = tmp_path / "evidence" / "index.jsonl"
    write_index(path, items)
    raw = path.read_text(encoding="utf-8")
    assert "秘密の本文" not in raw
    rows = read_index(path)
    assert rows[0]["id"] == "ref:t:p1"
    assert rows[0]["chars"] == 5
    assert len(rows[0]["sha256"]) == 64


def test_search_finds_japanese_page():
    pages = [
        RefPage("a.pdf", 1, "ブランチを作成する手順"),
        RefPage("a.pdf", 2, "リモートへ送るpush"),
        RefPage("a.pdf", 3, "変更を記録するcommit"),
    ]
    index = EvidenceIndex(ref_items("t", pages))
    results = index.search("ブランチ")
    assert [item.id for item, _ in results] == ["ref:t:p1"]


def test_search_ascii_and_no_match():
    pages = [
        RefPage("a.pdf", 1, "git commit records staged changes"),
        RefPage("a.pdf", 2, "git push sends commits to a remote"),
    ]
    index = EvidenceIndex(ref_items("t", pages))
    results = index.search("push remote")
    assert results[0][0].id == "ref:t:p2"
    assert index.search("zzzz") == []


def test_items_are_deterministic():
    pages = [RefPage("a.pdf", 1, "本文A"), RefPage("a.pdf", 2, "本文B")]
    assert ref_items("t", pages) == ref_items("t", pages)


def test_tokenize_mixes_ascii_and_cjk():
    tokens = set(tokenize("Git commit と ブランチ"))
    assert {"git", "commit", "と", "ブラ", "ラン", "ンチ"} <= tokens
    