/* ============================================================
   total-tiki-taka · chat — rich result cards
   Each MCP tool result renders as a card. All colors via CSS vars
   so the theme + accent palette tweaks reskin everything.
   ============================================================ */

function Crest({ team, size = 44 }) {
  const T = (window.CHAT.TEAMS[team]) || { abbr: team.slice(0, 3).toUpperCase(), c1: "#4FA8E8", c2: "#1C2C5B", ink: "#fff" };
  return (
    <span className="ch-crest" style={{ width: size, height: size, fontSize: size * 0.3,
      background: `linear-gradient(135deg, ${T.c1} 0%, ${T.c1} 55%, ${T.c2} 55%, ${T.c2} 100%)`, color: T.ink }}>
      {T.abbr}
    </span>
  );
}

// ── Tool-call transparency strip ───────────────────────────────
function ToolCall({ tool }) {
  const [open, setOpen] = React.useState(false);
  const argStr = Object.entries(tool.args || {}).map(([k, v]) => `${k}=${JSON.stringify(v)}`).join(", ");
  return (
    <div className={"ch-tool" + (open ? " is-open" : "")}>
      <button className="ch-tool__head" onClick={() => setOpen(!open)}>
        <span className="ch-tool__ico">{tool.ok ? "✓" : "…"}</span>
        <span className="ch-tool__name dash-mono">{tool.name}<span className="ch-tool__args">({argStr})</span></span>
        <span className="ch-tool__badge">MCP</span>
        <span className="ch-tool__ms dash-mono">{tool.ms}ms</span>
        <span className="ch-tool__chev">{open ? "▾" : "▸"}</span>
      </button>
      {open && (
        <div className="ch-tool__body">
          <div className="ch-tool__row"><span>server</span><b className="dash-mono">football-mcp</b></div>
          {tool.model && <div className="ch-tool__row"><span>model</span><b className="dash-mono">{tool.model}</b></div>}
          <div className="ch-tool__row"><span>trace</span><b className="dash-mono">mcp.{tool.name} · logged</b></div>
          <div className="ch-tool__row"><span>status</span><b style={{ color: "var(--pos)" }}>200 · traced to Langfuse + logsink</b></div>
        </div>
      )}
    </div>
  );
}

// ── PREDICTION (hero) ──────────────────────────────────────────
function PredictionCard({ data: d }) {
  const pct = (n) => Math.round(n * 100);
  const segs = [
    { k: d.home, v: d.probs.home, c: "var(--home)" },
    { k: "Draw", v: d.probs.draw, c: "var(--mid)" },
    { k: d.away, v: d.probs.away, c: "var(--away)" },
  ];
  return (
    <div className="ch-card ch-pred">
      <div className="ch-pred__hero">
        <span className="ch-pred__comp">{d.comp}</span>
        <div className="ch-pred__teams">
          <div className="ch-pred__team"><Crest team={d.home} size={56} /><span className="ch-pred__tname">{d.home}</span></div>
          <div className="ch-pred__vs">
            <span className="ch-pred__score dash-num">{d.scoreline}</span>
            <span className="ch-pred__pred">predicted</span>
          </div>
          <div className="ch-pred__team"><Crest team={d.away} size={56} /><span className="ch-pred__tname">{d.away}</span></div>
        </div>
      </div>

      <div className="ch-pred__body">
        <div className="ch-pred__probrow">
          {segs.map((s) => (<span key={s.k} className="ch-pred__problabel"><b className="dash-num">{pct(s.v)}%</b>{s.k}</span>))}
        </div>
        <div className="ch-pred__bar">
          {segs.map((s) => <span key={s.k} style={{ width: pct(s.v) + "%", background: s.c }} title={`${s.k} ${pct(s.v)}%`} />)}
        </div>

        <div className="ch-pred__conf">
          <span className="ch-pred__conf-label">Model confidence</span>
          <div className="ch-pred__conf-track"><i style={{ width: pct(d.confidence) + "%" }} /></div>
          <b className="dash-num">{d.confidence.toFixed(2)}</b>
        </div>

        <div className="ch-pred__factors">
          {d.factors.map((f) => (
            <div key={f.k} className={"ch-fac ch-fac--" + f.lean}>
              <span className="ch-fac__k">{f.k}</span>
              <b className="ch-fac__v dash-num">{f.v}</b>
            </div>
          ))}
        </div>

        <p className="ch-pred__brief">{d.briefing}</p>
        <div className="ch-pred__foot dash-mono">{d.model}</div>
      </div>
    </div>
  );
}

