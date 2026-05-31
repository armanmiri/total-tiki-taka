/* ============================================================
   total-tiki-taka · chat — app shell + streaming orchestration
   ============================================================ */
const { useState, useEffect, useRef, useCallback } = React;

const CHAT_THEMES = {
  dark: { "--bg": "#150523", "--panel": "#210a36", "--line": "rgba(255,255,255,.10)", "--line2": "rgba(255,255,255,.20)",
    "--ink": "#FFFFFF", "--muted": "#A99FC4", "--hover": "rgba(255,255,255,.06)", "--topbar": "rgba(20,5,34,.85)", "--field": "#1a0729" },
  light: { "--bg": "#F2F0F3", "--panel": "#FFFFFF", "--line": "#E3E0EA", "--line2": "#C1BDD0",
    "--ink": "#200833", "--muted": "#736A90", "--hover": "#F2F0F3", "--topbar": "rgba(255,255,255,.9)", "--field": "#FFFFFF" },
};
const CHAT_PALS = {
  champions: { "--accent": "#4FA8E8", "--home": "#4FA8E8", "--mid": "#C7CEDB", "--away": "#9B7BEE", "--pos": "#3DDC97", "--neg": "#EC0000" },
  city:      { "--accent": "#6CABDD", "--home": "#6CABDD", "--mid": "#C7CEDB", "--away": "#6E86C9", "--pos": "#49A11F", "--neg": "#EC0000" },
  barca:     { "--accent": "#C8154F", "--home": "#C8154F", "--mid": "#EDBB00", "--away": "#2A6FDB", "--pos": "#3DDC97", "--neg": "#EC0000" },
};
function chatVars(theme, palette) {
  const p = { ...CHAT_PALS[palette] };
  if (palette === "barca" && theme === "light") { p["--accent"] = "#A50044"; p["--home"] = "#A50044"; }
  return { ...CHAT_THEMES[theme], ...p };
}

const SICONS = {
  predict: "M3 17l5-5 4 3 6-7M21 8V3h-5",
  table: "M3 5h18M3 12h18M3 19h18M9 5v14",
  compare: "M12 3v18M5 8l-3 4 3 4M19 8l3 4-3 4",
  odds: "M12 2v20M7 5h7a3 3 0 0 1 0 6H7m0 0h9a3 3 0 0 1 0 6H6",
  xg: "M3 3v18h18M7 14l3-4 3 2 4-6",
  form: "M20 6L9 17l-5-5",
};
const SIcon = ({ d }) => (<svg viewBox="0 0 24 24"><path d={d} /></svg>);

const TWEAK_DEFAULTS = /*EDITMODE-BEGIN*/{
  "theme": "dark",
  "palette": "champions"
}/*EDITMODE-END*/;

// ── A single AI turn that reveals itself in stages ─────────────
function AiTurn({ intent, onTick }) {
  const nTools = intent.tools.length;
  // stages: 0 thinking · 1 tools · 2 intro · 3 card · 4 followups
  const [stage, setStage] = useState(0);
  useEffect(() => {
    const seq = [];
    let s = 0;
    const steps = nTools > 0
      ? [[1, 700], [2, 450 + nTools * 350], [3, 420], [4, 360]]
      : [[2, 650], [3, 380], [4, 320]];
    let acc = 0;
    steps.forEach(([target, dt]) => { acc += dt; seq.push(setTimeout(() => { setStage(target); onTick && onTick(); }, acc)); });
    return () => seq.forEach(clearTimeout);
  }, []);
  useEffect(() => { onTick && onTick(); }, [stage]);

  return (
    <div className="ch-msg ch-msg--ai">
      <div className="ch-ai__row">
        <span className="ch-ai__av">⚽</span>
        {stage < 1 ? <span className="ch-think"><i /><i /><i /></span>
          : <div className="ch-ai__intro">{stage >= 2 ? intent.intro : <span className="ch-think"><i /><i /><i /></span>}</div>}
      </div>
      {(stage >= 1 && nTools > 0) && (
        <div className="ch-ai__body">
          {intent.tools.map((tl, i) => <ToolCall key={i} tool={tl} />)}
        </div>
      )}
      {stage >= 3 && (
        <div className="ch-ai__body"><ResultCard card={intent.card} /></div>
      )}
      {stage >= 4 && intent.followups && intent.followups.length > 0 && (
        <div className="ch-followups">
          {intent.followups.map((f) => <FollowupBtn key={f} text={f} />)}
        </div>
      )}
    </div>
  );
}

