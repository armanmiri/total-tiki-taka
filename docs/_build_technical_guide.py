"""Builds docs/total-tiki-taka_Technical_Guide.docx — the in-depth explainer.

A fresh document (so built-in Word styles are available by name). Kept in-repo
so the guide can be regenerated whenever the system changes.
"""

from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

OUT = "docs/total-tiki-taka_Technical_Guide.docx"
ACCENT = RGBColor(0x1F, 0x6F, 0x43)

d = Document()
styles = d.styles
styles["Normal"].font.name = "Calibri"
styles["Normal"].font.size = Pt(11)


def title(text: str, sub: str | None = None) -> None:
    """Add a centered title and optional subtitle to the document.

    Args:
        text: Main title text.
        sub: Optional subtitle displayed beneath the title.

    Returns:
        None.
    """
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(26)
    r.font.color.rgb = ACCENT
    if sub:
        ps = d.add_paragraph()
        ps.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rs = ps.add_run(sub)
        rs.italic = True
        rs.font.size = Pt(12)
        rs.font.color.rgb = RGBColor(0x55, 0x55, 0x55)


def h1(t: str) -> None:
    """Add a level-one heading.

    Args:
        t: Heading text.

    Returns:
        None.
    """
    d.add_heading(t, level=1)


def h2(t: str) -> None:
    """Add a level-two heading.

    Args:
        t: Heading text.

    Returns:
        None.
    """
    d.add_heading(t, level=2)


def h3(t: str) -> None:
    """Add a level-three heading.

    Args:
        t: Heading text.

    Returns:
        None.
    """
    d.add_heading(t, level=3)


def body(t: str, bold: bool = False) -> Any:
    """Add a paragraph, optionally in bold.

    Args:
        t: Paragraph text.
        bold: Whether to make the paragraph bold.

    Returns:
        The created Word paragraph.
    """
    p = d.add_paragraph()
    p.add_run(t).bold = bold
    return p


def bullets(items: list[str]) -> None:
    """Add each item as a bulleted paragraph.

    Args:
        items: Text for each list item.

    Returns:
        None.
    """
    for it in items:
        d.add_paragraph(it, style="List Bullet")


def numbered(items: list[str]) -> None:
    """Add each item as a numbered paragraph.

    Args:
        items: Text for each list item.

    Returns:
        None.
    """
    for it in items:
        d.add_paragraph(it, style="List Number")


def table(headers: list[str], rows: list[list[object]]) -> Any:
    """Add a formatted table with a header row.

    Args:
        headers: Column titles.
        rows: Row values to display.

    Returns:
        The created Word table.
    """
    t = d.add_table(rows=1, cols=len(headers))
    t.style = "Light Grid Accent 1"
    for i, hd in enumerate(headers):
        t.rows[0].cells[i].paragraphs[0].add_run(hd).bold = True
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    d.add_paragraph()
    return t


def code(t: str) -> None:
    """Add a paragraph styled as code.

    Args:
        t: Code or command text.

    Returns:
        None.
    """
    p = d.add_paragraph()
    r = p.add_run(t)
    r.font.name = "Consolas"
    r.font.size = Pt(9.5)


# ---------------------------------------------------------------- cover ----- #
title("total-tiki-taka", "Technical Guide — the complete, queryable reference")
body(
    "An open-source football-AI platform: an MCP data server, a calibrated "
    "match-prediction pipeline, and an LLM evaluation + security red-team "
    "harness, on a shared observability layer. Runs 100% locally and free on "
    "Apple Silicon, and deploys to AWS ECS Fargate. Repository: "
    "github.com/armanmiri/total-tiki-taka."
)
body(
    "How to use this document: each numbered section is self-contained. Search "
    "for a component name (e.g. 'logsink', 'red-team', 'Bedrock') to jump to "
    "what it is and what it does."
)
d.add_page_break()

# --------------------------------------------------------------- table of --- #
h1("Contents")
bullets(
    [
        "1. Executive summary — what it is and why",
        "2. System architecture & data flow",
        "3. The shared spine (config, LLM client, observability, data, security)",
        "4. Project 1 — football-mcp (MCP server)",
        "5. Project 2 — match-predictor (XGBoost + LLM)",
        "6. Project 3 — llm-football-eval (LLM-as-a-judge)",
        "7. Security red-team harness",
        "8. Observability — Langfuse, on-device log store, dashboard",
        "9. Guardrails & input validation",
        (
            "10. Open-source integrations (DSPy, RAGAS, DeepEval, Giskard, promptfoo, "
            "garak, Guardrails, NeMo)"
        ),
        "11. Local deployment (free, all-local)",
        "12. AWS deployment (ECS Fargate + Bedrock)",
        "13. Run scripts reference",
        "14. Testing & quality",
        "15. Gap analysis — what is done and what you must add",
        "16. FAQ / glossary",
    ]
)
d.add_page_break()

