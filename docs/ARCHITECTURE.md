# Architecture (high level)

> Read this first. It explains *what the system is* and *how the pieces fit*,
> without the line-by-line detail (that's in [DEEP_DIVE.md](./DEEP_DIVE.md)).

## One sentence

Three small open-source projects share a common Python layer so that a football
data tool, an ML match predictor, and an LLM eval harness all speak the same
config, the same swappable LLM client, and the same self-hosted Langfuse — and
all run identically whether you're on a laptop (Ollama) or on AWS (Bedrock).

## The shared layer is the spine

Everything depends on `shared/`. Nothing in `shared/` depends on the three
projects. That one rule keeps the system decoupled.

| Module | Responsibility | Key idea |
|--------|----------------|----------|
| `shared/config.py` | One `Settings` object from env/`.env` | `DEPLOY_ENV` (`local`/`aws`) is the master switch |
| `shared/llm.py` | Swappable LLM client | `get_llm()` → Ollama \| Bedrock \| Mock, one interface |
| `shared/observability.py` | Langfuse tracing **+ on-device logsink** | No-op Langfuse when keys absent; logsink always captures locally |
| `shared/logsink.py` | Durable local event store (JSONL) | Powers the dashboard even with Langfuse off |
| `shared/cache.py` | TTL disk cache | Keeps free-tier APIs inside rate limits |
| `shared/football_data.py` | Data fetch + **mock fallback** | Everything works offline in `--dry-run` |
| `shared/security.py` | Input validation + output scanning | Fail-closed tool args; secret/prompt leak detection |
| `shared/guardrails.py` | Output guardrails | Builtin scanner; Guardrails AI / NeMo pluggable |

## The three projects

### 1. football-mcp (`football_mcp/`)
An MCP server (built on the official `mcp` SDK via `FastMCP`). Each tool is a
thin function with a typed signature and docstring — that signature *is* the
JSON schema the LLM sees. Tools live in `football_mcp/tools/` and are unit-
testable without the MCP transport. `predict_match` reaches into project 2.

### 2. match-predictor (`match_predictor/`)
A classical ML pipeline: `features.py` (the real ML work) → `train.py`
(XGBoost, calibrated, time-split) → `predict.py` (loads the model, or falls
back to a transparent ELO+xG heuristic so it *always* returns something) →
`llm_briefing.py` (the LLM reasoning layer) → `api/app.py` (FastAPI). The same
`predict()` function backs both the REST endpoint and the MCP tool, so they
can't drift.

### Observability, security & the dashboard
Cross-cutting platform layer used by all three projects:
- **Tracing + logsink** — `shared/observability.py` opens a trace per
  operation; every generation/score is written to both Langfuse (when on) and
  the on-device JSONL store (`shared/logsink.py`, always on).
- **Red-team** — `llm_eval/redteam/` runs adversarial probes (injection,
  jailbreak, secret/PII extraction, harmful-refusal, tool abuse), scores attack
  success, and emits an ASR report. Reuses the same LLM client + tracing.
- **Guardrails + input validation** — `shared/guardrails.py` scans outputs for
  leaks; `shared/security.py` validates tool inputs (fail closed).
- **Integrations** — `llm_eval/integrations.py` detects & bridges optional OSS
  tools (DSPy, RAGAS, DeepEval, Giskard, promptfoo, garak, Guardrails, NeMo).
- **Dashboard** — `dashboard/` is a local FastAPI + static UI over the logsink,
  leaderboard, and red-team report; the one screen to see all captured data.

### 3. llm-football-eval (`llm_eval/`)
The deep-eval harness: `runner.py` runs an eval set against any model →
`judge.py` (LLM-as-a-judge, 5 dimensions) → `metrics.py` (deterministic
first-pass) → `report.py` (the committed `leaderboard.md`) → `regression.py`
(CI gate). `pipeline.py` chains them. Every question becomes a Langfuse trace
with the judge scores attached.

## Two deployments, one codebase

```
            DEPLOY_ENV=local                     DEPLOY_ENV=aws
        ┌───────────────────────┐           ┌────────────────────────┐
        │ Ollama (M3 Pro GPU)   │           │ Amazon Bedrock          │
        │ docker-compose stack  │           │ ECS Fargate + ALB       │
        │ self-hosted Langfuse  │           │ self-hosted Langfuse    │
        │ $0 / month            │           │ pay-per-use, no GPU     │
        └───────────────────────┘           └────────────────────────┘
                     \                               /
                      \                             /
                       ▼                           ▼
                 identical application code (shared/ + 3 projects)
```

The only thing that changes between them is configuration. `shared/llm.py`
picks the backend; the projects never know which one they're on.

## Data flow (a prediction, end to end)

1. Client asks Claude → Claude calls `predict_match` on the MCP server.
2. The tool opens a Langfuse trace and calls `match_predictor.predict()`.
3. `predict()` builds features from `shared.football_data` (mock or live).
4. It loads the XGBoost model if present, else uses the heuristic.
5. `llm_briefing` asks the LLM (Ollama/Bedrock/mock) for a written briefing —
   logged as a generation span on the same trace.
6. The result (probabilities + briefing) returns to Claude; the trace and a
   `confidence` score land in Langfuse.

## Why it's built this way (resume narrative)

- **MCP server** → Anthropic invented MCP; this is a runnable artifact.
- **Calibrated XGBoost + LLM fusion** → Applied-ML rigor, not prompt-only.
- **Eval harness + Langfuse** → evaluation/observability, the most-hired skill.
- **local ↔ aws parity** → production thinking: same code, swappable infra.
