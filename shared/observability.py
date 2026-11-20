"""Observability backbone — Langfuse tracing + a durable on-device log store.

Every LLM call, tool call, and eval/red-team score flows through here. Two
sinks run in parallel:

  * **Langfuse** (self-hosted) — rich trace UI; enabled when keys are set.
  * **logsink** (``shared/logsink.py``) — append-only JSONL on disk; ALWAYS on
    (unless LOG_SINK_ENABLED=false), so you keep full local history and the
    built-in dashboard has data even with Langfuse off.

Design goals:
  * zero hard dependency at runtime (import never fails, calls never raise)
  * one ``trace`` -> many ``generation`` spans -> attached ``score``s
  * the eval + red-team harnesses reuse the same scoring API, so all results are
    visible alongside production traces, not in a separate silo.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from collections.abc import Iterator
from typing import Any

from shared import logsink
from shared.config import settings

log = logging.getLogger("football_ai.observability")

_client = None


def _get_client():
    """Lazily build a Langfuse client; return None if disabled/unavailable."""
    global _client
    if _client is not None:
        return _client
    if not settings.langfuse_enabled:
        log.debug("Langfuse disabled (no keys set) — using local logsink only.")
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
        log.warning("Langfuse init failed (%s); continuing with logsink only.", exc)
        _client = None
    return _client


class _Generation:
    """A generation span. Logs to the local sink and (optionally) Langfuse."""

    def __init__(self, trace_name: str, name: str, lf_gen, tags: list[str]):
        self._trace_name = trace_name
        self._name = name
        self._lf_gen = lf_gen
        self._tags = tags

    def end(self, *, output: Any = None, **kwargs: Any) -> None:
        """Finish the generation and record its output in available sinks.

        Args:
            output: Generated text or other provider output.
            **kwargs: Additional provider-specific generation metadata.
        """
        logsink.emit(
            "generation",
            self._name,
            tags=self._tags,
            data={
                "trace": self._trace_name,
                "output": (str(output)[:2000] if output is not None else None),
                **{k: str(v)[:500] for k, v in kwargs.items()},
            },
        )
        if self._lf_gen is not None:
            try:
                self._lf_gen.end(output=output, **kwargs)
            except Exception:  # pragma: no cover
                log.debug("Langfuse generation close failed", exc_info=True)


class _Trace:
    """Unified trace handle: writes to logsink always, Langfuse when present."""

    def __init__(self, name: str, lf_trace, tags: list[str] | None, metadata: dict | None):
        self.name = name
        self._lf_trace = lf_trace
        self._tags = tags or []
        logsink.emit("trace", name, tags=self._tags, data={"metadata": metadata or {}})

    def generation(
        self, *, name: str, model: str | None = None, input: Any = None, **kwargs: Any
    ) -> _Generation:
        """Start a generation span associated with this trace.

        Args:
            name: Name of the model operation.
            model: Optional model identifier.
            input: Optional prompt or input payload.
            **kwargs: Provider-specific span metadata.

        Returns:
            A handle used to finish and record the generation.
        """
        logsink.emit(
            "generation_start",
            name,
            tags=self._tags,
            data={
                "trace": self.name,
                "model": model,
                "input": (str(input)[:2000] if input is not None else None),
            },
        )
        lf_gen = None
        if self._lf_trace is not None:
            try:
                lf_gen = self._lf_trace.generation(name=name, model=model, input=input, **kwargs)
            except Exception:  # pragma: no cover
                log.debug("Langfuse generation start failed", exc_info=True)
                lf_gen = None
        return _Generation(self.name, name, lf_gen, self._tags)

    def score(self, *, name: str, value: float, comment: str | None = None) -> None:
        """Record a numeric evaluation score on this trace.

        Args:
            name: Score name.
            value: Numeric score value.
            comment: Optional explanation.
        """
        logsink.emit(
            "score",
            name,
            tags=self._tags,
            data={"trace": self.name, "value": value, "comment": comment},
        )
        if self._lf_trace is not None:
            try:
                self._lf_trace.score(name=name, value=value, comment=comment)
            except Exception:  # pragma: no cover
                log.debug("Langfuse score recording failed", exc_info=True)

    def update(self, **kwargs: Any) -> None:
        """Update the underlying Langfuse trace when available.

        Args:
            **kwargs: Trace fields accepted by the configured Langfuse client.
        """
        if self._lf_trace is not None:
            try:
                self._lf_trace.update(**kwargs)
            except Exception:  # pragma: no cover
                log.debug("Langfuse trace update failed", exc_info=True)

    def end(self, **kwargs: Any) -> None:
        """Finish the Langfuse trace when an active trace exists.

        Args:
            **kwargs: Trace fields accepted by the configured Langfuse client.
        """
        # Traces don't need an explicit end; kept for API symmetry.
        ...


@contextmanager
def trace(
    name: str,
    *,
    user_id: str | None = None,
    metadata: dict | None = None,
    tags: list[str] | None = None,
) -> Iterator[_Trace]:
    """Open a trace scope. Yields a handle exposing ``.generation()`` and
    ``.score()``. Always safe to use — logs locally, and to Langfuse when on.

    Example::

        with trace("predict_match", tags=["match-predictor"]) as t:
            gen = t.generation(name="briefing", model=..., input=prompt)
            ...
            gen.end(output=text)
            t.score(name="confidence", value=0.54)
    """
    client = _get_client()
    lf_trace = None
    if client is not None:
        try:
            lf_trace = client.trace(name=name, user_id=user_id, metadata=metadata, tags=tags)
        except Exception:  # pragma: no cover
            log.debug("Langfuse trace creation failed", exc_info=True)
            lf_trace = None
    try:
        yield _Trace(name, lf_trace, tags, metadata)
    finally:
        if client is not None:
            try:
                client.flush()
            except Exception:  # pragma: no cover
                log.debug("Langfuse flush failed", exc_info=True)


def flush() -> None:
    """Flush buffered Langfuse events (call before a short-lived process exits)."""
    client = _get_client()
    if client is not None:
        try:
            client.flush()
        except Exception:  # pragma: no cover
            log.debug("Langfuse flush failed", exc_info=True)
