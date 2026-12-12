import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lsa.llm import LLMClient  # noqa: E402


def main() -> None:
    client = LLMClient.from_env()
    tag = f"smoke-{int(time.time())}"
    for i in (1, 2):
        r = client.generate("「OK」とだけ返してください。", cache_tag=tag)
        print(
            f"[{i}] text={r.text.strip()} cached={r.cached} "
            f"in={r.input_tokens} out={r.output_tokens}"
        )
    print(f"spent_usd={client.guard.spent():.6f} stop_line={client.guard.stop_line:.2f}")


if __name__ == "__main__":
    main()
    