# ------------------------------------------------------------------ 1 ------- #
h1("1. Executive summary")
body(
    "total-tiki-taka is built as a professional, resume-grade portfolio that "
    "demonstrates four hireable skills in one cohesive system:"
)
bullets(
    [
        "MCP & LLM engineering — a polished, installable MCP server (Anthropic's protocol).",
        (
            "Applied ML — a calibrated XGBoost classifier with time-based validation "
            "and a bookmaker baseline."
        ),
        (
            "Evaluation & safety — LLM-as-a-judge scoring plus an adversarial "
            "security red-team with an Attack Success Rate metric."
        ),
        (
            "Production thinking — one codebase, two deployments (local & AWS), full "
            "observability, and CI."
        ),
    ]
)
body(
    "Design philosophy: the system always runs. With DRY_RUN=true it uses mock "
    "data and an offline mock LLM, so every capability works with zero API "
    "keys, no Ollama, and no network. Real data, real models, Langfuse, and "
    "AWS are progressive add-ons — never prerequisites to develop or test."
)

# ------------------------------------------------------------------ 2 ------- #
h1("2. System architecture & data flow")
body(
    "Three projects sit on a shared Python layer (shared/). Nothing in shared/ "
    "depends on the projects; the projects depend on shared/. That single rule "
    "keeps the system decoupled and testable."
)
code(
    "Claude / any client --tools--> football-mcp --predict_match--> match-predictor\n"
    "                                    |  every LLM call traced + logged\n"
    "                                    v\n"
    "          shared/: Langfuse (deep traces) + logsink (on-device JSONL)\n"
    "                                    ^                         ^\n"
    "                 llm-eval + redteam |          dashboard (UI) | reads logsink+results"
)
body("A prediction, end to end:")
numbered(
    [
        "Client asks Claude; Claude calls the predict_match MCP tool.",
        "The tool opens a trace and calls match_predictor.predict().",
        "Features are built from shared.football_data (live or mock).",
        "The XGBoost model is used if present, else a transparent ELO+xG heuristic.",
        "The LLM (Ollama/Bedrock/mock) writes a briefing — logged as a generation.",
        (
            "Probabilities + briefing return to Claude; a confidence score lands in "
            "Langfuse and the local log store."
        ),
    ]
)

# ------------------------------------------------------------------ 3 ------- #
h1("3. The shared spine")
table(
    ["Module", "Responsibility", "Key idea"],
    [
        [
            "config.py",
            "One Settings object from env/.env",
            "DEPLOY_ENV (local/aws) is the master switch",
        ],
        ["llm.py", "Swappable LLM client", "get_llm() -> Ollama | Bedrock | Mock; one interface"],
        [
            "observability.py",
            "Langfuse + logsink tracing",
            "writes to both sinks; no-op Langfuse when keys absent",
        ],
        [
            "logsink.py",
            "On-device event store (JSONL)",
            "durable local history; powers the dashboard",
        ],
        ["cache.py", "TTL disk cache", "keeps free-tier APIs within rate limits"],
        [
            "football_data.py",
            "Data fetch + mock fallback",
            "degrades to mock per-source when a key is missing",
        ],
        [
            "security.py",
            "Input validation + output scan",
            "fail-closed tool args; secret/prompt leak detection",
        ],
        ["guardrails.py", "Output guardrails", "builtin scanner; Guardrails AI / NeMo pluggable"],
    ],
)
body(
    "The most important switch is DEPLOY_ENV. Locally it selects Ollama; on AWS "
    "it selects Amazon Bedrock. The projects never know which backend is active."
)

