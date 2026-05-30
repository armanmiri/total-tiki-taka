"""Langfuse integration — the project's deep-eval / observability backbone.

Every LLM call across all three projects flows through here, so traces,
generations, latencies, and eval scores land in one self-hosted Langfuse
instance. When Langfuse keys are absent the client becomes a transparent
no-op, so local development never depends on the observability stack being up.

Design goals:
  * zero hard dependency at runtime (import never fails, calls never raise)
  * one ``trace`` -> many ``generation`` spans -> attached ``score``s
  * the eval harness reuses the same scoring API so "deep eval" results are
    visible alongside production traces, not in a separate silo.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Any

from shared.config import settings

log = logging.getLogger("football_ai.observability")

_client = None


def _get_client():
    """Lazily build a Langfuse client; return None if disabled/unavailable."""
    global _client
    if _client is not None:
        return _client
    if not settings.langfuse_enabled:
        log.debug("Langfuse disabled (no keys set) — tracing is a no-op.")
        return None
    try:
        from langfuse import Langfuse

        _client = Langfuse(
            host=settings.langfuse_host,
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
        )
        log.info("Langfuse tracing enabled -> %s", settings.langfuse_host)
    except Exception as exc:  # pragma: no cover - defensive
        log.warning("Langfuse init failed (%s); continuing without tracing.", exc)
        _client = None
    return _client


class _NoOpSpan:
    """Stands in for a Langfuse trace/generation when tracing is off."""

    def update(self, **_: Any) -> None: ...
    def score(self, **_: Any) -> None: ...
    def end(self, **_: Any) -> None: ...

    def generation(self, **_: Any) -> "_NoOpSpan":
        return self


class _RealTrace:
    def __init__(self, trace):
        self._trace = trace

    def generation(self, **kwargs: Any):
        return self._trace.generation(**kwargs)

    def score(self, *, name: str, value: float, comment: str | None = None) -> None:
        self._trace.score(name=name, value=value, comment=comment)

    def update(self, **kwargs: Any) -> None:
        self._trace.update(**kwargs)

    def end(self, **kwargs: Any) -> None:
        # Traces don't need an explicit end; kept for API symmetry.
        ...


@contextmanager
def trace(name: str, *, user_id: str | None = None, metadata: dict | None = None,
          tags: list[str] | None = None):
    """Open a trace scope. Yields an object exposing ``.generation()`` and
    ``.score()``. Always safe to use — no-ops when Langfuse is off.

    Example::

        with trace("predict_match", tags=["match-predictor"]) as t:
            gen = t.generation(name="briefing", model=..., input=prompt)
            ...
            gen.end(output=text)
            t.score(name="briefing_words", value=len(text.split()))
    """
    client = _get_client()
    if client is None:
        yield _NoOpSpan()
        return
    t = client.trace(name=name, user_id=user_id, metadata=metadata, tags=tags)
    try:
        yield _RealTrace(t)
    finally:
        try:
            client.flush()
        except Exception:  # pragma: no cover
            pass


def flush() -> None:
    """Flush buffered events (call before a short-lived process exits)."""
    client = _get_client()
    if client is not None:
        try:
            client.flush()
        except Exception:  # pragma: no cover
            pass
