import unicodedata

PT_CM = 2.54 / 72
ASCII_UNITS = 0.55
SPACE_UNITS = 0.3


def char_units(char: str) -> float:
    if char == " ":
        return SPACE_UNITS
    if unicodedata.east_asian_width(char) in ("W", "F", "A"):
        return 1.0
    return ASCII_UNITS


def text_units(text: str) -> float:
    return sum(char_units(char) for char in text)


def wrap_line_count(text: str, units_per_line: float) -> int:
    if units_per_line <= 0:
        raise ValueError("units_per_line は正の値にしてください")
    total = 0
    for paragraph in text.split("\n"):
        lines = 1
        used = 0.0
        for char in paragraph:
            width = char_units(char)
            if used + width > units_per_line + 1e-9:
                lines += 1
                used = 0.0
            used += width
        total += lines
    return total


def box_capacity(
    width_cm: float,
    height_cm: float,
    font_pt: float,
    inset_x_cm: float = 0.25,
    inset_y_cm: float = 0.13,
    line_spacing: float = 1.4,
) -> tuple[float, int]:
    em = font_pt * PT_CM
    units = max((width_cm - 2 * inset_x_cm) / em, 0.0)
    lines = max(int((height_cm - 2 * inset_y_cm) / (em * line_spacing) + 1e-9), 0)
    return units, lines


def fits(
    text: str,
    width_cm: float,
    height_cm: float,
    font_pt: float,
    inset_x_cm: float = 0.25,
    inset_y_cm: float = 0.13,
    line_spacing: float = 1.4,
) -> bool:
    units, lines = box_capacity(width_cm, height_cm, font_pt, inset_x_cm, inset_y_cm, line_spacing)
    if units <= 0 or lines <= 0:
        return False
    return wrap_line_count(text, units) <= lines
