"""XGBoost training with calibration and a time-based split.

This is the Week 4-5 deliverable. It is written to run today against a small
synthetic dataset (so the pipeline is exercised end-to-end and a model artifact
is produced), and to swap in the real 5-season dataset once
``data/processed/matches.csv`` exists.

Key roadmap requirements honoured here:
  * 3-class softmax objective (home / draw / away)
  * time-based train/test split — never random (avoids leakage)
  * probability calibration (isotonic / sigmoid)
  * Brier score + log-loss reported on the holdout
"""

from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np

from match_predictor.src.features import FEATURE_ORDER

DATA = Path(__file__).resolve().parents[1] / "data" / "processed" / "matches.csv"
SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample" / "matches.csv"
MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "xgb_v1.pkl"


def _data_source() -> Path | None:
    """Prefer real processed data; fall back to the committed sample so the
    project trains a real model fully offline; else None (synthesize)."""
    if DATA.exists():
        return DATA
    if SAMPLE.exists():
        return SAMPLE
    return None


def _load_or_synthesize() -> tuple[np.ndarray, np.ndarray]:
    """Load processed/sample matches, or synthesize a set so training runs."""
    source = _data_source()
    if source is not None:
        import pandas as pd

        df = pd.read_csv(source)
        X = df[FEATURE_ORDER].to_numpy(dtype=float)
        y = df["result"].to_numpy()  # 0=home,1=draw,2=away, time-ordered
        return X, y

    rng = np.random.default_rng(42)
    n = 600
    X = rng.normal(size=(n, len(FEATURE_ORDER)))
    # Make the label depend on a couple of "real" features so it's learnable.
    elo_diff = X[:, FEATURE_ORDER.index("elo_diff")]
    logits = np.stack([elo_diff, np.zeros(n) + 0.2, -elo_diff], axis=1)
    y = logits.argmax(axis=1)
    return X, y


def train() -> dict:
    """Fit and calibrate the match model, then save its artifact.

    Returns:
        Training metrics, dataset source, and saved model path.
    """
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.metrics import brier_score_loss, log_loss
    from xgboost import XGBClassifier

    X, y = _load_or_synthesize()
    # Time-based split: first 80% train, last 20% holdout (rows are time-ordered).
    cut = int(len(X) * 0.8)
    X_tr, X_te, y_tr, y_te = X[:cut], X[cut:], y[:cut], y[cut:]

    base = XGBClassifier(
        objective="multi:softprob",
        num_class=3,
        n_estimators=300,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="mlogloss",
    )
    model = CalibratedClassifierCV(base, method="isotonic", cv=3)
    model.fit(X_tr, y_tr)

    proba = model.predict_proba(X_te)
    ll = log_loss(y_te, proba, labels=[0, 1, 2])
    # one-vs-rest Brier averaged over classes
    brier = float(
        np.mean([brier_score_loss((y_te == c).astype(int), proba[:, c]) for c in range(3)])
    )

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MODEL_PATH, "wb") as fh:
        pickle.dump(model, fh)

    src = _data_source()
    metrics = {
        "log_loss": round(ll, 4),
        "brier": round(brier, 4),
        "n_train": int(cut),
        "n_test": int(len(X) - cut),
        "data_source": str(src) if src else "synthetic",
        "synthetic": src is None,
        "model_path": str(MODEL_PATH),
    }
    print("Training complete:", metrics)
    return metrics


if __name__ == "__main__":
    train()
