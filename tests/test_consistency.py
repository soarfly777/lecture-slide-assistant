import ast
import json
import re
import subprocess
import sys
import tomllib
from datetime import datetime
from importlib import import_module
from pathlib import Path
from urllib.parse import urlparse

import pytest

from lsa.config import load_topic
from lsa.fetch import normalize_url
from lsa.research import MIN_RELEVANCE
from lsa.sources import SourceStore, record_id

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "lsa"
TOPIC_FILES = sorted((ROOT / "configs" / "topics").glob("*.toml"))
IMPORT_TO_DIST = {
    "google": "google-genai",
    "tavily": "tavily-python",
    "pptx": "python-pptx",
    "dotenv": "python-dotenv",
    "yaml": "pyyaml",
}
FORBIDDEN_SUFFIXES = {".pptx", ".ppt", ".pdf", ".zip", ".xlsx"}


def host_in(host, domains):
    host = (host or "").lower()
    return any(host == d.lower() or host.endswith("." + d.lower()) for d in domains)


def top_level(name):
    head, _, _ = name.partition(".")
    return head


def normalize_dist(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def read_pyproject():
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def declared_dependencies():
    names = set()
    for dep in read_pyproject()["project"]["dependencies"]:
        names.add(normalize_dist(re.match(r"[A-Za-z0-9_.-]+", dep).group(0)))
    return names


@pytest.mark.parametrize("path", TOPIC_FILES, ids=lambda p: p.stem)
def test_topic_definition_is_consistent(path):
    topic = load_topic(path)
    problems = []
    if topic.id != path.stem:
        problems.append(f"id({topic.id}) とファイル名({path.stem})が違う")
    for domain in topic.primary_domains:
        if not host_in(domain, topic.allowlist):
            problems.append(f"primary_domains の {domain} が allowlist にない")
    if not topic.seed_urls:
        problems.append("seed_urls が空")
    if len(set(topic.seed_urls)) != len(topic.seed_urls):
        problems.append("seed_urls に重複がある")
    if len(topic.seed_urls) > topic.max_sources:
        problems.append("seed_urls が max_sources より多い")
    excluded = [re.compile(p) for p in topic.exclude_url_patterns]
    for url in topic.seed_urls:
        parts = urlparse(url)
        if parts.scheme != "https":
            problems.append(f"https でない起点URL: {url}")
        if not host_in(parts.hostname, topic.allowlist):
            problems.append(f"allowlist にないホストの起点URL: {url}")
        if normalize_url(url) != url:
            problems.append(f"追跡パラメータ等が残る起点URL: {url}")
        if any(p.search(url) for p in excluded):
            problems.append(f"除外パターンに一致する起点URL: {url}")
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    for item in raw.get("url_rewrites", []):
        pattern = re.compile(item["pattern"])
        for number in (int(n) for n in re.findall(r"\\(\d+)", item["replacement"])):
            if number > pattern.groups:
                problems.append(f"書き換えが存在しないグループ \\{number} を参照: {item['pattern']}")
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize("path", TOPIC_FILES, ids=lambda p: p.stem)
def test_saved_records_are_consistent(path):
    topic = load_topic(path)
    records_file = ROOT / "data" / "records" / topic.id / "sources.jsonl"
    if not records_file.exists():
        pytest.skip("出典記録がまだない")
    lines = [ln for ln in records_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
    ids_in_file = [json.loads(ln)["id"] for ln in lines]
    problems = []
    if ids_in_file != sorted(ids_in_file):
        problems.append("JSONLがID順になっていない")
    if len(ids_in_file) != len(set(ids_in_file)):
        problems.append("JSONLにIDの重複がある")
    excluded = [re.compile(p) for p in topic.exclude_url_patterns]
    for record in SourceStore(records_file).load().values():
        host = urlparse(record.url).hostname
        if record.id != record_id(record.url):
            problems.append(f"IDがURLと対応しない: {record.url}")
        if normalize_url(record.url) != record.url:
            problems.append(f"URLが正規化されていない: {record.url}")
        if not host_in(host, topic.allowlist):
            problems.append(f"allowlist にないホスト: {record.url}")
        if any(p.search(record.url) for p in excluded):
            problems.append(f"除外パターンに一致する記録が残っている: {record.url}")
        if record.is_archived_version:
            problems.append(f"旧版の記録が残っている: {record.url}")
        if record.relevance is not None and record.relevance < MIN_RELEVANCE:
            problems.append(f"関連度が閾値未満: {record.url}")
        if not record.key_points or len(record.key_points) > 6:
            problems.append(f"要点の件数が範囲外: {record.url}")
        if not all(point.strip() for point in record.key_points):
            problems.append(f"空の要点がある: {record.url}")
        if not re.fullmatch(r"[0-9a-f]{64}", record.content_sha256):
            problems.append(f"content_sha256 が不正: {record.url}")
        try:
            datetime.fromisoformat(record.retrieved_at)
        except ValueError:
            problems.append(f"retrieved_at が日時形式でない: {record.url}")
        expected = "primary" if host_in(host, topic.primary_domains) else "secondary"
        if record.source_type != expected:
            problems.append(f"種別が設定と食い違う({record.source_type}≠{expected}): {record.url}")
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize("path", TOPIC_FILES, ids=lambda p: p.stem)
def test_source_list_matches_records(path):
    topic = load_topic(path)
    records_file = ROOT / "data" / "records" / topic.id / "sources.jsonl"
    if not records_file.exists():
        pytest.skip("出典記録がまだない")
    report = ROOT / "docs" / "results" / topic.id / "sources.md"
    assert report.exists(), f"出典一覧がない: {report}"
    text = report.read_text(encoding="utf-8")
    records = list(SourceStore(records_file).load().values())
    rows = [ln for ln in text.splitlines() if ln.startswith("| ")]
    assert len(rows) - 1 == len(records), "出典一覧の行数が記録の件数と違う(lsa sources を再実行)"
    missing = [r.url for r in records if r.url not in text]
    assert not missing, f"出典一覧にないURL: {missing}"


def test_env_keys_used_in_code_are_documented():
    example = ROOT / ".env.example"
    if not example.exists():
        pytest.skip(".env.example がない")
    pattern = re.compile(r"\b(?:LSA_[A-Z0-9_]+|GEMINI_API_KEY|TAVILY_API_KEY)\b")
    used = set()
    for file in SRC.glob("*.py"):
        used |= set(pattern.findall(file.read_text(encoding="utf-8")))
    documented = set()
    for line in example.read_text(encoding="utf-8").splitlines():
        key, sep, _ = line.partition("=")
        if sep:
            documented.add(key.lstrip("# ").strip())
    missing = sorted(used - documented)
    assert not missing, f"コードで使うが .env.example にない: {missing}"


def test_third_party_imports_are_declared():
    imported = set()
    for file in SRC.glob("*.py"):
        tree = ast.parse(file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(top_level(alias.name) for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                imported.add(top_level(node.module))
    third_party = {m for m in imported if m not in sys.stdlib_module_names and m != "lsa"}
    needed = {normalize_dist(IMPORT_TO_DIST.get(m, m)) for m in third_party}
    missing = sorted(needed - declared_dependencies())
    assert not missing, f"importしているが pyproject.toml の dependencies にない: {missing}"


def test_requirements_cover_pyproject_dependencies():
    req = ROOT / "requirements.txt"
    if not req.exists():
        pytest.skip("requirements.txt がない")
    names = set()
    for line in req.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        match = re.match(r"[A-Za-z0-9_.-]+", line)
        if line and not line.startswith(("#", "-")) and match:
            names.add(normalize_dist(match.group(0)))
    missing = sorted(declared_dependencies() - names)
    assert not missing, f"pyproject.toml にあるが requirements.txt にない: {missing}"


def test_console_script_target_exists():
    scripts = read_pyproject()["project"].get("scripts", {})
    assert "lsa" in scripts
    for name, target in scripts.items():
        module, _, attr = target.partition(":")
        assert callable(getattr(import_module(module), attr, None)), f"{name} -> {target}"


def test_no_forbidden_files_are_tracked():
    try:
        result = subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git が使えない")
    bad = []
    for name in result.stdout.splitlines():
        path = Path(name)
        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            bad.append(name)
        elif path.name == ".env":
            bad.append(name)
        elif ".venv/" in name or "data/cache/" in name or ".egg-info" in name:
            bad.append(name)
    assert not bad, f"コミットしてはいけないファイルが追跡されている: {bad}"


def test_ci_runs_pytest():
    files = list((ROOT / ".github" / "workflows").glob("*.y*ml"))
    assert files, "CIの設定ファイルがない"
    assert any("pytest" in f.read_text(encoding="utf-8") for f in files)

def test_source_policy_covers_all_allowed_domains():
    policy = ROOT / "docs" / "source_policy.md"
    assert policy.exists(), "docs/source_policy.md がない"
    text = policy.read_text(encoding="utf-8")
    missing = set()
    for path in TOPIC_FILES:
        for domain in load_topic(path).allowlist:
            if domain not in text:
                missing.add(domain)
    assert not missing, f"方針文書に記載のないドメイン: {sorted(missing)}"
        