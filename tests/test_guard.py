from lsa.factcheck import ClaimVerdict
from lsa.guard import MASK, mask_copied_claims


def _verdict(text):
    return ClaimVerdict("C3-1", 3, 1, text, "other", "supported", [], "", False, [], [])


def test_mask_copied_claims_hides_only_long_matches():
    source = "これは配布資料に書かれている長い文章であり三十文字を超える内容です。"
    masked, hidden = mask_copied_claims([_verdict(source), _verdict("短い主張")], [source])
    assert hidden == 1
    assert masked[0].text == MASK
    assert masked[1].text == "短い主張"
    