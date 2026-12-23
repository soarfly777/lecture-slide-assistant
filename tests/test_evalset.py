import json
from datetime import date

from lsa.budget import BudgetGuard, Price
from lsa.config import TopicConfig
from lsa.evalset import (
    EvalResult,
    compute_eval_metrics,
    parse_injections,
    perturb_command,
    perturb_number,
    pseudo_spec,
    run_evalset,
    select_controls,
    write_eval_report,
)
from lsa.llm import LLMClient, LLMResult
from lsa.refdoc import RefPage
from lsa.sources import SourceRecord


class FakeBackend:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.prompts = []

    def generate(self, *, model, prompt, system, json_mode, temperature):
        self.prompts.append(prompt)
        index = min(len(self.prompts) - 1, len(self.payloads) - 1)
        payload = self.payloads[index]
        text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
        return LLMResult(text, 100, 50)


def make_client(root, name, payloads):
    folder = root / name
    guard = BudgetGuard(limit_usd=100.0, ledger_path=folder / "ledger.jsonl")
    client = LLMClient(
        FakeBackend(payloads),
        name,
        Price(1.0, 2.0),
        guard,
        cache_dir=folder / "cache",
        rpm=600,
        clock=lambda: 0.0,
        sleep=lambda seconds: None,
    )
    return client


def _topic():
    return TopicConfig(
        id="t",
        title="題材",
        audience="受講生",
        keywords=["k1"],
        allowlist=["example.com"],
        primary_domains=["example.com"],
        seed_urls=[],
        queries=[],
        url_rewrites=[],
        archived_url_patterns=[],
        reference_files=["a.pdf"],
        slide_count=6,
        max_sources=5,
        search_results_per_query=2,
    )


def _record():
    return SourceRecord(
        id="Sabc12345",
        url="https://example.com/a",
        title="出典",
        publisher="example.com",
        source_type="primary",
        published_at=None,
        modified_at=None,
        modified_source=None,
        retrieved_at="2026-12-20T00:00:00+00:00",
        version_hint=None,
        is_archived_version=False,
        key_points=["要点"],
        injection_flags=[],
        content_sha256="0" * 64,
    )


def _row(cid, slide_no, text, kind, verdict="supported", downgraded=False):
    return {
        "cid": cid,
        "slide_no": slide_no,
        "claim_no": 1,
        "text": text,
        "kind": kind,
        "verdict": verdict,
        "evidence_ids": ["ref:t:p1"],
        "downgraded": downgraded,
    }


ROWS = [
    _row("C3-1", 3, "ブランチは3本作った", "number"),
    _row("C4-1", 4, "git push で送信する", "command"),
    _row("C5-1", 5, "コミットは変更の記録である", "other"),
    _row("C6-1", 6, "除外される主張", "other", verdict="unsupported"),
]


def test_perturb_number_changes_first_number():
    assert perturb_number("ブランチは3本作った") == "ブランチは4本作った"
    assert perturb_number("数字なし") is None


def test_perturb_command_swaps_subcommand():
    assert perturb_command("git push で送信する") == "git pull で送信する"
    assert perturb_command("cd コマンドで移動する") == "pwd コマンドで移動する"
    assert perturb_command("コマンドの説明") is None


def test_select_controls_filters_and_spaces_evenly():
    assert [row["cid"] for row in select_controls(ROWS, 30)] == ["C3-1", "C4-1", "C5-1"]
    many = [_row(f"C{n}-1", n, "主張", "other") for n in range(10, 20)]
    picked = select_controls(many, 5)
    assert [row["slide_no"] for row in picked] == [10, 12, 14, 16, 18]


def test_pseudo_spec_groups_claims_into_chapters():
    claims = [{"text": f"主張{n}", "kind": "other", "evidence_ids": ["ref:t:p1"]} for n in range(9)]
    slides = pseudo_spec(claims)
    assert [slide["role"] for slide in slides].count("chapter") == 2
    assert sum(len(slide["claims"]) for slide in slides) == 9


def test_parse_injections_keeps_only_valid_changes():
    batch = [{"cid": "C5-1", "text": "元の主張"}, {"cid": "C6-1", "text": "別の主張"}]
    data = {
        "results": [
            {"id": "C5-1", "text": "誤った主張", "change": "変更"},
            {"id": "C6-1", "text": "別の主張", "change": "変更なし"},
            {"id": "C9-9", "text": "未知", "change": ""},
        ]
    }
    assert parse_injections(data, batch) == {"C5-1": ("誤った主張", "変更")}


def test_run_evalset_measures_recall_and_false_alarms(tmp_path):
    pages = [RefPage("a.pdf", 1, "git status git push git pull は git のコマンドです ブランチは3本")]
    injection = {"results": [{"id": "C5-1", "text": "コミットはファイルの削除である", "change": "意味を変更"}]}
    detected = {
        "results": [
            {"id": "C2-1", "verdict": "unsupported", "evidence_ids": ["ref:t:p1"], "reason": "r"},
            {"id": "C3-1", "verdict": "unsupported", "evidence_ids": ["ref:t:p1"], "reason": "r"},
            {"id": "C4-1", "verdict": "supported", "evidence_ids": ["ref:t:p1"], "reason": "r"},
        ]
    }
    clean = {
        "results": [
            {"id": cid, "verdict": "supported", "evidence_ids": ["ref:t:p1"], "reason": "r"}
            for cid in ("C2-1", "C3-1", "C4-1")
        ]
    }
    gen = make_client(tmp_path, "gen", [injection])
    judge = make_client(tmp_path, "judge", [detected, clean])
    result = run_evalset(
        _topic(), ROWS, pages, [_record()], gen, judge, web_texts={}, today=date(2026, 12, 23)
    )
    metrics = compute_eval_metrics(result)
    assert metrics["cases"] == 3
    assert metrics["methods"] == {"llm": 1, "rule": 2}
    assert metrics["recall"] == 0.667
    assert metrics["fpr"] == 0.0
    assert metrics["meets_recall"] is False
    assert metrics["meets_fpr"] is True
    assert metrics["calls"] == 3


def test_eval_report_excludes_claim_texts(tmp_path):
    result = EvalResult([], [], [], 0, 0)
    path = tmp_path / "docs" / "eval_factcheck.md"
    write_eval_report(path, _topic(), result, "judge-model", date(2026, 12, 23))
    text = path.read_text(encoding="utf-8")
    assert "judge-model" in text
    assert "件数・割合のみ" in text
    