"""Registry of optional open-source eval / prompt-opt / guardrail integrations.

The project's own harnesses (functional eval + red-team) need none of these,
but they are first-class, supported extension points. This module detects what
is installed and provides thin usage helpers, so you can cross-check results
against industry-standard tools without changing the core.

All are permissively licensed (Apache-2.0 / MIT) and OK to use in this repo.

| Tool          | Role                                         | Install extra      |
|---------------|----------------------------------------------|--------------------|
| DSPy          | Programmatic prompt/agent optimization       | [optimize]         |
| RAGAS         | RAG / retrieval-grounded answer eval         | [eval-ext]         |
| DeepEval      | "Pytest for LLMs" — assertion-style eval     | [eval-ext]/[redteam]|
| promptfoo     | Declarative eval + red-team in CI (Node CLI) | (npm)              |
| Guardrails AI | Output validation / safety rails             | [guardrails]       |
| NeMo Guardrails | Programmable conversational rails          | [guardrails]       |
| Giskard       | ML/LLM testing, scan for vulnerabilities     | [eval-ext]         |
| garak         | LLM vulnerability scanner (red-team probes)  | [redteam]          |
"""

from __future__ import annotations

import importlib.util
import shutil

_PY_LIBS = {
    "dspy": "dspy",  # DSPy (import name 'dspy')
    "ragas": "ragas",
    "deepeval": "deepeval",
    "guardrails_ai": "guardrails",
    "nemoguardrails": "nemoguardrails",
    "giskard": "giskard",
    "garak": "garak",
}


def available() -> dict[str, bool]:
    """Which integrations are importable / present right now."""
    out = {name: importlib.util.find_spec(mod) is not None for name, mod in _PY_LIBS.items()}
    # promptfoo is a Node CLI, detected on PATH rather than importable.
    out["promptfoo"] = shutil.which("promptfoo") is not None
    return out


def summary() -> str:
    """Format the availability of optional integration tools.

    Returns:
        A human-readable status and installation guide.
    """
    avail = available()
    lines = ["Open-source integration status:"]
    for name, ok in sorted(avail.items()):
        lines.append(f"  [{'x' if ok else ' '}] {name}")
    lines.append("")
    lines.append('Install Python extras: pip install ".[eval-ext,redteam,guardrails,optimize]"')
    lines.append("Install promptfoo:     npm i -g promptfoo")
    return "\n".join(lines)


# --- usage hints (kept as text so the repo carries the integration recipes) --


def dspy_hint() -> str:
    """Return usage guidance for the optional DSPy integration."""
    return (
        "DSPy: wrap shared.llm.get_llm().generate as a dspy.LM, then use "
        "dspy.MIPROv2 / BootstrapFewShot to optimize the briefing & judge "
        "prompts against the eval sets in llm_eval/evals/."
    )


def ragas_hint() -> str:
    """Return usage guidance for the optional RAGAS integration."""
    return (
        "RAGAS: evaluate MCP tool-grounded answers (faithfulness, answer "
        "relevancy, context precision) by treating tool outputs as the "
        "retrieved context for each predict_match / data query."
    )


def deepeval_hint() -> str:
    """Return usage guidance for the optional DeepEval integration."""
    return (
        "DeepEval: write assertion-style tests, e.g. assert_test(LLMTestCase(...), "
        "[AnswerRelevancyMetric(), HallucinationMetric()]). Reuse our eval JSONL "
        "as the dataset and run under pytest alongside tests/."
    )


def giskard_hint() -> str:
    """Return usage guidance for the optional Giskard integration."""
    return (
        "Giskard: giskard.scan(model) over a wrapped predict function to "
        "auto-detect robustness/bias/injection issues; export the report next "
        "to llm_eval/results/."
    )


def promptfoo_hint() -> str:
    """Return usage guidance for the optional promptfoo integration."""
    return (
        "promptfoo: declarative redteam/eval in CI via promptfooconfig.yaml; "
        "point its provider at the local Ollama endpoint and reuse our probes."
    )
