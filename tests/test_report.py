from datetime import date

from lsa.config import TopicConfig
from lsa.report import render_sources_markdown, write_sources_report
from lsa.sources import SourceRecord

TODAY = date(2026, 12, 13)


def make_topic():
    return TopicConfig(
        id="demo",
        title="デモ題材",
        audience="a",
        keywords=["k"],
        allowlist=["git-scm.com"],
        primary_domains=["git-scm.com"],
        seed_urls=["https://git-scm.com/docs/git-branch"],
        queries=[],
        url_rewrites=[],
        archived_url_patterns=[],
        reference_files=[],
        slide_count=30,
        max_sources=10,
        search_results_per_query=5,
    )


def make_record(record_id, **kw):
    base = dict(
        id=record_id,
        url=f"https://git-scm.com/docs/{record_id}",
        title="タイトル",
        publisher="git-scm.com",
        source_type="primary",
        published_at=None,
        modified_at=None,
        modified_source=None,
        retrieved_at="2026-12-13T00:00:00+00:00",
        version_hint=None,
        is_archived_version=False,
        key_points=["要点です"],
        injection_flags=[],
        content_sha256="0" * 64,
    )
    base.update(kw)
    return SourceRecord(**base)


def test_summary_counts_and_ratio():
    records = [
        make_record("a", content_date="2026-09-28"),
        make_record("b", source_type="secondary"),
        make_record("c", is_archived_version=True),
    ]
    text = render_sources_markdown(make_topic(), records, TODAY)
    assert "- 出典数: 3" in text
    assert "一次情報の割合: 2/3 (66%)" in text
    assert "ok 1 / stale 0 / unknown 1 / archived_version 1" in text


def test_pipe_in_title_is_escaped():
    text = render_sources_markdown(make_topic(), [make_record("a", title="A|B")], TODAY)
    assert "A\\|B" in text


def test_empty_records_do_not_divide_by_zero():
    text = render_sources_markdown(make_topic(), [], TODAY)
    assert "出典数: 0" in text and "0/0" in text


def test_write_report_creates_file(tmp_path):
    path = write_sources_report(make_topic(), [make_record("a")], TODAY, out_dir=tmp_path)
    assert path == tmp_path / "demo" / "sources.md"
    assert path.read_text(encoding="utf-8").startswith("# 出典一覧")

def test_ok_label_with_old_publication_gets_note():
    record = make_record(
        "a",
        published_at="2024-12-19T00:00:00.000Z",
        modified_at="2026-10-09T06:34:08.000Z",
        modified_source="meta",
    )
    text = render_sources_markdown(make_topic(), [record], TODAY)
    assert "公開は1年以上前" in text
    assert "2024-12-19" in text and "2026-10-09" in text

def test_month_only_publication_date_gets_note():
    record = make_record("a", published_at="2026-04")
    text = render_sources_markdown(make_topic(), [record], TODAY)
    assert "arXiv IDから推定" in text

def test_slash_publication_date_is_shown_with_hyphens():
    record = make_record("a", published_at="2022/10/06")
    text = render_sources_markdown(make_topic(), [record], TODAY)
    assert "2022-10-06" in text
    
    