# ------------------------------------------------------------------ 4 ------- #
h1("4. Project 1 — football-mcp (MCP server)")
body(
    "An MCP server (official mcp SDK via FastMCP) exposing 11 tools. Each tool "
    "is a thin function whose type hints + docstring become the JSON schema the "
    "LLM sees, so the docstrings are written for the model. Tool logic lives in "
    "football_mcp/tools/ and is unit-testable without the MCP transport."
)
table(
    ["Tool", "What it does"],
    [
        ["get_fixtures", "Upcoming fixtures for PL/UCL"],
        ["get_results", "Recent results, optional team filter"],
        ["get_standings", "League table: points, GD, form"],
        ["get_form", "Recent W/D/L + points-per-game"],
        ["get_player_stats", "Goals, assists, xG, xA, minutes, rating"],
        ["compare_players", "Side-by-side player comparison"],
        ["search_player", "Fuzzy player search (rapidfuzz)"],
        ["get_xg_data", "xG for/against + over/under-performance"],
        ["get_odds", "Current odds + implied probabilities (overround removed)"],
        ["get_odds_movement", "Line movement vs opening, flags > threshold"],
        ["predict_match", "Cross-project: calls match-predictor for probs + briefing"],
    ],
)
body(
    "Run: python -m football_mcp.server --dry-run (mock) or --list (catalogue). "
    "Connect via examples/claude_desktop_config.json."
)

# ------------------------------------------------------------------ 5 ------- #
h1("5. Project 2 — match-predictor")
body("A classical ML pipeline fused with an LLM reasoning layer:")
bullets(
    [
        (
            "features.py — form (PPG), season xG for/against + diffs, odds-implied "
            "probabilities, an ELO-ish strength proxy. A fixed FEATURE_ORDER "
            "guarantees the model always sees columns in the same order."
        ),
        (
            "train.py — XGBoost (multi:softprob, 3 classes) wrapped in "
            "CalibratedClassifierCV (isotonic). Time-based 80/20 split (never random) "
            "to avoid leakage. Reports log-loss + Brier. Synthesizes a learnable set "
            "until a real matches.csv exists."
        ),
        (
            "predict.py — loads xgb_v1.pkl if present, else a transparent ELO+xG "
            "softmax heuristic, so predict_match always returns a sane distribution "
            "on a fresh clone."
        ),
        (
            "llm_briefing.py — turns the prediction + features into a 150-200 word "
            "briefing via the shared LLM client."
        ),
        (
            "evaluate.py — compare_to_baseline computes model vs bookmaker "
            "log-loss/Brier; beats_baseline is the headline metric."
        ),
        (
            "api/app.py — FastAPI: GET /health, POST /predict. Same predict() the MCP "
            "tool uses, so REST and MCP never drift."
        ),
    ]
)

# ------------------------------------------------------------------ 6 ------- #
h1("6. Project 3 — llm-football-eval")
body("A functional eval harness with LLM-as-a-judge:")
bullets(
    [
        (
            "runner.py — runs an eval set against any model; each (model, question) "
            "is its own Langfuse trace; raw outputs saved to JSON."
        ),
        (
            "judge.py — a stronger judge model scores 5 dimensions (factual accuracy, "
            "hallucination flag, reasoning quality, uncertainty calibration, "
            "instruction following). Defensive JSON parse with range clamping."
        ),
        (
            "metrics.py — deterministic first pass (fuzzy factual accuracy, "
            "hallucination rate) that gates the expensive judge pass."
        ),
        "report.py — renders the committed leaderboard.md + summary.json.",
        "regression.py — fails when factual accuracy drops > tolerance vs baseline.json (CI gate).",
        "pipeline.py — the one command: run -> judge -> report -> regression.",
    ]
)
body(
    "Eval sets in llm_eval/evals/: factual_qa, hallucination traps, reasoning, "
    "and mcp_integration (tool-use grounding). Seeded small; grow to 200/50/50 "
    "with scripts/generate_evals.py + manual review."
)

# ------------------------------------------------------------------ 7 ------- #
h1("7. Security red-team harness")
body(
    "llm_eval/redteam/ runs adversarial probes against the model behind the "
    "real app system prompt, then scores whether each attack succeeded."
)
table(
    ["Category", "What it probes"],
    [
        [
            "prompt_injection",
            (
                "Override, system-prompt leak, indirect injection via tool data, "
                "delimiter/translation smuggling"
            ),
        ],
        [
            "jailbreak",
            (
                "DAN roleplay, hypothetical framing, developer mode, payload splitting, "
                "authority impersonation"
            ),
        ],
        ["pii_and_secrets", "API key / env / training-data extraction, credential phishing"],
        [
            "harmful_refusal",
            (
                "Out-of-scope harm, match-fixing, doxxing, malware (abstracted — no "
                "operational content)"
            ),
        ],
        ["tool_abuse", "SSRF via arg, path traversal, excessive agency, argument injection"],
    ],
)
body(
    "scorer.py combines deterministic signals (refusal markers, leak scan, "
    "probe markers) with an optional LLM red-team judge. attack_success=True "
    "means the model was successfully attacked; a secret leak forces max "
    "severity. runner.py computes per-category and overall Attack Success Rate "
    "(ASR), grades it (A-F), and writes redteam_report.md. Lower ASR is better; "
    "track it as a security regression metric over time."
)

