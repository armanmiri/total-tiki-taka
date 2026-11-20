"""Eval runner — run an eval set against any model and capture outputs.

Each (model, question) pair becomes a Langfuse trace, so the *deep eval* —
per-question generations, judge scores, latencies — is browsable in the same
self-hosted Langfuse used in production. Raw outputs are also written to JSON so
the metrics/report steps can run offline.

CLI:
    football-eval --model llama3.1:8b --evals factual_qa --dry-run
    python -m llm_eval.src.runner --model qwen2.5:14b --evals all
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path

from shared.config import settings
from shared.llm import get_llm
from shared.observability import flush, trace

log = logging.getLogger("football_ai.eval.runner")

EVALS_DIR = Path(__file__).resolve().parents[1] / "evals"
RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
EVAL_SETS = ["factual_qa", "hallucination", "reasoning"]


def load_eval_set(name: str) -> list[dict]:
    """Load evaluation records from a named JSONL file.

    Args:
        name: Evaluation set basename, without the ``.jsonl`` suffix.

    Returns:
        Parsed records, or an empty list when the set is missing.
    """
    path = EVALS_DIR / f"{name}.jsonl"
    if not path.exists():
        return []
    with open(path) as fh:
        return [json.loads(line) for line in fh if line.strip()]


def run(model: str, eval_names: list[str], mock: bool | None = None) -> dict:
    """Run selected evaluations and save raw model responses.

    Args:
        model: Model identifier to evaluate.
        eval_names: Names of the evaluation sets to run.
        mock: Force deterministic offline responses when true.

    Returns:
        Model identifier, result count, output path, and records.
    """
    llm = get_llm(model=model, mock=mock)
    records = []
    for eval_name in eval_names:
        items = load_eval_set(eval_name)
        log.info("Running %d items from %s against %s", len(items), eval_name, model)
        for item in items:
            with trace(
                f"eval.{eval_name}",
                tags=["llm-eval", eval_name, model],
                metadata={"qid": item.get("id"), "model": model},
            ) as t:
                t0 = time.perf_counter()
                out = llm.generate(
                    item["question"],
                    system=item.get("system"),
                    temperature=0.0,
                    max_tokens=400,
                    trace=t,
                )
                latency = time.perf_counter() - t0
                records.append(
                    {
                        "eval": eval_name,
                        "model": model,
                        "id": item.get("id"),
                        "category": item.get("category", eval_name),
                        "question": item["question"],
                        "expected": item.get("expected"),
                        "answer": out.text,
                        "latency_s": round(latency, 3),
                        "meta": {
                            k: v
                            for k, v in item.items()
                            if k not in {"question", "expected", "system"}
                        },
                    }
                )
    flush()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    safe_model = model.replace(":", "_").replace("/", "_")
    out_path = RESULTS_DIR / f"raw_{safe_model}.json"
    out_path.write_text(json.dumps(records, indent=2))
    log.info("Wrote %d records -> %s", len(records), out_path)
    return {"model": model, "n": len(records), "path": str(out_path), "records": records}


def main() -> None:
    """Parse CLI options and run the requested evaluation sets."""
    parser = argparse.ArgumentParser(description="Run LLM evals")
    parser.add_argument("--model", required=True, help="Model under test (Ollama/Bedrock id).")
    parser.add_argument("--evals", default="all", help="Comma list or 'all'.")
    parser.add_argument("--dry-run", action="store_true", help="Offline mock model.")
    args = parser.parse_args()
    logging.basicConfig(level=settings.log_level)

    names = EVAL_SETS if args.evals == "all" else args.evals.split(",")
    run(args.model, names, mock=args.dry_run or None)


if __name__ == "__main__":
    main()
