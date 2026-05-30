#!/usr/bin/env bash
# Download free public football data and build the training set.
# Source: football-data.co.uk (results + odds, no key). Optional xG via soccerdata.
#   ./scripts/fetch_data.sh                 # default 5 PL seasons
#   ./scripts/fetch_data.sh 2223,2324       # specific seasons
#   NO_XG=1 ./scripts/fetch_data.sh         # skip Understat xG enrichment
# Runs on your run machine (downloads data).
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
activate_venv

SEASONS="${1:-}"
ARGS=()
[ -n "$SEASONS" ] && ARGS+=(--seasons "$SEASONS")
[ "${NO_XG:-0}" = "1" ] && ARGS+=(--no-xg)

c_blue "==> Building match_predictor/data/processed/matches.csv from football-data.co.uk"
python -m match_predictor.src.ingest "${ARGS[@]}"
c_green "==> Done. Next: ./scripts/train_model.sh"
