from dataclasses import replace

from lsa.factcheck import ClaimVerdict
from lsa.sources import is_verbatim

MASK = "(配布資料・出典の文と一致するため非掲載)"


def mask_copied_claims(
    verdicts: list[ClaimVerdict], source_texts: list[str]
) -> tuple[list[ClaimVerdict], int]:
    masked: list[ClaimVerdict] = []
    hidden = 0
    for item in verdicts:
        if any(is_verbatim(item.text, text) for text in source_texts):
            item = replace(item, text=MASK)
            hidden += 1
        masked.append(item)
    return masked, hidden
