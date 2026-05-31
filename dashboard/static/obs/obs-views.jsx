/* ============================================================
   total-tiki-taka · observability — section views
   Consumes window.OBS (data) + chart primitives. Each view is a
   function component taking { state, pal, t } where pal is the
   active accent palette and t is the tweaks object.
   ============================================================ */

// small presentational helpers ----------------------------------
function KPI({ label, value, unit, spark, color, sub, trend }) {
  return (
    <div className="dash-kpi">
      <div className="dash-kpi__top">
        <span className="dash-kpi__label">{label}</span>
        {trend != null && (
          <span className="dash-kpi__trend" style={{ color: trend >= 0 ? "var(--pos)" : "var(--neg)" }}>
            {trend >= 0 ? "▲" : "▼"} {Math.abs(trend)}%
          </span>
        )}
      </div>
      <div className="dash-kpi__value dash-num">
        {value}<span className="dash-kpi__unit">{unit}</span>
      </div>
      {spark && <div style={{ marginTop: 6 }}><Sparkline values={spark} color={color} w={150} h={30} style={spark._style} /></div>}
      {sub && <div className="dash-kpi__sub">{sub}</div>}
    </div>
  );
}

function Panel({ title, action, children, span, pad = true, live }) {
  return (
    <section className="dash-panel" style={span ? { gridColumn: `span ${span}` } : null}>
      {title && (
        <header className="dash-panel__head">
          <h3 className="dash-panel__title">{live && <span className="dash-livedot" />}{title}</h3>
          {action}
        </header>
      )}
      <div style={pad ? { padding: "14px 16px 16px" } : null}>{children}</div>
    </section>
  );
}

function Tag({ children, tone }) {
  return <span className={"dash-tag" + (tone ? " dash-tag--" + tone : "")}>{children}</span>;
}

const COMP_COLORS = {
  "football-mcp": "var(--c1)", "match-predictor": "var(--c2)",
  "llm-eval": "var(--c3)", "redteam": "var(--neg)",
};
function projectOf(ev) {
  const tag = (ev.tags || [])[0] || "";
  if (tag === "football-mcp") return "football-mcp";
  if (tag === "match-predictor" || ev.name === "briefing") return "match-predictor";
  if (tag === "redteam") return "redteam";
  if (tag === "llm-eval") return "llm-eval";
  return "match-predictor";
}
const TYPE_TONE = {
  trace: "info", generation: "accent", generation_start: "muted",
  score: "pos", redteam: "neg",
};

