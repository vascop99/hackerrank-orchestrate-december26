"""Messages clients for Anthropic and DeepSeek, with shared usage accounting."""

from __future__ import annotations

import json
import os
import threading
from dataclasses import dataclass, field
from decimal import Decimal
from time import sleep
from types import SimpleNamespace
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .trace import ModelUsage

PROVIDER_MODELS = {"anthropic": "claude-opus-5-5", "deepseek": "deepseek-flash"}
DEFAULT_EFFORT = os.environ.get("CAMPAIGN_AGENT_EFFORT", "medium")
DEEPSEEK_MESSAGES_URL = "https://api.deepseek.com/anthropic/v1/messages"


def default_model(provider: str) -> str:
    return os.environ.get("CAMPAIGN_AGENT_MODEL") or PROVIDER_MODELS[provider]

# USD per million tokens: input, output, cache write (5-minute TTL), cache read.
# First-party list prices as of 2026-11; cache figures marked * are estimates
# (1.25x input for writes; 10% of input for the Haiku read price).
PRICES: dict[str, tuple[Decimal, Decimal, Decimal, Decimal]] = {
    "claude-opus-5-5": (Decimal("4"), Decimal("20"), Decimal("5"), Decimal("0.20")),
    "claude-sonnet-5-5": (Decimal("2"), Decimal("10"), Decimal("2.5"), Decimal("0.10")),
    "claude-haiku-5-5": (Decimal("0.10"), Decimal("0.50"), Decimal("0.125"), Decimal("0.01")),
    # DeepSeek estimates use published peak rates. Cache creation is currently zero.
    "deepseek-flash": (Decimal("0.30"), Decimal("1.20"), Decimal("0.30"), Decimal("0.006")),
    "deepseek-v4-pro": (Decimal("1.32"), Decimal("3.96"), Decimal("1.32"), Decimal("0.044")),
}
# Models that accept the server-side refusal fallback (`fallbacks: "default"`).
_FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5"}
_MILLION = Decimal(1_000_000)


def _deepseek_family(model: str) -> str:
    name = model.lower().partition("[")[0]
    aliases = {"deepseek-flash", "deepseek-v4-flash", "deepseek-v4-flash-vision-exp"}
    if name in aliases or name.startswith("deepseek-v4.1-flash-"):
        return "deepseek-flash"
    if name.startswith("deepseek-v4-pro"):
        return "deepseek-v4-pro"
    return name


def estimate_cost(model: str, input_tokens: int, output_tokens: int,
                  cache_write: int = 0, cache_read: int = 0) -> Decimal:
    price = PRICES.get(model)
    if price is None:
        return Decimal(0)
    p_in, p_out, p_write, p_read = price
    total = (input_tokens * p_in + output_tokens * p_out + cache_write * p_write + cache_read * p_read) / _MILLION
    return total.quantize(Decimal("0.000001"))


class LLMUnavailable(RuntimeError):
    """The model is unavailable or the request could not be served."""


