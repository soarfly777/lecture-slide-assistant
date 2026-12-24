import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from lsa.config import load_topic
from lsa.outline import OUTPUT_DIR, RESULTS_DIR, parse_json_object
from lsa.textfit import text_units

FLOW_STEPS = (2, 5)
FLOW_UNITS = 14.0
TABLE_COLS = (2, 4)
TABLE_ROWS = (1, 5)
HEADER_UNITS = 10.0
CELL_UNITS = 16.0
_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_.\-]*|[0-9]+")

SYSTEM = "\n".join(
    [
        "あなたは、講義スライドの図のデータを作るアシスタントです。",
        "与えられた箇条書きとノートの内容だけを、図(手順・表)の形に整理して、JSONで出力します。",
        "規則:",
        "1. 新しい事実・固有名詞・数値・コマンド・日付を足さない(箇条書きとノートにある語だけを使う)。",
        "2. 文字数の上限を守る。短い名詞句・動詞句にする。",
        "3. 出力はJSONのみ。",
    ]
)

SCHEMAS = {
    "flow": (
        '出力形式: {"diagram": {"steps": ["手順1", "手順2", "手順3"]}}\n'
        f"手順は{FLOW_STEPS[0]}〜{FLOW_STEPS[1]}個。各{FLOW_UNITS:.0f}字以内。順序のある流れとして整理する。"
    ),
    "table": (
        '出力形式: {"diagram": {"header": ["観点", "内容A"], "rows": [["項目1", "説明"]]}}\n'
        f"列は{TABLE_COLS[0]}〜{TABLE_COLS[1]}個、行は{TABLE_ROWS[0]}〜{TABLE_ROWS[1]}個。"
        f"見出しは各{HEADER_UNITS:.0f}字以内、セルは各{CELL_UNITS:.0f}字以内。各行の個数は見出しと同じにする。"
    ),
}


def slide_tokens(slide: dict) -> set[str]:
    parts = [slide.get("title") or "", *(slide.get("blocks") or []), slide.get("notes") or ""]
    return {token.lower().rstrip(".-_") for token in _TOKEN.findall("\n".join(parts))}


def _texts(kind: str, data: dict) -> list[str]:
    if kind == "flow":
        return list(data.get("steps") or [])
    return [*(data.get("header") or []), *(cell for row in data.get("rows") or [] for cell in row)]


def check_diagram(kind: str, data, slide: dict) -> list[str]:
    if not isinstance(data, dict):
        return ["diagram がオブジェクトではありません"]
    problems: list[str] = []
    if kind == "flow":
        steps = data.get("steps")
        if not isinstance(steps, list) or not all(isinstance(item, str) and item.strip() for item in steps):
            return ["steps は空でない文字列の配列にしてください"]
        if not FLOW_STEPS[0] <= len(steps) <= FLOW_STEPS[1]:
            problems.append(f"手順は{FLOW_STEPS[0]}〜{FLOW_STEPS[1]}個にしてください({len(steps)}個)")
        for step in steps:
            if text_units(step) > FLOW_UNITS:
                problems.append(f"手順「{step}」が長すぎます")
    else:
        header, rows = data.get("header"), data.get("rows")
        if not isinstance(header, list) or not isinstance(rows, list):
            return ["header と rows は配列にしてください"]
        if not all(isinstance(item, str) and item.strip() for item in header):
            return ["header は空でない文字列の配列にしてください"]
        if not all(isinstance(row, list) and all(isinstance(cell, str) and cell.strip() for cell in row) for row in rows):
            return ["rows は空でない文字列の配列の配列にしてください"]
        if not TABLE_COLS[0] <= len(header) <= TABLE_COLS[1]:
            problems.append(f"列は{TABLE_COLS[0]}〜{TABLE_COLS[1]}個にしてください({len(header)}個)")
        if not TABLE_ROWS[0] <= len(rows) <= TABLE_ROWS[1]:
            problems.append(f"行は{TABLE_ROWS[0]}〜{TABLE_ROWS[1]}個にしてください({len(rows)}個)")
        if any(len(row) != len(header) for row in rows):
            problems.append("各行の個数を見出しと同じにしてください")
        problems += [f"見出し「{item}」が長すぎます" for item in header if text_units(item) > HEADER_UNITS]
        problems += [f"セル「{cell}」が長すぎます" for row in rows for cell in row if text_units(cell) > CELL_UNITS]
    allowed = slide_tokens(slide)
    used = {token.lower().rstrip(".-_") for text in _texts(kind, data) for token in _TOKEN.findall(text)}
    missing = sorted(token for token in used - allowed if len(token) >= 2)
    if missing:
        problems.append("箇条書き・ノートにない語があります: " + ", ".join(missing))
    return problems


