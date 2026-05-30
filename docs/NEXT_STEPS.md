# Next Steps — Handoff Guide (run it on your native device)

This repo was **built on your code device and never executed here** (no install,
no server, no Docker, no AWS). Everything is written to run, and the offline
path is designed to work on first try — but it has not been run yet. This guide
is your checklist to bridge that gap on the device you'll actually run it on.

> Status legend: ✅ done in repo · 🔲 you do this on the run device · 🧪 verify

---

## Phase 0 — Get the code on the run device

```bash
git clone https://github.com/armanmiri/total-tiki-taka.git
cd total-tiki-taka
./scripts/bootstrap.sh           # 🔲 venv + deps + .env + Langfuse secrets
./scripts/doctor.sh              # 🧪 gap analysis: ready vs to-add
```

🧪 **First smoke test (offline, should pass with zero config):**
```bash
./scripts/run_tests.sh                        # the whole suite
./scripts/run_mcp.sh --list                   # 11 tools listed
./scripts/run_eval.sh                         # writes results/leaderboard.md
./scripts/run_redteam.sh                      # writes results/redteam_report.md
./scripts/run_predict.sh Arsenal Chelsea 31   # a full mock prediction
./scripts/run_dashboard.sh                    # http://localhost:8050 — see it all
```
If any of these fail, that's the first thing to fix — they need no keys.

---

## Phase 1 — Local LLM (Ollama)

```bash
brew install ollama && ollama serve           # 🔲
ollama pull llama3.1:8b mistral:7b qwen2.5:14b  # 🔲 (pull individually if needed)
```
🧪 Turn off dry-run for one call:
```bash
DRY_RUN=false python -c "from match_predictor.src.predict import predict; \
import json; print(json.dumps(predict('Arsenal','Chelsea',31), indent=2))"
```
The `briefing` field should now be real model text (not `[mock...]`).

**Likely gaps to bridge:**
- If `briefing` errors: confirm `ollama serve` is up and `OLLAMA_MODEL` matches
  a pulled model.
- 18 GB RAM: run the judge model (`qwen2.5:14b`) separately from the 8B models;
  `ollama stop` between heavy steps.

---

## Phase 2 — Self-hosted Langfuse (deep eval / tracing)

```bash
cd infra/local && cp .env.example .env        # 🔲
# generate stable secrets (see SETUP.md §5) and paste into .env   # 🔲
docker compose up -d                            # 🔲
open http://localhost:3000
```
Put the Langfuse keys into the **app** `.env` (repo root). Then:
```bash
DRY_RUN=false make eval-dry      # or a real predict — traces appear in the UI
```
🧪 Open Langfuse → you should see traces tagged `llm-eval`, `match-predictor`,
`football-mcp`, with judge scores attached.

**Likely gaps:**
- ClickHouse/Postgres slow to become healthy on first boot — give it a minute.
- No traces showing → keys mismatch between `infra/local/.env` and root `.env`.

---

## Phase 3 — Real data

1. 🔲 Get the free keys (football-data.org, The Odds API) — see SETUP.md §2.
2. 🔲 Put them in root `.env`, set `DRY_RUN=false`.
3. 🔲 Implement the FBref/Understat scrapers in `shared/football_data.py`
   (`get_player_stats`/`get_xg_data` real branches — currently mock-only).
4. 🔲 Collect 5 seasons → `match_predictor/data/processed/matches.csv` with the
   columns in `features.FEATURE_ORDER` + a `result` column (0/1/2, time-ordered).
5. 🔲 `python -m match_predictor.src.train` → real `models/xgb_v1.pkl`.
6. 🧪 Confirm `evaluate.compare_to_baseline(...)["beats_baseline"]` is `True`
   on your holdout — that's the headline resume metric.

---

## Phase 4 — Connect to Claude Desktop (project 1 payoff)

1. 🔲 Copy the `football-mcp` block from `examples/claude_desktop_config.json`
   into `~/Library/Application Support/Claude/claude_desktop_config.json`.
2. 🔲 Restart Claude Desktop; run the prompts in `examples/demo_queries.md`.
3. 🧪 Record a 90-second GIF (roadmap checklist) for the README.

---

## Phase 5 — AWS deployment (when ready)

```bash
aws configure                                   # 🔲 profile with VPC/ECS/RDS/IAM
make tf-init && make tf-plan                     # 🧪 review the plan
docker build -f infra/docker/Dockerfile -t total-tiki-taka .   # 🔲
# push to ECR (terraform output ecr_repository_url), set var.predictor_image
# terraform apply                                # 🔲 only when you're ready
```
The AWS path runs Bedrock (no GPU), so `terraform apply` is the only thing that
costs money. **Nothing here has been applied.**

**Likely gaps:**
- Request Bedrock model access in the console first (Phase 6 of SETUP.md §6).
- `langfuse.tf` provisions Postgres + the web service skeleton; you must supply
  ClickHouse/Redis/S3 endpoints via the Secrets Manager secret (`var
  .langfuse_secret_arn`). Reuse your existing managed-datastore pattern.

---

## Known intentional gaps (not bugs)

These are deliberately stubbed/synthetic so the repo runs today; they are the
real "build" work the roadmap describes:

- **FBref / Understat scrapers** → mock data only (`shared/football_data.py`).
- **Training data** → `train.py` synthesizes a learnable set until you provide
  a real `matches.csv`.
- **Eval sets** → ~20 curated questions seeded; roadmap target is 200/50/50.
  Grow them with `python -m llm_eval.scripts.generate_evals` + manual review.
- **AWS Langfuse datastores** → ClickHouse/Redis/S3 are inputs, not provisioned.

---

## Suggested commit cadence on the run device

You'll be filling the gaps above — keep commits small and meaningful (the
roadmap wants ≥5 real commits, not one dump). A natural sequence:
`feat: ollama briefing live` → `feat: fbref scraper` → `feat: real training
data + model` → `feat: 200 curated eval questions` → `docs: README demo GIF`.
