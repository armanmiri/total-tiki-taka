# Fonts

The design uses **Bally Thrill** (proprietary, Bally's brand font) for display
type. Those `.ttf` files are **intentionally NOT committed** — they're licensed
and this repo is a public-facing portfolio.

- The UI renders fine without them: `tokens.css` falls back to **Barlow
  Condensed** (loaded from Google Fonts), which is the documented stand-in.
- If you have a license and want the exact look, drop the licensed TTFs here:
  `BallyThrill_Rg.ttf`, `BallyThrill_Bd.ttf`, `BallyThrill_CdBd.ttf`,
  `BallyThrill_CdXBd.ttf` (+ italics). They're git-ignored, so they stay local.
- `@font-face` rules in `../tokens.css` already point at these filenames.
