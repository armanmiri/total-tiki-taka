/* ============================================================
   total-tiki-taka · observability — app shell
   Owns: theme + accent palette (→ CSS vars), nav, the live
   streaming loop, and the Tweaks panel.
   ============================================================ */
const { useState, useEffect, useRef, useMemo } = React;

// ── Theme + palette tokens ─────────────────────────────────────
const THEMES = {
  dark: {
    "--bg": "#150523", "--panel": "#210a36", "--line": "rgba(255,255,255,.10)",
    "--ink": "#FFFFFF", "--muted-ink": "#A99FC4", "--hover": "rgba(255,255,255,.06)",
    "--topbar-bg": "rgba(20,5,34,.85)", "--side-bg": "#1a0729",
  },
  light: {
    "--bg": "#F2F0F3", "--panel": "#FFFFFF", "--line": "#E3E0EA",
    "--ink": "#200833", "--muted-ink": "#736A90", "--hover": "#F2F0F3",
    "--topbar-bg": "rgba(255,255,255,.88)", "--side-bg": "#FBFAFC",
  },
};
const PALETTES = {
  champions: { "--c1": "#4FA8E8", "--c2": "#9B7BEE", "--c3": "#C7CEDB", "--c1-soft": "rgba(79,168,232,.32)", "--pos": "#3DDC97", "--neg": "#EC0000", "--warn": "#FF9D43" },
  city:      { "--c1": "#6CABDD", "--c2": "#1C2C5B", "--c3": "#EFB810", "--c1-soft": "rgba(108,171,221,.34)", "--pos": "#49A11F", "--neg": "#EC0000", "--warn": "#FF9D43" },
  barca:     { "--c1": "#C8154F", "--c2": "#2A6FDB", "--c3": "#EDBB00", "--c1-soft": "rgba(200,21,79,.30)", "--pos": "#3DDC97", "--neg": "#EC0000", "--warn": "#FF9D43" },
};
// city's c2 (navy) is too dark on dark bg — lift it there.
function paletteFor(name, theme) {
  const p = { ...PALETTES[name] };
  if (name === "city" && theme === "dark") { p["--c2"] = "#9FC6EA"; }
  if (name === "barca" && theme === "light") { p["--c1"] = "#A50044"; }
  return p;
}

const ICONS = {
  overview: "M3 13h8V3H3zM13 21h8V11h-8zM13 3v6h8V3zM3 21h8v-6H3z",
  stream: "M4 6h16M4 12h16M4 18h10",
  eval: "M3 3v18h18M7 15l3-4 3 2 4-6",
  redteam: "M12 2l8 4v6c0 5-3.5 8-8 10-4.5-2-8-5-8-10V6z",
  traces: "M4 5h16M7 5v14M4 12h10M4 19h7",
  integrations: "M9 3v6M15 3v6M4 9h16v4a8 8 0 0 1-16 0z",
};
const Icon = ({ d }) => (
  <span className="dash-navbtn__ico"><svg viewBox="0 0 24 24"><path d={d} /></svg></span>
);

const NAV = [
  { id: "overview", label: "Overview", icon: "overview" },
  { id: "stream", label: "Live stream", icon: "stream" },
  { id: "eval", label: "Eval leaderboard", icon: "eval" },
  { id: "redteam", label: "Red-team", icon: "redteam" },
  { id: "traces", label: "Traces", icon: "traces" },
  { id: "integrations", label: "Integrations", icon: "integrations" },
];

const TWEAK_DEFAULTS = /*EDITMODE-BEGIN*/{
  "theme": "dark",
  "palette": "champions",
  "density": "in-depth",
  "layout": "sidebar",
  "chartStyle": "filled",
  "live": true
}/*EDITMODE-END*/;

// ── live event store hook ───────────────────────────────────────
function useLiveStore(live, speed) {
  // LIVE WIRING: when served by FastAPI, obs-live.js sets OBS._serverMode and
  // OBS._liveEvents from /api/events. Otherwise we fall back to the mock engine
  // (offline / file:// preview) — identical behaviour, just no backend.
  const serverMode = !!(window.OBS && OBS._serverMode);
  const seed = useMemo(() => {
    if (serverMode && OBS._liveEvents && OBS._liveEvents.length) {
      return OBS._liveEvents.slice(0, 200);
    }
    const evs = [];
    let now = Date.now() - 60000;
    for (let i = 0; i < 40; i++) { now += 1500; OBS.makeBurst(now).forEach((e) => evs.push(e)); }
    return evs.reverse();
  }, [serverMode]);
  const [events, setEvents] = useState(seed);
  const seriesRef = useRef(OBS.seedSeries(40));
  const [, force] = useState(0);
  const toolHits = useRef({});

  useEffect(() => {
    if (!live) return;
    let tick = 0;
    const keyOf = (e) => (e.iso || "") + "|" + e.type + "|" + e.name + "|" + (e.data && e.data.value);

    const advanceSeries = () => {
      const s = seriesRef.current;
      const last = s.throughput[s.throughput.length - 1];
      s.throughput = [...s.throughput.slice(-39), Math.max(2, Math.round(last + (Math.random() * 8 - 4)))];
      s.latency = [...s.latency.slice(-39), +(0.7 + Math.random() * 1.4).toFixed(2)];
      force((x) => x + 1);
    };

    const id = setInterval(() => {
      if (serverMode && OBS.fetchEvents) {
        // Poll the on-device log store; prepend genuinely new rows (flash-fade).
        OBS.fetchEvents(120).then((fresh) => {
          setEvents((prev) => {
            const seen = new Set(prev.map(keyOf));
            const add = fresh.filter((e) => !seen.has(keyOf(e))).map((e) => ({ ...e, _new: true }));
            const cleared = prev.map((e) => (e._new ? { ...e, _new: false } : e));
            return [...add, ...cleared].slice(0, 200);
          });
        }).catch(() => {});
      } else {
        const burst = OBS.makeBurst(Date.now()).map((e) => ({ ...e, _new: true }));
        burst.forEach((e) => {
          if (e.type === "trace" && e.name.startsWith("mcp.")) {
            const tool = e.name.slice(4); toolHits.current[tool] = (toolHits.current[tool] || 0) + 1;
          }
        });
        setEvents((prev) => {
          const cleared = prev.map((e) => (e._new ? { ...e, _new: false } : e));
          return [...burst, ...cleared].slice(0, 200);
        });
      }
      tick++;
      if (tick % 4 === 0) advanceSeries();
    }, speed);
    return () => clearInterval(id);
  }, [live, speed, serverMode]);

  const counts = useMemo(() => {
    const by = {};
    events.forEach((e) => { by[e.type] = (by[e.type] || 0) + 1; });
    return by;
  }, [events]);

  return { events, counts, series: seriesRef.current, toolHits: toolHits.current };
}

