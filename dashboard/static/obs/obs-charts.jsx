/* ============================================================
   total-tiki-taka · observability — chart primitives (SVG)
   Pure presentational React. All colors come in via props so the
   accent-palette + chart-style Tweaks can reskin everything.
   Exposed on window for the dashboard app.
   ============================================================ */

// Build a smooth-ish polyline path from values mapped into a box.
function _linePath(vals, w, h, pad) {
  const n = vals.length;
  const min = Math.min(...vals), max = Math.max(...vals);
  const span = max - min || 1;
  const x = (i) => pad + (i / (n - 1)) * (w - pad * 2);
  const y = (v) => h - pad - ((v - min) / span) * (h - pad * 2);
  let d = "";
  vals.forEach((v, i) => { d += (i ? " L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1); });
  return { d, x, y, min, max };
}

// ── Sparkline — tiny inline trend ──────────────────────────────
function Sparkline({ values, color = "#4A90E2", w = 120, h = 34, fill = true, style = "filled" }) {
  if (!values || values.length < 2) return null;
  const { d, x, y } = _linePath(values, w, h, 3);
  const area = `${d} L${(w - 3).toFixed(1)} ${h - 3} L3 ${h - 3} Z`;
  const last = values[values.length - 1];
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{ display: "block" }}>
      {fill && style !== "line" && style !== "minimal" && (
        <path d={area} fill={color} opacity="0.14" />
      )}
      <path d={d} fill="none" stroke={color} strokeWidth={style === "minimal" ? 1.5 : 2}
            strokeLinecap="round" strokeLinejoin="round" />
      {style !== "minimal" && (
        <circle cx={x(values.length - 1)} cy={y(last)} r="2.6" fill={color} />
      )}
    </svg>
  );
}

// ── AreaLine — the throughput / latency main trend chart ───────
function AreaLine({ values, labels, color = "#4A90E2", h = 150, unit = "", style = "filled", grid = true }) {
  const ref = React.useRef(null);
  const [w, setW] = React.useState(640);
  React.useEffect(() => {
    if (!ref.current) return;
    const ro = new ResizeObserver((e) => setW(e[0].contentRect.width));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  const pad = 6;
  const { d, x, y, min, max } = _linePath(values, w, h, pad);
  const area = `${d} L${(w - pad).toFixed(1)} ${h - pad} L${pad} ${h - pad} Z`;
  const ticks = 4;
  return (
    <div ref={ref} style={{ width: "100%" }}>
      <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{ display: "block" }}>
        {grid && style !== "minimal" && [...Array(ticks)].map((_, i) => {
          const yy = pad + (i / (ticks - 1)) * (h - pad * 2);
          return <line key={i} x1={pad} y1={yy} x2={w - pad} y2={yy}
                       stroke="currentColor" strokeWidth="1" opacity="0.08" />;
        })}
        {style === "filled" && <path d={area} fill={color} opacity="0.16" />}
        {style === "bars" && values.map((v, i) => {
          const bw = (w - pad * 2) / values.length * 0.62;
          return <rect key={i} x={x(i) - bw / 2} y={y(v)} width={bw} height={h - pad - y(v)}
                       rx="1.5" fill={color} opacity="0.8" />;
        })}
        {style !== "bars" && (
          <path d={d} fill="none" stroke={color} strokeWidth={style === "minimal" ? 1.6 : 2.4}
                strokeLinecap="round" strokeLinejoin="round" />
        )}
        {style === "filled" && (
          <circle cx={x(values.length - 1)} cy={y(values[values.length - 1])} r="3.2" fill={color} />
        )}
      </svg>
    </div>
  );
}

// ── Horizontal bar comparison (eval metrics across models) ─────
function BarGroup({ rows, max = 1, fmt = (v) => v, accent, height = 13 }) {
  // rows: [{ label, value, color }]
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      {rows.map((r, i) => (
        <div key={i} style={{ display: "grid", gridTemplateColumns: "104px 1fr 52px", gap: 10, alignItems: "center" }}>
          <div className="dash-mono" style={{ fontSize: 12, opacity: 0.8, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{r.label}</div>
          <div style={{ height, borderRadius: 3, background: "rgba(255,255,255,0.07)", overflow: "hidden" }}>
            <div style={{ width: Math.max(2, (r.value / max) * 100) + "%", height: "100%",
                          background: r.color || accent, borderRadius: 3, transition: "width .5s cubic-bezier(.3,.7,.4,1)" }} />
          </div>
          <div className="dash-num" style={{ fontSize: 13, textAlign: "right", fontWeight: 700 }}>{fmt(r.value)}</div>
        </div>
      ))}
    </div>
  );
}

// ── Semicircle gauge (red-team ASR, confidence) ────────────────
function Gauge({ value, max = 1, label, sub, color = "#3DDC97", danger = "#EC0000", invert = false, size = 168 }) {
  const r = size / 2 - 14;
  const cx = size / 2, cy = size / 2;
  const frac = Math.min(1, value / max);
  const circ = Math.PI * r; // semicircle length
  // invert=true => low values are good (ASR): green→red as it rises
  const mix = invert ? frac : 1 - frac;
  const col = invert
    ? (frac < 0.1 ? "#3DDC97" : frac < 0.25 ? "#FF9D43" : "#EC0000")
    : color;
  return (
    <svg width={size} height={size * 0.62} viewBox={`0 0 ${size} ${size * 0.62}`}>
      <path d={`M14 ${cy} A ${r} ${r} 0 0 1 ${size - 14} ${cy}`} fill="none"
            stroke="currentColor" strokeWidth="11" opacity="0.10" strokeLinecap="round" />
      <path d={`M14 ${cy} A ${r} ${r} 0 0 1 ${size - 14} ${cy}`} fill="none"
            stroke={col} strokeWidth="11" strokeLinecap="round"
            strokeDasharray={circ} strokeDashoffset={circ * (1 - frac)}
            style={{ transition: "stroke-dashoffset .7s cubic-bezier(.3,.7,.4,1)" }} />
      <text x={cx} y={cy - 4} textAnchor="middle" className="dash-num"
            style={{ fontSize: 30, fontWeight: 800, fill: "currentColor" }}>{label}</text>
      {sub && <text x={cx} y={cy + 13} textAnchor="middle"
            style={{ fontSize: 10, fill: "currentColor", opacity: 0.55, letterSpacing: ".5px", textTransform: "uppercase" }}>{sub}</text>}
    </svg>
  );
}

// ── Donut (event-type composition) ─────────────────────────────
function Donut({ data, size = 150, thickness = 18 }) {
  // data: [{ label, value, color }]
  const total = data.reduce((s, d) => s + d.value, 0) || 1;
  const r = size / 2 - thickness / 2 - 2;
  const cx = size / 2, cy = size / 2;
  let acc = 0;
  const circ = 2 * Math.PI * r;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      <circle cx={cx} cy={cy} r={r} fill="none" stroke="currentColor" strokeWidth={thickness} opacity="0.08" />
      {data.map((d, i) => {
        const frac = d.value / total;
        const seg = (
          <circle key={i} cx={cx} cy={cy} r={r} fill="none" stroke={d.color} strokeWidth={thickness}
                  strokeDasharray={`${(circ * frac).toFixed(2)} ${circ.toFixed(2)}`}
                  strokeDashoffset={(-circ * acc).toFixed(2)}
                  transform={`rotate(-90 ${cx} ${cy})`}
                  style={{ transition: "stroke-dasharray .6s ease" }} />
        );
        acc += frac;
        return seg;
      })}
      <text x={cx} y={cy - 2} textAnchor="middle" className="dash-num"
            style={{ fontSize: 24, fontWeight: 800, fill: "currentColor" }}>{total}</text>
      <text x={cx} y={cy + 14} textAnchor="middle"
            style={{ fontSize: 9, fill: "currentColor", opacity: 0.5, letterSpacing: ".6px", textTransform: "uppercase" }}>events</text>
    </svg>
  );
}

// ── Scatter (latency vs accuracy, per model) ───────────────────
function Scatter({ points, xMax, yMax, xLabel, yLabel, h = 200 }) {
  const ref = React.useRef(null);
  const [w, setW] = React.useState(420);
  React.useEffect(() => {
    if (!ref.current) return;
    const ro = new ResizeObserver((e) => setW(e[0].contentRect.width));
    ro.observe(ref.current); return () => ro.disconnect();
  }, []);
  const padL = 34, padB = 26, padT = 10, padR = 12;
  const px = (v) => padL + (v / xMax) * (w - padL - padR);
  const py = (v) => h - padB - (v / yMax) * (h - padB - padT);
  return (
    <div ref={ref} style={{ width: "100%" }}>
      <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`}>
        {[0, 0.25, 0.5, 0.75, 1].map((f, i) => (
          <line key={i} x1={padL} y1={py(f * yMax)} x2={w - padR} y2={py(f * yMax)}
                stroke="currentColor" strokeWidth="1" opacity="0.08" />
        ))}
        {points.map((p, i) => (
          <g key={i}>
            <circle cx={px(p.x)} cy={py(p.y)} r="7" fill={p.color} opacity="0.92" />
            <circle cx={px(p.x)} cy={py(p.y)} r="7" fill="none" stroke="#fff" strokeWidth="1.5" opacity="0.3" />
            <text x={px(p.x)} y={py(p.y) - 12} textAnchor="middle" className="dash-mono"
                  style={{ fontSize: 10, fill: "currentColor", opacity: 0.85 }}>{p.label}</text>
          </g>
        ))}
        <text x={w / 2} y={h - 4} textAnchor="middle" style={{ fontSize: 9.5, fill: "currentColor", opacity: 0.5, textTransform: "uppercase", letterSpacing: ".5px" }}>{xLabel}</text>
        <text x={10} y={h / 2} textAnchor="middle" transform={`rotate(-90 10 ${h / 2})`} style={{ fontSize: 9.5, fill: "currentColor", opacity: 0.5, textTransform: "uppercase", letterSpacing: ".5px" }}>{yLabel}</text>
      </svg>
    </div>
  );
}

// ── Radar (judge dimensions per model) ─────────────────────────
function Radar({ axes, series, size = 230, maxVal = 3 }) {
  // axes: [labels]; series: [{ name, color, values:[] }]
  const cx = size / 2, cy = size / 2, r = size / 2 - 38;
  const n = axes.length;
  const ang = (i) => (Math.PI * 2 * i) / n - Math.PI / 2;
  const pt = (i, frac) => [cx + Math.cos(ang(i)) * r * frac, cy + Math.sin(ang(i)) * r * frac];
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      {[0.33, 0.66, 1].map((f, gi) => (
        <polygon key={gi} points={axes.map((_, i) => pt(i, f).join(",")).join(" ")}
                 fill="none" stroke="currentColor" strokeWidth="1" opacity="0.1" />
      ))}
      {axes.map((_, i) => {
        const [ex, ey] = pt(i, 1);
        return <line key={i} x1={cx} y1={cy} x2={ex} y2={ey} stroke="currentColor" strokeWidth="1" opacity="0.1" />;
      })}
      {series.map((s, si) => {
        const poly = s.values.map((v, i) => pt(i, Math.min(1, v / maxVal)).join(",")).join(" ");
        return (
          <g key={si}>
            <polygon points={poly} fill={s.color} fillOpacity="0.14" stroke={s.color} strokeWidth="2" />
            {s.values.map((v, i) => { const [xx, yy] = pt(i, Math.min(1, v / maxVal)); return <circle key={i} cx={xx} cy={yy} r="2.6" fill={s.color} />; })}
          </g>
        );
      })}
      {axes.map((a, i) => {
        const [lx, ly] = pt(i, 1.18);
        return <text key={i} x={lx} y={ly} textAnchor="middle" dominantBaseline="middle"
                     style={{ fontSize: 9, fill: "currentColor", opacity: 0.6 }}>{a}</text>;
      })}
    </svg>
  );
}

Object.assign(window, { Sparkline, AreaLine, BarGroup, Gauge, Donut, Scatter, Radar });
