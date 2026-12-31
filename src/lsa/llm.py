import hashlib
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol

from dotenv import load_dotenv

from lsa.budget import BudgetGuard, Price, load_price

ROOT = Path(__file__).resolve().parents[2]
PRICING_PATH = ROOT / "configs" / "pricing.json"
CACHE_DIR = ROOT / "data" / "cache" / "llm"
RETRIABLE_CODES = {429, 500, 502, 503, 504}


@dataclass(frozen=True)
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int
    cached: bool = False


class Backend(Protocol):
    def generate(
        self,
        *,
        model: str,
        prompt: str,
        system: str | None,
        json_mode: bool,
        temperature: float,
    ) -> LLMResult: ...

RETRIABLE_ERROR_NAMES = frozenset(
    {
        "ReadError",
        "WriteError",
        "ConnectError",
        "ConnectTimeout",
        "ReadTimeout",
        "PoolTimeout",
        "RemoteProtocolError",
        "NetworkError",
        "TimeoutException",
        "TransportError",
    }
)


def _is_connection_error(exc: BaseException | None) -> bool:
    depth = 0
    while exc is not None and depth < 5:
        if isinstance(exc, (ConnectionError, TimeoutError)):
            return True
        if any(cls.__name__ in RETRIABLE_ERROR_NAMES for cls in type(exc).__mro__):
            return True
        exc = exc.__cause__ or exc.__context__
        depth += 1
    return False


def is_retriable(exc: Exception) -> bool:
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    return code in RETRIABLE_CODES or _is_connection_error(exc)


class GeminiBackend:
    def __init__(self, api_key: str | None = None) -> None:
        from google import genai

        self._client = genai.Client(api_key=api_key or os.environ["GEMINI_API_KEY"])

    def generate(
        self,
        *,
        model: str,
        prompt: str,
        system: str | None,
        json_mode: bool,
        temperature: float,
    ) -> LLMResult:
        from google.genai import types

        config = types.GenerateContentConfig(
            temperature=temperature,
            system_instruction=system,
            response_mime_type="application/json" if json_mode else None,
        )
        res = self._client.models.generate_content(
            model=model, contents=prompt, config=config
        )
        usage = res.usage_metadata
        input_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
        total_tokens = int(getattr(usage, "total_token_count", 0) or 0)
        output_tokens = max(total_tokens - input_tokens, 0)
        return LLMResult(res.text or "", input_tokens, output_tokens)


class LLMClient:
    def __init__(
        self,
        backend: Backend,
        model: str,
        price: Price,
        guard: BudgetGuard,
        cache_dir: Path = CACHE_DIR,
        rpm: int = 12,
        max_retries: int = 4,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if rpm <= 0:
            raise ValueError("rpm は正の整数にしてください")
        self.backend = backend
        self.model = model
        self.price = price
        self.guard = guard
        self.cache_dir = Path(cache_dir)
        self.min_interval = 60.0 / rpm
        self.max_retries = max_retries
        self.clock = clock
        self.sleep = sleep
        self._last: float | None = None

    @classmethod
    def from_env(cls, model: str | None = None) -> "LLMClient":
        load_dotenv()
        model = model or os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite"
        price = load_price(PRICING_PATH, model)
        guard = BudgetGuard.from_env()
        rpm = int(os.getenv("LSA_LLM_RPM") or "12")
        return cls(GeminiBackend(), model, price, guard, rpm=rpm)

    def _key(
        self,
        prompt: str,
        system: str | None,
        json_mode: bool,
        temperature: float,
        cache_tag: str,
    ) -> str:
        payload = json.dumps(
            [self.model, prompt, system, json_mode, temperature, cache_tag],
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _read_cache(self, key: str) -> LLMResult | None:
        path = self.cache_dir / f"{key}.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return LLMResult(
            data["text"], data["input_tokens"], data["output_tokens"], cached=True
        )

    def _write_cache(self, key: str, result: LLMResult) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path = self.cache_dir / f"{key}.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(
                {
                    "text": result.text,
                    "input_tokens": result.input_tokens,
                    "output_tokens": result.output_tokens,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        tmp.replace(path)

    def _wait(self) -> None:
        if self._last is not None:
            delta = self.clock() - self._last
            if delta < self.min_interval:
                self.sleep(self.min_interval - delta)
        self._last = self.clock()

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        json_mode: bool = False,
        temperature: float = 0.2,
        cache_tag: str = "default",
    ) -> LLMResult:
        key = self._key(prompt, system, json_mode, temperature, cache_tag)
        hit = self._read_cache(key)
        if hit is not None:
            return hit
        for attempt in range(self.max_retries + 1):
            self.guard.check()
            self._wait()
            try:
                result = self.backend.generate(
                    model=self.model,
                    prompt=prompt,
                    system=system,
                    json_mode=json_mode,
                    temperature=temperature,
                )
            except Exception as exc:
                if is_retriable(exc) and attempt < self.max_retries:
                    self.sleep(min(2**attempt * 2, 60))
                    continue
                raise
            self.guard.record(
                self.model, result.input_tokens, result.output_tokens, self.price
            )
            self._write_cache(key, result)
            return result
        raise RuntimeError("到達しないはずの分岐です")
    