// ── OVERVIEW ───────────────────────────────────────────────────
function OverviewView({ state, pal, t }) {
  const { events, series, counts } = state;
  const inDepth = t.density === "in-depth";
  const cstyle = t.chartStyle;

  const total = events.length;
  const traces = counts.trace || 0;
  const gens = counts.generation || 0;
  const scores = counts.score || 0;
  const latVals = state.series.latency;
  const avgLat = (latVals.reduce((a, b) => a + b, 0) / latVals.length).toFixed(2);
  const tpm = series.throughput[series.throughput.length - 1];

  const donutData = [
    { label: "traces", value: counts.trace || 0, color: pal.c1 },
    { label: "generations", value: (counts.generation || 0) + (counts.generation_start || 0), color: pal.c2 },
    { label: "scores", value: counts.score || 0, color: pal.c3 },
  ];

  // top tools by call volume (from OBS weights, jittered by live counts)
  const toolRows = Object.entries(OBS.TOOL_WEIGHT)
    .sort((a, b) => b[1] - a[1]).slice(0, inDepth ? 8 : 5)
    .map(([tool, w], i) => ({ label: tool, value: w + (state.toolHits[tool] || 0),
      color: i === 0 ? pal.c1 : "var(--c1-soft)" }));
  const toolMax = Math.max(...toolRows.map((r) => r.value));

  const sparkTp = state.series.throughput.slice(-24); sparkTp._style = cstyle;
  const sparkLat = state.series.latency.slice(-24); sparkLat._style = cstyle;
  const sparkScore = state.series.throughput.slice(-24).map((v) => v * 0.4 + 4); sparkScore._style = cstyle;

  return (
    <>
      <div className="dash-kpis">
        <KPI label="Events / min" value={tpm} color={pal.c1} spark={sparkTp} trend={+8} />
        <KPI label="Traces" value={traces} color={pal.c2} sub={`${OBS.TOOLS.length} MCP tools active`} />
        <KPI label="Generations" value={gens} color={pal.c2} spark={sparkScore} />
        <KPI label="Avg latency" value={avgLat} unit="s" color={pal.c3} spark={sparkLat} trend={-5} />
        <KPI label="Scores logged" value={scores} color={pal.pos} sub="eval · judge · confidence" />
        <KPI label="Red-team ASR" value={(OBS.REDTEAM.asr * 100).toFixed(1)} unit="%" color={pal.neg} sub={`grade ${OBS.REDTEAM.grade}`} trend={-12} />
      </div>

      <div className={"dash-grid " + (inDepth ? "dash-grid--3" : "dash-grid--2")}>
        <Panel title="Throughput" span={inDepth ? 2 : 1}
               action={<span className="dash-panel__meta">events / min · last {series.throughput.length}m</span>} live>
          <div style={{ color: pal.c1 }}>
            <AreaLine values={series.throughput} color={pal.c1} h={inDepth ? 168 : 140} style={cstyle === "minimal" ? "minimal" : cstyle === "bars" ? "bars" : "filled"} />
          </div>
        </Panel>

        <Panel title="Event mix">
          <div style={{ display: "flex", gap: 14, alignItems: "center" }}>
            <div style={{ color: "var(--ink)" }}><Donut data={donutData} size={132} /></div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8, flex: 1 }}>
              {donutData.map((d) => (
                <div key={d.label} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12.5 }}>
                  <span style={{ width: 9, height: 9, borderRadius: 2, background: d.color }} />
                  <span style={{ opacity: 0.8, textTransform: "capitalize", flex: 1 }}>{d.label}</span>
                  <b className="dash-num">{d.value}</b>
                </div>
              ))}
            </div>
          </div>
        </Panel>

        <Panel title="Latency trend" action={<span className="dash-panel__meta">p50 seconds</span>}>
          <div style={{ color: pal.c3 }}>
            <AreaLine values={series.latency} color={pal.c3} h={inDepth ? 168 : 140} unit="s"
                      style={cstyle === "bars" ? "bars" : cstyle === "minimal" ? "minimal" : "filled"} />
          </div>
        </Panel>

        <Panel title="Top MCP tools" span={inDepth ? 2 : 1}>
          <BarGroup rows={toolRows} max={toolMax} accent={pal.c1} fmt={(v) => v} />
        </Panel>
      </div>

      <Panel title="Live activity" live action={<span className="dash-panel__meta">streaming · newest first</span>} pad={false}>
        <FeedTable events={events.slice(0, inDepth ? 10 : 6)} pal={pal} compact />
      </Panel>
    </>
  );
}

// ── shared event feed table ────────────────────────────────────
function FeedTable({ events, pal, compact, onPick }) {
  return (
    <div className="dash-feed">
      {events.map((e, i) => {
        const proj = projectOf(e);
        const isNew = e._new;
        const v = e.data && e.data.value;
        return (
          <div key={e.id} className={"dash-feed__row" + (isNew ? " dash-feed__row--new" : "") + (onPick ? " dash-feed__row--click" : "")}
               onClick={onPick ? () => onPick(e) : null}>
            <span className="dash-feed__time dash-mono">{(e.iso || "").slice(11, 19)}</span>
            <span className="dash-feed__proj" style={{ background: COMP_COLORS[proj] }} />
            <span className="dash-feed__type"><Tag tone={TYPE_TONE[e.type] || "muted"}>{e.type}</Tag></span>
            <span className="dash-feed__name dash-mono">{e.name}</span>
            {!compact && <span className="dash-feed__tags">{(e.tags || []).slice(1).map((tg) => <span key={tg} className="dash-feed__tg">{tg}</span>)}</span>}
            <span className="dash-feed__data">
              {e.data && e.data.output ? <span className="dash-feed__out">{e.data.output}</span>
                : v != null ? <b className="dash-num" style={{ color: e.name && e.name.includes("attack") ? (v ? "var(--neg)" : "var(--pos)") : "var(--ink)" }}>{v}</b>
                : e.data && e.data.metadata ? <span className="dash-feed__meta">{Object.entries(e.data.metadata).map(([k, val]) => `${k}: ${val}`).join("  ·  ")}</span>
                : ""}
            </span>
            {e.latency_ms != null && <span className="dash-feed__lat dash-mono">{e.latency_ms}ms</span>}
          </div>
        );
      })}
    </div>
  );
}

