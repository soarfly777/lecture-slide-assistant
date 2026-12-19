import hashlib
import io
import json
import os
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / "data" / "cache" / "refdocs"
SPARSE_CHARS = 80


@dataclass(frozen=True)
class RefPage:
    doc: str
    page: int
    text: str


def materials_dir() -> Path:
    value = os.getenv("LSA_MATERIALS_DIR")
    if not value:
        raise ValueError("LSA_MATERIALS_DIR が設定されていません(.env を確認)")
    path = Path(value)
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()


def pages_from_reader(doc: str, reader) -> list[RefPage]:
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        raw = page.extract_text() or ""
        text = "\n".join(line.strip() for line in raw.splitlines() if line.strip())
        pages.append(RefPage(doc=doc, page=number, text=text))
    return pages


def load_pdf_pages(path: Path, *, cache_dir: Path = CACHE_DIR, reader_factory=PdfReader) -> list[RefPage]:
    data = Path(path).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    cache_file = Path(cache_dir) / f"{digest}.json"
    if cache_file.exists():
        items = json.loads(cache_file.read_text(encoding="utf-8"))
        return [RefPage(doc=Path(path).name, page=i["page"], text=i["text"]) for i in items]
    reader = reader_factory(io.BytesIO(data))
    pages = pages_from_reader(Path(path).name, reader)
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    payload = [{"page": p.page, "text": p.text} for p in pages]
    cache_file.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return pages


def load_reference_pages(
    reference_files: list[str], *, base_dir: Path | None = None, cache_dir: Path = CACHE_DIR
) -> list[RefPage]:
    base = Path(base_dir) if base_dir else materials_dir()
    pages: list[RefPage] = []
    for name in reference_files:
        path = base / name
        if not path.is_file():
            raise FileNotFoundError(f"参考資料が見つかりません: {path}(LSA_MATERIALS_DIR を確認)")
        pages.extend(load_pdf_pages(path, cache_dir=cache_dir))
    return pages


def summarize(pages: list[RefPage]) -> dict[str, dict]:
    result: dict[str, dict] = {}
    for page in pages:
        info = result.setdefault(page.doc, {"pages": 0, "chars": 0, "sparse": []})
        info["pages"] += 1
        info["chars"] += len(page.text)
        if len(page.text) < SPARSE_CHARS:
            info["sparse"].append(page.page)
    return result