@dataclass
class LLMClient:
    model: str = ""
    effort: str = DEFAULT_EFFORT
    max_tokens: int = 16000
    max_retries: int = 4
    provider: str = "anthropic"
    _client: object = field(default=None, init=False, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.provider not in PROVIDER_MODELS:
            raise ValueError(f"Unsupported model provider: {self.provider}")
        self.model = self.model or default_model(self.provider)
        if self.provider == "deepseek" and not self.model.startswith("deepseek-"):
            raise ValueError("With --provider deepseek, use a DeepSeek model such as --model deepseek-flash")

    @property
    def supports_images(self) -> bool:
        return self.provider == "anthropic" or _deepseek_family(self.model) == "deepseek-flash"

    def check_configuration(self) -> None:
        if self.provider == "deepseek":
            self._deepseek_key()

    @staticmethod
    def _deepseek_key() -> str:
        key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
        if not key:
            raise LLMUnavailable("Set DEEPSEEK_API_KEY before running with --provider deepseek")
        return key

    def _sdk(self, anthropic):
        with self._lock:
            if self._client is None:
                self._client = anthropic.Anthropic(max_retries=self.max_retries)
            return self._client

    def create(self, *, system: str, messages: list, tools: list | None = None,
               usage_sink: list[ModelUsage] | None = None, purpose: str = "") -> object:
        """Make one provider call and return content blocks for the shared tool loop."""
        if self.provider == "deepseek":
            response = self._deepseek_create(system, messages, tools)
        else:
            response = self._anthropic_create(system, messages, tools)
        if usage_sink is not None:
            usage_sink.append(self.usage_of(response, purpose))
        return response

    def _anthropic_create(self, system: str, messages: list, tools: list | None):
        try:
            import anthropic
        except ImportError as error:
            raise LLMUnavailable("The 'anthropic' package is not installed (pip install anthropic)") from error
        client = self._sdk(anthropic)
        kwargs = dict(
            model=self.model,
            max_tokens=self.max_tokens,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=messages,
            cache_control={"type": "ephemeral"},  # auto-cache the latest block: later turns reuse the prefix
            output_config={"effort": self.effort},
        )
        if tools:
            kwargs["tools"] = tools
        try:
            if self.model in _FALLBACK_MODELS:
                response = client.beta.messages.create(
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
            else:
                response = client.messages.create(**kwargs)
        except anthropic.AuthenticationError as error:
            raise LLMUnavailable("Authentication failed: set ANTHROPIC_API_KEY or run `ant auth login`") from error
        except anthropic.BadRequestError as error:
            raise LLMUnavailable(f"Bad request: {error.message}") from error
        except anthropic.RateLimitError as error:
            raise LLMUnavailable("Rate limited after retries") from error
        except anthropic.APIStatusError as error:
            raise LLMUnavailable(f"API error {error.status_code}") from error
        except anthropic.APIConnectionError as error:
            raise LLMUnavailable("Network error reaching the API") from error

        return response

    def _deepseek_create(self, system: str, messages: list, tools: list | None):
        key = self._deepseek_key()
        effort = self.effort if self.effort in {"low", "high", "max"} else "high"
        payload = {"model": self.model, "max_tokens": self.max_tokens, "system": system, "messages": messages,
                   "output_config": {"effort": effort}}
        if tools:
            payload["tools"] = tools
        request = Request(DEEPSEEK_MESSAGES_URL, data=json.dumps(payload, default=_encode_block).encode("utf-8"),
                          headers={"Content-Type": "application/json"}, method="POST")
        # A redirect must not forward the key to another endpoint.
        request.add_unredirected_header("x-api-key", key)

        for attempt in range(self.max_retries + 1):
            try:
                with urlopen(request, timeout=180) as handle:
                    result = json.load(handle)
                return _decode_deepseek(result)
            except HTTPError as error:
                code = error.code
                with error:
                    if code in {401, 403}:
                        raise LLMUnavailable("DeepSeek authentication failed: check DEEPSEEK_API_KEY") from error
                    if code == 402:
                        raise LLMUnavailable("DeepSeek rejected the request for insufficient balance") from error
                    if attempt == self.max_retries or (code not in {408, 429} and code < 500):
                        raise LLMUnavailable(f"DeepSeek API error {code} for model {self.model}") from error
            except (URLError, TimeoutError) as error:
                if attempt == self.max_retries:
                    raise LLMUnavailable("Network error reaching DeepSeek") from error
            except (ValueError, KeyError, TypeError) as error:
                raise LLMUnavailable("DeepSeek returned an invalid Messages response") from error
            sleep(min(2 ** attempt, 8))

    def usage_of(self, response, purpose: str = "") -> ModelUsage:
        u = response.usage
        cache_write = getattr(u, "cache_creation_input_tokens", 0) or 0
        cache_read = getattr(u, "cache_read_input_tokens", 0) or 0
        model = getattr(response, "model", None) or self.model
        price_model = _deepseek_family(model) if self.provider == "deepseek" else model
        if self.provider == "deepseek" and price_model not in {"deepseek-flash", "deepseek-v4-pro"}:
            price_model = _deepseek_family(self.model)
        return ModelUsage(
            provider=self.provider,
            model=model,
            input_tokens=u.input_tokens or 0,
            output_tokens=u.output_tokens or 0,
            estimated_cost_usd=estimate_cost(price_model, u.input_tokens or 0, u.output_tokens or 0, cache_write, cache_read),
            cache_creation_input_tokens=cache_write,
            cache_read_input_tokens=cache_read,
            purpose=purpose,
        )


def _encode_block(block):
    if isinstance(block, SimpleNamespace):
        return vars(block)
    raise TypeError(f"Unsupported message value: {type(block).__name__}")


def _decode_deepseek(result: dict) -> SimpleNamespace:
    # Preserve the complete blocks for the next turn, including thinking and signatures.
    content = [SimpleNamespace(**block) for block in result["content"]]
    usage = result["usage"]
    return SimpleNamespace(content=content, stop_reason=result["stop_reason"], model=result.get("model"),
                           stop_details=result.get("stop_details"), usage=SimpleNamespace(**usage))


def response_text(response) -> str:
    return "".join(block.text for block in response.content if getattr(block, "type", "") == "text")