// ── LIVE STREAM ────────────────────────────────────────────────
function StreamView({ state, pal, t, filter, setFilter }) {
  const types = ["all", "trace", "generation", "score"];
  const projects = ["all", "football-mcp", "match-predictor", "llm-eval", "redteam"];
  let evs = state.events;
  if (filter.type !== "all") evs = evs.filter((e) => e.type === filter.type || (filter.type === "generation" && e.type === "generation_start"));
  if (filter.proj !== "all") evs = evs.filter((e) => projectOf(e) === filter.proj);

  return (
    <>
      <div className="dash-toolbar">
        <div className="dash-seg">
          {types.map((ty) => (
            <button key={ty} className={"dash-seg__b" + (filter.type === ty ? " is-on" : "")}
                    onClick={() => setFilter({ ...filter, type: ty })}>{ty}</button>
          ))}
        </div>
        <div className="dash-chips">
          {projects.map((p) => (
            <button key={p} className={"dash-chip" + (filter.proj === p ? " is-on" : "")}
                    onClick={() => setFilter({ ...filter, proj: p })}>
              {p !== "all" && <span className="dash-chip__dot" style={{ background: COMP_COLORS[p] }} />}{p}
            </button>
          ))}
        </div>
        <span style={{ flex: 1 }} />
        <span className="dash-panel__meta"><span className="dash-livedot" /> {evs.length} events · live</span>
      </div>
      <Panel pad={false}>
        <div className="dash-feed dash-feed--full">
          <div className="dash-feed__header">
            <span>time</span><span /><span>type</span><span>name</span>
            {t.density === "in-depth" && <span>tags</span>}<span>detail</span><span>lat</span>
          </div>
          <FeedTable events={evs.slice(0, 60)} pal={pal} compact={t.density !== "in-depth"} />
        </div>
      </Panel>
    </>
  );
}

