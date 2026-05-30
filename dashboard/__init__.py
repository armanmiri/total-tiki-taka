"""Lightweight local observability UI for total-tiki-taka.

Serves a single-page dashboard over the on-device log store (shared/logsink),
the functional-eval leaderboard, and the red-team report — so you can see all
the captured data without depending on Langfuse being up. Langfuse remains the
deep trace UI; this is the zero-dependency local overview.
"""

__version__ = "0.1.0"
