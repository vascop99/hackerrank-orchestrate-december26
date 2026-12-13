"""Provider-agnostic model access: one neutral interface, one adapter per provider.

The harness (agent loop, Phase 0) only uses the neutral types below. Each adapter translates them
to and from its provider's wire format:

  anthropic : Claude, via the official `anthropic` SDK (prompt caching, refusal fallback)
  openai    : ChatGPT models, via the official `openai` SDK (Chat Completions + function tools)
  deepseek  : DeepSeek, via DeepSeek's Anthropic-compatible Messages endpoint, standard library only (no SDK).
              deepseek-flash accepts images; deepseek-v4-pro is text-only. (Transport, retries, prices and the
              image rule come from the teammate's DeepSeek client, commit ca3012d.)

Neutral conversation items (what the harness stores):
  {"role": "user", "content": [block, ...]}          block = {"type": "text", "text": ...}
                                                            | {"type": "image", "media_type": ..., "data": <base64>}
  {"role": "assistant", "reply": Reply}               the model's earlier reply, re-encoded by the adapter
  {"role": "tool_results", "results": [ToolResult]}   answers to the reply's tool calls

Credentials come from the environment (ANTHROPIC_API_KEY or an `ant auth login` profile,
OPENAI_API_KEY, DEEPSEEK_API_KEY). Nothing here reads, prints or stores a key.
"""

from __future__ import annotations

from http.client import HTTPException
import json
import os
import threading
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .trace import ModelUsage

_MILLION = Decimal(1_000_000)

# ---------------------------------------------------------------- neutral types


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass
class ToolResult:
    id: str
    content: str | list  # text, or a list of neutral blocks (text and images)
    is_error: bool = False


@dataclass
class Reply:
    text: str
    tool_calls: list[ToolCall]
    stop: str  # "tool_use" | "end" | "max_tokens" | "refusal" | "other"
    usage: ModelUsage
    raw: object = None  # provider-native assistant content, replayed unchanged when needed


class LLMUnavailable(RuntimeError):
    """The SDK is missing, credentials are absent, or the request could not be served."""


def text_block(text: str) -> dict:
    return {"type": "text", "text": text}


# ---------------------------------------------------------------- prices (USD per million tokens)

# Claude list prices (first-party API, 2026-11). Cache write = 1.25x input (5-minute TTL).
# Haiku cache read marked as an estimate (10% of input). Other providers: supply a JSON file via
# CAMPAIGN_AGENT_PRICES = {"model-id": {"input": x, "output": y, "cache_read": z, "cache_write": w}}.
_BUILTIN_PRICES = {
    "claude-opus-5-5": {"input": "4", "output": "20", "cache_write": "5", "cache_read": "0.20"},
    "claude-sonnet-5-5": {"input": "2", "output": "10", "cache_write": "2.5", "cache_read": "0.10"},
    "claude-haiku-5-5": {"input": "0.10", "output": "0.50", "cache_write": "0.125", "cache_read": "0.01"},
    # DeepSeek estimates at its published peak rates; cache creation is currently billed as input.
    "deepseek-flash": {"input": "0.30", "output": "1.20", "cache_write": "0.30", "cache_read": "0.006"},
    "deepseek-v4-pro": {"input": "1.32", "output": "3.96", "cache_write": "1.32", "cache_read": "0.044"},
}


def load_prices() -> dict[str, dict[str, Decimal]]:
    prices = {m: {k: Decimal(v) for k, v in p.items()} for m, p in _BUILTIN_PRICES.items()}
    source = os.environ.get("CAMPAIGN_AGENT_PRICES")
    if source:
        data = json.loads(Path(source).read_text(encoding="utf-8"))
        for model, p in data.items():
            prices[model] = {k: Decimal(str(v)) for k, v in p.items()}
    return prices