// ── App ─────────────────────────────────────────────────────────
function App() {
  const [t, setTweak] = useTweaks(TWEAK_DEFAULTS);
  const [page, setPage] = useState("overview");
  const [filter, setFilter] = useState({ type: "all", proj: "all" });
  const store = useLiveStore(t.live, 1700);

  const pal = useMemo(() => {
    const p = paletteFor(t.palette, t.theme);
    return { c1: p["--c1"], c2: p["--c2"], c3: p["--c3"], pos: p["--pos"], neg: p["--neg"], warn: p["--warn"] };
  }, [t.palette, t.theme]);

  const vars = useMemo(() => ({
    ...THEMES[t.theme], ...paletteFor(t.palette, t.theme),
  }), [t.theme, t.palette]);

  const cur = NAV.find((n) => n.id === page);
  const subtitle = {
    overview: "Live platform health across MCP · predictor · eval",
    stream: "Every LLM call, tool call & score — on-device JSONL store",
    eval: "LLM-as-a-judge · regression gate · model leaderboard",
    redteam: "Injection · jailbreak · PII · tool-abuse — attack success rate",
    traces: "One request → its spans, timings & attached scores",
    integrations: "OSS eval & safety frameworks wired into the harness",
  }[page];

  const view = {
    overview: <OverviewView state={store} pal={pal} t={t} />,
    stream: <StreamView state={store} pal={pal} t={t} filter={filter} setFilter={setFilter} />,
    eval: <EvalView pal={pal} t={t} />,
    redteam: <RedTeamView pal={pal} t={t} />,
    traces: <TracesView pal={pal} t={t} />,
    integrations: <IntegrationsView pal={pal} />,
  }[page];

  const NavList = ({ inTop }) => (
    NAV.map((n) => (
      <button key={n.id} className={"dash-navbtn" + (page === n.id ? " is-on" : "")} onClick={() => setPage(n.id)}>
        <Icon d={ICONS[n.icon]} />
        <span>{n.label}</span>
        {!inTop && n.id === "stream" && t.live && <span className="dash-navbtn__n"><span className="dash-livedot" /></span>}
        {!inTop && n.id === "overview" && <span className="dash-navbtn__n">{store.events.length}</span>}
      </button>
    ))
  );

  return (
    <div className="dash" style={vars}>
      <header className="dash-top">
        <div className="dash-brand">
          <span className="dash-brand__mark">⚽</span>
          <div>
            <div className="dash-brand__name">total-tiki-taka</div>
            <div className="dash-brand__sub">Observability</div>
          </div>
        </div>
        {t.layout === "topnav" && <span style={{ flex: 0 }} />}
        <div className="dash-top__pills">
          <span className="dash-pill">env <b>{(window.OBS && OBS._summary && OBS._summary.deploy_env) || "local"}</b></span>
          {(window.OBS && OBS._summary && !OBS._summary.langfuse_enabled)
            ? <span className="dash-pill">langfuse · off</span>
            : <span className="dash-pill dash-pill--ok">langfuse · on</span>}
          {t.live && <span className="dash-pill dash-pill--live"><span className="dash-livedot" /> live · 1.7s</span>}
        </div>
      </header>

      <div className={"dash-shell" + (t.layout === "topnav" ? " dash-shell--top" : "")}>
        <aside className="dash-side">
          <div className="dash-side__cap">Monitor</div>
          <NavList inTop={false} />
          <div className="dash-side__foot">
            On-device store<br /><code>var/logs/events-*.jsonl</code><br />
            Survives Langfuse being off.
          </div>
        </aside>

        {t.layout === "topnav" && <nav className="dash-topnav"><NavList inTop={true} /></nav>}

        <main className="dash-main">
          <div className="dash-pagehead">
            <div>
              <h1 className="dash-pagehead__title">{cur.label}</h1>
              <div className="dash-pagehead__sub">{subtitle}</div>
            </div>
          </div>
          {view}
        </main>
      </div>

      <TweaksPanel title="Tweaks">
        <TweakSection label="Appearance" />
        <TweakRadio label="Theme" value={t.theme} options={["dark", "light"]} onChange={(v) => setTweak("theme", v)} />
      </TweaksPanel>
    </div>
  );
}

// Fetch live data + patch OBS BEFORE first render (obs-live.js defines OBS_BOOT);
// on failure (offline/file://) it no-ops and the bundled mock data is used.
(window.OBS_BOOT ? window.OBS_BOOT() : Promise.resolve()).finally(() => {
  ReactDOM.createRoot(document.getElementById("root")).render(<App />);
});
