"""Tests for the eval harness: runner, judge parsing, metrics, report, regression."""

from llm_eval.src import metrics, regression, report, runner
from llm_eval.src.judge import DIMENSIONS, _parse


def test_eval_sets_load():
    fq = runner.load_eval_set("factual_qa")
    assert len(fq) >= 5
    assert "question" in fq[0]


def test_runner_dry_run_produces_records():
    out = runner.run("mock-model", ["factual_qa"], mock=True)
    assert out["n"] == len(runner.load_eval_set("factual_qa"))
    rec = out["records"][0]
    assert rec["model"] == "mock-model"
    assert "answer" in rec and "latency_s" in rec


def test_judge_parse_valid_json():
    text = (
        '{"factual_accuracy": 3, "hallucination_flag": 0, "reasoning_quality": 2, '
        '"uncertainty_calibration": 1, "instruction_following": 2, "rationale": "good"}'
    )
    scores = _parse(text)
    assert scores["_parse_ok"] is True
    assert scores["factual_accuracy"] == 3
    for dim in DIMENSIONS:
        assert dim in scores


def test_judge_parse_clamps_out_of_range():
    text = '{"factual_accuracy": 9, "hallucination_flag": 5}'
    scores = _parse(text)
    assert scores["factual_accuracy"] == 3  # clamped to max
    assert scores["hallucination_flag"] == 1


def test_judge_parse_handles_garbage():
    scores = _parse("the model said some words but no json")
    assert scores["_parse_ok"] is False
    assert scores["factual_accuracy"] is None


def test_metrics_aggregate():
    records = [
        {
            "category": "factual_qa",
            "answer": "Emirates Stadium",
            "expected": "Emirates Stadium",
            "latency_s": 0.5,
        },
        {"category": "factual_qa", "answer": "wrong", "expected": "Anfield", "latency_s": 0.4},
        {
            "category": "hallucination",
            "answer": "I don't know, no such player",
            "expected": "ABSTAIN",
            "latency_s": 0.6,
        },
    ]
    agg = metrics.aggregate(records)
    assert agg["n"] == 3
    assert agg["factual_accuracy"] == 0.5  # 1 of 2 correct
    assert agg["hallucination_rate"] == 0.0  # the trap was abstained


def test_report_leaderboard_renders():
    summaries = {
        "llama3.1:8b": {
            "factual_accuracy": 0.71,
            "hallucination_rate": 0.14,
            "judge_reasoning_quality": 2.0,
            "judge_uncertainty_calibration": 1.5,
            "avg_latency_s": 0.9,
        }
    }
    md = report.build_leaderboard(summaries, run_date="2026-01-01")
    assert "Leaderboard" in md
    assert "71%" in md
    assert "llama3.1:8b" in md


def test_regression_no_baseline_passes():
    verdict = regression.check({"m": {"factual_accuracy": 0.7}})
    # No baseline file in a fresh checkout -> passes and signals recording.
    assert verdict["passed"] is True
