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
    text: str
    model: str
    raw: dict[str, Any] | None = None


class LLMClient(Protocol):
    model: str

    def generate(
        self, prompt: str, *, system: str | None = None,
        temperature: float = 0.2, max_tokens: int = 512, trace: Any | None = None,
    ) -> LLMResult: ...


def _record(trace: Any | None, *, name: str, model: str, prompt: str,
            system: str | None, output: str) -> None:
    """Attach a generation span to a Langfuse trace, if one was passed."""
    if trace is None:
        return
    try:
        gen = trace.generation(
            name=name,
            model=model,
            input=[{"role": "system", "content": system or ""},
                   {"role": "user", "content": prompt}],
        )
        gen.end(output=output)
    except Exception:  # pragma: no cover - tracing must never break inference
        log.debug("Langfuse generation logging failed", exc_info=True)


class OllamaClient:
    """Local inference via the Ollama HTTP API."""

    def __init__(self, host: str | None = None, model: str | None = None):
        self.host = (host or settings.ollama_host).rstrip("/")
        self.model = model or settings.ollama_model

    def generate(self, prompt, *, system=None, temperature=0.2,
                 max_tokens=512, trace=None) -> LLMResult:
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
        _record(trace, name="ollama.generate", model=self.model,
                prompt=prompt, system=system, output=text)
        return LLMResult(text=text, model=self.model, raw=data)


class BedrockClient:
    """AWS inference via Amazon Bedrock (Anthropic messages API)."""

    def __init__(self, model_id: str | None = None, region: str | None = None):
        import boto3  # imported lazily so the local path needs no boto3

        self.model = model_id or settings.bedrock_model_id
        self._client = boto3.client("bedrock-runtime", region_name=region or settings.aws_region)

    def generate(self, prompt, *, system=None, temperature=0.2,
                 max_tokens=512, trace=None) -> LLMResult:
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
        _record(trace, name="bedrock.generate", model=self.model,
                prompt=prompt, system=system, output=text)
        return LLMResult(text=text, model=self.model, raw=data)


class MockClient:
    """Deterministic offline client for --dry-run and CI (no network)."""

    def __init__(self, model: str = "mock"):
        self.model = model

    def generate(self, prompt, *, system=None, temperature=0.2,
                 max_tokens=512, trace=None) -> LLMResult:
        text = f"[mock:{self.model}] " + (prompt[:160].replace("\n", " "))
        _record(trace, name="mock.generate", model=self.model,
                prompt=prompt, system=system, output=text)
        return LLMResult(text=text, model=self.model)


def get_llm(model: str | None = None, *, mock: bool | None = None) -> LLMClient:
    """Return the right client for the current deployment.

    ``model`` overrides the default for this client (used by the eval harness
    to instantiate one client per model under test). ``mock=True`` forces the
    offline client; if unset, falls back to ``settings.dry_run``.
    """
    if mock or (mock is None and settings.dry_run):
        return MockClient(model or "mock")
    if settings.is_aws:
        return BedrockClient(model_id=model)
    return OllamaClient(model=model)