// ── STANDINGS ──────────────────────────────────────────────────
function StandingsCard({ data: d }) {
  const formClr = { W: "var(--pos)", D: "var(--mid)", L: "var(--neg)" };
  return (
    <div className="ch-card">
      <div className="ch-card__head"><h4>{d.league} · Table</h4><span className="ch-card__meta">UCL spots highlighted</span></div>
      <table className="ch-stand">
        <thead><tr><th>#</th><th>Club</th><th>P</th><th>GD</th><th>Pts</th><th className="ch-hide-sm">Form</th></tr></thead>
        <tbody>
          {d.rows.map((r) => (
            <tr key={r.team} className={r.pos <= 4 ? "is-ucl" : ""}>
              <td className="ch-stand__pos">{r.pos}</td>
              <td><span className="ch-stand__club"><Crest team={r.team} size={24} /><b>{r.team}</b></span></td>
              <td className="dash-num">{r.p}</td>
              <td className="dash-num">{r.gd > 0 ? "+" + r.gd : r.gd}</td>
              <td className="dash-num ch-stand__pts">{r.pts}</td>
              <td className="ch-hide-sm"><span className="ch-form">{r.form.map((f, i) => <i key={i} style={{ background: formClr[f] }}>{f}</i>)}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ── COMPARE ────────────────────────────────────────────────────
function CompareCard({ data: d }) {
  const rows = [
    { k: "Goals", a: d.a.goals, b: d.b.goals }, { k: "Assists", a: d.a.assists, b: d.b.assists },
    { k: "xG", a: d.a.xg, b: d.b.xg }, { k: "xA", a: d.a.xa, b: d.b.xa },
    { k: "Minutes", a: d.a.mins, b: d.b.mins }, { k: "Rating", a: d.a.rating, b: d.b.rating },
  ];
  return (
    <div className="ch-card">
      <div className="ch-cmp__head">
        <div className="ch-cmp__p"><Crest team={d.a.team} size={40} /><div><b>{d.a.name}</b><span>{d.a.team} · {d.a.pos}</span></div></div>
        <span className="ch-cmp__v">vs</span>
        <div className="ch-cmp__p ch-cmp__p--r"><div><b>{d.b.name}</b><span>{d.b.team} · {d.b.pos}</span></div><Crest team={d.b.team} size={40} /></div>
      </div>
      <div className="ch-cmp__rows">
        {rows.map((r) => {
          const max = Math.max(r.a, r.b) || 1; const aWin = r.a >= r.b;
          return (
            <div key={r.k} className="ch-cmp__row">
              <span className={"ch-cmp__val dash-num" + (aWin ? " is-win" : "")}>{r.a}</span>
              <div className="ch-cmp__barwrap">
                <div className="ch-cmp__bar ch-cmp__bar--a"><i style={{ width: (r.a / max) * 100 + "%", background: aWin ? "var(--home)" : "var(--line2)" }} /></div>
                <span className="ch-cmp__k">{r.k}</span>
                <div className="ch-cmp__bar ch-cmp__bar--b"><i style={{ width: (r.b / max) * 100 + "%", background: !aWin ? "var(--away)" : "var(--line2)" }} /></div>
              </div>
              <span className={"ch-cmp__val dash-num" + (!aWin ? " is-win" : "")}>{r.b}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ── ODDS ───────────────────────────────────────────────────────
function OddsCard({ data: d }) {
  return (
    <div className="ch-card">
      <div className="ch-card__head"><h4>{d.match.home} v {d.match.away}</h4><span className="ch-card__meta">{d.match.comp} · {d.match.kickoff}</span></div>
      <div className="ch-odds">
        {d.markets.map((m) => (
          <button key={m.sel} className="ch-odds__cell">
            <span className="ch-odds__sel">{m.sel}</span>
            <b className="ch-odds__dec dash-num">{m.dec.toFixed(2)}</b>
            <span className="ch-odds__prob dash-num">{Math.round(m.prob * 100)}% implied</span>
            <span className={"ch-odds__move " + (m.move > 0 ? "up" : "down")}>{m.move > 0 ? "▲" : "▼"} {Math.abs(m.move).toFixed(2)}</span>
          </button>
        ))}
      </div>
      <div className="ch-odds__note">Implied probabilities shown with the bookmaker overround removed.</div>
    </div>
  );
}

// ── ODDS MOVEMENT ──────────────────────────────────────────────
function MovementCard({ data: d }) {
  return (
    <div className="ch-card">
      <div className="ch-card__head"><h4>Line movement · fixture 1001</h4><span className="ch-card__meta">since open</span></div>
      <div className="ch-move">
        {d.movement.map((m) => (
          <div key={m.sel} className="ch-move__row">
            <span className="ch-move__sel"><Crest team={m.sel} size={26} /><b>{m.sel}</b></span>
            <span className="ch-move__nums dash-num"><s>{m.open.toFixed(2)}</s> → <b>{m.now.toFixed(2)}</b></span>
            <span className={"ch-move__tag " + m.dir}>{m.dir === "in" ? "shortening" : "drifting"}</span>
          </div>
        ))}
      </div>
      <div className="ch-odds__note">Barcelona shortening, City drifting — money is coming for the home side.</div>
    </div>
  );
}

// ── XG ─────────────────────────────────────────────────────────
function XGCard({ data: d }) {
  const over = d.over >= 0;
  return (
    <div className="ch-card">
      <div className="ch-card__head"><h4><Crest team={d.team} size={26} /> {d.team} · xG profile</h4></div>
      <div className="ch-xg">
        <div className="ch-xg__stat"><span>xG for</span><b className="dash-num">{d.xgf}</b><i>{d.goals} scored</i></div>
        <div className="ch-xg__stat"><span>xG against</span><b className="dash-num">{d.xga}</b><i>{d.conceded} conceded</i></div>
        <div className="ch-xg__stat ch-xg__stat--big">
          <span>vs expected</span>
          <b className="dash-num" style={{ color: over ? "var(--pos)" : "var(--neg)" }}>{over ? "+" : ""}{d.over}</b>
          <i>{over ? "over-performing" : "under-performing"}</i>
        </div>
      </div>
    </div>
  );
}

// ── PLAYER ─────────────────────────────────────────────────────
function PlayerCard({ data: d }) {
  const stats = [["Goals", d.goals], ["Assists", d.assists], ["xG", d.xg], ["xA", d.xa], ["Minutes", d.mins], ["Rating", d.rating]];
  return (
    <div className="ch-card">
      <div className="ch-player__head"><Crest team={d.team} size={46} /><div><b>{d.name}</b><span>{d.team} · {d.pos}</span></div></div>
      <div className="ch-player__grid">
        {stats.map(([k, v]) => (<div key={k} className="ch-player__stat"><b className="dash-num">{v}</b><span>{k}</span></div>))}
      </div>
    </div>
  );
}

// ── FORM ───────────────────────────────────────────────────────
function FormCard({ data: d }) {
  const clr = { W: "var(--pos)", D: "var(--mid)", L: "var(--neg)" };
  return (
    <div className="ch-card">
      <div className="ch-card__head"><h4><Crest team={d.team} size={26} /> {d.team} · Last 5</h4><span className="ch-card__meta">{d.ppg} PPG</span></div>
      <div className="ch-formbig">{d.form.map((f, i) => <span key={i} style={{ background: clr[f] }}>{f}</span>)}</div>
    </div>
  );
}

// ── HELP / fallback ────────────────────────────────────────────
function HelpCard() {
  const tools = ["get_standings", "get_form", "get_fixtures", "get_results", "get_player_stats", "compare_players", "search_player", "get_xg_data", "get_odds", "get_odds_movement", "predict_match"];
  return (
    <div className="ch-card ch-help">
      <div className="ch-help__cap">11 MCP tools available</div>
      <div className="ch-help__tools">{tools.map((t) => <span key={t} className="dash-mono">{t}</span>)}</div>
    </div>
  );
}

const CARD_MAP = { prediction: PredictionCard, standings: StandingsCard, compare: CompareCard, odds: OddsCard, movement: MovementCard, xg: XGCard, player: PlayerCard, form: FormCard, help: HelpCard };
function ResultCard({ card }) {
  const C = CARD_MAP[card.type];
  return C ? <C data={card.data} /> : null;
}

Object.assign(window, { Crest, ToolCall, ResultCard });
