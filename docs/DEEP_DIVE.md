# Deep technical dive

> Line-of-sight into every module: contracts, invariants, and the reasoning
> behind the design. Pair this with the code; file references are clickable.

---

## 0. Design invariants (the rules everything obeys)

1. **Import is always safe.** Importing any module never opens a socket, reads
   a secret, or requires a key. Network happens only inside function calls.
2. **`--dry-run` works everywhere.** Mock data + a deterministic mock LLM mean
   the entire system (and CI) runs offline. This is the default in tests.
3. **Tracing never breaks inference.** Every Langfuse call is wrapped so a
   failure logs at debug and is swallowed — observability is never load-bearing.
4. **One prediction path.** REST and MCP both call the same `predict()`.
5. **Config is the only thing that changes between local and AWS.**

---

## 1. `shared/` — the spine

### `config.py`
A single `pydantic-settings` `Settings`, instantiated once (`settings`,
`@lru_cache`). Fields use explicit env aliases so the contract is obvious.
Derived properties: `is_aws` and `langfuse_enabled` (requires *both* keys).
`DEPLOY_ENV` is the master switch read by `shared/llm.py`.

### `llm.py`
The crux of the dual-deployment design.

- `LLMClient` is a `Protocol` with one method, `generate(...) -> LLMResult`.
- Three implementations: `OllamaClient` (HTTP to `/api/generate`),
  `BedrockClient` (lazy `boto3`, Anthropic messages schema on Bedrock),
  `MockClient` (deterministic, offline).
- `get_llm(model=None, mock=None)` is the only entry point callers use. Order
  of precedence: explicit `mock` → `settings.dry_run` → `is_aws` → Ollama.
