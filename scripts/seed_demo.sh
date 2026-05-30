#!/usr/bin/env bash
# Seed the project with demo/mock data so EVERYTHING has something to show
# without first running real models:
#   * copies the sample training set into data/processed/ (so train works)
#   * copies sample eval/red-team results into llm_eval/results/
#   * replays sample observability events into the on-device log store (var/logs)
# Idempotent and safe; uses only committed sample data (no network).
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
activate_venv

c_blue "==> Seeding demo data"

# 1) training data
if [ ! -f match_predictor/data/processed/matches.csv ]; then
  cp match_predictor/data/sample/matches.csv match_predictor/data/processed/matches.csv
  c_green "    copied sample matches.csv -> data/processed/ (run ./scripts/train_model.sh next)"
else
  c_yellow "    data/processed/matches.csv exists — left untouched"
fi

# 2) eval / red-team result artifacts
mkdir -p llm_eval/results
cp -n dashboard/sample_data/leaderboard.md     llm_eval/results/leaderboard.md     2>/dev/null || true
cp -n dashboard/sample_data/summary.json       llm_eval/results/summary.json       2>/dev/null || true
cp -n dashboard/sample_data/redteam_report.md  llm_eval/results/redteam_report.md  2>/dev/null || true
c_green "    seeded llm_eval/results/ (leaderboard + redteam report)"

# 3) replay sample events into the on-device log store
python - <<'PY'
import json
from pathlib import Path
from shared import logsink
from shared.config import settings
settings.log_sink_enabled = True
n = 0
for line in Path("dashboard/sample_data/events.jsonl").read_text().splitlines():
    if not line.strip():
        continue
    e = json.loads(line)
    logsink.emit(e["type"], e["name"], tags=e.get("tags"), data=e.get("data"))
    n += 1
print(f"    replayed {n} events into {settings.log_dir}")
PY

c_green "==> Demo data seeded. Now: ./scripts/run_dashboard.sh  ->  http://localhost:8050"
