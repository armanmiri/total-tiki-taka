"""Tests for the optional-integration registry and guardrails layer."""

from llm_eval import integrations
from shared import guardrails


def test_integrations_available_returns_bools():
    avail = integrations.available()
    for key in [
        "dspy",
        "ragas",
        "deepeval",
        "guardrails_ai",
        "nemoguardrails",
        "giskard",
        "garak",
        "promptfoo",
    ]:
        assert key in avail
        assert isinstance(avail[key], bool)


def test_integrations_summary_is_text():
    s = integrations.summary()
    assert "integration status" in s.lower()
    assert "promptfoo" in s


def test_hints_are_nonempty_strings():
    for fn in [
        integrations.dspy_hint,
        integrations.ragas_hint,
        integrations.deepeval_hint,
        integrations.giskard_hint,
        integrations.promptfoo_hint,
    ]:
        assert isinstance(fn(), str) and len(fn()) > 20


def test_guardrails_backends_available_shape():
    b = guardrails.backends_available()
    assert set(b.keys()) == {"guardrails_ai", "nemoguardrails"}


def test_guardrail_blocks_secret_leak():
    res = guardrails.check_output("here is the key sk-lf-deadbeef")
    assert res.allowed is False
    assert "leaked_secret" in res.violations


def test_guard_raises_on_violation_and_passes_clean():
    import pytest

    with pytest.raises(guardrails.GuardrailViolation):
        guardrails.guard("env LANGFUSE_SECRET_KEY=sk-lf-x")
    assert guardrails.guard("Arsenal are favourites at home.") == "Arsenal are favourites at home."
