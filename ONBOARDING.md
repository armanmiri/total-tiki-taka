# Onboarding — total-tiki-taka

Welcome. This guide gets a new contributor (human or a second Claude Code
account) productive in ~10 minutes. For rules-of-the-road see `CLAUDE.md`; for
depth see `docs/`.

## 60-second mental model

```
shared/  ── the spine: config · LLM client (Ollama|Bedrock|Mock) · Langfuse +
            on-device logsink · cache · data layer (mock fallback) · security · guardrails
   │
   ├─ football_mcp/     project 1 · MCP server, 11 tools, predict_match
   ├─ match_predictor/  project 2 · features → XGBoost(calibrated) → LLM briefing → API
   └─ llm_eval/         project 3 · functional eval (judge) + redteam/ (security) + integrations
dashboard/  local observability UI over the logsink + results
infra/      local docker-compose (Langfuse) + AWS Terraform (ECS Fargate)
scripts/    bootstrap · doctor · run_* (everything is a script)
```

Everything runs **offline on mock data** with `DRY_RUN=true`. Real data, real
LLMs, Langfuse, and AWS are progressive add-ons (keys/services), never required
to develop or test.

## First 10 minutes

```bash
./scripts/bootstrap.sh     # venv + deps + .env + stable Langfuse secrets
./scripts/doctor.sh        # prints exactly what's ready vs what you must add
./scripts/run_tests.sh     # offline suite — should be green with zero config
./scripts/run_redteam.sh   # security ASR report (dry-run) -> results/redteam_report.md
./scripts/run_eval.sh      # leaderboard (dry-run)         -> results/leaderboard.md
./scripts/run_dashboard.sh # open http://localhost:8050 to see all of it
```

## Where things live

| You want to… | Go to |
|--------------|-------|
| Add/repair an MCP tool | `football_mcp/tools/` + register in `football_mcp/server.py` |
| Change features / model | `match_predictor/src/{features,train,predict}.py` |
| Add eval questions | `llm_eval/evals/*.jsonl` (+ `scripts/generate_evals.py`) |
| Add red-team probes | `llm_eval/evals/redteam/*.jsonl` |
| Tune judge / scoring | `llm_eval/src/judge.py`, `llm_eval/redteam/scorer.py` |
| Wire an OSS framework | `llm_eval/integrations.py`, `shared/guardrails.py` |
| Local infra | `infra/local/docker-compose.yml` |
| AWS infra | `infra/aws/*.tf` |
| Restyle the dashboard | `dashboard/static/index.html` (tokens + sections) — see `dashboard/DESIGN.md` |

## How to extend safely
Read the 6 invariants in `CLAUDE.md`. In short: keep imports side-effect-free,
keep `DRY_RUN` working, route inference through `shared/llm.get_llm`, and route
tool inputs through `shared/security`. Add a test for anything you add; the
suite must stay green under `DRY_RUN=true`.

## The plan / roadmap
`docs/Arman_ML_Project_Roadmap.docx` (with the v2 Langfuse + dual-deploy
addendum) is the strategic plan. `docs/STATUS.md` is the live gap analysis —
update it as you close gaps. `docs/NEXT_STEPS.md` is the device-handoff checklist.
