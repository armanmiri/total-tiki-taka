# Project Status & Gap Analysis

Last updated: this commit. Run `./scripts/doctor.sh` on your Mac for a live
version of the bottom two sections.

Legend: ✅ done & in-repo · 🟡 works via mock/fallback (real version is your data/keys) · 🔲 not built yet (intentional roadmap work)

---

## 1. Capabilities — what's built

| Area | Status | Notes |
|------|:--:|-------|
| Monorepo structure, packaging, MIT license | ✅ | `pyproject.toml`, importable packages, console scripts |
| Shared config (`DEPLOY_ENV` switch) | ✅ | one `Settings`, env-driven |
| Swappable LLM client (Ollama / Bedrock / Mock) | ✅ | `shared/llm.py`, one interface |
| Langfuse tracing (self-hosted), no-op when off | ✅ | `shared/observability.py` |
| TTL disk cache | ✅ | `shared/cache.py` |
| Data layer with mock fallback | 🟡 | `shared/football_data.py`; real football-data.org wired, FBref/Understat stubbed |
| **Project 1 — MCP server (11 tools)** | ✅ | `football_mcp/`, `--dry-run`, Claude Desktop config |
| Input validation / SSRF & traversal guards | ✅ | `shared/security.py`, wired into odds/players tools |
| **Project 2 — match predictor** | ✅ | features, calibrated XGBoost, time-split, heuristic fallback, briefing, FastAPI |
| **Project 3 — functional eval harness** | ✅ | runner, LLM-as-a-judge (5 dims), metrics, leaderboard, regression gate |
| **Security red-team harness** | ✅ | injection / jailbreak / secret-leak / harmful-refusal / tool-abuse; ASR report + Langfuse |
| Output guardrails (secret/system-prompt scanner; OSS-pluggable) | ✅ | `shared/guardrails.py` (Guardrails AI / NeMo optional) |
| OSS integration registry (DSPy, RAGAS, DeepEval, Giskard, promptfoo, garak, Guardrails, NeMo) | ✅ | `llm_eval/integrations.py` + extras; import-guarded |
| On-device log store (all events → JSONL) | ✅ | `shared/logsink.py`; powers the UI even with Langfuse off |
| Local observability UI (dashboard) | ✅ | `dashboard/` FastAPI + static; `:8050`; reads logsink + results |
| Bally-design React UI (obs + chat + landing) | ✅ | high-fidelity UI in `dashboard/static/`; wired to live `/api/*` via `obs/obs-live.js` (mock fallback offline); served at `/`, `/chat`, `/home` |
| Agent handoff guides (other Claude account) | ✅ | `CLAUDE.md`, `ONBOARDING.md` |
| Local deployment (docker-compose: Langfuse + datastores + API) | ✅ | `infra/local/` |
| AWS deployment (Terraform ECS Fargate + ALB + Bedrock + Langfuse) | ✅ | `infra/aws/` — ready, **not applied** |
| Offline test suite | ✅ | `tests/` — mcp tools, predictor, eval, security, shared |
| CI (ruff + pytest + terraform validate) | ✅ | `.github/workflows/ci.yml` |
| Run scripts (bootstrap/doctor/stack/eval/redteam/...) | ✅ | `scripts/` |
| Docs (architecture / deep-dive / setup / next-steps / status) | ✅ | `docs/` + enhanced roadmap.docx |

## 1b. Newly added (this milestone)

| Area | Status | Notes |
|------|:--:|-------|
| Cloud LLM option (no local compute) | ✅ | `LLM_PROVIDER=openai_compatible` → Groq/OpenRouter/Gemini/Together (`shared/llm.py`) |
| Free public data ingestion | ✅ | `match_predictor/src/ingest.py` (football-data.co.uk + Understat via soccerdata) |
| FBref / Understat scrapers | ✅ | real branches in `shared/football_data.py` (soccerdata, import-guarded, mock fallback) |
| Committed sample dataset (offline real model) | ✅ | `match_predictor/data/sample/matches.csv` (240 rows); `train.py` falls back to it |
| Mock observability dataset + dashboard fallback | ✅ | `dashboard/sample_data/`; UI populated out of the box; `scripts/seed_demo.sh` |

## 2. Remaining roadmap work (optional polish)

| Item | Status | What it needs |
|------|:--:|----------------|
| Full 5-season real dataset | 🟡 | `./scripts/fetch_data.sh` / `make ingest` on the run machine (downloads) |
| Trained model on real data | 🟡 | `make train` already works on the committed sample; swap in real CSV for production |
| Eval set at full 200/50/50 scale | 🟡 | ~31 curated seeded; grow with `generate_evals.py` + manual review |
| Beat-the-bookmaker metric | 🟡 | `evaluate.compare_to_baseline` ready; needs real odds data to report |
| Demo GIFs for README | 🔲 | record once running in Claude Desktop |

---

## 3. What YOU must add for a real local run (the only blockers)

Everything runs **offline on mock data today**. To go live you add, in order:

1. **Nothing** for the offline path — `./scripts/run_tests.sh`, `run_eval.sh`,
   `run_redteam.sh`, `run_predict.sh` all work with zero keys.
2. **Ollama + models** (`./scripts/pull_models.sh`) → real local LLM instead of mock.
3. **API keys** in `.env` (free): `FOOTBALL_DATA_API_KEY`, `ODDS_API_KEY` → real data.
4. **Langfuse keys** in `.env` (created by `./scripts/run_stack.sh` on first boot) → tracing on.
5. **Training data**: drop `matches.csv` in `match_predictor/data/processed/`, then `./scripts/train_model.sh`.
6. **(AWS only)** an AWS profile + Bedrock model access → `make tf-plan` / apply.

## 4. One-command paths

```bash
./scripts/bootstrap.sh     # venv + deps + .env + stable Langfuse secrets
./scripts/doctor.sh        # live gap analysis on your machine
./scripts/run_tests.sh     # offline suite (no keys)
./scripts/run_redteam.sh   # security ASR report (dry-run)
./scripts/run_stack.sh     # local Langfuse + API
```
