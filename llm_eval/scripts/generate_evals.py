"""Helper to grow the eval sets from source data.

Roadmap calls for 200 factual + 50 hallucination + 50 reasoning questions.
Hand-authoring is what makes the harness credible, so this script only
*scaffolds* new questions from the tracked data (standings/players) for a human
to verify and edit — it never auto-labels ground truth it can't verify.

    python -m llm_eval.scripts.generate_evals --out factual_qa --n 20
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from shared import football_data

EVALS_DIR = Path(__file__).resolve().parents[1] / "evals"


def scaffold_factual(n: int) -> list[dict[str, object]]:
    """Create review-only factual questions from current standings.

    Args:
        n: Maximum number of standings rows to use.

    Returns:
        Draft evaluation records marked for human review.
    """
    out = []
    standings = football_data.get_standings("PL")
    for i, row in enumerate(standings[:n]):
        out.append(
            {
                "id": f"auto_factual_{i}",
                "category": "factual_qa",
                "question": f"How many points does {row['team']} have in the Premier League table?",
                "expected": str(row["points"]),
                "source": "football-data.org standings",
                "_needs_review": True,
            }
        )
    return out


def main() -> None:
    """Write a review-only evaluation scaffold from CLI options.

    Returns:
        None.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="factual_qa")
    parser.add_argument("--n", type=int, default=10)
    args = parser.parse_args()

    items = scaffold_factual(args.n)
    path = EVALS_DIR / f"{args.out}.generated.jsonl"
    path.write_text("\n".join(json.dumps(it) for it in items))
    print(f"Wrote {len(items)} scaffolded questions -> {path}")
    print("Review and merge into the curated set before using.")


if __name__ == "__main__":
    main()
