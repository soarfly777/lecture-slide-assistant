import hashlib
import json
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from lsa.fetch import CACHE_DIR as WEB_CACHE_DIR
from lsa.fetch import normalize_url
from lsa.refdoc import RefPage
from lsa.sources import SourceRecord

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE_DIR = ROOT / "data" / "evidence"
MAX_SECTION_CHARS = 1500
BM25_K1 = 1.5
BM25_B = 0.75
_WORD = re.compile(r"[a-z0-9_]+")
_CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uff66-\uff9f]+")


@dataclass(frozen=True)
class EvidenceItem:
    id: str
    kind: str
    source: str
    locator: str
    chars: int
    sha256: str
    text: str = field(default="", repr=False, compare=False)

    def to_index(self) -> dict:
        return {
            "id": self.id,
            "kind": self.kind,
            "source": self.source,
            "locator": self.locator,
            "chars": self.chars,
            "sha256": self.sha256,
        }


@dataclass(frozen=True)
class EvidenceStats:
    ref: int
    section: int
    point: int
    without_text: list[str]


def make_item(item_id: str, kind: str, source: str, locator: str, text: str) -> EvidenceItem:
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return EvidenceItem(
        id=item_id,
        kind=kind,
        source=source,
        locator=locator,
        chars=len(text),
        sha256=digest,
        text=text,
    )


def split_sections(text: str, max_chars: int = MAX_SECTION_CHARS) -> list[str]:
    sections: list[str] = []
    current: list[str] = []
    size = 0

    def flush() -> None:
        nonlocal current, size
        if current:
            sections.append("\n".join(current))
        current = []
        size = 0

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#") and current:
            flush()
        while len(line) > max_chars:
            flush()
            sections.append(line[:max_chars])
            line = line[max_chars:]
        if size + len(line) + 1 > max_chars and current:
            flush()
        current.append(line)
        size += len(line) + 1
    flush()
    return sections


def ref_items(topic_id: str, pages: list[RefPage]) -> list[EvidenceItem]:
    docs: list[str] = []
    for page in pages:
        if page.doc not in docs:
            docs.append(page.doc)
    items = []
    for page in pages:
        if not page.text.strip():
            continue
        if len(docs) > 1:
            item_id = f"ref:{topic_id}:d{docs.index(page.doc) + 1}:p{page.page}"
        else:
            item_id = f"ref:{topic_id}:p{page.page}"
        items.append(make_item(item_id, "ref", page.doc, str(page.page), page.text))
    return items


def section_items(source_id: str, text: str, max_chars: int = MAX_SECTION_CHARS) -> list[EvidenceItem]:
    return [
        make_item(f"{source_id}#s{number}", "section", source_id, str(number), section)
        for number, section in enumerate(split_sections(text, max_chars), start=1)
    ]


def point_items(record: SourceRecord) -> list[EvidenceItem]:
    return [
        make_item(f"{record.id}#k{number}", "point", record.id, str(number), point)
        for number, point in enumerate(record.key_points, start=1)
        if point.strip()
    ]


def index_path(topic_id: str) -> Path:
    return EVIDENCE_DIR / topic_id / "index.jsonl"


def load_web_texts(cache_dir=None) -> dict[str, str]:
    directory = Path(cache_dir) if cache_dir else WEB_CACHE_DIR
    texts: dict[str, str] = {}
    if not directory.is_dir():
        return texts
    for path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            text = data["text"]
            urls = [data["url"], data["final_url"]]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if not isinstance(text, str):
            continue
        for url in urls:
            if isinstance(url, str) and url:
                texts[normalize_url(url)] = text
    return texts


def build_topic_evidence(
    topic_id: str,
    pages: list[RefPage],
    records: list[SourceRecord],
    web_texts: dict[str, str],
) -> tuple[list[EvidenceItem], EvidenceStats]:
    items = ref_items(topic_id, pages)
    ref_count = len(items)
    section_count = 0
    point_count = 0
    without_text: list[str] = []
    for record in sorted(records, key=lambda item: item.id):
        points = point_items(record)
        items.extend(points)
        point_count += len(points)
        text = web_texts.get(normalize_url(record.url))
        if not text:
            without_text.append(record.url)
            continue
        sections = section_items(record.id, text)
        items.extend(sections)
        section_count += len(sections)
    stats = EvidenceStats(
        ref=ref_count,
        section=section_count,
        point=point_count,
        without_text=without_text,
    )
    return items, stats


def tokenize(text: str) -> list[str]:
    lowered = text.lower()
    tokens = [word for word in _WORD.findall(lowered) if len(word) >= 2]
    for run in _CJK.findall(lowered):
        if len(run) == 1:
            tokens.append(run)
        else:
            tokens.extend(run[i : i + 2] for i in range(len(run) - 1))
    return tokens


class EvidenceIndex:
    def __init__(self, items: list[EvidenceItem]) -> None:
        self.items = {item.id: item for item in items}
        self._tokens = {item.id: Counter(tokenize(item.text)) for item in items}
        self._lengths = {key: sum(counter.values()) for key, counter in self._tokens.items()}
        total = sum(self._lengths.values())
        self._avg = total / len(items) if items else 0.0
        self._df: Counter = Counter()
        for counter in self._tokens.values():
            self._df.update(counter.keys())

    def search(self, query: str, k: int = 5) -> list[tuple[EvidenceItem, float]]:
        terms = set(tokenize(query))
        count = len(self.items)
        scored = []
        for item_id, counter in self._tokens.items():
            length = self._lengths[item_id] or 1
            score = 0.0
            for term in terms:
                tf = counter.get(term, 0)
                if not tf:
                    continue
                df = self._df[term]
                idf = math.log(1 + (count - df + 0.5) / (df + 0.5))
                norm = tf + BM25_K1 * (1 - BM25_B + BM25_B * length / self._avg)
                score += idf * tf * (BM25_K1 + 1) / norm
            if score > 0:
                scored.append((score, item_id))
        scored.sort(key=lambda pair: (-pair[0], pair[1]))
        return [(self.items[item_id], score) for score, item_id in scored[:k]]


def write_index(path, items: list[EvidenceItem]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        json.dumps(item.to_index(), ensure_ascii=False, sort_keys=True)
        for item in sorted(items, key=lambda item: item.id)
    ]
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(rows) + ("\n" if rows else ""))


def read_index(path) -> list[dict]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]