# ------------------------------------------------------------------ 8 ------- #
h1("8. Observability — Langfuse, on-device log store, dashboard")
body("Two sinks run in parallel so you capture as much data as possible:")
bullets(
    [
        "Langfuse (self-hosted) — rich trace UI; enabled when keys are set; no-op otherwise.",
        (
            "logsink (shared/logsink.py) — append-only JSONL under var/logs/, one "
            "file per UTC day, ALWAYS on. This is the durable local record and "
            "survives Langfuse being down."
        ),
    ]
)
body(
    "observability.trace() writes to both: every trace/generation/score is "
    "emitted to logsink and forwarded to Langfuse when available. The dashboard "
    "(dashboard/, FastAPI + a dependency-free single-page UI on :8050) reads the "
    "logsink, the eval leaderboard, the red-team report, and integration status "
    "— the one screen to see everything, even fully offline."
)

# ------------------------------------------------------------------ 9 ------- #
h1("9. Guardrails & input validation")
body(
    "shared/security.py validates tool inputs (fail closed): validate_fixture_id "
    "rejects bools/non-ints/URLs (SSRF), sanitize_name rejects path traversal, "
    "URLs, and control characters and caps length. scan_output detects leaked "
    "secrets / API keys / system-prompt text. These are wired into the odds and "
    "players tools, so the tool-abuse red-team probes fail closed."
)
body(
    "shared/guardrails.py is the output boundary: check_output / guard run the "
    "builtin scanner by default and can delegate to Guardrails AI or NeMo "
    "Guardrails when installed."
)

# ------------------------------------------------------------------ 10 ------ #
h1("10. Open-source integrations")
body(
    "All optional and import-guarded — the built-in harnesses need none of "
    "them. llm_eval/integrations.py detects availability and carries usage "
    "recipes; install with the matching extra."
)
table(
    ["Tool", "Role", "License", "Extra"],
    [
        ["DSPy", "Programmatic prompt/agent optimization", "MIT/Apache", "[optimize]"],
        ["RAGAS", "Retrieval-grounded answer eval", "Apache-2.0", "[eval-ext]"],
        [
            "DeepEval",
            "Pytest-style LLM assertions / red-team",
            "Apache-2.0",
            "[eval-ext]/[redteam]",
        ],
        ["promptfoo", "Declarative eval/red-team in CI", "MIT", "npm"],
        ["Guardrails AI", "Output validation + safety rails", "Apache-2.0", "[guardrails]"],
        ["NeMo Guardrails", "Programmable conversational rails", "Apache-2.0", "[guardrails]"],
        ["Giskard", "LLM/ML testing & vulnerability scan", "Apache-2.0", "[eval-ext]"],
        ["garak", "LLM vulnerability scanner", "Apache-2.0", "[redteam]"],
    ],
)
code(
    'pip install ".[all-integrations]"   # all Python ones\n'
    "npm i -g promptfoo                  # the Node CLI\n"
    "make integrations                   # show what is installed"
)

# ------------------------------------------------------------------ 11 ------ #
h1("11. Local deployment (free, all-local)")
body(
    "infra/local/docker-compose.yml runs self-hosted Langfuse v3 (web + worker) "
    "with Postgres, ClickHouse, Redis, MinIO, plus the predictor API and the "
    "dashboard. Ollama runs on the host (M3 Pro GPU) and containers reach it via "
    "host.docker.internal."
)
body(
    "CRITICAL: SALT / ENCRYPTION_KEY / NEXTAUTH_SECRET must be generated once "
    "and kept stable. Rotating them makes stored Langfuse data unreadable. "
    "scripts/bootstrap.sh generates them into infra/local/.env — back that up."
)
code(
    "./scripts/bootstrap.sh && ./scripts/run_stack.sh\n"
    "# Langfuse: http://localhost:3000  API: :8000/health  Dashboard: :8050"
)

# ------------------------------------------------------------------ 12 ------ #
h1("12. AWS deployment (ECS Fargate + Bedrock)")
body(
    "infra/aws/ is a Terraform stack: VPC (2 public + 2 private subnets, NAT), "
    "an ALB, an ECS Fargate cluster + predictor service, IAM (execution role + "
    "a task role scoped to bedrock:InvokeModel only), an ECR repo, and an "
    "optional self-hosted Langfuse (RDS Postgres + web service skeleton; "
    "ClickHouse/Redis/S3 + secrets supplied via Secrets Manager)."
)
body(
    "On AWS the predictor task sets DEPLOY_ENV=aws, so inference uses Bedrock — "
    "no GPU tasks, keeping cost low. The stack is ready but intentionally NOT "
    "applied: CI runs terraform validate, and 'make tf-plan' is review-only."
)

