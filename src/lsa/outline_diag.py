import argparse
import json
import re
import sys

from lsa.config import load_topic
from lsa.evidence import ref_items
from lsa.outline import outline_json_path
from lsa.refdoc import load_reference_pages

PAGE = re.compile(r"^ref:[^:]+:(?:(d\d+):)?p(\d+)$")


def ref_page_key(evidence_id: str) -> tuple[str, int] | None:
    match = PAGE.match(evidence_id)
    if not match:
        return None
    return (match.group(1) or "", int(match.group(2)))


def fmt(key: tuple[str, int]) -> str:
    return f"{key[0]}:p{key[1]}" if key[0] else f"p{key[1]}"


def chapter_stats(slides: list[dict]) -> list[dict]:
    stats: list[dict] = []
    current: dict | None = None
    last_min: tuple[str, int] | None = None
    for slide in slides:
        role = slide.get("role")
        if role == "chapter":
            current = {"chapter": len(stats) + 1, "body": 0, "pages": set(), "unordered": 0}
            stats.append(current)
            last_min = None
        elif role == "body" and current is not None:
            current["body"] += 1
            raw = [ref_page_key(value) for value in slide.get("evidence_ids", [])]
            keys = [key for key in raw if key]
            if keys:
                first = min(keys)
                if last_min is not None and first < last_min:
                    current["unordered"] += 1
                last_min = first
                current["pages"].update(keys)
    for item in stats:
        item["pages"] = sorted(item["pages"])
    return stats


def overlapping_chapters(stats: list[dict]) -> list[tuple[int, int]]:
    pairs: list[tuple[int, int]] = []
    for index, left in enumerate(stats):
        for right in stats[index + 1 :]:
            if left["pages"] and right["pages"] and max(left["pages"]) > min(right["pages"]):
                pairs.append((left["chapter"], right["chapter"]))
    return pairs


def unused_pages(slides: list[dict], ref_ids: set[str]) -> list[tuple[str, int]]:
    used = {value for slide in slides for value in slide.get("evidence_ids", [])}
    keys = [ref_page_key(value) for value in sorted(ref_ids - used)]
    return sorted(key for key in keys if key)


def main(argv=None) -> int:
    from dotenv import load_dotenv

    load_dotenv()
    parser = argparse.ArgumentParser(prog="lsa.outline_diag")
    parser.add_argument("--topic", required=True, help="題材設定TOMLのパス")
    args = parser.parse_args(argv)
    topic = load_topic(args.topic)
    path = outline_json_path(topic.id)
    if not path.exists():
        print(f"構成案がありません: {path}")
        return 1
    slides = json.loads(path.read_text(encoding="utf-8"))["slides"]
    pages = load_reference_pages(topic.reference_files)
    ref_ids = {item.id for item in ref_items(topic.id, pages)}
    stats = chapter_stats(slides)
    print(f"topic={topic.id} chapters={len(stats)} body={sum(item['body'] for item in stats)}")
    for item in stats:
        used = item["pages"]
        span = f"{fmt(used[0])}-{fmt(used[-1])}" if used else "なし"
        listed = ",".join(fmt(key) for key in used)
        print(
            f"  章{item['chapter']} 本文{item['body']}枚 範囲 {span} "
            f"逆順{item['unordered']} ページ {listed}"
        )
    pairs = overlapping_chapters(stats)
    labels = ", ".join(f"章{a}-章{b}" for a, b in pairs) or "なし"
    print(f"範囲が重なる章: {labels}")
    unused = unused_pages(slides, ref_ids)
    print(f"未使用ページ {len(unused)}/{len(ref_ids)}: " + ",".join(fmt(key) for key in unused))
    return 0


if __name__ == "__main__":
    sys.exit(main())
    