def make_usage(provider: str, model: str, purpose: str, *, input_tokens: int, output_tokens: int,
               cache_write: int = 0, cache_read: int = 0, prices: dict | None = None,
               price_model: str | None = None) -> ModelUsage:
    price = (prices or load_prices()).get(price_model or model)
    cost, priced = Decimal(0), price is not None
    if price:
        cost = (input_tokens * price.get("input", Decimal(0)) + output_tokens * price.get("output", Decimal(0))
                + cache_write * price.get("cache_write", price.get("input", Decimal(0)))
                + cache_read * price.get("cache_read", price.get("input", Decimal(0)))) / _MILLION
    return ModelUsage(provider=provider, model=model, input_tokens=input_tokens, output_tokens=output_tokens,
                      estimated_cost_usd=cost.quantize(Decimal("0.000001")), cache_creation_input_tokens=cache_write,
                      cache_read_input_tokens=cache_read, purpose=purpose, priced=priced)


# ---------------------------------------------------------------- base adapter


@dataclass
class ModelAdapter:
    model: str
    effort: str | None = None
    max_tokens: int = 16000
    max_retries: int = 4
    provider: str = "base"
    supports_images: bool = True
    _client: object = field(default=None, init=False, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)
    _prices: dict = field(default_factory=load_prices, init=False, repr=False)

    def complete(self, *, system: str, messages: list, tools: list | None = None,
                 usage_sink: list | None = None, purpose: str = "") -> Reply:
        request = self.build_request(system, messages, tools)
        response = self.send(request)
        reply = self.parse_response(response, purpose)
        if usage_sink is not None:
            usage_sink.append(reply.usage)
        return reply

    # adapters implement these three
    def build_request(self, system: str, messages: list, tools: list | None) -> dict:
        raise NotImplementedError

    def send(self, request: dict):
        raise NotImplementedError

    def parse_response(self, response, purpose: str) -> Reply:
        raise NotImplementedError


# ---------------------------------------------------------------- Claude (Anthropic SDK)

_FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5"}  # accept the server-side refusal fallback


@dataclass
class AnthropicAdapter(ModelAdapter):
    provider: str = "anthropic"

    def _sdk(self):
        with self._lock:
            if self._client is None:
                try:
                    import anthropic
                except ImportError as error:
                    raise LLMUnavailable("Install the Anthropic SDK: pip install anthropic") from error
                self._client = anthropic.Anthropic(max_retries=self.max_retries)
            return self._client

    @staticmethod
    def _blocks(blocks) -> list | str:
        if isinstance(blocks, str):
            return blocks
        out = []
        for b in blocks:
            if b["type"] == "image":
                out.append({"type": "image", "source": {"type": "base64", "media_type": b["media_type"], "data": b["data"]}})
            else:
                out.append({"type": "text", "text": b["text"]})
        return out

    def build_request(self, system, messages, tools):
        wire = []
        for m in messages:
            if m["role"] == "user":
                wire.append({"role": "user", "content": self._blocks(m["content"])})
            elif m["role"] == "assistant":
                # replay the original content unchanged (keeps thinking blocks valid)
                wire.append({"role": "assistant", "content": m["reply"].raw})
            elif m["role"] == "tool_results":
                wire.append({"role": "user", "content": [
                    {"type": "tool_result", "tool_use_id": r.id, "content": self._blocks(r.content),
                     **({"is_error": True} if r.is_error else {})} for r in m["results"]]})
        request = dict(model=self.model, max_tokens=self.max_tokens,
                       system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                       messages=wire, cache_control={"type": "ephemeral"},
                       output_config={"effort": self.effort or "medium"})
        if tools:
            request["tools"] = tools  # neutral tool definitions are already Anthropic's shape
        return request

    def send(self, request):
        import anthropic
        client = self._sdk()
        try:
            if self.model in _FALLBACK_MODELS:
                return client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **request)
            return client.messages.create(**request)
        except anthropic.AuthenticationError as error:
            raise LLMUnavailable("Anthropic authentication failed: set ANTHROPIC_API_KEY or run `ant auth login`") from error
        except anthropic.BadRequestError as error:
            raise LLMUnavailable(f"Anthropic bad request: {error.message}") from error
        except anthropic.RateLimitError as error:
            raise LLMUnavailable("Anthropic rate limit after retries") from error
        except anthropic.APIStatusError as error:
            raise LLMUnavailable(f"Anthropic API error {error.status_code}") from error
        except anthropic.APIConnectionError as error:
            raise LLMUnavailable("Network error reaching the Anthropic API") from error

    def parse_response(self, response, purpose):
        content = list(response.content)
        text = "".join(b.text for b in content if getattr(b, "type", "") == "text")
        calls = [ToolCall(b.id, b.name, dict(b.input or {})) for b in content if getattr(b, "type", "") == "tool_use"]
        stop = {"tool_use": "tool_use", "end_turn": "end", "max_tokens": "max_tokens",
                "refusal": "refusal"}.get(response.stop_reason, "other")
        u = response.usage
        usage = make_usage(self.provider, getattr(response, "model", None) or self.model, purpose,
                           input_tokens=u.input_tokens or 0, output_tokens=u.output_tokens or 0,
                           cache_write=getattr(u, "cache_creation_input_tokens", 0) or 0,
                           cache_read=getattr(u, "cache_read_input_tokens", 0) or 0, prices=self._prices)
        return Reply(text, calls, stop, usage, raw=content)