def build_prompt(topic_title: str, slide: dict, kind: str, problems: list[str]) -> str:
    lines = [f"題材: {topic_title}", f"スライドの題名: {slide['title']}", "箇条書き:"]
    lines += [f"- {block}" for block in slide.get("blocks") or []]
    if slide.get("notes"):
        lines += ["講師ノート:", slide["notes"]]
    lines += ["", SCHEMAS[kind]]
    if problems:
        lines += ["", "前回の問題点(直してください):", *[f"- {item}" for item in problems]]
    return "\n".join(lines)


def generate_diagram(llm, topic_title: str, slide: dict, kind: str):
    problems: list[str] = []
    calls = 0
    for attempt in range(2):
        response = llm.generate(
            build_prompt(topic_title, slide, kind, problems),
            system=SYSTEM,
            json_mode=True,
            temperature=0.2,
            cache_tag=f"diagram-{slide['no']}-{attempt}",
        )
        calls += 1
        try:
            data = parse_json_object(response.text).get("diagram")
        except ValueError as error:
            problems = [str(error)]
            continue
        problems = check_diagram(kind, data, slide)
        if not problems:
            return data, [], calls
    return None, problems, calls


def run_diagrams(topic_title: str, spec: dict, llm) -> dict:
    result: dict = {"slides": {}, "failed": [], "unsupported": [], "calls": 0}
    for slide in sorted(spec["slides"], key=lambda item: item["no"]):
        kind = slide.get("diagram")
        if slide.get("role") != "body" or kind in (None, "none"):
            continue
        if kind == "chart":
            result["unsupported"].append(slide["no"])
            continue
        shape = "flow" if kind == "flow" else "table"
        data, _, calls = generate_diagram(llm, topic_title, slide, shape)
        result["calls"] += calls
        if data is None:
            result["failed"].append(slide["no"])
        else:
            result["slides"][str(slide["no"])] = {"type": shape, **data}
    return result


def diagram_json_path(topic_id: str) -> Path:
    return OUTPUT_DIR / f"diagram_{topic_id}.json"


def diagram_metrics_path(topic_id: str) -> Path:
    return RESULTS_DIR / topic_id / "diagram_metrics.md"


def write_diagram_json(path, topic_id: str, result: dict) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({"topic": topic_id, **result}, ensure_ascii=False, indent=2) + "\n")


def write_diagram_metrics(path, topic_title: str, result: dict, model: str, today: date) -> None:
    kinds = [item["type"] for item in result["slides"].values()]
    total = len(kinds) + len(result["failed"]) + len(result["unsupported"])
    lines = [
        f"# 図のデータ生成の指標: {topic_title}",
        "",
        f"- 出力日: {today.isoformat()}",
        f"- 生成モデル: {model}",
        "- 本ファイルは件数のみを含む",
        f"- 図の指定があるスライド: {total} 枚",
        f"- 生成できた: {len(kinds)} 枚(flow {kinds.count('flow')} / table {kinds.count('table')})",
        f"- 生成できず、番号リストにした: {len(result['failed'])} 枚",
        f"- 未対応の種類(chart): {len(result['unsupported'])} 枚",
        f"- LLMの呼び出し回数: {result['calls']}",
    ]
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")


def main(argv=None) -> int:
    from dotenv import load_dotenv

    from lsa.llm import LLMClient

    load_dotenv()
    parser = argparse.ArgumentParser(prog="lsa.diagram")
    parser.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    args = parser.parse_args(argv)
    topic = load_topic(args.topic)
    spec_path = OUTPUT_DIR / f"spec_{topic.id}.json"
    if not spec_path.exists():
        print(f"スライド仕様がありません。先に lsa write を実行してください: {spec_path}")
        return 1
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    llm = LLMClient.from_env()
    result = run_diagrams(topic.title, spec, llm)
    print(
        f"topic={topic.id} generated={len(result['slides'])} failed={result['failed']} "
        f"unsupported={result['unsupported']} calls={result['calls']}"
    )
    write_diagram_json(diagram_json_path(topic.id), topic.id, result)
    write_diagram_metrics(diagram_metrics_path(topic.id), topic.title, result, llm.model, date.today())
    print(f"wrote {diagram_json_path(topic.id)} (コミットしない)")
    print(f"wrote {diagram_metrics_path(topic.id)}")
    print(f"llm_spent_usd={llm.guard.spent():.6f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
    