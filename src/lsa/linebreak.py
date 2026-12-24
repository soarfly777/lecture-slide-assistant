from pptx.util import Emu

from lsa.template_lib import set_shape_lines
from lsa.textfit import box_capacity, char_units, text_units, wrap_line_count

WRAP_MARGIN = 0.92
_NO_BREAK_BEFORE = "、。，．）」』】!?！？"
_BREAK_AFTER = "、。"
_PARSER = None


def _is_hiragana(char: str) -> bool:
    return "\u3040" <= char <= "\u309f"


def heuristic_phrases(text: str) -> list[str]:
    chunks: list[str] = []
    current = ""
    for char in text:
        if current and _is_hiragana(current[-1]) and not _is_hiragana(char) and char not in _NO_BREAK_BEFORE:
            chunks.append(current)
            current = ""
        current += char
        if char in _BREAK_AFTER:
            chunks.append(current)
            current = ""
    if current:
        chunks.append(current)
    return chunks


def phrases(text: str) -> list[str]:
    global _PARSER
    try:
        import budoux
    except ImportError:
        return heuristic_phrases(text)
    if _PARSER is None:
        _PARSER = budoux.load_default_japanese_parser()
    return _PARSER.parse(text)


def wrap_lines(text: str, units_per_line: float, chunker=phrases) -> list[str]:
    if units_per_line <= 0:
        raise ValueError("units_per_line は正の値にしてください")
    limit = units_per_line + 1e-9
    lines: list[str] = []
    for paragraph in text.split("\n"):
        line = ""
        used = 0.0
        for chunk in chunker(paragraph):
            width = text_units(chunk)
            if line and used + width > limit:
                lines.append(line)
                line = ""
                used = 0.0
            if width > limit:
                for char in chunk:
                    unit = char_units(char)
                    if line and used + unit > limit:
                        lines.append(line)
                        line = ""
                        used = 0.0
                    line += char
                    used += unit
                continue
            line += chunk
            used += width
        lines.append(line)
    return lines


def _holders(shape):
    if shape.has_table:
        table = shape.table
        for row in table.rows:
            for index, cell in enumerate(row.cells):
                yield cell, table.columns[index].width, row.height
    elif shape.has_text_frame:
        yield shape, shape.width, shape.height


def _wrap_holder(holder, width, height) -> bool:
    paragraphs = holder.text_frame.paragraphs
    if len(paragraphs) != 1:
        return False
    runs = paragraphs[0].runs
    if len(runs) != 1 or runs[0].font.size is None:
        return False
    text = runs[0].text
    if not text:
        return False
    units, max_lines = box_capacity(Emu(width).cm, Emu(height).cm, runs[0].font.size.pt)
    units *= WRAP_MARGIN
    if units <= 0 or wrap_line_count(text, units) <= 1:
        return False
    lines = wrap_lines(text, units)
    if len(lines) > max_lines:
        return False
    set_shape_lines(holder, lines)
    return True


def apply_phrase_wrap(prs, skip: int, names: set[str]) -> int:
    wrapped = 0
    for number, slide in enumerate(prs.slides):
        if number < skip:
            continue
        for shape in slide.shapes:
            if shape.name not in names:
                continue
            for holder, width, height in _holders(shape):
                if _wrap_holder(holder, width, height):
                    wrapped += 1
    return wrapped