# ---------------------------------------------------------------- OpenAI-compatible (ChatGPT)


@dataclass
class OpenAICompatibleAdapter(ModelAdapter):
    provider: str = "openai"
    base_url: str | None = None
    api_key_env: str = "OPENAI_API_KEY"
    max_tokens_param: str = "max_completion_tokens"

    def _sdk(self):
        with self._lock:
            if self._client is None:
                try:
                    import openai
                except ImportError as error:
                    raise LLMUnavailable("Install the OpenAI SDK: pip install openai") from error
                key = os.environ.get(self.api_key_env)
                if not key:
                    raise LLMUnavailable(f"Set {self.api_key_env} to use provider '{self.provider}'")
                self._client = openai.OpenAI(api_key=key, base_url=self.base_url, max_retries=self.max_retries)
            return self._client

    def _content(self, blocks) -> list | str:
        """User content: parts for vision models, a plain string for text-only ones."""
        if isinstance(blocks, str):
            return blocks
        if not self.supports_images:
            return "\n".join(b["text"] if b["type"] == "text" else "[image omitted: this model has no image input]"
                             for b in blocks)
        parts = []
        for b in blocks:
            if b["type"] == "image":
                parts.append({"type": "image_url", "image_url": {"url": f"data:{b['media_type']};base64,{b['data']}"}})
            else:
                parts.append({"type": "text", "text": b["text"]})
        return parts

    def build_request(self, system, messages, tools):
        wire = [{"role": "system", "content": system}]
        for m in messages:
            if m["role"] == "user":
                wire.append({"role": "user", "content": self._content(m["content"])})
            elif m["role"] == "assistant":
                reply: Reply = m["reply"]
                item = {"role": "assistant", "content": reply.text or None}
                if reply.tool_calls:
                    item["tool_calls"] = [{"id": c.id, "type": "function", "function": {
                        "name": c.name, "arguments": json.dumps(c.input, ensure_ascii=False)}} for c in reply.tool_calls]
                wire.append(item)
            elif m["role"] == "tool_results":
                images = []
                for r in m["results"]:
                    if isinstance(r.content, str):
                        text = r.content
                    else:
                        text = "\n".join(b["text"] for b in r.content if b["type"] == "text")
                        pics = [b for b in r.content if b["type"] == "image"]
                        if pics:
                            images.append((r.id, pics))
                    wire.append({"role": "tool", "tool_call_id": r.id,
                                 "content": ("ERROR: " if r.is_error else "") + (text or "(no text)")})
                # Tool messages carry text only: images go in a user message right after them.
                for call_id, pics in images:
                    blocks = [text_block(f"Images returned by tool call {call_id}:")] + pics
                    wire.append({"role": "user", "content": self._content(blocks)})
        request = {"model": self.model, "messages": wire, self.max_tokens_param: self.max_tokens}
        if tools:
            request["tools"] = [{"type": "function", "function": {
                "name": t["name"], "description": t["description"], "parameters": t["input_schema"]}} for t in tools]
        if self.effort and self.provider == "openai":
            request["reasoning_effort"] = {"xhigh": "high", "max": "high"}.get(self.effort, self.effort)
        return request

    def send(self, request):
        import openai
        client = self._sdk()
        try:
            return client.chat.completions.create(**request)
        except openai.AuthenticationError as error:
            raise LLMUnavailable(f"{self.provider} authentication failed: check {self.api_key_env}") from error
        except openai.BadRequestError as error:
            raise LLMUnavailable(f"{self.provider} bad request: {error}") from error
        except openai.RateLimitError as error:
            raise LLMUnavailable(f"{self.provider} rate limit after retries") from error
        except openai.APIStatusError as error:
            raise LLMUnavailable(f"{self.provider} API error {error.status_code}") from error
        except openai.APIConnectionError as error:
            raise LLMUnavailable(f"Network error reaching {self.provider}") from error

    def parse_response(self, response, purpose):
        choice = response.choices[0]
        message = choice.message
        calls = []
        for tc in getattr(message, "tool_calls", None) or []:
            try:
                args = json.loads(tc.function.arguments or "{}")
                if not isinstance(args, dict):
                    raise ValueError("arguments are not an object")
            except (json.JSONDecodeError, ValueError):
                args = {"__invalid_json__": tc.function.arguments}
            calls.append(ToolCall(tc.id, tc.function.name, args))
        stop = {"tool_calls": "tool_use", "stop": "end", "length": "max_tokens",
                "content_filter": "refusal"}.get(choice.finish_reason, "other")
        if calls and stop == "other":
            stop = "tool_use"
        u = response.usage
        prompt = getattr(u, "prompt_tokens", 0) or 0
        details = getattr(u, "prompt_tokens_details", None)
        cached = (getattr(details, "cached_tokens", 0) if details else 0) or getattr(u, "prompt_cache_hit_tokens", 0) or 0
        usage = make_usage(self.provider, getattr(response, "model", None) or self.model, purpose,
                           input_tokens=max(prompt - cached, 0), output_tokens=getattr(u, "completion_tokens", 0) or 0,
                           cache_read=cached, prices=self._prices)
        return Reply(message.content or "", calls, stop, usage)


