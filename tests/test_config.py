from pathlib import Path

import pytest

from lsa.config import load_topic

ROOT = Path(__file__).resolve().parents[1]

VALID = r"""
id = "demo_topic"
title = "デモ"
audience = "受講生"
allowlist = ["git-scm.com"]
primary_domains = ["git-scm.com"]
seed_urls = ["https://git-scm.com/docs/git-branch"]
queries = ["git branch"]
archived_url_patterns = ['/docs/[^/]+/\d+\.\d+/?$']

[[url_rewrites]]
pattern = '/docs/([^/]+)/\d+\.\d+/?$'
replacement = '/docs/\1'
"""


def write(tmp_path, text):
    path = tmp_path / "t.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_load_valid_topic(tmp_path):
    topic = load_topic(write(tmp_path, VALID))
    assert topic.id == "demo_topic"
    assert topic.slide_count == 30 and topic.max_sources == 20
    assert topic.url_rewrites == [(r"/docs/([^/]+)/\d+\.\d+/?$", r"/docs/\1")]


def test_missing_required_key(tmp_path):
    text = VALID.replace('id = "demo_topic"\n', "")
    with pytest.raises(ValueError):
        load_topic(write(tmp_path, text))


def test_seed_outside_allowlist(tmp_path):
    text = VALID.replace("https://git-scm.com/docs/git-branch", "https://example.com/x")
    with pytest.raises(ValueError):
        load_topic(write(tmp_path, text))


def test_invalid_regex_rejected(tmp_path):
    text = VALID.replace(r"pattern = '/docs/([^/]+)/\d+\.\d+/?$'", "pattern = '('")
    with pytest.raises(ValueError):
        load_topic(write(tmp_path, text))


def test_repository_topics_are_valid():
    paths = sorted((ROOT / "configs" / "topics").glob("*.toml"))
    assert paths
    for path in paths:
        topic = load_topic(path)
        assert topic.id == path.stem

def test_exclude_url_patterns_default_and_parsed(tmp_path):
    assert load_topic(write(tmp_path, VALID)).exclude_url_patterns == []
    text = VALID.replace(
        'queries = ["git branch"]',
        'queries = ["git branch"]\nexclude_url_patterns = [\'/contributing/\']',
    )
    assert load_topic(write(tmp_path, text)).exclude_url_patterns == ["/contributing/"]
          