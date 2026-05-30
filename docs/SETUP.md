# Setup & Configuration

Everything you need to install, the accounts/keys to create, and how the mock
data works. **Nothing here is required for the offline `--dry-run` path** — you
can run the whole system on mock data with zero keys first, then add the real
integrations one at a time.

---

## TL;DR — fastest path to "it runs"

```bash
git clone https://github.com/armanmiri/total-tiki-taka.git
cd total-tiki-taka
./scripts/bootstrap.sh          # venv + deps + .env + stable Langfuse secrets
./scripts/doctor.sh             # what's ready / what to add (gap analysis)
./scripts/run_tests.sh          # offline test suite — should pass
./scripts/run_eval.sh           # -> llm_eval/results/leaderboard.md
./scripts/run_redteam.sh        # -> llm_eval/results/redteam_report.md
./scripts/run_dashboard.sh      # observability UI at http://localhost:8050
```

No keys, no Ollama, no Docker needed for the above (mock data + mock LLM).

---

## 1. Toolchain to install

| Tool | Why | Install (macOS) |
|------|-----|-----------------|
| Python 3.11+ | All app code | `brew install python@3.11` |
| Ollama | Local LLM inference (M3 Pro GPU) | `brew install ollama` → `ollama serve` |
| Docker Desktop | Local Langfuse + datastores | https://docker.com |
| Terraform ≥ 1.6 | AWS stack (review/deploy) | `brew install terraform` |
| AWS CLI v2 | AWS auth for Terraform/Bedrock | `brew install awscli` |

After Ollama is running, pull the models the projects expect:

```bash
ollama pull llama3.1:8b      # default model + briefing layer
ollama pull mistral:7b       # eval comparison
ollama pull qwen2.5:14b      # the LLM-as-a-judge model
```

> 18 GB RAM note: don't keep all three loaded at once. The eval harness loads
> one model at a time; `ollama stop <model>` frees memory between runs.

---

## 2. Accounts & API keys to create (all free tiers)

| Service | Used for | How to get it | Env var |
|---------|----------|---------------|---------|
| **football-data.org** | Fixtures, standings, results (PL + UCL) | Register → free API token (10 calls/min) | `FOOTBALL_DATA_API_KEY` |
| **The Odds API** | Odds + line movement | Register → free key (500 req/month) | `ODDS_API_KEY` |
| **Langfuse** (self-hosted) | Tracing + deep eval | No signup — runs in Docker locally; keys are created on first boot | `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` |
| **AWS account** | Bedrock inference + ECS deploy | Existing account; enable Bedrock model access in the console | AWS CLI profile |

FBref and Understat need **no key** — they're scraped (with caching). Those
scrapers are stubbed with mock data right now (Week-2 work item).

---

## 3. Configure the app

```bash
cp .env.example .env
```

Then edit `.env`:

- Leave `FOOTBALL_DATA_API_KEY` / `ODDS_API_KEY` blank to keep using mock data.
- Fill them in to go live. The code auto-switches: a missing key → mock for
  that source, so partial configuration is fine.
- `DEPLOY_ENV=local` uses Ollama; `DEPLOY_ENV=aws` uses Bedrock.
- `DRY_RUN=true` forces mock data **and** the offline mock LLM everywhere
  (this is what CI and the tests use).

---

## 4. How the mock data works (important)

The system is designed so it always runs, even with nothing configured:

- `shared/football_data.py` holds small, realistic mock datasets (a 4-team PL
  table, two fixtures, two players, xG for two teams, odds for fixture `1001`).
- `_use_mock()` returns true when `DRY_RUN=true` **or** the relevant API key is
  missing — so each data source degrades independently.
- `shared/llm.py`'s `MockClient` returns deterministic, offline text, so LLM
  calls never need Ollama/Bedrock in mock mode.
- The match predictor's `predict.py` falls back to an ELO+xG **heuristic** when
  no trained `models/xgb_v1.pkl` exists, so `predict_match` works on a fresh
  clone before any training.

**To move from mock → real data:**
1. Add the API keys to `.env` and set `DRY_RUN=false`.
2. `python -m match_predictor.src.train` to produce a real model (it will
   synthesize data until you drop a real `data/processed/matches.csv` in).
3. Implement the FBref/Understat scrapers in `shared/football_data.py`
   (the `get_player_stats` / `get_xg_data` real branches).

---

## 5. Start the local Langfuse stack

```bash
cd infra/local
cp .env.example .env
# Generate stable secrets ONCE and paste them into .env:
#   openssl rand -base64 32     -> LANGFUSE_SALT and LANGFUSE_NEXTAUTH_SECRET
#   openssl rand -hex 32        -> LANGFUSE_ENCRYPTION_KEY (must be 64 hex chars)
docker compose up -d
open http://localhost:3000
```

⚠️ **Never rotate `SALT` / `ENCRYPTION_KEY` after data exists** — it makes
stored traces unreadable. Back up `.env` somewhere safe.

On first boot the stack auto-provisions a project with the keys from `.env`
(`pk-lf-local` / `sk-lf-local` by default). Put the same keys in the app `.env`
so traces show up.

---

## 6. AWS prerequisites (only when you deploy)

1. `aws configure` (or SSO) with a profile that can create VPC/ECS/RDS/IAM.
2. In the Bedrock console, **request access** to the model in
   `BEDROCK_MODEL_ID` (Claude Haiku by default).
3. Build & push the image to the ECR repo Terraform creates:
   ```bash
   make tf-init && make tf-plan        # review the plan first
   # terraform apply   # (only when you're ready — not run for you)
   docker build -f infra/docker/Dockerfile -t total-tiki-taka .
   # docker tag / push to the ECR URL from `terraform output ecr_repository_url`
   ```
4. Set `var.predictor_image` to the pushed image and `terraform apply` again.

See `infra/aws/README.md` for the full sequence.

---

## 7. Observability, red-team & optional integrations

**Observability UI (local):**
```bash
./scripts/run_dashboard.sh      # http://localhost:8050
```
Reads the on-device log store (`var/logs/*.jsonl`, written by `shared/logsink`)
plus the eval leaderboard and red-team report. Works even with Langfuse off.
With the docker stack up, the dashboard also runs as a compose service on :8050.

**Security red-team:**
```bash
./scripts/run_redteam.sh                # dry-run (mock model)
./scripts/run_redteam.sh llama3.1:8b    # real model -> ASR report
GARAK=1 ./scripts/run_redteam.sh llama3.1:8b   # also run NVIDIA garak (if installed)
```

**Optional open-source integrations** (none required — the built-in harnesses
work alone):
```bash
pip install ".[all-integrations]"   # DSPy, RAGAS, DeepEval, Giskard, Guardrails, NeMo, garak
npm i -g promptfoo                  # Node CLI for declarative eval/red-team
make integrations                   # prints which are installed + how to use them
```
All are Apache-2.0 / MIT licensed. The registry + usage recipes live in
`llm_eval/integrations.py`; output guardrails in `shared/guardrails.py`.