// followup buttons dispatch a custom event the app listens to
function FollowupBtn({ text }) {
  return <button className="ch-followup" onClick={() => window.dispatchEvent(new CustomEvent("chat-send", { detail: text }))}>{text}</button>;
}

function App() {
  const [t, setTweak] = useTweaks(TWEAK_DEFAULTS);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const scrollRef = useRef(null);
  const taRef = useRef(null);

  const scrollBottom = useCallback(() => {
    const el = scrollRef.current; if (!el) return;
    requestAnimationFrame(() => { el.scrollTop = el.scrollHeight; });
  }, []);

  const send = useCallback((text) => {
    const q = (text || "").trim(); if (!q) return;
    const intent = window.CHAT.route(q);
    setMessages((m) => [...m, { role: "user", text: q }, { role: "ai", intent, id: Date.now() + Math.random() }]);
    setInput("");
    if (taRef.current) taRef.current.style.height = "auto";
    setTimeout(scrollBottom, 30);
  }, [scrollBottom]);

  useEffect(() => {
    const h = (e) => send(e.detail);
    window.addEventListener("chat-send", h);
    return () => window.removeEventListener("chat-send", h);
  }, [send]);

  useEffect(() => { scrollBottom(); }, [messages.length]);

  const onKey = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); } };
  const grow = (e) => { const ta = e.target; ta.style.height = "auto"; ta.style.height = Math.min(120, ta.scrollHeight) + "px"; setInput(ta.value); };

  const vars = chatVars(t.theme, t.palette);
  const empty = messages.length === 0;

  return (
    <div className="chat" style={vars}>
      <header className="ch-top">
        <div className="ch-brand">
          <span className="ch-brand__mark">⚽</span>
          <div>
            <div className="ch-brand__name">total-tiki-taka</div>
            <div className="ch-brand__sub">Football AI</div>
          </div>
        </div>
        <span className="ch-top__pill">11 MCP tools · <b>live</b></span>
        <button className="ch-newbtn" onClick={() => setMessages([])} style={{ marginLeft: 10 }}>+ New chat</button>
      </header>

      <div className="ch-scroll" ref={scrollRef}>
        <div className="ch-thread">
          {empty && (
            <div className="ch-hero">
              <div className="ch-hero__mark">⚽</div>
              <h1 className="ch-hero__title">Ask the football AI</h1>
              <p className="ch-hero__sub">Live Premier League &amp; Champions League data through 11 MCP tools — standings, xG, odds, player compares, and calibrated match predictions with a written briefing.</p>
              <div className="ch-starters">
                {window.CHAT.STARTERS.map((s) => (
                  <button key={s.label} className="ch-starter" onClick={() => send(s.q)}>
                    <span className="ch-starter__ico"><SIcon d={SICONS[s.icon]} /></span>
                    <span className="ch-starter__txt">{s.label}</span>
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((m, i) => (
            m.role === "user"
              ? <div key={i} className="ch-msg ch-msg--user"><div className="ch-bubble">{m.text}</div></div>
              : <AiTurn key={m.id} intent={m.intent} onTick={scrollBottom} />
          ))}
        </div>
      </div>

      <div className="ch-composer">
        <div className="ch-composer__inner">
          {!empty && (
            <div className="ch-chips">
              {window.CHAT.STARTERS.map((s) => <button key={s.label} className="ch-chip" onClick={() => send(s.q)}>{s.label}</button>)}
            </div>
          )}
          <div className="ch-field">
            <textarea ref={taRef} rows={1} placeholder="Ask about a match, player, odds, or prediction…"
                      value={input} onChange={grow} onKeyDown={onKey} />
            <button className="ch-send" disabled={!input.trim()} onClick={() => send(input)} aria-label="Send">
              <svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6" /></svg>
            </button>
          </div>
          <div className="ch-disc">Mock data · every tool call traced to the on-device log store + Langfuse</div>
        </div>
      </div>

      <TweaksPanel title="Tweaks">
        <TweakSection label="Appearance" />
        <TweakRadio label="Theme" value={t.theme} options={["dark", "light"]} onChange={(v) => setTweak("theme", v)} />
      </TweaksPanel>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
