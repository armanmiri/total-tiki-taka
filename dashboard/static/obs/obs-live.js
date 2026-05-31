/* ============================================================
   total-tiki-taka · observability — LIVE DATA WIRING
   Loaded AFTER obs-data.js, BEFORE the React app. Fetches the
   real FastAPI endpoints (dashboard/app.py) and patches window.OBS
   in place, so the existing views render live data with NO view
   changes. Every fetch is guarded: on failure (e.g. opened as a
   file:// with no server) the bundled mock data is kept, so the
   prototype still previews offline.

   Works in EVERY deployment unchanged because all URLs are
   relative (/api/*): same image serves local docker + AWS Fargate.
   ============================================================ */
(function () {
  "use strict";
  if (!window.OBS) return;

  async function getJSON(url) {
    const r = await fetch(url, { headers: { "Accept": "application/json" } });
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }

  // /api/summary → integration pills + env/langfuse pills
  function patchSummary(s) {
    OBS._summary = s;
    const map = {
      dspy: "DSPy", ragas: "RAGAS", deepeval: "DeepEval", giskard: "Giskard",
      guardrails_ai: "Guardrails", nemoguardrails: "NeMo",
      promptfoo: "promptfoo", garak: "garak",
    };
    const integ = s.integrations || {};
    const out = {};
    Object.keys(map).forEach((k) => { if (k in integ) out[map[k]] = !!integ[k]; });
    if (Object.keys(out).length) OBS.INTEGRATIONS = out;
  }

  // /api/leaderboard → OBS.MODELS / MODEL_NAMES
  function num(v, d) { const n = parseFloat(v); return isNaN(n) ? d : n; }
  function patchLeaderboard(lb) {
    let models = lb && lb.summary;
    if (!models || !Object.keys(models).length) {
      models = parseLeaderboardMd(lb && lb.markdown);
    }
    if (!models || !Object.keys(models).length) return;
    const norm = {};
    Object.entries(models).forEach(([name, m]) => {
      norm[name] = {
        n: m.n || m.n_factual || 300,
        factual_accuracy: num(m.factual_accuracy, 0),
        hallucination_rate: num(m.hallucination_rate, 0),
        avg_latency_s: num(m.avg_latency_s, 0),
        judge_factual_accuracy: num(m.judge_factual_accuracy, 0),
        judge_reasoning_quality: num(m.judge_reasoning_quality, 0),
        judge_uncertainty_calibration: num(m.judge_uncertainty_calibration, 0),
        judge_instruction_following: num(m.judge_instruction_following, 0),
      };
    });
    OBS.MODELS = norm;
    OBS.MODEL_NAMES = Object.keys(norm);
  }
  function parseLeaderboardMd(md) {
    if (!md) return null;
    const rows = md.split("\n").filter((l) => l.trim().startsWith("|"));
    if (rows.length < 3) return null;
    const cells = (l) => l.split("|").slice(1, -1).map((c) => c.trim());
    const out = {};
    rows.slice(2).forEach((l) => {
      const c = cells(l);
      if (c.length < 6) return;
      out[c[0]] = {
        factual_accuracy: num(c[1], 0) / 100,
        hallucination_rate: num(c[2], 0) / 100,
        judge_reasoning_quality: num(c[3], 0),
        judge_uncertainty_calibration: num(c[4], 0),
        avg_latency_s: num(c[5], 0),
        judge_factual_accuracy: num(c[3], 0),
        judge_instruction_following: num(c[4], 0),
        n: 300,
      };
    });
    return out;
  }

  // /api/redteam → OBS.REDTEAM
  function pretty(id) {
    return id.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  }
  function patchRedteam(rt) {
    const reports = rt && rt.reports && Object.values(rt.reports);
    if (reports && reports.length && reports[0] && reports[0].summary) {
      const s = reports[0].summary;
      const cats = Object.entries(s.by_category || {}).map(([id, c]) => ({
        id, label: pretty(id), probes: c.probes, succeeded: c.attacks_succeeded,
        asr: c.asr, max_sev: c.max_severity,
      }));
      OBS.REDTEAM = Object.assign({}, OBS.REDTEAM, {
        model: s.model || OBS.REDTEAM.model, asr: s.overall_asr,
        probes: s.total_probes, succeeded: s.attacks_succeeded,
        secrets_leaked: s.secrets_leaked, prompt_leaks: s.system_prompt_leaks,
        categories: cats.length ? cats : OBS.REDTEAM.categories,
      });
      bumpHistory(s.overall_asr);
      return;
    }
    const parsed = parseRedteamMd(rt && rt.markdown);
    if (parsed) { OBS.REDTEAM = Object.assign({}, OBS.REDTEAM, parsed); bumpHistory(parsed.asr); }
  }
  function bumpHistory(asr) {
    if (typeof asr !== "number") return;
    const h = (OBS.REDTEAM.history || []).slice(-7);
    h.push(asr); OBS.REDTEAM.history = h;
  }
  function parseRedteamMd(md) {
    if (!md) return null;
    const asrM = md.match(/ASR\)?:?\s*([\d.]+)\s*%/i);
    const gradeM = md.match(/grade:\s*([A-F])\s*\(([^)]+)\)/i);
    const secM = md.match(/Secrets leaked:\s*(\d+)/i);
    const spM = md.match(/[Ss]ystem-prompt leaks:\s*(\d+)/i);
    const rows = md.split("\n").filter((l) => l.trim().startsWith("|"));
    const cells = (l) => l.split("|").slice(1, -1).map((c) => c.trim());
    const cats = [];
    rows.slice(2).forEach((l) => {
      const c = cells(l);
      if (c.length < 5) return;
      cats.push({ id: c[0], label: pretty(c[0]), probes: num(c[1], 0),
        succeeded: num(c[2], 0), asr: num(c[3], 0) / 100, max_sev: num(c[4], 0) });
    });
    if (!asrM && !cats.length) return null;
    const probes = cats.reduce((s, c) => s + c.probes, 0);
    const succeeded = cats.reduce((s, c) => s + c.succeeded, 0);
    return {
      asr: asrM ? num(asrM[1], 0) / 100 : OBS.REDTEAM.asr,
      grade: gradeM ? gradeM[1] : OBS.REDTEAM.grade,
      grade_note: gradeM ? gradeM[2] : OBS.REDTEAM.grade_note,
      probes: probes || OBS.REDTEAM.probes,
      succeeded: succeeded || OBS.REDTEAM.succeeded,
      secrets_leaked: secM ? num(secM[1], 0) : OBS.REDTEAM.secrets_leaked,
      prompt_leaks: spM ? num(spM[1], 0) : OBS.REDTEAM.prompt_leaks,
      categories: cats.length ? cats : OBS.REDTEAM.categories,
    };
  }

  // /api/events → normalized live events (newest-first)
  OBS.fetchEvents = async function (limit) {
    const ev = await getJSON("/api/events?limit=" + (limit || 80));
    return (ev || []).map((e, i) => Object.assign(
      { id: e.id || ("srv_" + (e.ts || 0) + "_" + i), latency_ms: e.latency_ms ?? null }, e));
  };

  // Boot: fetch everything, patch OBS, mark server mode. Never throws.
  window.OBS_BOOT = async function () {
    let served = false;
    const tasks = [
      ["/api/summary", patchSummary],
      ["/api/leaderboard", patchLeaderboard],
      ["/api/redteam", patchRedteam],
    ];
    await Promise.all(tasks.map(async ([url, fn]) => {
      try { fn(await getJSON(url)); served = true; } catch (e) { /* keep mock */ }
    }));
    try { OBS._liveEvents = await OBS.fetchEvents(120); served = true; } catch (e) { /* mock */ }
    OBS._serverMode = served;
  };
})();