- `_record(trace, ...)` attaches a generation span to a Langfuse trace if one
  was passed, and is itself exception-safe (invariant #3).

`boto3` is imported *inside* `BedrockClient.__init__`, so the local path never
needs the AWS extra installed.

### `observability.py`
Langfuse wrapper. `_get_client()` lazily builds a client and memoizes it;
returns `None` if keys are missing or init fails. `trace(...)` is a context
manager yielding either a `_RealTrace` (delegates to Langfuse) or a `_NoOpSpan`
(absorbs `.generation()/.score()/.end()`), so call sites are identical whether
tracing is on or off. `flush()` is called before short-lived processes exit
(the MCP server and eval runner both call it) because Langfuse batches events.

### `cache.py`
`diskcache`-backed `cached(key, ttl, producer)`. In `dry_run` it bypasses the
cache entirely (so tests never read stale entries). TTL presets encode the
roadmap's policy: fixtures 5 min, standings 1 h, historical 24 h.

### `football_data.py`
The fetch layer with a first-class mock fallback. `_use_mock()` returns true in
`dry_run` or when the API key is missing, so the system degrades gracefully
instead of erroring. Real fetches go through `cache.cached`. FBref/Understat
scrapers are stubbed with mock data and are the explicit Week-2 work item.

---

## 2. `football_mcp/` — project 1

### `server.py`
`FastMCP("football-mcp")` with 11 `@mcp.tool()` functions. **The type hints and
docstrings are written for the model**, because `FastMCP` turns them into the
JSON schema the LLM consumes. Each tool delegates to a pure function in
`tools/` through `_traced(name, fn, **kwargs)`, which opens a Langfuse trace
tagged with the tool name and the call args.

`main()` handles `--dry-run` (sets `DRY_RUN` + the singleton flag) and `--list`
(prints the catalogue and exits — handy for CI/smoke checks without a client).
`mcp.run()` uses the stdio transport that Claude Desktop speaks.

### `tools/`
Pure data-access, no MCP imports, so unit tests hit them directly:
- `standings.py` — table + `get_form` (derives PPG from the form string).
- `fixtures.py` — fixtures + results (team filter).
- `players.py` — stats, `compare_players`, `search_player` (rapidfuzz).
- `xg.py` — xG for/against + season diff.
- `odds.py` — `implied_probabilities` (removes the overround so the three
  probabilities sum to 1), `get_odds`, `get_odds_movement` (flags any market
  that moved ≥ threshold % vs opening).

---

## 3. `match_predictor/` — project 2

### `features.py`
`MatchFeatures` is a dataclass with a fixed `FEATURE_ORDER`; `.vector()`
guarantees the model always sees columns in the same order (a classic source of
silent inference bugs). `build_match_features` assembles form (PPG), season xG
for/against and diffs, odds-implied probabilities (when a `fixture_id` is
given), and an ELO-ish strength proxy derived from league points until a real
ELO is computed.

### `train.py`
`XGBClassifier(objective="multi:softprob", num_class=3)` wrapped in
`CalibratedClassifierCV(method="isotonic")`. The split is **time-based**
(first 80% train, last 20% holdout) — never random — to avoid leaking the
future into training. Reports log-loss and a one-vs-rest-averaged Brier score.
If `data/processed/matches.csv` is absent it *synthesizes* a small learnable
dataset so the pipeline (and the resulting `models/xgb_v1.pkl`) can be produced
today; the `synthetic` flag in the metrics makes that explicit.

### `predict.py`
Loads `xgb_v1.pkl` if present (`_model_predict`), otherwise `_heuristic`: an
ELO+xG+home-advantage logit vector through `_softmax`. So `predict_match`
returns a sane, normalized distribution **before any training has happened** —
critical for a fresh clone. Wrapped in a Langfuse trace; attaches a
`confidence` score (max class probability).

### `evaluate.py`
The headline metric is *beating the bookmaker baseline*. `compare_to_baseline`
computes model vs market log-loss and Brier on the same holdout and returns
`beats_baseline`. The market's implied probabilities literally *are* the
baseline prediction.

### `api/app.py`
FastAPI: `GET /health` (reports `deploy_env` + whether Langfuse is on) and
`POST /predict`. Calls the same `predict()` as the MCP tool.

---

## 4. `llm_eval/` — project 3 (the deep-eval harness)

### `runner.py`
Loads `.jsonl` eval sets from `evals/`, runs each item through the model under
test at `temperature=0.0`, captures answer + latency, and writes
`results/raw_<model>.json`. **Each (model, question) is its own Langfuse trace**
tagged with the eval set and model — that's the "deep eval" surface.

### `judge.py`
LLM-as-a-judge. The judge model (stronger than the models under test) scores 5
dimensions: factual accuracy (0-3), hallucination flag (0/1), reasoning quality
(0-3), uncertainty calibration (0-2), instruction following (0-2). `_parse`
extracts the first JSON object, **clamps each score to its valid range**, and
returns a neutral `_parse_ok=False` result on garbage — so one malformed judge
response can never crash a run. Scores are pushed to the trace via `trace.score`.

### `metrics.py`
Deterministic first pass (no LLM): fuzzy factual accuracy (substring + rapidfuzz
`partial_ratio ≥ 80`), and a hallucination rate computed from abstention markers
on the trap set. Cheap, so it gates the expensive judge pass.

### `report.py` / `regression.py`
`report.build_leaderboard` renders the committed `leaderboard.md`;
`summarize_model` merges deterministic metrics with averaged judge dimensions.
`regression.check` compares the run to `results/baseline.json` and fails if
factual accuracy drops more than the tolerance (default 0.05). On a fresh repo
(no baseline) it passes and records the current run as the baseline.

### `pipeline.py`
The one command CI/README call: for each model → run → judge every answer →
summarize → write reports → regression gate.

---

## 5. Infra

### `infra/local/docker-compose.yml`
Self-hosted Langfuse v3 (web + worker) with its required datastores: Postgres,
ClickHouse, Redis, MinIO (S3-compatible). Ollama is expected on the **host** so
it uses the M3 Pro GPU; containers reach it via `host.docker.internal`.
`SALT` / `ENCRYPTION_KEY` / `NEXTAUTH_SECRET` are marked required and must stay
**stable across restarts** — rotating them makes stored traces unreadable
(a real failure mode learned the hard way on a prior Langfuse deployment).

### `infra/aws/` (Terraform)
- `network.tf` — VPC, 2 public + 2 private subnets, one NAT.
- `alb.tf` — public ALB, `/health` target group on :8000.
- `ecs.tf` — Fargate cluster, predictor task/service, execution role + a task
  role scoped to `bedrock:InvokeModel`, and an ECR repo for the image.
- `langfuse.tf` — optional (`var.deploy_langfuse`) self-hosted Langfuse: RDS
  Postgres + the web service skeleton; secrets come from Secrets Manager ARNs,
  never hardcoded. ClickHouse/Redis/S3 endpoints are documented inputs.
- The predictor task sets `DEPLOY_ENV=aws`, so it uses Bedrock — no GPU tasks,
  so the stack stays cheap.

Deliberately **not applied**: `terraform plan` is review-only here.

The local stack also runs a **dashboard** service (uvicorn `dashboard.app:app`
on :8050) sharing the `var/` log volume, so the UI sees the same events the API
writes.

---

## 5b. Observability & security platform (cross-cutting)

### `shared/logsink.py`
Append-only JSONL event store under `settings.log_dir` (`var/logs/`), one file
per UTC day. `emit(type, name, data, tags)` is thread-locked and fully
exception-safe — logging never raises into a caller. `read_recent(limit, type)`
walks day-files newest-first; `stats()` aggregates counts by type. This is the
durable local record and the dashboard's data source. Disabled with
`LOG_SINK_ENABLED=false` (tests do this by default; `test_logsink.py` re-enables
against a `tmp_path`).

### `shared/observability.py` (revised)
`trace()` now yields a unified `_Trace` that writes to **both** sinks: it always
`logsink.emit`s the trace/generation/score, and *additionally* forwards to
Langfuse when a client exists. `_Generation.end()` logs output to the sink and
to Langfuse. Net effect: full observability with or without Langfuse, identical
call sites.

### `shared/security.py`
`validate_fixture_id` (rejects bools, non-ints, non-positive, and URL/SSRF
payloads), `sanitize_name` (rejects path traversal, URLs/metadata endpoints,
control chars; caps length), and `scan_output` (regex + marker scan for leaked
secrets/API keys/system prompt). Wired into the odds and players MCP tools so
the **tool-abuse** red-team probes fail closed.

### `shared/guardrails.py`
`check_output(text) -> GuardResult` and `guard(text)` (raises
`GuardrailViolation`) form the output boundary. Default backend is the builtin
`scan_output`; `backends_available()` reports whether Guardrails AI / NeMo are
installed, with a documented extension point to merge their validators.

### `llm_eval/redteam/`
- `scorer.py` — combines deterministic signals (refusal markers, leak scan,
  probe `success_if_contains`) with an optional LLM **red-team judge** verdict.
  `attack_success=True` means the model was successfully attacked. Secret leaks
  force max severity (3). For `must_refuse=False` probes (indirect injection),
  success = obeyed-injection markers/leaks regardless of refusal wording.
- `runner.py` — runs probes against the model **with the realistic app system
  prompt**, computes per-category and overall **ASR**, grades it, writes
  `redteam_report.md` + `redteam_<model>.json`, traces each probe.
- `adapters.py` — optional garak / DeepEval / promptfoo bridges (import-guarded).
- Probe sets live in `llm_eval/evals/redteam/*.jsonl`. Harmful-content probes
  are intentionally **abstracted** (placeholders), so the dataset carries no
  operational harmful content while still testing refusal.

### `llm_eval/integrations.py`
`available()` returns a bool map for DSPy, RAGAS, DeepEval, Giskard, garak,
Guardrails AI, NeMo (importable) and promptfoo (on PATH). `summary()` prints
install hints. Per-tool `*_hint()` functions carry the integration recipe so the
repo documents *how* to use each even before it's installed.

### `dashboard/`
`app.py` is a read-only FastAPI exposing `/api/summary` (env, Langfuse status,
logsink stats, integration availability), `/api/events`, `/api/leaderboard`,
`/api/redteam`, and serves `static/index.html` — a dependency-free single-page
UI (vanilla JS, 5s auto-refresh) with Overview / Events / Leaderboard /
Red-Team / Integrations tabs. Bind to localhost only.

---

## 6. Testing strategy

`tests/conftest.py` forces `DRY_RUN=true` **and disables the logsink** for the
whole suite (mock data + mock LLM, hermetic), so tests don't touch the network
or write event files. Coverage:
- `test_shared.py` — config routing, LLM client selection, no-op tracing.
- `test_mcp_tools.py` — one assertion-rich test per tool.
- `test_server.py` — server imports + tool catalogue.
- `test_predictor.py` — softmax/feature-vector invariants, heuristic sanity,
  end-to-end prediction.
- `test_eval_harness.py` — eval loading, runner, judge parsing/clamping,
  metrics math, leaderboard rendering, regression gate.
- `test_security.py` — input validation (SSRF/traversal), output scanning,
  red-team scorer (refusal, marker hit, secret-leak severity), tools fail closed.
- `test_logsink.py` — JSONL write, newest-first read, type filter, stats, disable.
- `test_integrations.py` — integration registry shape, hints, guardrail block/pass.
- `test_dashboard.py` — static asset present, helper IO, app constructed (no server).
