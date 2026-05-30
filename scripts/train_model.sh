#!/usr/bin/env bash
# Train the XGBoost match-outcome model. Uses real data if
# match_predictor/data/processed/matches.csv exists, else synthesizes a set so
# a model artifact (models/xgb_v1.pkl) is produced and predict.py stops using
# the heuristic fallback.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
activate_venv
c_blue "==> Training XGBoost model"
python -m match_predictor.src.train
c_green "==> Model written to match_predictor/models/xgb_v1.pkl"
