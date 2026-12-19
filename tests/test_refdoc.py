import pytest

from lsa.refdoc import (
    SPARSE_CHARS,
    RefPage,
    load_pdf_pages,
    load_reference_pages,
    materials_dir,
    pages_from_reader,
    summarize,
)


class FakePage:
    def __init__(self, text):
        self._text = text

    def extract_text(self):
        return self._text


class FakeReader:
    def __init__(self, texts):
        self.pages = [FakePage(t) for t in texts]


def test_pages_from_reader_normalizes_text():
    pages = pages_from_reader("a.pdf", FakeReader(["  Git  \n\n  branch \n", None]))
    assert pages == [RefPage("a.pdf", 1, "Git\nbranch"), RefPage("a.pdf", 2, "")]


def test_summarize_flags_sparse_pages():
    pages = [RefPage("a.pdf", 1, "x" * SPARSE_CHARS), RefPage("a.pdf", 2, "y")]
    info = summarize(pages)["a.pdf"]
    assert info["pages"] == 2 and info["sparse"] == [2]
    assert info["chars"] == SPARSE_CHARS + 1


def test_load_pdf_pages_uses_cache(tmp_path):
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-fake")
    calls = []

    def factory(stream):
        calls.append(1)
        return FakeReader(["hello"])

    first = load_pdf_pages(pdf, cache_dir=tmp_path / "cache", reader_factory=factory)
    second = load_pdf_pages(pdf, cache_dir=tmp_path / "cache", reader_factory=factory)
    assert first == second == [RefPage("doc.pdf", 1, "hello")]
    assert len(calls) == 1


def test_missing_reference_file_has_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="参考資料が見つかりません"):
        load_reference_pages(["none.pdf"], base_dir=tmp_path, cache_dir=tmp_path / "c")


def test_materials_dir_requires_env(monkeypatch):
    monkeypatch.delenv("LSA_MATERIALS_DIR", raising=False)
    with pytest.raises(ValueError, match="LSA_MATERIALS_DIR"):
        materials_dir()
