import pytest

from lsa.config import load_topic

BASE = (
    'id = "t"\n'
    'title = "題"\n'
    'audience = "対象"\n'
    'allowlist = ["example.com"]\n'
    'seed_urls = ["https://example.com/a"]\n'
)


def test_subtitle_is_optional_and_limited_to_eight_characters(tmp_path):
    path = tmp_path / "t.toml"
    path.write_text(BASE, encoding="utf-8")
    assert load_topic(path).subtitle == ""
    path.write_text(BASE + 'subtitle = "入門講座"\n', encoding="utf-8")
    assert load_topic(path).subtitle == "入門講座"
    path.write_text(BASE + 'subtitle = "これは九文字以上の長い文字列です"\n', encoding="utf-8")
    with pytest.raises(ValueError):
        load_topic(path)
        