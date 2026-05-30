# Demo Queries

Ten prompts to try once `football-mcp` is connected to Claude Desktop. These
double as the screenshots/GIF material for the README.

1. **Standings** — "Show me the current Premier League table top 4."
2. **Form** — "What's Arsenal's form over the last 5 games, in points per game?"
3. **Fixtures** — "What are the upcoming Premier League fixtures for matchday 31?"
4. **Player stats** — "Give me Erling Haaland's goals, assists and xG this season."
5. **Compare** — "Compare Bukayo Saka and Erling Haaland side by side."
6. **xG** — "Is Arsenal over- or under-performing their xG this season?"
7. **Odds** — "What are the current odds for fixture 1001, and what do they imply?"
8. **Line movement** — "Has the line moved on fixture 1001 since it opened?"
9. **Search** — "Search for a player named 'haaland'."
10. **Prediction (cross-project)** — "Predict Arsenal vs Chelsea and write me a
    pre-match briefing." (routes to the match-predictor model via `predict_match`)

> Tip: run the server with `--dry-run` first to confirm the full loop works on
> mocked data before adding API keys.