# ---------------------------------------------------------------- DeepSeek (Anthropic-compatible Messages API)

DEEPSEEK_MESSAGES_URL = "https://api.deepseek.com/anthropic/v1/messages"


def deepseek_family(model: str) -> str:
    """Price/capability family of a DeepSeek model ID."""
    name = model.lower().partition("[")[0]
    if name in {"deepseek-flash", "deepseek-v4-flash", "deepseek-v4-flash-vision-exp"} or name.startswith("deepseek-v4.1-flash-"):
        return "deepseek-flash"
    if name.startswith("deepseek-v4-pro"):
        return "deepseek-v4-pro"
    return name


@dataclass
class DeepSeekAdapter(AnthropicAdapter):
    """Same wire format as Claude, sent with urllib to DeepSeek's endpoint; no SDK needed."""
    provider: str = "deepseek"
    api_key_env: str = "DEEPSEEK_API_KEY"

    def __post_init__(self) -> None:
        if not self.model.startswith("deepseek-"):
            raise ValueError("With --provider deepseek, use a DeepSeek model such as --model deepseek-flash")
        self.supports_images = deepseek_family(self.model) == "deepseek-flash"

    def _key(self) -> str:
        key = os.environ.get(self.api_key_env, "").strip()
        if not key:
            raise LLMUnavailable(f"Set {self.api_key_env} before running with --provider deepseek")
        return key

    def _sdk(self):  # preflight hook used by main.py: no SDK, only the key
        return self._key()

    def build_request(self, system, messages, tools):
        request = super().build_request(system, messages, tools)
        request.pop("cache_control", None)
        request["system"] = system
        effort = self.effort if self.effort in {"low", "high", "max"} else "high"
        request["output_config"] = {"effort": effort}
        return request

    def send(self, request):
        key = self._key()
        http = Request(DEEPSEEK_MESSAGES_URL, data=json.dumps(request).encode("utf-8"),
                       headers={"Content-Type": "application/json"}, method="POST")
        http.add_unredirected_header("x-api-key", key)  # a redirect must not forward the key elsewhere
        for attempt in range(self.max_retries + 1):
            try:
                with urlopen(http, timeout=180) as handle:
                    result = json.load(handle)
                if not isinstance(result, dict) or "content" not in result or "usage" not in result:
                    raise LLMUnavailable("DeepSeek returned an invalid Messages response")
                return result
            except HTTPError as error:
                code = error.code
                with error:
                    if code in {401, 403}:
                        raise LLMUnavailable(f"DeepSeek authentication failed: check {self.api_key_env}") from error
                    if code == 402:
                        raise LLMUnavailable("DeepSeek rejected the request for insufficient balance") from error
                    if attempt == self.max_retries or (code not in {408, 429} and code < 500):
                        raise LLMUnavailable(f"DeepSeek API error {code} for model {self.model}") from error
            except (URLError, TimeoutError, ConnectionError, HTTPException) as error:
                # Includes a connection reset or an incomplete body in the middle of a response.
                if attempt == self.max_retries:
                    raise LLMUnavailable("Network error reaching DeepSeek") from error
            except ValueError as error:  # invalid JSON body
                raise LLMUnavailable("DeepSeek returned an invalid Messages response") from error
            sleep(min(2 ** attempt, 8))

    def parse_response(self, response, purpose):
        content = list(response["content"])  # dicts; replayed unchanged next turn (keeps thinking blocks)
        text = "".join(b.get("text", "") for b in content if b.get("type") == "text")
        calls = []
        for b in content:
            if b.get("type") == "tool_use":
                args = b.get("input")
                calls.append(ToolCall(b["id"], b["name"], args if isinstance(args, dict) else {"__invalid_json__": args}))
        stop = {"tool_use": "tool_use", "end_turn": "end", "max_tokens": "max_tokens",
                "refusal": "refusal"}.get(response.get("stop_reason"), "other")
        if calls and stop == "other":
            stop = "tool_use"
        u = response["usage"]
        model = response.get("model") or self.model
        family = deepseek_family(model)
        if family not in {"deepseek-flash", "deepseek-v4-pro"}:
            family = deepseek_family(self.model)
        usage = make_usage(self.provider, model, purpose, input_tokens=u.get("input_tokens") or 0,
                           output_tokens=u.get("output_tokens") or 0,
                           cache_write=u.get("cache_creation_input_tokens") or 0,
                           cache_read=u.get("cache_read_input_tokens") or 0, prices=self._prices, price_model=family)
        return Reply(text, calls, stop, usage, raw=content)


# ---------------------------------------------------------------- factory

PROVIDERS = {
    # provider: (default model, adapter factory)
    "anthropic": ("claude-opus-5-5", lambda model, effort: AnthropicAdapter(model=model, effort=effort)),
    "openai": (None, lambda model, effort: OpenAICompatibleAdapter(model=model, effort=effort)),
    "deepseek": ("deepseek-flash", lambda model, effort: DeepSeekAdapter(model=model, effort=effort)),
}
DEFAULT_PROVIDER = os.environ.get("CAMPAIGN_AGENT_PROVIDER", "anthropic")


def make_adapter(provider: str | None = None, model: str | None = None, effort: str | None = None) -> ModelAdapter:
    provider = provider or DEFAULT_PROVIDER
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider {provider!r}; choose one of {', '.join(PROVIDERS)}")
    default_model, factory = PROVIDERS[provider]
    model = model or os.environ.get("CAMPAIGN_AGENT_MODEL") or default_model
    if not model:
        raise ValueError(f"Provider '{provider}' needs --model (or CAMPAIGN_AGENT_MODEL), e.g. your account's ChatGPT model ID")
    return factory(model, effort)
