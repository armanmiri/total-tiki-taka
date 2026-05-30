"""Shared layer used by all three projects.

Provides a single config surface, a swappable LLM client (Ollama locally /
Bedrock on AWS), a Langfuse tracing client (no-op when unconfigured), and a
TTL disk cache. Importing this package never requires network access or API
keys — everything degrades to a safe local default.
"""

from shared.config import settings  # noqa: F401
