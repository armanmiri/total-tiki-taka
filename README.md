# ⚽️ total-tiki-taka

Open-source football AI portfolio — three connected projects that share one
data layer, one swappable LLM client, and one self-hosted **Langfuse** instance
for tracing and deep eval. Runs **100% locally** on Apple Silicon (Ollama), and
ships a **ready-to-deploy AWS stack** (ECS Fargate + Bedrock).

[![CI](https://github.com/armanmiri/total-tiki-taka/actions/workflows/ci.yml/badge.svg)](./.github/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.11+-blue)
![license](https://img.shields.io/badge/license-MIT-green)

---

## The three projects

| # | Project | What it is | Primary signal |
|---|---------|------------|----------------|
| 1 | **football-mcp** (`football_mcp/`) | An MCP server exposing 11 PL/UCL data tools to any LLM (Claude Desktop, etc.) | MCP + LLM engineering |
| 2 | **match-predictor** (`match_predictor/`) | XGBoost match-outcome model + a local-LLM reasoning layer, served over REST and as an MCP tool | Applied ML + fusion |
| 3 | **llm-football-eval** (`llm_eval/`) | Multi-model eval harness: LLM-as-a-judge, hallucination traps, regression gate, published leaderboard | Eval + safety thinking |

They link together: project 2's `predict_match` is exposed through project 1's
MCP server; project 3 evaluates the models used by 1 and 2. Every LLM call in
all three flows through a shared Langfuse trace.

```
┌─────────────┐   tools    ┌──────────────┐   predict_match   ┌────────────────┐
│ Claude /    │──────────▶ │ football-mcp │ ─────────────────▶│ match-predictor│
│ any client  │            │  (project 1) │                   │  (project 2)   │
└─────────────┘            └──────┬───────┘                   └───────┬────────┘
                                  │  every LLM call traced            │
                                  ▼                                   ▼
                           ┌────────────────────────────────────────────┐
                           │   self-hosted Langfuse  (tracing + scores)  │
                           └────────────────────────────────────────────┘
                                  ▲
                                  │ judged eval runs + leaderboard
                           ┌──────┴───────┐
                           │ llm-football │  (project 3)
                           │   -eval      │
                           └──────────────┘
```

## Quickstart (offline, no keys)

```bash
pip install -e ".[dev]"

# 1. MCP tools catalogue
python -m football_mcp.server --list

# 2. A full prediction on mocked data
make predict            # or: DRY_RUN=true python -c "..."

# 3. The eval pipeline against a mock model (writes results/leaderboard.md)
make eval-dry

# 4. The whole test suite (offline)
make test
```

Everything above runs with **mocked data and an offline mock LLM** — no API
keys, no Ollama, no network. That is the `DRY_RUN=true` path used by CI.

## Running for real (local)

1. `cp .env.example .env` and fill in the free API keys (see **docs/SETUP.md**).
2. `brew install ollama && ollama serve`, then `ollama pull llama3.1:8b`.
3. `make stack-up` to start self-hosted Langfuse + the predictor API.
4. Point Claude Desktop at the server (`examples/claude_desktop_config.json`).

## Deploying to AWS

`infra/aws/` is a Terraform ECS Fargate stack (predictor API behind an ALB,
optional self-hosted Langfuse, Bedrock for inference — no GPU). It is
**ready to deploy but intentionally not applied**:

```bash
make tf-init
make tf-plan      # review only
```

See **docs/SETUP.md** for the prerequisites and **docs/DEEP_DIVE.md** for how
the `local` ↔ `aws` switch works.

## Documentation

- **docs/ARCHITECTURE.md** — high-level system map (start here).
- **docs/DEEP_DIVE.md** — deep technical walkthrough of every module.
- **docs/SETUP.md** — exactly what to install, configure, and get keys for.
- **docs/NEXT_STEPS.md** — the plan after you take this off this machine.
- **docs/Arman_ML_Project_Roadmap.docx** — the source roadmap (now updated with
  the Langfuse + dual-deployment additions).

## Repo layout

```
total-tiki-taka/
├── shared/            # config, swappable LLM client, Langfuse, cache, data
├── football_mcp/      # project 1 — MCP server + tools
├── match_predictor/   # project 2 — features, train, predict, briefing, API
├── llm_eval/          # project 3 — runner, judge, metrics, report, regression
├── infra/
│   ├── local/         # docker-compose: Langfuse + datastores + API
│   ├── aws/           # Terraform: ECS Fargate + ALB + Langfuse + Bedrock
│   └── docker/        # shared Dockerfile
├── tests/             # offline test suite (one test per MCP tool, + more)
├── docs/              # architecture, deep-dive, setup, next-steps, roadmap.docx
└── examples/          # Claude Desktop config + demo queries
```

## License

MIT — see [LICENSE](./LICENSE).