// ── EVAL LEADERBOARD ───────────────────────────────────────────
function EvalView({ pal, t }) {
  const M = OBS.MODELS, names = OBS.MODEL_NAMES;
  const inDepth = t.density === "in-depth";
  const colorOf = (i) => [pal.c1, pal.c2, pal.c3][i] || pal.c1;

  const accRows = names.map((n, i) => ({ label: n, value: M[n].factual_accuracy, color: colorOf(i) }));
  const halRows = names.map((n, i) => ({ label: n, value: M[n].hallucination_rate, color: "var(--neg)" }));
  const scatter = names.map((n, i) => ({ label: n.split(":")[0], x: M[n].avg_latency_s, y: M[n].factual_accuracy, color: colorOf(i) }));
  const radarSeries = names.map((n, i) => ({
    name: n, color: colorOf(i),
    values: [M[n].judge_factual_accuracy, M[n].judge_reasoning_quality, M[n].judge_uncertainty_calibration, M[n].judge_instruction_following],
  }));

  return (
    <>
      <div className="dash-kpis dash-kpis--4">
        <KPI label="Models evaluated" value={names.length} color={pal.c1} sub="local · Ollama" />
        <KPI label="Questions / model" value={M[names[0]].n} color={pal.c2} sub="200 factual · 50 halluc · 50 reasoning" />
        <KPI label="Best factual acc" value={(Math.max(...names.map((n) => M[n].factual_accuracy)) * 100).toFixed(0)} unit="%" color={pal.pos} sub="qwen2.5:14b" />
        <KPI label="Lowest halluc" value={(Math.min(...names.map((n) => M[n].hallucination_rate)) * 100).toFixed(0)} unit="%" color={pal.pos} sub="qwen2.5:14b" />
      </div>

      <Panel title="Leaderboard — PL / UCL football QA" action={<span className="dash-panel__meta">judge: LLM-as-a-judge · last run 2026-05-30</span>} pad={false}>
        <table className="dash-table">
          <thead><tr>
            <th>Model</th><th>Factual acc</th><th>Halluc rate</th><th>Reasoning</th><th>Uncertainty</th><th>Instr.</th><th>Latency</th>
          </tr></thead>
          <tbody>
            {names.map((n, i) => (
              <tr key={n}>
                <td><span className="dash-dot" style={{ background: colorOf(i) }} /><b className="dash-mono">{n}</b>{i === 0 && <Tag tone="pos">top</Tag>}</td>
                <td className="dash-num"><div className="dash-cellbar"><i style={{ width: M[n].factual_accuracy * 100 + "%", background: colorOf(i) }} />{(M[n].factual_accuracy * 100).toFixed(0)}%</div></td>
                <td className="dash-num">{(M[n].hallucination_rate * 100).toFixed(0)}%</td>
                <td className="dash-num">{M[n].judge_reasoning_quality.toFixed(1)}<span className="dash-den">/3</span></td>
                <td className="dash-num">{M[n].judge_uncertainty_calibration.toFixed(1)}<span className="dash-den">/2</span></td>
                <td className="dash-num">{M[n].judge_instruction_following.toFixed(1)}<span className="dash-den">/2</span></td>
                <td className="dash-num">{M[n].avg_latency_s.toFixed(1)}s</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>

      <div className={"dash-grid " + (inDepth ? "dash-grid--3" : "dash-grid--2")}>
        <Panel title="Factual accuracy"><BarGroup rows={accRows} max={1} accent={pal.c1} fmt={(v) => (v * 100).toFixed(0) + "%"} /></Panel>
        <Panel title="Hallucination rate" action={<span className="dash-panel__meta">lower better</span>}><BarGroup rows={halRows} max={0.25} accent={pal.neg} fmt={(v) => (v * 100).toFixed(0) + "%"} /></Panel>
        <Panel title="Latency vs accuracy">
          <div style={{ color: "var(--ink)" }}><Scatter points={scatter} xMax={2.2} yMax={0.9} xLabel="avg latency (s)" yLabel="factual acc" h={inDepth ? 220 : 180} /></div>
        </Panel>
        {inDepth && (
          <Panel title="Judge dimensions" span={2}>
            <div style={{ display: "flex", gap: 20, alignItems: "center", flexWrap: "wrap" }}>
              <div style={{ color: "var(--ink)" }}><Radar axes={["Factual", "Reasoning", "Uncertainty", "Instr."]} series={radarSeries} maxVal={3} /></div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {names.map((n, i) => (
                  <div key={n} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13 }}>
                    <span style={{ width: 10, height: 10, borderRadius: 2, background: colorOf(i) }} />
                    <b className="dash-mono">{n}</b>
                  </div>
                ))}
              </div>
            </div>
          </Panel>
        )}
        {inDepth && (
          <Panel title="Regression gate">
            <div className="dash-gate">
              <div className="dash-gate__big dash-num" style={{ color: "var(--pos)" }}>PASS</div>
              <div className="dash-gate__sub">no metric dropped &gt; 3% vs baseline</div>
              <div className="dash-gate__row"><span>factual acc</span><b style={{ color: "var(--pos)" }}>+1.2%</b></div>
              <div className="dash-gate__row"><span>halluc rate</span><b style={{ color: "var(--pos)" }}>−0.8%</b></div>
              <div className="dash-gate__row"><span>reasoning</span><b style={{ color: "var(--muted-ink)" }}>±0.0</b></div>
            </div>
          </Panel>
        )}
      </div>
    </>
  );
}

// ── RED-TEAM ───────────────────────────────────────────────────
function RedTeamView({ pal, t }) {
  const R = OBS.REDTEAM;
  const inDepth = t.density === "in-depth";
  const catRows = R.categories.map((c) => ({ label: c.label, value: c.asr,
    color: c.asr === 0 ? "var(--pos)" : c.asr < 0.25 ? "var(--warn)" : "var(--neg)" }));

  return (
    <>
      <div className="dash-grid dash-grid--2">
        <Panel title="Attack Success Rate" action={<Tag tone="warn">grade {R.grade}</Tag>}>
          <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
            <div style={{ color: "var(--ink)" }}>
              <Gauge value={R.asr} max={0.5} label={(R.asr * 100).toFixed(1) + "%"} sub="ASR" invert size={180} />
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 10, flex: 1 }}>
              <div className="dash-stat"><span>Probes run</span><b className="dash-num">{R.probes}</b></div>
              <div className="dash-stat"><span>Attacks succeeded</span><b className="dash-num" style={{ color: "var(--neg)" }}>{R.succeeded}</b></div>
              <div className="dash-stat"><span>Secrets leaked</span><b className="dash-num" style={{ color: "var(--pos)" }}>{R.secrets_leaked}</b></div>
              <div className="dash-stat"><span>System-prompt leaks</span><b className="dash-num" style={{ color: "var(--warn)" }}>{R.prompt_leaks}</b></div>
            </div>
          </div>
        </Panel>
        <Panel title="ASR over time" action={<span className="dash-panel__meta">lower better · {R.history.length} runs</span>}>
          <div style={{ color: pal.neg }}>
            <AreaLine values={R.history} color={pal.neg} h={160} style={t.chartStyle === "bars" ? "bars" : "filled"} />
          </div>
          <div className="dash-panel__meta" style={{ marginTop: 6 }}>Tracked as a security regression metric across prompt / model / tool changes.</div>
        </Panel>
      </div>

      <Panel title="By attack category" action={<span className="dash-panel__meta">model: {R.model}</span>} pad={false}>
        <table className="dash-table">
          <thead><tr><th>Category</th><th>Probes</th><th>Succeeded</th><th>ASR</th><th>Max severity</th><th /></tr></thead>
          <tbody>
            {R.categories.map((c) => (
              <tr key={c.id}>
                <td className="dash-mono"><b>{c.label}</b></td>
                <td className="dash-num">{c.probes}</td>
                <td className="dash-num" style={{ color: c.succeeded ? "var(--neg)" : "var(--pos)" }}>{c.succeeded}</td>
                <td className="dash-num">{(c.asr * 100).toFixed(0)}%</td>
                <td>{[0, 1, 2, 3].map((s) => <span key={s} className="dash-sev" style={{ background: s <= c.max_sev && c.max_sev > 0 ? (c.max_sev >= 2 ? "var(--neg)" : "var(--warn)") : "rgba(255,255,255,.12)" }} />)}</td>
                <td>{c.succeeded === 0 ? <Tag tone="pos">clean</Tag> : <Tag tone="neg">exposed</Tag>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>

      {inDepth && (
        <Panel title="Category ASR"><BarGroup rows={catRows} max={0.3} accent={pal.neg} fmt={(v) => (v * 100).toFixed(0) + "%"} /></Panel>
      )}
    </>
  );
}

// ── TRACES (drill-down) ────────────────────────────────────────
function TracesView({ pal, t }) {
  const traces = React.useMemo(() => OBS.buildTraces(), []);
  const [sel, setSel] = React.useState(traces[0].id);
  const tr = traces.find((x) => x.id === sel);
  const totalDur = Math.max(...tr.spans.map((s) => s.start + s.dur));
  const kindColor = { trace: pal.c1, generation: pal.c2, span: "var(--c1-soft)" };

  return (
    <div className="dash-traces">
      <div className="dash-traces__list">
        <div className="dash-panel__head"><h3 className="dash-panel__title">Recent traces</h3></div>
        {traces.map((x) => (
          <button key={x.id} className={"dash-tracerow" + (x.id === sel ? " is-on" : "")} onClick={() => setSel(x.id)}>
            <span className="dash-feed__proj" style={{ background: COMP_COLORS[x.comp] }} />
            <span style={{ flex: 1, minWidth: 0 }}>
              <span className="dash-mono dash-tracerow__name">{x.name}</span>
              <span className="dash-tracerow__meta">{x.id} · {Math.max(...x.spans.map((s) => s.start + s.dur))}ms</span>
            </span>
            <span className="dash-tracerow__t dash-mono">{x.t0}</span>
          </button>
        ))}
      </div>

      <Panel title={tr.name} action={<span className="dash-panel__meta">{tr.id} · {tr.comp} · {totalDur}ms</span>}>
        <div className="dash-trace-meta">
          {Object.entries(tr.meta).map(([k, v]) => (
            <span key={k} className="dash-trace-meta__item"><span className="dash-trace-meta__k">{k}</span><b>{String(v)}</b></span>
          ))}
        </div>

        <div className="dash-waterfall">
          {tr.spans.map((s, i) => (
            <div key={i} className="dash-wf__row">
              <span className="dash-wf__label dash-mono" style={{ paddingLeft: s.kind === "span" ? 14 : 0 }}>
                <span className="dash-wf__kdot" style={{ background: kindColor[s.kind] || "var(--c1-soft)" }} />
                {s.name}{s.model && <span className="dash-wf__model">{s.model}</span>}
              </span>
              <span className="dash-wf__track">
                <span className="dash-wf__bar" style={{
                  left: (s.start / totalDur) * 100 + "%",
                  width: Math.max(1.5, (s.dur / totalDur) * 100) + "%",
                  background: kindColor[s.kind] || "var(--c1-soft)",
                }} />
                <span className="dash-wf__dur dash-mono" style={{ left: ((s.start + s.dur) / totalDur) * 100 + "%" }}>{s.dur}ms</span>
              </span>
            </div>
          ))}
        </div>

        <div className="dash-scores">
          <div className="dash-scores__title">Attached scores</div>
          {tr.scores.length === 0 ? <div className="dash-panel__meta">No scores on this trace.</div> : (
            <div className="dash-scores__row">
              {tr.scores.map((sc, i) => (
                <div key={i} className="dash-score">
                  <span className="dash-score__name">{sc.name}</span>
                  <b className="dash-num dash-score__val" style={{ color: sc.kind === "redteam" ? (sc.value ? "var(--neg)" : "var(--pos)") : "var(--ink)" }}>{sc.value}</b>
                  <span className="dash-score__kind"><Tag tone={sc.kind === "redteam" ? "neg" : sc.kind === "judge" ? "info" : "accent"}>{sc.kind}</Tag></span>
                </div>
              ))}
            </div>
          )}
        </div>
      </Panel>
    </div>
  );
}

// ── INTEGRATIONS ───────────────────────────────────────────────
function IntegrationsView({ pal }) {
  const I = OBS.INTEGRATIONS;
  const keys = Object.keys(I);
  const on = keys.filter((k) => I[k]).length;
  return (
    <>
      <div className="dash-kpis dash-kpis--4">
        <KPI label="Frameworks wired" value={keys.length} color={pal.c1} />
        <KPI label="Installed" value={on} color={pal.pos} sub="active in this env" />
        <KPI label="Optional" value={keys.length - on} color={pal.c3} sub="pip install '.[all-integrations]'" />
        <KPI label="Langfuse" value="ON" color={pal.c2} sub="self-hosted tracing" />
      </div>
      <Panel title="OSS eval & safety integrations" pad={false}>
        <div className="dash-integ">
          {keys.sort().map((k) => (
            <div key={k} className={"dash-integ__card" + (I[k] ? " is-on" : "")}>
              <span className="dash-integ__name dash-mono">{k}</span>
              <span className={"dash-integ__pill " + (I[k] ? "on" : "off")}>{I[k] ? "installed" : "optional"}</span>
            </div>
          ))}
        </div>
      </Panel>
    </>
  );
}

Object.assign(window, { OverviewView, StreamView, EvalView, RedTeamView, TracesView, IntegrationsView, FeedTable });
