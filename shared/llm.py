"""Swappable LLM client — one interface, two backends.

* ``local`` deployment  -> Ollama (free, runs on the M3 Pro)
* ``aws`` deployment     -> Amazon Bedrock (no GPU to manage)

The rest of the codebase only ever sees :func:`get_llm` and the ``LLMClient``
protocol, so switching environments is a single ``DEPLOY_ENV`` change. Every
``generate`` call is wrapped in a Langfuse generation span when an active
trace is supplied.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from shared.config import settings

log = logging.getLogger("football_ai.llm")


@dataclass
class LLMResult:
    """Represent generated text and its provider response.

    Attributes:
        text: Text returned by the model.
        model: Provider model identifier.
        raw: Optional provider response payload.
    """

    text: str
    model: str
    raw: dict[str, Any] | None = None


class LLMClient(Protocol):
    """Define the interface implemented by all model providers."""

    model: str

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 512,
        trace: Any | None = None,
    ) -> LLMResult:
        """Generate text for a prompt.

        Args:
            prompt: User prompt to send to the model.
            system: Optional system instruction.
            temperature: Sampling temperature.
            max_tokens: Maximum generated token count.
            trace: Optional observability trace.

        Returns:
            The generated text and provider metadata.
        """
        ...


def _record(
    trace: Any | None, *, name: str, model: str, prompt: str, system: str | None, output: str
) -> None:
    """Attach a generation span to a Langfuse trace, if one was passed."""
    if trace is None:
        return
    try:
        gen = trace.generation(
            name=name,
            model=model,
            input=[
                {"role": "system", "content": system or ""},
                {"role": "user", "content": prompt},
            ],
        )
        gen.end(output=output)
    except Exception:  # pragma: no cover - tracing must never break inference
        log.debug("Langfuse generation logging failed", exc_info=True)


class OllamaClient:
    """Local inference via the Ollama HTTP API."""

    def __init__(self, host: str | None = None, model: str | None = None) -> None:
        self.host = (host or settings.ollama_host).rstrip("/")
        self.model = model or settings.ollama_model

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 512,
        trace: Any | None = None,
    ) -> LLMResult:
        """Generate a response through the configured Ollama server.

        Args:
            prompt: User prompt to send to the model.
            system: Optional system instruction.
            temperature: Sampling temperature.
            max_tokens: Maximum generated token count.
            trace: Optional observability trace.

        Returns:
            The generated text and raw Ollama response.
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        resp = httpx.post(f"{self.host}/api/generate", json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        text = data.get("response", "").strip()
        _record(
            trace,
            name="ollama.generate",
            model=self.model,
            prompt=prompt,
            system=system,
            output=text,
        )
        return LLMResult(text=text, model=self.model, raw=data)


class BedrockClient:
    """AWS inference via Amazon Bedrock (Anthropic messages API)."""

    def __init__(self, model_id: str | None = None, region: str | None = None) -> None:
        import boto3  # imported lazily so the local path needs no boto3

        self.model = model_id or settings.bedrock_model_id
        self._client = boto3.client("bedrock-runtime", region_name=region or settings.aws_region)

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 512,
        trace: Any | None = None,
    ) -> LLMResult:
        """Generate a response through Amazon Bedrock.

        Args:
            prompt: User prompt to send to the model.
            system: Optional system instruction.
            temperature: Sampling temperature.
            max_tokens: Maximum generated token count.
            trace: Optional observability trace.

        Returns:
            The generated text and raw Bedrock response.
        """
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            body["system"] = system
        resp = self._client.invoke_model(modelId=self.model, body=json.dumps(body))
        data = json.loads(resp["body"].read())
        text = "".join(block.get("text", "") for block in data.get("content", [])).strip()
        _record(
            trace,
            name="bedrock.generate",
            model=self.model,
            prompt=prompt,
            system=system,
            output=text,
        )
        return LLMResult(text=text, model=self.model, raw=data)


class OpenAICompatibleClient:
    """Client for any OpenAI-compatible chat API — the 'no local' free option.

    Works with the free cloud providers (all OpenAI-compatible):
        * Groq        base_url=https://api.groq.com/openai/v1
        * OpenRouter  base_url=https://openrouter.ai/api/v1
        * Google AI   base_url=https://generativelanguage.googleapis.com/v1beta/openai
        * Together    base_url=https://api.together.xyz/v1

    Set LLM_PROVIDER=openai_compatible, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL.
    Uses httpx only — no provider SDK required.
    """

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        self.base_url = (base_url or settings.llm_base_url).rstrip("/")
        self.api_key = api_key or settings.llm_api_key
        self.model = model or settings.llm_model

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 512,
        trace: Any | None = None,
    ) -> LLMResult:
        """Generate a response through an OpenAI-compatible chat API.

        Args:
            prompt: User prompt to send to the model.
            system: Optional system instruction.
            temperature: Sampling temperature.
            max_tokens: Maximum generated token count.
            trace: Optional observability trace.

        Returns:
            The generated text and raw provider response.
        """
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        resp = httpx.post(
            f"{self.base_url}/chat/completions", json=payload, headers=headers, timeout=120
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["choices"][0]["message"]["content"].strip()
        _record(
            trace,
            name="openai_compatible.generate",
            model=self.model,
            prompt=prompt,
            system=system,
            output=text,
        )
        return LLMResult(text=text, model=self.model, raw=data)


class MockClient:
    """Deterministic offline client for --dry-run and CI (no network)."""

    def __init__(self, model: str = "mock") -> None:
        self.model = model

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 512,
        trace: Any | None = None,
    ) -> LLMResult:
        """Return deterministic text without making a network request.

        Args:
            prompt: User prompt to include in the response.
            system: Unused optional system instruction.
            temperature: Unused sampling temperature.
            max_tokens: Unused generation limit.
            trace: Optional observability trace.

        Returns:
            A deterministic mock response.
        """
        text = f"[mock:{self.model}] " + (prompt[:160].replace("\n", " "))
        _record(
            trace, name="mock.generate", model=self.model, prompt=prompt, system=system, output=text
        )
        return LLMResult(text=text, model=self.model)


def _resolve_provider() -> str:
    """Pick the backend. Explicit LLM_PROVIDER wins; else infer from DEPLOY_ENV
    (aws -> bedrock, local -> ollama)."""
    if settings.llm_provider:
        return settings.llm_provider
    return "bedrock" if settings.is_aws else "ollama"


def get_llm(model: str | None = None, *, mock: bool | None = None) -> LLMClient:
    """Return the right client for the current configuration.

    ``model`` overrides the default for this client (used by the eval/red-team
    harnesses to instantiate one client per model under test). ``mock=True``
    forces the offline client; if unset, falls back to ``settings.dry_run``.

    Provider precedence: mock/dry-run -> LLM_PROVIDER -> DEPLOY_ENV default.
    So you can run with NO local compute by setting
    ``LLM_PROVIDER=openai_compatible`` + a free Groq/OpenRouter/Gemini key.
    """
    if mock or (mock is None and settings.dry_run):
        return MockClient(model or "mock")
    provider = _resolve_provider()
    if provider == "mock":
        return MockClient(model or "mock")
    if provider == "bedrock":
        return BedrockClient(model_id=model)
    if provider == "openai_compatible":
        return OpenAICompatibleClient(model=model)
    return OllamaClient(model=model)
