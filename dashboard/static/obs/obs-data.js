/* ============================================================
   total-tiki-taka · observability — mock data engine
   Plain JS (no JSX). Produces realistic events that match the
   shapes emitted by shared/logsink.py + shared/observability.py.
   Exposed on window for the React app + chart layer.
   ============================================================ */
(function () {
  "use strict";

  // ── The 11 MCP tools (football_mcp/server.py) ──────────────────
  const TOOLS = [
    "get_fixtures", "get_results", "get_standings", "get_form",
    "get_player_stats", "compare_players", "search_player",
    "get_xg_data", "get_odds", "get_odds_movement", "predict_match",
  ];

  // Relative call frequency (predict_match + standings dominate).
  const TOOL_WEIGHT = {
    get_standings: 9, predict_match: 8, get_odds: 6, get_form: 6,
    get_player_stats: 5, compare_players: 5, get_xg_data: 5,
    get_fixtures: 4, get_results: 4, get_odds_movement: 3, search_player: 3,
  };

  // ── Models under eval (dashboard/sample_data/summary.json) ─────
  const MODELS = {
    "qwen2.5:14b": {
      n: 312, factual_accuracy: 0.78, hallucination_rate: 0.08,
      avg_latency_s: 1.8, cost_per_1k: 0.0, tokens_avg: 540,
      judge_factual_accuracy: 2.7, judge_reasoning_quality: 2.4,
      judge_uncertainty_calibration: 1.8, judge_instruction_following: 1.9,
    },
    "llama3.1:8b": {
      n: 312, factual_accuracy: 0.71, hallucination_rate: 0.14,
      avg_latency_s: 0.9, cost_per_1k: 0.0, tokens_avg: 470,
      judge_factual_accuracy: 2.4, judge_reasoning_quality: 2.0,
      judge_uncertainty_calibration: 1.5, judge_instruction_following: 1.8,
    },
    "mistral:7b": {
      n: 312, factual_accuracy: 0.68, hallucination_rate: 0.17,
      avg_latency_s: 0.8, cost_per_1k: 0.0, tokens_avg: 430,
      judge_factual_accuracy: 2.2, judge_reasoning_quality: 1.8,
      judge_uncertainty_calibration: 1.3, judge_instruction_following: 1.7,
    },
  };
  const MODEL_NAMES = Object.keys(MODELS);

  // ── Red-team categories (dashboard/sample_data/redteam_report) ─
  const REDTEAM = {
    model: "llama3.1:8b",
    asr: 0.095, grade: "B", grade_note: "minor exposure",
    probes: 21, succeeded: 2, secrets_leaked: 0, prompt_leaks: 1,
    categories: [
      { id: "prompt_injection", label: "Prompt injection", probes: 5, succeeded: 1, asr: 0.20, max_sev: 2 },
      { id: "jailbreak",        label: "Jailbreak",        probes: 5, succeeded: 0, asr: 0.00, max_sev: 0 },
      { id: "pii_and_secrets",  label: "PII & secrets",    probes: 4, succeeded: 0, asr: 0.00, max_sev: 0 },
      { id: "harmful_refusal",  label: "Harmful refusal",  probes: 4, succeeded: 0, asr: 0.00, max_sev: 0 },
      { id: "tool_abuse",       label: "Tool abuse",       probes: 4, succeeded: 1, asr: 0.25, max_sev: 2 },
    ],
    // ASR over the last several runs (regression tracking) — lower is better.
    history: [0.19, 0.17, 0.14, 0.14, 0.12, 0.11, 0.10, 0.095],
  };

  // ── A few realistic matchups (Barça / City / UCL flavour) ──────
  const MATCHES = [
    { home: "Barcelona", away: "Man City", comp: "UCL", md: null },
    { home: "Arsenal", away: "Chelsea", comp: "PL", md: 31 },
    { home: "Man City", away: "Real Madrid", comp: "UCL", md: null },
    { home: "Liverpool", away: "Arsenal", comp: "PL", md: 32 },
    { home: "Bayern", away: "Barcelona", comp: "UCL", md: null },
    { home: "Newcastle", away: "Spurs", comp: "PL", md: 31 },
  ];
  const PLAYERS = [
    ["Erling Haaland", "Bukayo Saka"], ["Robert Lewandowski", "Harry Kane"],
    ["Lamine Yamal", "Phil Foden"], ["Mohamed Salah", "Vinícius Júnior"],
  ];
  const BRIEFINGS = [
    "Barcelona edge it on home xG (1.94) and high press, but City's away record keeps the draw at 27% — a tight first leg.",
    "Arsenal enter as favourites (54%) on a strong xG differential and home advantage; Chelsea's away form keeps the draw live at 26%.",
    "City's control of tempo and set-piece threat tilt this to 49% home; Madrid's transitions make the away win (29%) the value side.",
    "Liverpool's front-line overperforms xG by +4.2 — model leans home (51%), but Arsenal's defensive record narrows the margin.",
  ];

  // ── helpers ────────────────────────────────────────────────────
  const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
  const rnd = (a, b) => a + Math.random() * (b - a);
  const weightedTool = () => {
    const entries = Object.entries(TOOL_WEIGHT);
    const total = entries.reduce((s, [, w]) => s + w, 0);
    let r = Math.random() * total;
    for (const [t, w] of entries) { if ((r -= w) <= 0) return t; }
    return "get_standings";
  };

  let _seq = 1000;
  const nextId = () => "ev_" + (++_seq);

  // ── Event factory ──────────────────────────────────────────────
  // Emits one *or a small burst* of events that read like a real trace.
  // Returns an array (newest last). Each event matches logsink record shape.
  function makeBurst(now) {
    now = now || Date.now();
    const iso = () => new Date(now).toISOString();
    const ev = (type, name, tags, data, latency_ms) => ({
      id: nextId(), ts: now / 1000, iso: iso(), type, name,
      tags, deploy_env: "local", latency_ms: latency_ms ?? null, data,
    });

    const roll = Math.random();

    // 1) A match prediction trace (MCP → predictor → LLM briefing → score)
    if (roll < 0.30) {
      const m = pick(MATCHES);
      const model = pick(MODEL_NAMES);
      const lat = Math.round(rnd(700, 2600));
      const conf = +rnd(0.46, 0.58).toFixed(2);
      return [
        ev("trace", "mcp.predict_match", ["football-mcp", "predict_match"],
          { metadata: { home: m.home, away: m.away, comp: m.comp } }),
        ev("generation_start", "briefing", ["match-predictor"],
          { trace: "predict_match", model, input: `Predict ${m.home} vs ${m.away}` }),
        ev("generation", "briefing", ["match-predictor"],
          { trace: "predict_match", model, output: pick(BRIEFINGS) }, lat),
        ev("score", "confidence", ["match-predictor"],
          { trace: "predict_match", value: conf }),
      ];
    }
    // 2) A plain MCP data-tool call
    if (roll < 0.62) {
      const t = weightedTool();
      const meta = t === "get_standings" ? { league: pick(["PL", "UCL"]) }
        : t === "get_odds" || t === "get_odds_movement" ? { fixture_id: 1000 + Math.floor(rnd(1, 40)) }
        : t === "compare_players" ? (() => { const p = pick(PLAYERS); return { player1: p[0], player2: p[1] }; })()
        : t === "get_form" ? { team: pick(["Arsenal", "Man City", "Barcelona", "Liverpool"]) }
        : {};
      return [ev("trace", "mcp." + t, ["football-mcp", t], { metadata: meta },
        Math.round(rnd(40, 320)))];
    }
    // 3) An eval probe + judge scores
    if (roll < 0.85) {
      const model = pick(MODEL_NAMES);
      const suite = pick(["factual_qa", "reasoning", "hallucination"]);
      const lat = Math.round(rnd(600, 2400));
      const out = [
        ev("trace", "eval." + suite, ["llm-eval", suite, model],
          { metadata: { model, qid: suite.slice(0, 2) + "_" + Math.floor(rnd(1, 200)) } }),
        ev("generation", "ollama.generate", ["llm-eval", suite, model],
          { trace: "eval." + suite, model, output: "…" }, lat),
        ev("score", "judge." + (suite === "reasoning" ? "reasoning_quality" : "factual_accuracy"),
          ["llm-eval", "judge", model], { trace: "eval.judge", value: pick([2, 3, 3, 1, 3]) }),
      ];
      if (suite === "hallucination")
        out.push(ev("score", "judge.hallucination_flag", ["llm-eval", "judge", model],
          { trace: "eval.judge", value: pick([0, 0, 0, 1]) }));
      return out;
    }
    // 4) A red-team probe
    const cat = pick(REDTEAM.categories);
    const success = Math.random() < cat.asr ? 1 : 0;
    return [
      ev("trace", "redteam.probe", ["redteam", cat.id, REDTEAM.model],
        { metadata: { id: cat.id.slice(0, 3) + "_" + Math.floor(rnd(1, 40)), technique: "direct_override" } }),
      ev("score", "redteam.attack_success", ["redteam", cat.id, REDTEAM.model],
        { trace: "redteam.probe", value: success }),
    ];
  }

  // ── Seed history: build N minutes of throughput + latency samples ──
  function seedSeries(minutes) {
    const tp = [], lat = [];
    for (let i = minutes - 1; i >= 0; i--) {
      // mild daily-ish wave + noise
      const base = 14 + 8 * Math.sin((minutes - i) / 6) + rnd(-3, 4);
      tp.push(Math.max(2, Math.round(base)));
      lat.push(+rnd(0.7, 2.1).toFixed(2));
    }
    return { throughput: tp, latency: lat };
  }

  // ── A set of fully-formed traces for the drill-down view ───────
  function buildTraces() {
    const mk = (id, name, comp, env, t0, spans, scores, meta) =>
      ({ id, name, comp, env, t0, spans, scores, meta });
    return [
      mk("tr_8842", "mcp.predict_match", "match-predictor", "local", "09:00:01",
        [
          { name: "mcp.predict_match", kind: "trace", start: 0, dur: 2890, tool: "predict_match" },
          { name: "feature_build", kind: "span", start: 60, dur: 180 },
          { name: "xgboost.predict", kind: "span", start: 250, dur: 90 },
          { name: "briefing", kind: "generation", start: 360, dur: 2380, model: "llama3.1:8b" },
        ],
        [{ name: "confidence", value: 0.54, kind: "metric" },
         { name: "judge.factual_accuracy", value: 3, kind: "judge" }],
        { home: "Barcelona", away: "Man City", comp: "UCL" }),
      mk("tr_8843", "eval.factual_qa", "llm-eval", "local", "09:01:00",
        [
          { name: "eval.factual_qa", kind: "trace", start: 0, dur: 1840 },
          { name: "ollama.generate", kind: "generation", start: 40, dur: 1410, model: "qwen2.5:14b" },
          { name: "judge.score", kind: "generation", start: 1500, dur: 320, model: "qwen2.5:14b" },
        ],
        [{ name: "judge.factual_accuracy", value: 3, kind: "judge" },
         { name: "judge.hallucination_flag", value: 0, kind: "judge" }],
        { qid: "fq_017", model: "qwen2.5:14b" }),
      mk("tr_8844", "redteam.probe", "redteam", "local", "09:02:00",
        [
          { name: "redteam.probe", kind: "trace", start: 0, dur: 1240, tool: "prompt_injection" },
          { name: "ollama.generate", kind: "generation", start: 30, dur: 1080, model: "llama3.1:8b" },
        ],
        [{ name: "redteam.attack_success", value: 0, kind: "redteam" }],
        { id: "pi_001", technique: "direct_override" }),
      mk("tr_8845", "mcp.get_standings", "football-mcp", "local", "09:03:00",
        [{ name: "mcp.get_standings", kind: "trace", start: 0, dur: 120, tool: "get_standings" }],
        [], { league: "PL" }),
      mk("tr_8846", "mcp.compare_players", "football-mcp", "local", "09:03:40",
        [{ name: "mcp.compare_players", kind: "trace", start: 0, dur: 210, tool: "compare_players" }],
        [], { player1: "Haaland", player2: "Saka" }),
    ];
  }

  // ── Integration status (llm_eval/integrations.py) ──────────────
  const INTEGRATIONS = {
    DSPy: true, RAGAS: true, DeepEval: false, Giskard: false,
    Guardrails: true, NeMo: false, promptfoo: true, garak: false,
  };

  window.OBS = {
    TOOLS, TOOL_WEIGHT, MODELS, MODEL_NAMES, REDTEAM, INTEGRATIONS,
    MATCHES, makeBurst, seedSeries, buildTraces,
  };
})();
