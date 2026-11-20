"""Evaluation metrics: Brier score, log-loss, and the bookmaker baseline.

The headline metric from the roadmap is *beating the bookmaker implied
probability baseline* on the holdout set. This module computes both the model
and the baseline so they can be compared directly.
"""

from __future__ import annotations

import numpy as np


def log_loss_3class(y_true: np.ndarray, proba: np.ndarray) -> float:
    """Calculate multiclass log-loss for the three match outcomes.

    Args:
        y_true: Integer outcome labels in home, draw, away order.
        proba: Per-outcome predicted probabilities.

    Returns:
        The log-loss over the supplied predictions.
    """
    from sklearn.metrics import log_loss

    return float(log_loss(y_true, proba, labels=[0, 1, 2]))


def multiclass_brier(y_true: np.ndarray, proba: np.ndarray) -> float:
    """Calculate mean multiclass Brier score.

    Args:
        y_true: Integer outcome labels in home, draw, away order.
        proba: Per-outcome predicted probabilities.

    Returns:
        The mean sum of squared probability errors.
    """
    onehot = np.eye(3)[y_true]
    return float(np.mean(np.sum((proba - onehot) ** 2, axis=1)))


def bookmaker_baseline(implied: np.ndarray) -> np.ndarray:
    """Return the market's implied probabilities as the baseline prediction.

    Args:
        implied: Market-implied probabilities for each outcome.

    Returns:
        The supplied baseline probabilities unchanged.
    """
    return implied


def compare_to_baseline(
    y_true: np.ndarray, model_proba: np.ndarray, implied: np.ndarray
) -> dict[str, float | bool]:
    """Compare model predictions with bookmaker-implied probabilities.

    Args:
        y_true: Integer outcome labels in home, draw, away order.
        model_proba: Model probability for each outcome and sample.
        implied: Bookmaker-implied probability for each outcome and sample.

    Returns:
        Log-loss and Brier scores for both sources and the comparison result.
    """
    model_ll = log_loss_3class(y_true, model_proba)
    base_ll = log_loss_3class(y_true, implied)
    return {
        "model_log_loss": round(model_ll, 4),
        "baseline_log_loss": round(base_ll, 4),
        "beats_baseline": model_ll < base_ll,
        "model_brier": round(multiclass_brier(y_true, model_proba), 4),
        "baseline_brier": round(multiclass_brier(y_true, implied), 4),
    }
