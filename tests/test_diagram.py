import json
from datetime import date

from lsa.budget import BudgetGuard, Price
from lsa.diagram import (
    check_diagram,
    generate_diagram,
    run_diagrams,
    write_diagram_metrics,
)
from lsa.llm import LLMClient, LLMResult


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


def make_client(root, payloads):
    backend = FakeBackend(payloads)
    guard = BudgetGuard(limit_usd=100.0, ledger_path=root / "ledger.jsonl")
    client = LLMClient(
        backend,
        "fake-model",
        Price(1.0, 2.0),
        guard,
        cache_dir=root / "cache",
        rpm=600,
        clock=lambda: 0.0,
        sleep=lambda seconds: None,
    )
    return client, backend


SLIDE = {
    "no": 5,
    "role": "body",
    "title": "git add と commit",
    "blocks": ["git add でステージする", "git commit で記録する"],
    "notes": "",
    "diagram": "flow",
}


def test_check_flow_accepts_valid_and_rejects_bad():
    assert check_diagram("flow", {"steps": ["git add", "git commit"]}, SLIDE) == []
    assert check_diagram("flow", {"steps": ["git add"]}, SLIDE)
    assert check_diagram("flow", {"steps": ["あ" * 20, "git add"]}, SLIDE)
    problems = check_diagram("flow", {"steps": ["git add", "git push"]}, SLIDE)
    assert any("push" in item for item in problems)
    assert check_diagram("flow", "文字列", SLIDE)


def test_check_table_rules():
    ok = {"header": ["コマンド", "役割"], "rows": [["git add", "ステージ"], ["git commit", "記録"]]}
    assert check_diagram("table", ok, SLIDE) == []
    bad_row = {"header": ["コマンド", "役割"], "rows": [["git add"]]}
    assert check_diagram("table", bad_row, SLIDE)
    one_col = {"header": ["コマンド"], "rows": [["git add"]]}
    assert check_diagram("table", one_col, SLIDE)


def test_generate_diagram_retries_with_problems_only(tmp_path):
    first = {"diagram": {"steps": ["git add", "git push"]}}
    second = {"diagram": {"steps": ["git add", "git commit"]}}
    client, backend = make_client(tmp_path, [first, second])
    data, problems, calls = generate_diagram(client, "題材", SLIDE, "flow")
    assert data == {"steps": ["git add", "git commit"]}
    assert problems == []
    assert calls == 2
    assert "前回の問題点" not in backend.prompts[0]
    assert "前回の問題点" in backend.prompts[1]
    head, _, _ = backend.prompts[1].partition("前回の問題点")
    assert "git push" not in head

def test_run_diagrams_selects_body_slides_and_kinds(tmp_path):
    spec = {
        "slides": [
            {**SLIDE, "no": 3},
            {**SLIDE, "no": 4, "diagram": "none"},
            {**SLIDE, "no": 6, "diagram": "chart"},
            {**SLIDE, "no": 7, "role": "chapter"},
        ]
    }
    client, _ = make_client(tmp_path, [{"diagram": {"steps": ["git add", "git commit"]}}])
    result = run_diagrams("題材", spec, client)
    assert list(result["slides"]) == ["3"]
    assert result["slides"]["3"]["type"] == "flow"
    assert result["unsupported"] == [6]
    assert result["failed"] == []
    assert result["calls"] == 1


def test_write_diagram_metrics_has_counts_only(tmp_path):
    result = {
        "slides": {"3": {"type": "flow", "steps": ["秘密の手順", "二つ目"]}},
        "failed": [8],
        "unsupported": [6],
        "calls": 3,
    }
    path = tmp_path / "docs" / "diagram_metrics.md"
    write_diagram_metrics(path, "題材", result, "fake-model", date(2026, 12, 24))
    text = path.read_text(encoding="utf-8")
    assert "秘密" not in text
    assert "図の指定があるスライド: 3 枚" in text
    assert "flow 1 / table 0" in text
    