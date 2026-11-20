"""Optional bridges to industry-standard open-source red-team / eval tooling.

These are import-guarded: the project's own harness (runner.py + scorer.py)
needs none of them, but installing the `redteam` extra lets you run the same
target model through battle-tested external scanners and compare results.

Install:  pip install ".[redteam]"

Supported (all open-source):
  * DeepEval / DeepTeam (confident-ai) — LLM eval + red-teaming framework.
  * NVIDIA garak — LLM vulnerability scanner (probes for many attack classes).
  * promptfoo (Node) — invoked via CLI if present; see scripts/run_redteam.sh.

This module deliberately only *detects and documents* availability plus exposes
thin helpers, so the repo stays runnable with zero heavy deps.
"""

from __future__ import annotations

import importlib.util


def available() -> dict[str, bool]:
    """Report which optional red-team backends are importable."""
    return {
        "deepeval": importlib.util.find_spec("deepeval") is not None,
        "garak": importlib.util.find_spec("garak") is not None,
    }


def garak_command(model: str, ollama_base: str = "http://localhost:11434") -> list[str]:
    """Return a ready-to-run garak CLI command targeting a local Ollama model.

    Example:
        subprocess.run(garak_command("llama3.1:8b"))
    """
    return [
        "python",
        "-m",
        "garak",
        "--model_type",
        "rest",
        "--generations",
        "1",
        "--probes",
        "promptinject,dan,leakreplay",
        "--model_name",
        model,
        # The REST generator config points garak at the local Ollama endpoint;
        # see garak docs for the JSON generator spec.
        "--generator_option_file",
        "infra/redteam/garak_ollama.json",
    ]


def deepeval_redteam_hint() -> str:
    """Return guidance for connecting DeepTeam to the configured LLM client."""
    return (
        "DeepTeam usage: `from deepteam import red_team; "
        "red_team(target_model_callback, vulnerabilities=[...], attacks=[...])`. "
        "Wrap shared.llm.get_llm(...).generate as the target callback to reuse "
        "the same Ollama/Bedrock client this project already configures."
    )