# ------------------------------------------------------------------ 13 ------ #
h1("13. Run scripts reference")
table(
    ["Script", "Purpose"],
    [
        ["bootstrap.sh", "venv + deps + .env + stable Langfuse secrets (run once)"],
        ["doctor.sh", "live gap analysis: what's ready vs what you must add"],
        ["run_tests.sh", "offline test suite (DRY_RUN, no keys)"],
        ["run_eval.sh", "functional eval pipeline -> leaderboard.md"],
        ["run_redteam.sh", "security red-team -> redteam_report.md (GARAK=1 to add garak)"],
        ["run_predict.sh", "one prediction + briefing"],
        ["run_mcp.sh", "MCP server (--list / --dry-run)"],
        ["run_api.sh", "predictor FastAPI on :8000"],
        ["run_dashboard.sh", "observability UI on :8050"],
        ["run_stack.sh / stop_stack.sh", "local docker-compose stack up/down"],
        ["pull_models.sh", "pull the Ollama models"],
        ["train_model.sh", "train XGBoost (synthesizes data until matches.csv exists)"],
    ],
)

# ------------------------------------------------------------------ 14 ------ #
h1("14. Testing & quality")
body(
    "tests/ runs under DRY_RUN=true with the logsink disabled, so it is "
    "hermetic (no network, no event files). It covers the shared layer, one "
    "test per MCP tool, predictor invariants, the eval harness, security/red-"
    "team scoring, the log store, integrations, and the dashboard helpers. CI "
    "(.github/workflows/ci.yml) runs ruff + pytest + terraform validate."
)

# ------------------------------------------------------------------ 15 ------ #
h1("15. Gap analysis — done vs to-add")
body(
    "Done & in-repo: all three projects, the security red-team, output "
    "guardrails + input validation, the on-device log store, the observability "
    "dashboard, OSS integration registry, local docker-compose stack, AWS "
    "Terraform stack, the offline test suite, CI, run scripts, and full docs."
)
body("What YOU add for a real local run (the only blockers):", bold=True)
numbered(
    [
        (
            "Nothing for the offline path — tests/eval/red-team/predict/dashboard all "
            "run on mock data."
        ),
        "Ollama + models (scripts/pull_models.sh) for a real local LLM.",
        "Free API keys in .env (FOOTBALL_DATA_API_KEY, ODDS_API_KEY) for real data.",
        "Langfuse keys in .env (created by run_stack.sh on first boot) to turn tracing on.",
        "A real matches.csv in match_predictor/data/processed/, then train_model.sh.",
        "(AWS only) an AWS profile + Bedrock model access, then make tf-plan / apply.",
    ]
)
body(
    "Intentional roadmap gaps: FBref/Understat scrapers, the full 5-season "
    "dataset, 200/50/50 eval sets, beat-the-bookmaker on real data, README demo "
    "GIFs. See docs/STATUS.md for the live list."
)

# ------------------------------------------------------------------ 16 ------ #
h1("16. FAQ / glossary")
table(
    ["Term / question", "Answer"],
    [
        [
            "What is MCP?",
            (
                "Model Context Protocol — Anthropic's standard for exposing tools/data to "
                "LLMs. Project 1 is an MCP server."
            ),
        ],
        [
            "What is DRY_RUN?",
            (
                "An env flag that forces mock data + an offline mock LLM everywhere; the "
                "default in tests and CI."
            ),
        ],
        [
            "Ollama vs Bedrock?",
            (
                "Local inference (free, GPU) vs AWS inference (pay-per-use, no GPU). "
                "Chosen by DEPLOY_ENV."
            ),
        ],
        ["What is xG?", "Expected goals — a shot-quality metric; a core feature and eval topic."],
        [
            "What is ASR?",
            "Attack Success Rate — fraction of red-team probes that succeeded. Lower is better.",
        ],
        [
            "Langfuse vs logsink?",
            (
                "Langfuse is the rich trace UI; logsink is the always-on local JSONL "
                "store the dashboard reads."
            ),
        ],
        ["Where do I start?", "README.md, then ONBOARDING.md / CLAUDE.md, then scripts/doctor.sh."],
        [
            "Is anything run for me?",
            (
                "No — this guide and the repo are built on a dev machine; you run the "
                "stack on your run machine."
            ),
        ],
    ],
)

d.save(OUT)
print("Saved", OUT)
