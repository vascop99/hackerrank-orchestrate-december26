"""Thin Claude client: one place for model settings, caching and token/cost accounting.

Credentials are resolved by the Anthropic SDK from the environment
(`ANTHROPIC_API_KEY`, or an `ant auth login` profile). Nothing here reads,
prints or stores a key.
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field
from decimal import Decimal

from .trace import ModelUsage

DEFAULT_MODEL = os.environ.get("CAMPAIGN_AGENT_MODEL", "claude-opus-5-5")
DEFAULT_EFFORT = os.environ.get("CAMPAIGN_AGENT_EFFORT", "medium")

# USD per million tokens: input, output, cache write (5-minute TTL), cache read.
# First-party list prices as of 2026-11; cache figures marked * are estimates
# (1.25x input for writes; 10% of input for the Haiku read price).
PRICES: dict[str, tuple[Decimal, Decimal, Decimal, Decimal]] = {
    "claude-opus-5-5": (Decimal("4"), Decimal("20"), Decimal("5"), Decimal("0.20")),
    "claude-sonnet-5-5": (Decimal("2"), Decimal("10"), Decimal("2.5"), Decimal("0.10")),
    "claude-haiku-5-5": (Decimal("0.10"), Decimal("0.50"), Decimal("0.125"), Decimal("0.01")),
}
# Models that accept the server-side refusal fallback (`fallbacks: "default"`).
_FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5"}
_MILLION = Decimal(1_000_000)


def estimate_cost(model: str, input_tokens: int, output_tokens: int,
                  cache_write: int = 0, cache_read: int = 0) -> Decimal:
    price = PRICES.get(model)
    if price is None:
        return Decimal(0)
    p_in, p_out, p_write, p_read = price
    total = (input_tokens * p_in + output_tokens * p_out + cache_write * p_write + cache_read * p_read) / _MILLION
    return total.quantize(Decimal("0.000001"))


class LLMUnavailable(RuntimeError):
    """The SDK is missing or the request could not be served."""


@dataclass
class LLMClient:
    model: str = DEFAULT_MODEL
    effort: str = DEFAULT_EFFORT
    max_tokens: int = 16000
    max_retries: int = 4
    _client: object = field(default=None, init=False, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)

    def _sdk(self):
        with self._lock:
            if self._client is None:
                try:
                    import anthropic  # imported lazily so offline mode needs no SDK
                except ImportError as error:  # pragma: no cover - environment dependent
                    raise LLMUnavailable("The 'anthropic' package is not installed (pip install anthropic)") from error
                self._client = anthropic.Anthropic(max_retries=self.max_retries)
            return self._client

    def create(self, *, system: str, messages: list, tools: list | None = None,
               usage_sink: list[ModelUsage] | None = None, purpose: str = "") -> object:
        """One Messages API call. The stable system prompt and the conversation so far are cached."""
        import anthropic

        client = self._sdk()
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

        if usage_sink is not None:
            usage_sink.append(self.usage_of(response, purpose))
        return response

    def usage_of(self, response, purpose: str = "") -> ModelUsage:
        u = response.usage
        cache_write = getattr(u, "cache_creation_input_tokens", 0) or 0
        cache_read = getattr(u, "cache_read_input_tokens", 0) or 0
        model = getattr(response, "model", None) or self.model
        return ModelUsage(
            provider="anthropic",
            model=model,
            input_tokens=u.input_tokens or 0,
            output_tokens=u.output_tokens or 0,
            estimated_cost_usd=estimate_cost(model, u.input_tokens or 0, u.output_tokens or 0, cache_write, cache_read),
            cache_creation_input_tokens=cache_write,
            cache_read_input_tokens=cache_read,
            purpose=purpose,
        )


def response_text(response) -> str:
    return "".join(block.text for block in response.content if getattr(block, "type", "") == "text")
