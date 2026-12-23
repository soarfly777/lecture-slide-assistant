import json

import pytest

from lsa.cli import main
from lsa.evidence import build_topic_evidence, load_web_texts
from lsa.refdoc import RefPage
from lsa.sources import SourceRecord


def _record(url, points, record_id):
    return SourceRecord(
        id=record_id,
        url=url,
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


def _write_cache(directory, name, url, final_url, text):
    payload = {
        "url": url,
        "final_url": final_url,
        "title": None,
        "text": text,
        "published_at": None,
        "modified_at": None,
        "retrieved_at": "2026-12-20T00:00:00+00:00",
        "injection_flags": [],
        "modified_source": None,
    }
    path = directory / f"{name}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_load_web_texts_maps_urls_and_skips_broken(tmp_path):
    _write_cache(tmp_path, "a", "https://example.com/redirect", "https://example.com/a", "本文")
    (tmp_path / "broken.json").write_text("not json", encoding="utf-8")
    texts = load_web_texts(tmp_path)
    assert texts["https://example.com/a"] == "本文"
    assert texts["https://example.com/redirect"] == "本文"
    assert len(texts) == 2


def test_load_web_texts_missing_directory_is_empty(tmp_path):
    assert load_web_texts(tmp_path / "none") == {}


def test_build_topic_evidence_counts_and_missing_text():
    pages = [RefPage("a.pdf", 1, "本文A")]
    records = [
        _record("https://example.com/a", ["要点1", "要点2"], "Sabc12345"),
        _record("https://example.com/b", ["要点3"], "Sdef67890"),
    ]
    texts = {"https://example.com/a": "# 見出し\n本文"}
    items, stats = build_topic_evidence("t", pages, records, texts)
    ids = {item.id for item in items}
    assert ids == {
        "ref:t:p1",
        "Sabc12345#k1",
        "Sabc12345#k2",
        "Sabc12345#s1",
        "Sdef67890#k1",
    }
    assert (stats.ref, stats.section, stats.point) == (1, 1, 3)
    assert stats.without_text == ["https://example.com/b"]


def test_build_topic_evidence_without_any_web_text():
    records = [_record("https://example.com/a", ["要点1"], "Sabc12345")]
    items, stats = build_topic_evidence("t", [], records, {})
    assert [item.id for item in items] == ["Sabc12345#k1"]
    assert stats.section == 0
    assert stats.without_text == ["https://example.com/a"]


def test_cli_lists_evidence_command(capsys):
    with pytest.raises(SystemExit):
        main(["-h"])
    assert "evidence" in capsys.readouterr().out
    