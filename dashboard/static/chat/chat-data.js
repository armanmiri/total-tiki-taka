/* ============================================================
   total-tiki-taka · chat — mock football data + intent router
   The chat is a faithful client of football_mcp's 11 tools. Each
   user prompt routes to a tool call (with args + latency) and a
   structured result card. All data is mock (DRY_RUN flavour).
   ============================================================ */
(function () {
  "use strict";

  // ── Teams (monogram crests — Barça / City / UCL flavour) ───────
  const TEAMS = {
    "Barcelona":   { abbr: "FCB", c1: "#A50044", c2: "#004D98", ink: "#fff" },
    "Man City":    { abbr: "MCI", c1: "#6CABDD", c2: "#1C2C5B", ink: "#0a1430" },
    "Real Madrid": { abbr: "RMA", c1: "#FEBE10", c2: "#00529F", ink: "#0a1430" },
    "Bayern":      { abbr: "BAY", c1: "#DC052D", c2: "#0066B2", ink: "#fff" },
    "Arsenal":     { abbr: "ARS", c1: "#EF0107", c2: "#063672", ink: "#fff" },
    "Chelsea":     { abbr: "CHE", c1: "#034694", c2: "#DBA111", ink: "#fff" },
    "Liverpool":   { abbr: "LIV", c1: "#C8102E", c2: "#00B2A9", ink: "#fff" },
    "Newcastle":   { abbr: "NEW", c1: "#241F20", c2: "#ffffff", ink: "#fff" },
    "Spurs":       { abbr: "TOT", c1: "#132257", c2: "#ffffff", ink: "#fff" },
    "Aston Villa": { abbr: "AVL", c1: "#670E36", c2: "#95BFE5", ink: "#fff" },
  };

  // ── Premier League standings (plausible, late-season) ──────────
  const PL_TABLE = [
    { pos: 1, team: "Liverpool",  p: 35, w: 25, d: 7, l: 3, gd: 45, pts: 82, form: ["W", "W", "D", "W", "W"] },
    { pos: 2, team: "Arsenal",    p: 35, w: 24, d: 8, l: 3, gd: 41, pts: 80, form: ["W", "W", "W", "D", "W"] },
    { pos: 3, team: "Man City",   p: 35, w: 23, d: 7, l: 5, gd: 39, pts: 76, form: ["W", "L", "W", "W", "D"] },
    { pos: 4, team: "Chelsea",    p: 35, w: 19, d: 9, l: 7, gd: 24, pts: 66, form: ["D", "W", "W", "L", "W"] },
    { pos: 5, team: "Newcastle",  p: 35, w: 18, d: 8, l: 9, gd: 18, pts: 62, form: ["W", "W", "D", "W", "L"] },
    { pos: 6, team: "Aston Villa",p: 35, w: 17, d: 8, l: 10, gd: 9, pts: 59, form: ["L", "D", "W", "W", "D"] },
    { pos: 7, team: "Spurs",      p: 35, w: 17, d: 6, l: 12, gd: 12, pts: 57, form: ["W", "L", "L", "W", "W"] },
  ];

  // ── Players ────────────────────────────────────────────────────
  const PLAYERS = {
    "Erling Haaland":     { team: "Man City",  pos: "ST", goals: 27, assists: 5,  xg: 24.8, xa: 4.1, mins: 2790, rating: 7.9 },
    "Bukayo Saka":        { team: "Arsenal",   pos: "RW", goals: 14, assists: 13, xg: 11.2, xa: 9.8, mins: 2980, rating: 7.7 },
    "Robert Lewandowski": { team: "Barcelona", pos: "ST", goals: 25, assists: 6,  xg: 22.1, xa: 5.0, mins: 2710, rating: 7.8 },
    "Phil Foden":         { team: "Man City",  pos: "AM", goals: 17, assists: 9,  xg: 13.4, xa: 7.6, mins: 2840, rating: 7.6 },
    "Lamine Yamal":       { team: "Barcelona", pos: "RW", goals: 9,  assists: 11, xg: 7.8,  xa: 10.4, mins: 2510, rating: 7.5 },
    "Mohamed Salah":      { team: "Liverpool", pos: "RW", goals: 22, assists: 14, xg: 18.9, xa: 11.2, mins: 3010, rating: 8.1 },
  };

  // ── xG team data ───────────────────────────────────────────────
  const XG = {
    "Arsenal":   { xgf: 68.4, xga: 31.2, goals: 74, conceded: 28, over: +5.6 },
    "Man City":  { xgf: 71.2, xga: 33.8, goals: 70, conceded: 31, over: -1.2 },
    "Barcelona": { xgf: 74.9, xga: 36.1, goals: 79, conceded: 33, over: +4.1 },
    "Liverpool": { xgf: 72.0, xga: 30.4, goals: 78, conceded: 30, over: +6.0 },
  };

  // ── Odds (fixture 1001 = Barcelona vs Man City, UCL) ───────────
  const ODDS = {
    1001: {
      match: { home: "Barcelona", away: "Man City", comp: "UCL · QF 1st leg", kickoff: "Tue 21:00" },
      markets: [
        { sel: "Barcelona", dec: 2.40, prob: 0.43, move: +0.06 },
        { sel: "Draw",      dec: 3.50, prob: 0.27, move: -0.02 },
        { sel: "Man City",  dec: 2.75, prob: 0.30, move: -0.04 },
      ],
      overround_removed: true,
      movement: [
        { sel: "Barcelona", open: 2.60, now: 2.40, dir: "in" },
        { sel: "Man City",  open: 2.55, now: 2.75, dir: "out" },
      ],
    },
  };

  // ── Predictions ────────────────────────────────────────────────
  const PREDICTIONS = {
    "Barcelona|Man City": {
      home: "Barcelona", away: "Man City", comp: "UCL · Quarter-final, 1st leg",
      model: "match-predictor · xgboost + llama3.1:8b",
      probs: { home: 0.46, draw: 0.27, away: 0.27 }, confidence: 0.52,
      scoreline: "2–1", factors: [
        { k: "Home xG (last 6)", v: "1.94", lean: "home" },
        { k: "City away form", v: "W-D-W-L-W", lean: "neutral" },
        { k: "xG differential", v: "+4.1 vs −1.2", lean: "home" },
        { k: "Rest days", v: "4 vs 3", lean: "home" },
      ],
      briefing: "Barcelona enter narrow favourites (46%) on the back of a strong home xG profile (1.94/game) and a high defensive line that has overperformed its xGA at the Camp Nou. Manchester City's elite ball retention and set-piece threat keep the away win firmly live at 30%, and their record in two-legged ties means the draw (27%) carries real value as a first-leg result. The model leans to a tight 2–1 home win, but flags this as a low-confidence call (0.52) — a single set-piece or transition swings it.",
    },
    "Arsenal|Chelsea": {
      home: "Arsenal", away: "Chelsea", comp: "Premier League · MD 31",
      model: "match-predictor · xgboost + llama3.1:8b",
      probs: { home: 0.54, draw: 0.26, away: 0.20 }, confidence: 0.54,
      scoreline: "2–0", factors: [
        { k: "Home xG (last 6)", v: "2.11", lean: "home" },
        { k: "Chelsea away form", v: "D-W-W-L-W", lean: "neutral" },
        { k: "xG differential", v: "+5.6 vs +1.1", lean: "home" },
        { k: "Head-to-head", v: "3W in last 5", lean: "home" },
      ],
      briefing: "Arsenal enter as favourites (54%) on the back of a strong xG differential and home advantage; Chelsea's improving away form keeps the draw live at 26%. The model projects a controlled 2–0 home win with confidence 0.54.",
    },
  };

  const pretty = (n) => Math.round(n) + "ms";

  // ── Intent router ──────────────────────────────────────────────
  // Returns { intro, tools:[{name,args,ms,ok}], card:{type,data}, followups:[] }
  function route(text) {
    const q = text.toLowerCase();
    const has = (...k) => k.some((w) => q.includes(w));

    // PREDICT
    if (has("predict", "vs", "who win", "who wins", "first leg")) {
      let key = "Barcelona|Man City";
      if (q.includes("arsenal") && q.includes("chelsea")) key = "Arsenal|Chelsea";
      const p = PREDICTIONS[key];
      return {
        intro: `Running the match-predictor model on ${p.home} vs ${p.away}, then writing a briefing.`,
        tools: [{ name: "predict_match", args: { home_team: p.home, away_team: p.away }, ms: 2380, ok: true, model: "llama3.1:8b" }],
        card: { type: "prediction", data: p },
        followups: ["Show the odds for this game", "How's Barcelona's xG?", "Compare Lewandowski and Haaland"],
      };
    }
    // STANDINGS
    if (has("standings", "table", "top 4", "top four", "league table")) {
      return {
        intro: "Pulling the live Premier League table — top of the standings.",
        tools: [{ name: "get_standings", args: { league: "PL" }, ms: 118, ok: true }],
        card: { type: "standings", data: { league: "Premier League", rows: PL_TABLE } },
        followups: ["What's Arsenal's form?", "Predict Arsenal vs Chelsea", "Liverpool's xG this season"],
      };
    }
    // COMPARE
    if (has("compare", " vs ") && (q.includes("saka") || q.includes("haaland") || q.includes("lewandowski") || q.includes("foden") || q.includes("yamal"))) {
      const names = Object.keys(PLAYERS);
      const found = names.filter((n) => q.includes(n.split(" ").pop().toLowerCase()) || q.includes(n.toLowerCase()));
      const [a, b] = found.length >= 2 ? found : ["Bukayo Saka", "Erling Haaland"];
      return {
        intro: `Comparing ${a} and ${b} across the season.`,
        tools: [{ name: "compare_players", args: { player1: a, player2: b }, ms: 142, ok: true }],
        card: { type: "compare", data: { a: { name: a, ...PLAYERS[a] }, b: { name: b, ...PLAYERS[b] } } },
        followups: ["Predict Barcelona vs Man City", "Show the PL table", "Haaland's full stats"],
      };
    }
    // PLAYER STATS
    {
      const hit = Object.keys(PLAYERS).find((n) => q.includes(n.split(" ").pop().toLowerCase()));
      if (hit && has("stats", "goals", "xg", "assists", hit.split(" ").pop().toLowerCase())) {
        return {
          intro: `Fetching ${hit}'s season numbers.`,
          tools: [{ name: "get_player_stats", args: { player_name: hit }, ms: 96, ok: true }],
          card: { type: "player", data: { name: hit, ...PLAYERS[hit] } },
          followups: [`Compare ${hit} and Lewandowski`, "Predict Barcelona vs Man City", "Show the PL table"],
        };
      }
    }
    // ODDS MOVEMENT
    if (has("line", "movement", "moved", "drift")) {
      return {
        intro: "Checking line movement on fixture 1001 since it opened.",
        tools: [{ name: "get_odds_movement", args: { fixture_id: 1001, threshold_pct: 5 }, ms: 134, ok: true }],
        card: { type: "movement", data: ODDS[1001] },
        followups: ["Show current odds", "Predict Barcelona vs Man City", "Barcelona xG"],
      };
    }
    // ODDS
    if (has("odds", "price", "implied")) {
      return {
        intro: "Getting current odds for fixture 1001 with the overround removed.",
        tools: [{ name: "get_odds", args: { fixture_id: 1001 }, ms: 128, ok: true }],
        card: { type: "odds", data: ODDS[1001] },
        followups: ["Has the line moved?", "Predict Barcelona vs Man City", "Show the PL table"],
      };
    }
    // XG
    if (has("xg", "expected goals", "over-perform", "overperform", "underperform")) {
      const team = Object.keys(XG).find((tk) => q.includes(tk.toLowerCase())) || "Arsenal";
      return {
        intro: `Looking at ${team}'s xG for/against and over/under-performance.`,
        tools: [{ name: "get_xg_data", args: { team }, ms: 102, ok: true }],
        card: { type: "xg", data: { team, ...XG[team] } },
        followups: ["Predict Barcelona vs Man City", "Show the PL table", "Compare Saka and Haaland"],
      };
    }
    // FORM
    if (has("form", "last 5", "last five", "ppg", "points per game")) {
      const team = Object.keys(TEAMS).find((tk) => q.includes(tk.toLowerCase())) || "Arsenal";
      const row = PL_TABLE.find((r) => r.team === team) || PL_TABLE[1];
      return {
        intro: `Getting ${team}'s recent form and points-per-game.`,
        tools: [{ name: "get_form", args: { team, last_n: 5 }, ms: 88, ok: true }],
        card: { type: "form", data: { team, form: row.form, ppg: (row.pts / row.p).toFixed(2) } },
        followups: [`Predict ${team} vs Chelsea`, "Show the PL table", `${team}'s xG`],
      };
    }

    // FALLBACK — general help
    return {
      intro: "I'm the total-tiki-taka football assistant — I pull live PL & UCL data through 11 MCP tools and can predict matches with a calibrated model. Try one of these:",
      tools: [],
      card: { type: "help", data: null },
      followups: ["Predict Barcelona vs Man City", "Show the PL table top 4", "Compare Saka and Haaland", "Current odds for fixture 1001"],
    };
  }

  // Starter suggested prompts
  const STARTERS = [
    { icon: "predict", label: "Predict Barcelona vs Man City", q: "Predict Barcelona vs Man City and write a briefing" },
    { icon: "table", label: "Premier League top 4", q: "Show me the Premier League table top 4" },
    { icon: "compare", label: "Compare Saka & Haaland", q: "Compare Bukayo Saka and Erling Haaland" },
    { icon: "odds", label: "Odds for fixture 1001", q: "What are the current odds for fixture 1001?" },
    { icon: "xg", label: "Arsenal's xG", q: "Is Arsenal over- or under-performing their xG?" },
    { icon: "form", label: "Man City form", q: "What's Man City's form over the last 5 games?" },
  ];

  window.CHAT = { TEAMS, PL_TABLE, PLAYERS, XG, ODDS, PREDICTIONS, route, STARTERS, pretty };
})();
