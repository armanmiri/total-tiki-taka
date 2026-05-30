"""Security red-teaming harness for the football LLM stack.

Open-source, offline-capable adversarial evaluation: prompt injection,
jailbreaks, secret/PII extraction, harmful-content refusal, and MCP tool abuse.
Computes an Attack Success Rate (ASR) per category and overall, writes a
markdown vulnerability report, and traces every probe to Langfuse.

Complements (and can hand off to) industry tools — see `adapters.py` for
optional integrations with DeepEval/DeepTeam and NVIDIA garak.
"""

__all__ = ["runner", "scorer", "adapters"]
