import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


class BudgetExceeded(RuntimeError):
    pass


@dataclass(frozen=True)
class Price:
    input_per_m: float
    output_per_m: float


def load_price(path: Path, model: str) -> Price:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    entry = data.get("models", {}).get(model)
    if entry is None:
        raise ValueError(f"価格表にモデルがありません: {model}")
    if entry.get("input_per_m") is None or entry.get("output_per_m") is None:
        raise ValueError(f"価格が未設定です: {model}")
    return Price(float(entry["input_per_m"]), float(entry["output_per_m"]))


def _month_key() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


class BudgetGuard:
    def __init__(self, limit_usd: float, ledger_path: Path, stop_ratio: float = 0.8) -> None:
        if limit_usd <= 0:
            raise ValueError("limit_usd は正の値にしてください")
        if not 0 < stop_ratio <= 1:
            raise ValueError("stop_ratio は 0 より大きく 1 以下にしてください")
        self.limit_usd = limit_usd
        self.ledger_path = Path(ledger_path)
        self.stop_ratio = stop_ratio

    @classmethod
    def from_env(cls) -> "BudgetGuard":
        raw = os.environ.get("LSA_BUDGET_USD")
        if not raw:
            raise RuntimeError(
                "LSA_BUDGET_USD が未設定です。.env に LSA_BUDGET_USD=3 を追加してください"
            )
        limit = float(raw)
        ratio = float(os.getenv("LSA_BUDGET_STOP_RATIO") or "0.8")
        ledger = Path(os.getenv("LSA_LEDGER_PATH") or "output/usage_ledger.jsonl")
        return cls(limit, ledger, ratio)

    @property
    def stop_line(self) -> float:
        return self.limit_usd * self.stop_ratio

    def spent(self) -> float:
        if not self.ledger_path.exists():
            return 0.0
        month = _month_key()
        total = 0.0
        for line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec.get("month") == month:
                total += float(rec["cost_usd"])
        return total

    def check(self) -> None:
        spent = self.spent()
        if spent >= self.stop_line:
            raise BudgetExceeded(
                f"累計 {spent:.4f} USD が停止ライン {self.stop_line:.4f} USD "
                f"(上限 {self.limit_usd} USD の {self.stop_ratio:.0%}) に達しました。"
                "課金画面で状況を確認し、続ける場合は LSA_BUDGET_USD を手動で引き上げてください。"
            )

    def record(self, model: str, input_tokens: int, output_tokens: int, price: Price) -> float:
        cost = (input_tokens * price.input_per_m + output_tokens * price.output_per_m) / 1_000_000
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        rec = {
            "month": _month_key(),
            "ts": datetime.now(timezone.utc).isoformat(),
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_usd": cost,
        }
        with self.ledger_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return cost
    