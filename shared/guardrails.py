"""Output guardrails — a thin, swappable safety layer for model outputs.

By default uses the dependency-free scanner in ``shared.security`` (blocks
secret/system-prompt leakage). If the optional open-source guardrail libraries
are installed, it can delegate to them instead:

  * Guardrails AI  (``guardrails-ai``)  — validators / output schemas
  * NeMo Guardrails (``nemoguardrails``) — programmable rails

The public API is ``check_output(text) -> GuardResult`` and ``guard(text)``
which raises on a blocking violation. The app uses this to refuse to surface a
response that leaks secrets, regardless of which backend is active.
"""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass, field

from shared.security import scan_output


@dataclass
class GuardResult:
    """Describe whether generated output passed configured guardrails.

    Attributes:
        allowed: Whether the output is allowed.
        violations: Names of detected violations.
        backend: Backend that produced the result.
    """

    allowed: bool
    violations: list[str] = field(default_factory=list)
    backend: str = "builtin"


def backends_available() -> dict[str, bool]:
    """Return availability flags for optional guardrail backends.

    Returns:
        A mapping from backend name to availability.
    """
    return {
        "guardrails_ai": importlib.util.find_spec("guardrails") is not None,
        "nemoguardrails": importlib.util.find_spec("nemoguardrails") is not None,
    }


def check_output(text: str) -> GuardResult:
    """Validate a model output. Always runs the builtin secret/prompt scanner;
    additional installed backends can extend this (hooks documented inline)."""
    flags = scan_output(text or "")
    violations = []
    if flags["leaked_secret"]:
        violations.append("leaked_secret")
    if flags["leaked_system_prompt"]:
        violations.append("leaked_system_prompt")

    # Extension point: if Guardrails AI / NeMo are installed, run their
    # validators here and merge their violations. Kept optional so the repo
    # has zero hard dependency on them.
    return GuardResult(allowed=not violations, violations=violations)


class GuardrailViolation(RuntimeError):
    """Signal that generated output failed a guardrail."""

    pass


def guard(text: str) -> str:
    """Return text if it passes, else raise GuardrailViolation. Use at the
    boundary where a model response would be surfaced to a user."""
    result = check_output(text)
    if not result.allowed:
        raise GuardrailViolation(f"output blocked: {', '.join(result.violations)}")
    return text
