"""End-to-end eval pipeline: run -> judge -> metrics -> report -> regression.

This is the single command the README and CI call. It evaluates a list of
models, judges every answer with the judge model, writes the leaderboard, and
applies the regression gate.

    python -m llm_eval.src.pipeline --models llama3.1:8b,mistral:7b --dry-run
"""

from __future__ import annotations

import argparse
import logging

from llm_eval.src import regression, report, runner
from llm_eval.src.judge import judge_one
from shared.config import settings
from shared.observability import flush, trace

log = logging.getLogger("football_ai.eval.pipeline")


def evaluate_models(
    models: list[str],
    eval_names: list[str] | None = None,
    judge_model: str | None = None,
    mock: bool | None = None,
    run_date: str = "TBD",
) -> dict:
    """Run evaluations, judge outputs, write reports, and check regression.

    Args:
        models: Model identifiers to evaluate.
        eval_names: Evaluation set names, or ``None`` for all configured sets.
        judge_model: Optional model identifier for scoring.
        mock: Force deterministic offline responses when true.
        run_date: Date label included in generated reports.

    Returns:
        Summaries, report paths, and the regression verdict.
    """
    eval_names = eval_names or runner.EVAL_SETS
    summaries: dict[str, dict] = {}

    for model in models:
        run_out = runner.run(model, eval_names, mock=mock)
        records = run_out["records"]

        judged = []
        for rec in records:
            with trace(
                "eval.judge",
                tags=["llm-eval", "judge", model],
                metadata={"qid": rec.get("id"), "model": model},
            ) as t:
                judged.append(judge_one(rec, judge_model=judge_model, mock=mock, trace=t))

        summaries[model] = report.summarize_model(records, judged)

    flush()
    paths = report.write_reports(summaries, run_date=run_date)
    verdict = regression.check(summaries)
    if verdict.get("reason", "").startswith("no baseline"):
        regression.save_baseline(summaries)

    return {"summaries": summaries, "reports": paths, "regression": verdict}


def main() -> None:
    """Parse CLI options and run the full evaluation pipeline."""
    parser = argparse.ArgumentParser(description="Run the full eval pipeline")
    parser.add_argument("--models", required=True, help="Comma-separated model ids.")
    parser.add_argument("--evals", default="all")
    parser.add_argument("--judge", default=None, help="Judge model (defaults to settings).")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--date", default="TBD")
    args = parser.parse_args()
    logging.basicConfig(level=settings.log_level)

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    names = runner.EVAL_SETS if args.evals == "all" else args.evals.split(",")
    out = evaluate_models(
        models, names, judge_model=args.judge, mock=args.dry_run or None, run_date=args.date
    )
    print(report.build_leaderboard(out["summaries"], run_date=args.date))
    print("\nRegression:", out["regression"])


if __name__ == "__main__":
    main()
