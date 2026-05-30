# Dashboard — design handoff

This is the brief for restyling the observability dashboard
(`dashboard/static/index.html`). It's built so a designer (or a design tool)
can change the entire look by editing **tokens + per-section CSS**, without
touching the data logic. When the new design is ready, hand it back and it gets
wired in (the data contract below stays fixed).

## How to preview (no server needed)

Open `dashboard/static/index.html` directly in a browser (`file://`). It detects
there's no API and falls back to **embedded sample data** (`EMBEDDED_SAMPLE` in
the script), so you see a fully populated UI for pure-visual iteration. When
served by `dashboard/app.py` (`./scripts/run_dashboard.sh`, port 8050) it uses
live `/api/*` data instead.

## The three layers (keep them separated)

| Layer | Where | Restyle it? |
|-------|-------|-------------|
| **TOKENS** | `:root { --c-*, --font-*, --space, --radius, … }` | ✅ primary knob |
| **Section CSS** | the `<style>` blocks under each comment header | ✅ yes |
| **DATA layer** | `getJSON`, `EMBEDDED_SAMPLE`, `parseMdTable` | ❌ do not change |
| **RENDER layer** | `render*()` functions | ⚠️ markup/classes ok; keep section `id`s |

## Design tokens (the main knob)

```
--c-bg --c-surface --c-surface-2 --c-line     surfaces & borders
--c-text --c-muted                            text
--c-accent --c-accent-dim                     brand (pitch green)
--c-warn --c-bad --c-good                     status (amber/red/green)
--font-display --font-body --font-mono        type (display / body / data)
--space --radius --radius-sm --shadow --maxw  layout scale
```
Current direction: dark "stadium-at-night", pitch-green accent, Bricolage
Grotesque (display) + Hanken Grotesk (body) + JetBrains Mono (data). Replace any
of it — the structure is direction-agnostic.

## Style anchors (stable class/id names)

- Layout: `.app`, `.sidebar`, `.brand`, `.nav` (+ `button.active`), `.main`, `.topbar`
- Status: `.pill` (`.ok` / `.off`), `.live .blip`
- Content: `.grid`, `.card.kpi` (`.n` number, `.l` label), `.panel`, `table`
- Helpers: `.good` `.warn` `.bad`, `.chip`, `.tag`, `.empty`, `.hide`
- Tab sections (ids the nav targets — keep these): `#overview #events
  #leaderboard #redteam #integrations`

## Data contract (fixed — what the API returns)

```
GET /api/summary
  { deploy_env, langfuse_enabled, langfuse_host, log_dir,
    sample_mode: bool, log_stats: { total, by_type: {type: count} },
    integrations: { name: bool } }

GET /api/events?limit=&type=
  [ { ts, iso, type, name, tags: [], data: {}, deploy_env } , … ]   // newest-first

GET /api/leaderboard
  { markdown: "<GFM table>", summary: { model: {metrics…} } | null }

GET /api/redteam
  { markdown: "<GFM report+table>", reports: { redteam_<model>: {summary, results} } }
```
Source of truth: `dashboard/app.py`. The renderers parse the markdown tables
(`parseMdTable`) and color the red-team ASR column by severity.

## When the new design is ready

Hand back either (a) the edited `index.html`, or (b) HTML/CSS for the sections +
a token set. Wiring = drop your markup into the RENDER functions' output and map
your classes; the DATA layer and `app.py` endpoints stay as-is.
