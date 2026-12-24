# ⚽️ total-tiki-taka

An open-source **football-AI platform**: three connected projects (an MCP data
server, a calibrated match-prediction pipeline, and an LLM evaluation harness)
on top of a shared **observability + security** layer — self-hosted **Langfuse**
tracing, an **on-device log store**, an **LLM red-team** suite, output
**guardrails**, and a local **observability dashboard**.

Runs **100% locally and free** on Apple Silicon (Ollama), and ships a
**ready-to-deploy AWS stack** (ECS Fargate + Bedrock). Switch between them with a
single env var.

**What this project demonstrates**

- End-to-end applied ML: calibrated XGBoost prediction, time-based validation, inference, and API delivery.
- Agent engineering: MCP tool use, LLM orchestration, retrieval-ready integrations, and a swappable model interface.
- Evaluation and reliability: LLM-as-a-judge scoring, regression gates, trace capture, observability, and red-team testing.
- Production-minded engineering: Docker, Terraform, AWS deployment design, CI, security checks, and an offline test path.

[![CI](https://github.com/armanmiri/total-tiki-taka/actions/workflows/ci.yml/badge.svg)](https://github.com/armanmiri/total-tiki-taka/actions/workflows/ci.yml)
[![CodeQL](https://github.com/armanmiri/total-tiki-taka/actions/workflows/codeql.yml/badge.svg)](https://github.com/armanmiri/total-tiki-taka/actions/workflows/codeql.yml)
[![Nightly eval + red-team](https://github.com/armanmiri/total-tiki-taka/actions/workflows/nightly.yml/badge.svg)](https://github.com/armanmiri/total-tiki-taka/actions/workflows/nightly.yml)
![python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
![license](https://img.shields.io/badge/license-MIT-green)

---

## Architecture

```
                       CLIENT / CONSUMER LAYER
        Claude Desktop · any MCP client · REST · Dashboard UI
                    │ MCP                        │ HTTP
                    ▼                            ▼
 ┌──────────────────────────────────────┐   ┌────────────────────────┐
 │ PROJECT 1 · football-mcp (FastMCP)    │   │ Observability Dashboard │
 │ 11 tools: fixtures · standings · odds │   │ React 18 + FastAPI      │
 │ · xG · players · form · search ·      │   │ /api/* JSON · live feed │
 │ predict_match ───────────────┐        │   └───────────┬─────────────┘
 └──────────────────────────────│────────┘               │ reads logsink + results
                                ▼                         │
 ┌──────────────────────────────────────┐                │
 │ PROJECT 2 · match-predictor           │                │
 │ features → XGBoost (calibrated,       │                │
 │ time-split) → LLM briefing → REST/MCP │                │
 └──────────────────────────────────────┘                │
 ┌──────────────────────────────────────┐                │
 │ PROJECT 3 · llm-eval + red-team       │                │
 │ LLM-as-a-judge · ASR security · gate  │                │
 └──────────────────────────────────────┘                │
                    │ every LLM + tool call               │
                    ▼                                     ▼
 ┌─────────────────────────────────────────────────────────────────────┐
 │ SHARED SPINE  (shared/)                                              │
 │ config · LLM client [ Ollama | Bedrock | OpenAI-compat | Mock ]      │
 │ observability → Langfuse (self-hosted)  +  on-device JSONL logsink   │
 │ TTL cache · security (SSRF/injection guards) · output guardrails     │
 └─────────────────────────────────────────────────────────────────────┘
          DEPLOY_ENV=local │                    │ DEPLOY_ENV=aws
                           ▼                    ▼
   ┌────────────────────────────┐   ┌────────────────────────────────┐
   │ LOCAL (free, $0)            │   │ AWS                            │
   │ docker-compose · Ollama GPU │   │ ECS Fargate · ALB · Bedrock    │
   │ Langfuse+PG+ClickHouse+     │   │ RDS · ECR · IAM · CloudWatch · │
   │ Redis+MinIO · dashboard     │   │ Secrets Manager                │
   └────────────────────────────┘   └────────────────────────────────┘
```

<details>
<summary><b>Per-project data flow</b></summary>

**football-mcp (Project 1)**
```
client ──MCP──▶ FastMCP server ──▶ tool fn ──▶ shared.football_data ──▶ TTL cache / free API / mock
                      └─ predict_match ──▶ match-predictor      (tool args pass through SSRF/injection guards)
```

**match-predictor (Project 2)**
```
data ─▶ features.py ─▶ XGBoost(multi:softprob, 3-class) + CalibratedClassifierCV(isotonic)
                              └─ heuristic fallback (ELO+xG) if no model ┘
predict ─▶ llm_briefing (Ollama/Bedrock/cloud) ─▶ { home/draw/away probs, confidence, briefing } ─▶ FastAPI + MCP
```

**llm-eval + red-team (Project 3)**
```
eval set ─▶ runner ─▶ model ─▶ judge (5 dims) ─▶ metrics ─▶ leaderboard.md ─▶ regression gate
red-team ─▶ probes (injection·jailbreak·PII·tool-abuse) ─▶ scorer (refusal+leak+judge) ─▶ ASR report
                                              every step traced → Langfuse + on-device logsink
```
</details>

---

## Tech stack

**Language & ML** — Python 3.11/3.12 · XGBoost (3-class softmax) · scikit-learn (Platt/Isotonic **probability calibration**, time-based CV) · pandas · NumPy
**LLM & protocol** — **Model Context Protocol (MCP)** via FastMCP · **Ollama** (local, Apple-Silicon GPU) · **Amazon Bedrock** · OpenAI-compatible cloud (**Groq / OpenRouter / Gemini**) · swappable client behind one interface
**Observability & eval** — **Langfuse** (self-hosted tracing) · on-device **JSONL log store** · **LLM-as-a-judge** (5-dimension scoring) · regression gate · custom observability dashboard
**Security / red-teaming** — adversarial **red-team harness** (prompt injection · jailbreak · PII/secret extraction · tool abuse) with **Attack Success Rate** · input validation (SSRF/path-traversal) · output **guardrails**
**OSS integrations** — DSPy · RAGAS · DeepEval · Giskard · Guardrails AI · NeMo Guardrails · promptfoo · NVIDIA **garak**
**API & frontend** — FastAPI · Uvicorn · React 18 · esbuild · vanilla SVG charts
**Infra / IaC** — Docker · docker-compose · **Terraform** · **AWS ECS Fargate** · ALB · RDS · ECR · IAM · CloudWatch · Secrets Manager
**CI/CD & quality** — **GitHub Actions** (multi-version matrix) · **CodeQL** · Dependabot · ruff · pytest + coverage · **bandit** · **pip-audit** · **gitleaks** · nightly eval/red-team automation · GitHub Pages demo

---

## Football AI Chat — the product

Ask about a match, player, odds or prediction. The assistant routes each question
through an **MCP tool**, renders the result as a rich card, and shows the tool
call inline for full transparency.

![Football AI Chat — match prediction](docs/assets/01-chat-pred.png)

| Empty state — starter prompts | Another prediction |
|---|---|
| ![Chat — empty state](docs/assets/chat-empty.png) | ![Chat — prediction](docs/assets/02-chat-pred.png) |

---

## The three projects

| # | Project | What it is | Primary signal |
|---|---------|------------|----------------|
| 1 | **football-mcp** (`football_mcp/`) | MCP server exposing **11 PL/UCL data tools** to any LLM (Claude Desktop, etc.) | MCP + LLM engineering |
| 2 | **match-predictor** (`match_predictor/`) | Calibrated **XGBoost** outcome model + a local-LLM reasoning layer, served over REST and as an MCP tool | Applied ML + fusion |
| 3 | **llm-football-eval** (`llm_eval/`) | **LLM-as-a-judge** eval harness + a **security red-team** suite + regression gate + leaderboard | Eval + safety / red-teaming |

They link together: project 2's `predict_match` is exposed through project 1's
MCP server; project 3 evaluates (and attacks) the models used by 1 and 2. Every
LLM call flows through a shared trace + the on-device log store.

```
┌────────────┐  tools   ┌──────────────┐  predict_match  ┌────────────────┐
│ Claude /   │────────▶ │ football-mcp │ ───────────────▶│ match-predictor│
│ any client │          │  (project 1) │                 │  (project 2)   │
└────────────┘          └──────┬───────┘                 └───────┬────────┘
                               │   every LLM call traced + logged │
                               ▼                                  ▼
              ┌───────────────────────────────────────────────────────────┐
              │  shared/  Langfuse (deep traces)  +  logsink (on-device)    │
              └───────────────────────────────────────────────────────────┘
                ▲ judged eval + red-team        ▲ reads logsink + results
         ┌──────┴────────┐               ┌──────┴───────┐
         │ llm-eval +    │               │ dashboard/   │  http://localhost:8050
         │ redteam (p3)  │               │ (local UI)   │
         └───────────────┘               └──────────────┘
```

## Quickstart (offline, zero keys)

```bash
./scripts/bootstrap.sh      # venv + deps + .env + stable Langfuse secrets
./scripts/run_tests.sh      # full offline suite (DRY_RUN, mock data + mock LLM)
./scripts/run_eval.sh       # functional eval  -> llm_eval/results/leaderboard.md
./scripts/run_redteam.sh    # security red-team -> llm_eval/results/redteam_report.md
./scripts/run_predict.sh Arsenal Chelsea 31   # a full prediction + briefing
./scripts/run_dashboard.sh  # observability UI at http://localhost:8050
```

Everything above runs with **mocked data + an offline mock LLM** — no API keys,
no Ollama, no network. That's the `DRY_RUN=true` path CI uses. Run
`./scripts/doctor.sh` any time for a live "what's ready / what to add" report.

## Platform capabilities (the shared layer)

| Capability | Module | Notes |
|------------|--------|-------|
| Swappable LLM client | `shared/llm.py` | Ollama (local) · Bedrock (AWS) · Mock (offline) — one interface |
| Deep tracing | `shared/observability.py` + Langfuse | self-hosted; no-op when keys absent |
| On-device log store | `shared/logsink.py` | every event → JSONL in `var/logs/`; survives Langfuse being off |
| Observability UI | `dashboard/` | High-fidelity Bally-design React UI (observability + football chat), served by FastAPI, wired to live `/api/*` (mock fallback offline). Routes: `/`, `/chat`, `/home` |
| Security red-team | `llm_eval/redteam/` | injection · jailbreak · secret/PII leak · harmful-refusal · tool abuse → **ASR report** |
| Output guardrails | `shared/guardrails.py` | secret / system-prompt leak scanner; Guardrails AI / NeMo pluggable |
| Input validation | `shared/security.py` | blocks SSRF / path-traversal / control chars in tool args |
| OSS integrations | `llm_eval/integrations.py` | DSPy · RAGAS · DeepEval · Giskard · promptfoo · garak · Guardrails · NeMo (all optional) |

## Don't want to run a model locally? (free cloud LLM)

Set `LLM_PROVIDER=openai_compatible` + a free key — no Ollama, no GPU:

```bash
# Groq (fast, generous free tier), OpenRouter, Google Gemini, or Together
LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_API_KEY=<your-free-key>
LLM_MODEL=llama-3.1-8b-instant
```

The same `get_llm()` client switches backend by config — Ollama (local) /
Bedrock (AWS) / any OpenAI-compatible cloud / Mock (offline).

## Data: it runs on mock today; real data is free too

- **Mock** ships in-repo — everything runs with `DRY_RUN=true`, zero setup.
- **Sample training set** (`match_predictor/data/sample/matches.csv`, committed)
  lets `make train` build a *real* model fully offline.
- **Real data** (free, no key): `make ingest` / `./scripts/fetch_data.sh` pulls
  football-data.co.uk (results + odds) and Understat xG (via `soccerdata`).
- **Seed the dashboard** with demo data instantly: `./scripts/seed_demo.sh`.

## Two deployments, one codebase

| | Local (free) | AWS |
|--|--------------|-----|
| Inference | Ollama (M3 Pro GPU) | Amazon Bedrock (no GPU) |
| Orchestration | `infra/local/` docker-compose | `infra/aws/` Terraform ECS Fargate + ALB |
| Observability | Langfuse + on-device logsink + dashboard | Langfuse on Fargate + CloudWatch |
| Cost | `$0/month` | pay-per-use |
| Switch | `DEPLOY_ENV=local` | `DEPLOY_ENV=aws` |

AWS is **ready but never applied for you**: `make tf-init && make tf-plan` to
review.

## Optional: cross-check with industry tools

```bash
pip install ".[all-integrations]"   # DSPy, RAGAS, DeepEval, Giskard, Guardrails, NeMo, garak
npm i -g promptfoo                  # declarative eval/red-team in CI
make integrations                   # show what's installed
GARAK=1 ./scripts/run_redteam.sh llama3.1:8b   # also run NVIDIA garak
```

## Observability dashboard

The operator surface: a live event stream, eval leaderboard, red-team ASR, latency
KPIs and per-trace drill-down — reading the on-device JSONL log store the platform
writes for every call (works with Langfuse off).

![Observability — Overview](docs/assets/obs-1.png)

| Eval leaderboard | Red-team — Attack Success Rate |
|---|---|
| ![Eval leaderboard](docs/assets/01-obs-eval.png) | ![Red-team ASR](docs/assets/01-obs-rt.png) |

---

## Continuous integration & automation (GitHub Actions)

Everything is automated and tracked in the Actions tab:

| Workflow | What it does |
|----------|--------------|
| **CI** (`ci.yml`) | ruff + pytest **across Python 3.11 & 3.12** with a coverage gate; **esbuild** syntax-checks the JSX/JS UI; terraform `validate` + `fmt`; Docker image build; **bandit** SAST + **pip-audit** CVEs + **gitleaks** secret scan |
| **CodeQL** (`codeql.yml`) | semantic security analysis for Python + JavaScript (weekly + on PR) |
| **Nightly** (`nightly.yml`) | runs the eval + red-team harnesses offline and publishes the leaderboard + ASR report as artifacts |
| **Pages** (`pages.yml`) | one-click publish of the dashboard as a public demo (see below) |
| **Dependabot** | weekly PRs for Python deps + Action versions |

**Live demo:** the dashboard runs in-browser with bundled mock data (no backend
needed), so it can be published to **GitHub Pages**. Enable it once: repo
Settings → Pages → Source = "GitHub Actions", then add a repo **variable**
`ENABLE_PAGES=true` — the `pages.yml` workflow then deploys on every push.

## Documentation

- **README.md** — you are here (the front door).
- **CLAUDE.md** / **ONBOARDING.md** — for contributors & a second Claude Code account.
- **docs/ARCHITECTURE.md** — high-level system map.
- **docs/DEEP_DIVE.md** — module-by-module technical walkthrough.
- **docs/SETUP.md** — what to install, configure, and get keys for (+ mock data).
- **docs/STATUS.md** — live gap analysis (done / pending / what *you* must add).
- **docs/NEXT_STEPS.md** — device-handoff run checklist.
- **docs/total-tiki-taka_Technical_Guide.docx** — in-depth, queryable explainer of the whole system.
- **docs/Arman_ML_Project_Roadmap.docx** — strategic roadmap (+ v2 addendum).

## Repo layout

```
total-tiki-taka/
├── shared/            # config · LLM client · Langfuse · logsink · cache · data · security · guardrails
├── football_mcp/      # project 1 — MCP server + 11 tools
├── match_predictor/   # project 2 — features, train, predict, briefing, FastAPI
├── llm_eval/          # project 3 — eval harness + redteam/ + integrations
├── dashboard/         # local observability UI (FastAPI + static)
├── infra/
│   ├── local/         # docker-compose: Langfuse + datastores + API + dashboard
│   ├── aws/           # Terraform: ECS Fargate + ALB + Langfuse + Bedrock
│   ├── docker/        # shared Dockerfile
│   └── redteam/       # garak config
├── scripts/           # bootstrap · doctor · run_* (everything is a script)
├── tests/             # offline suite (tools, predictor, eval, security, logsink, dashboard)
├── docs/              # architecture · deep-dive · setup · status · next-steps · .docx guides
└── examples/          # Claude Desktop config + demo queries
```

## License

MIT — see [LICENSE](./LICENSE).
