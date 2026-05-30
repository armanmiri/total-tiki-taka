# CLAUDE.md — project guide for Claude Code

This file is auto-loaded by Claude Code. It tells any agent (or a second account)
how this repo is built and how to extend it safely. Read `ONBOARDING.md` for the
fuller narrative and `docs/` for depth.

## What this is
`total-tiki-taka` — an open-source football-AI portfolio monorepo with three
linked projects plus a security/eval/observability platform:
1. **football_mcp/** — MCP server exposing 11 PL/UCL data tools.
2. **match_predictor/** — calibrated XGBoost + LLM briefing, REST + MCP tool.
3. **llm_eval/** — functional eval harness (LLM-as-a-judge) **and** a security
   **red-team** harness (`llm_eval/redteam/`).
Plus: `shared/` (the spine), `dashboard/` (local observability UI),
`infra/` (local docker-compose + AWS Terraform), `scripts/` (run scripts).

## Non-negotiable invariants (keep these true)
1. **Import is always safe** — no module does network/secret/IO at import time.
2. **`DRY_RUN=true` works everywhere** — mock data + mock LLM, no keys/network.
   The test suite runs under this; never break it.
3. **Tracing/logging never breaks callers** — every Langfuse/logsink call is
   exception-swallowed.
4. **One config switch** — `DEPLOY_ENV` (`local`=Ollama, `aws`=Bedrock) is the
   only thing that changes between environments. Don't hardcode a backend.
5. **One prediction path** — REST and the MCP `predict_match` tool both call
   `match_predictor.src.predict.predict`. Keep it that way.
6. **Fail closed on tool args** — tool inputs go through `shared/security.py`.

## Two deployments, one codebase
- **Local (free):** Ollama + `infra/local/docker-compose.yml` (Langfuse + stores)
  + the on-device logsink. `$0`.
- **AWS:** `infra/aws/` Terraform (ECS Fargate + ALB + Bedrock + optional
  self-hosted Langfuse). Ready but **never `apply`** without the owner.

## How to work here
- Use the run scripts in `scripts/` (bootstrap, doctor, run_tests, run_eval,
  run_redteam, run_stack, run_dashboard). `./scripts/doctor.sh` = live gap check.
- Validate without running the app: `python -m py_compile <files>` and
  `DRY_RUN=true pytest -q`.
- Commit in small, logical, conventional commits (`feat(scope):`, `test:`,
  `docs:`). The owner wants many meaningful commits, not big dumps.
- **Do NOT** add a `Co-Authored-By: Claude` trailer to commits (owner preference).
- Keep the README the canonical entry point; update `docs/STATUS.md` when you
  change what's done vs pending.

## Current gaps to pick up (see docs/STATUS.md §2)
- FBref/Understat scrapers (real branches in `shared/football_data.py`).
- Real 5-season `match_predictor/data/processed/matches.csv` + train.
- Grow eval sets to 200/50/50; wire `compare_to_baseline` on real data.
- Optional: deepen DSPy/RAGAS/Giskard/Guardrails integrations (registry in
  `llm_eval/integrations.py`, guardrail hook in `shared/guardrails.py`).

## Owner context
Built on a dev laptop (this machine is NOT for running the stack — a separate
machine runs it). Default to static validation; never assume you can run servers
here unless told. Remote: `github.com/armanmiri/total-tiki-taka` (auth via gh in
`GH_CONFIG_DIR=~/.gh`).
