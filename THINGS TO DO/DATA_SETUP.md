# DATA_SETUP.md
# Football MCP — Automated Data Download & Setup
# Give this file to Claude Code to execute fully automatically.

---

## Overview

This script sets up all free, open-source football data for the project.
No API keys required. No signups. Total disk space: ~50MB. Time: ~2 minutes.

**Data sources:**
- `football-data.co.uk` — PL + UCL results with bookmaker odds (direct CSV)
- `openfootball` GitHub — fixtures and schedules (public domain)
- `soccerdata` Python package — xG, player stats, ELO (auto-cached locally)
- `datahub.io` — daily-updated PL CSVs (stable permanent URLs)

---

## Step 1 — Create the Data Directory Structure

```bash
mkdir -p data/raw/pl_results
mkdir -p data/raw/ucl_results
mkdir -p data/raw/fixtures/england
mkdir -p data/raw/fixtures/champions-league
mkdir -p data/processed
mkdir -p data/cache
touch data/raw/.gitkeep
touch data/processed/.gitkeep
touch data/cache/.gitkeep
```

---

## Step 2 — Download Premier League Results + Odds CSVs

Source: `football-data.co.uk` — no key, no signup, updated twice weekly.
Each file includes: result, goals, shots, corners, cards, and odds from
9 bookmakers (B365, BW, IW, PS, WH, VC, Pinnacle, etc.)

```bash
cd data/raw/pl_results

# 5 seasons of Premier League data
wget -q "https://www.football-data.co.uk/mmz4281/2425/E0.csv" -O 2024-25.csv
wget -q "https://www.football-data.co.uk/mmz4281/2324/E0.csv" -O 2023-24.csv
wget -q "https://www.football-data.co.uk/mmz4281/2223/E0.csv" -O 2022-23.csv
wget -q "https://www.football-data.co.uk/mmz4281/2122/E0.csv" -O 2021-22.csv
wget -q "https://www.football-data.co.uk/mmz4281/2021/E0.csv" -O 2020-21.csv

echo "✅ PL results downloaded:"
ls -lh *.csv

cd ../../..
```

---

## Step 3 — Download Champions League Results + Odds CSVs

```bash
cd data/raw/ucl_results

wget -q "https://www.football-data.co.uk/mmz4281/2425/UCL.csv" -O 2024-25.csv
wget -q "https://www.football-data.co.uk/mmz4281/2324/UCL.csv" -O 2023-24.csv
wget -q "https://www.football-data.co.uk/mmz4281/2223/UCL.csv" -O 2022-23.csv
wget -q "https://www.football-data.co.uk/mmz4281/2122/UCL.csv" -O 2021-22.csv
wget -q "https://www.football-data.co.uk/mmz4281/2021/UCL.csv" -O 2020-21.csv

echo "✅ UCL results downloaded:"
ls -lh *.csv

cd ../../..
```

---

## Step 4 — Clone openfootball Fixtures (Public Domain)

Source: `github.com/openfootball` — Creative Commons Zero, no restrictions.
Gives you upcoming fixtures, full schedules, and historical results in plain text.

```bash
# Premier League fixtures (all seasons including 2025-26)
git clone --depth=1 https://github.com/openfootball/england \
  data/raw/fixtures/england

# Champions League fixtures
git clone --depth=1 https://github.com/openfootball/champions-league \
  data/raw/fixtures/champions-league

echo "✅ openfootball fixtures cloned"
ls data/raw/fixtures/england/
ls data/raw/fixtures/champions-league/
```

---

## Step 5 — Install soccerdata and Pull xG + Player Stats

Source: `pip install soccerdata` — scrapes FBref, Understat, Club Elo.
Data auto-caches to `~/.soccerdata/` after first pull.

```bash
pip install soccerdata --quiet
```

Then run this Python script to pre-cache all data locally:

```python
# save as scripts/download_soccerdata.py and run: python scripts/download_soccerdata.py

import soccerdata as sd
import pandas as pd
import os

os.makedirs("data/raw/xg", exist_ok=True)
os.makedirs("data/raw/player_stats", exist_ok=True)
os.makedirs("data/raw/elo", exist_ok=True)

SEASONS = ["2021", "2122", "2223", "2324", "2425"]
LEAGUE = "ENG-Premier League"

print("📥 Downloading Understat xG data...")
try:
    for season in ["2021-22", "2022-23", "2023-24", "2024-25"]:
        u = sd.Understat(LEAGUE, season)
        df = u.read_team_match_stats()
        df.to_csv(f"data/raw/xg/understat_{season.replace('-', '')}.csv")
        print(f"  ✅ xG {season} — {len(df)} matches")
except Exception as e:
    print(f"  ⚠️  Understat error: {e} — skipping, will retry at runtime")

print("\n📥 Downloading FBref player stats...")
try:
    for season in ["2022-23", "2023-24", "2024-25"]:
        f = sd.FBref(LEAGUE, season)
        for stat_type in ["standard", "shooting", "passing"]:
            df = f.read_player_season_stats(stat_type=stat_type)
            df.to_csv(f"data/raw/player_stats/fbref_{season.replace('-', '')}_{stat_type}.csv")
            print(f"  ✅ FBref {stat_type} {season} — {len(df)} players")
except Exception as e:
    print(f"  ⚠️  FBref error: {e} — skipping, will retry at runtime")

print("\n📥 Downloading Club ELO ratings...")
try:
    elo = sd.ClubElo()
    df = elo.read_by_date("2024-08-01")
    df.to_csv("data/raw/elo/club_elo_2024.csv")
    df2 = elo.read_by_date("2025-08-01")
    df2.to_csv("data/raw/elo/club_elo_2025.csv")
    print(f"  ✅ Club ELO — {len(df)} clubs")
except Exception as e:
    print(f"  ⚠️  Club ELO error: {e}")

print("\n✅ soccerdata download complete. Cache stored at ~/.soccerdata/")
```

```bash
python scripts/download_soccerdata.py
```

---

## Step 6 — Download datahub.io Daily-Updated CSVs (Backup / Validation)

These have stable permanent URLs and update daily via GitHub Actions.
Use these as a validation source or live data fallback.

```bash
mkdir -p data/raw/datahub

wget -q "https://datahub.io/football/english-premier-league/r/season-2425.csv" \
  -O data/raw/datahub/pl_2024-25_live.csv

wget -q "https://datahub.io/football/english-premier-league/r/season-2324.csv" \
  -O data/raw/datahub/pl_2023-24.csv

wget -q "https://datahub.io/football/english-premier-league/r/season-2223.csv" \
  -O data/raw/datahub/pl_2022-23.csv

echo "✅ datahub.io CSVs downloaded"
ls -lh data/raw/datahub/
```

---

## Step 7 — Verify Everything Downloaded Correctly

Run this Python script to validate all files are present and readable:

```python
# save as scripts/verify_data.py and run: python scripts/verify_data.py

import os
import pandas as pd

errors = []
ok = []

# Check PL CSVs
for season in ["2024-25", "2023-24", "2022-23", "2021-22", "2020-21"]:
    path = f"data/raw/pl_results/{season}.csv"
    try:
        df = pd.read_csv(path)
        ok.append(f"✅ PL {season}: {len(df)} matches, {len(df.columns)} columns")
    except Exception as e:
        errors.append(f"❌ PL {season}: {e}")

# Check UCL CSVs
for season in ["2024-25", "2023-24", "2022-23"]:
    path = f"data/raw/ucl_results/{season}.csv"
    try:
        df = pd.read_csv(path)
        ok.append(f"✅ UCL {season}: {len(df)} matches")
    except Exception as e:
        errors.append(f"⚠️  UCL {season}: {e} (some seasons may not exist)")

# Check openfootball fixtures
for league in ["england", "champions-league"]:
    path = f"data/raw/fixtures/{league}"
    if os.path.exists(path) and len(os.listdir(path)) > 0:
        ok.append(f"✅ openfootball/{league}: {len(os.listdir(path))} items")
    else:
        errors.append(f"❌ openfootball/{league}: not found or empty")

# Check xG data
xg_files = os.listdir("data/raw/xg") if os.path.exists("data/raw/xg") else []
if xg_files:
    ok.append(f"✅ xG data: {len(xg_files)} files")
else:
    errors.append("⚠️  xG data: empty — run download_soccerdata.py")

# Check player stats
ps_files = os.listdir("data/raw/player_stats") if os.path.exists("data/raw/player_stats") else []
if ps_files:
    ok.append(f"✅ Player stats: {len(ps_files)} files")
else:
    errors.append("⚠️  Player stats: empty — run download_soccerdata.py")

# Print report
print("\n=== DATA VERIFICATION REPORT ===\n")
for line in ok:
    print(line)
if errors:
    print("\n--- Warnings / Errors ---")
    for line in errors:
        print(line)

# Show what bookmaker odds columns are available
print("\n=== ODDS COLUMNS AVAILABLE ===")
try:
    df = pd.read_csv("data/raw/pl_results/2023-24.csv")
    odds_cols = [
        c for c in df.columns if any(x in c for x in ["B365", "BW", "IW", "PS", "WH", "VC", "Odd"])
    ]
    print(f"Bookmaker odds columns: {odds_cols}")
except:
    pass

print("\n✅ Verification complete.")
```

```bash
python scripts/verify_data.py
```

---

## Step 8 — Update .gitignore

Add this to your `.gitignore` so you never accidentally commit raw data:

```gitignore
# Raw data — download via DATA_SETUP.md
data/raw/pl_results/*.csv
data/raw/ucl_results/*.csv
data/raw/datahub/*.csv
data/raw/fixtures/england/
data/raw/fixtures/champions-league/
data/raw/xg/*.csv
data/raw/player_stats/*.csv
data/raw/elo/*.csv

# soccerdata local cache
~/.soccerdata/

# Keep directory structure
!data/raw/.gitkeep
!data/processed/.gitkeep
!data/cache/.gitkeep
```

---

## Step 9 — Add a Makefile Target (One-Command Setup)

Add this to your `Makefile` so any contributor can reproduce the full data setup in one command:

```makefile
.PHONY: download-data verify-data clean-data

download-data:
	@echo "📥 Setting up football data..."
	@mkdir -p data/raw/pl_results data/raw/ucl_results data/raw/fixtures \
	           data/raw/xg data/raw/player_stats data/raw/elo data/raw/datahub \
	           data/processed data/cache
	@cd data/raw/pl_results && \
	  wget -q "https://www.football-data.co.uk/mmz4281/2425/E0.csv" -O 2024-25.csv && \
	  wget -q "https://www.football-data.co.uk/mmz4281/2324/E0.csv" -O 2023-24.csv && \
	  wget -q "https://www.football-data.co.uk/mmz4281/2223/E0.csv" -O 2022-23.csv && \
	  wget -q "https://www.football-data.co.uk/mmz4281/2122/E0.csv" -O 2021-22.csv && \
	  wget -q "https://www.football-data.co.uk/mmz4281/2021/E0.csv" -O 2020-21.csv
	@git clone --depth=1 https://github.com/openfootball/england \
	  data/raw/fixtures/england 2>/dev/null || true
	@git clone --depth=1 https://github.com/openfootball/champions-league \
	  data/raw/fixtures/champions-league 2>/dev/null || true
	@pip install soccerdata --quiet
	@python scripts/download_soccerdata.py
	@echo "✅ All data ready."

verify-data:
	@python scripts/verify_data.py

clean-data:
	@rm -rf data/raw/pl_results/*.csv data/raw/ucl_results/*.csv \
	        data/raw/datahub/*.csv data/raw/xg/*.csv \
	        data/raw/player_stats/*.csv data/raw/elo/*.csv
	@echo "🧹 Raw data cleaned. Run make download-data to re-download."
```

---

## Final Directory Structure After Setup

```
data/
├── raw/
│   ├── pl_results/
│   │   ├── 2024-25.csv     # 380 matches, goals, shots, 9 bookmaker odds
│   │   ├── 2023-24.csv
│   │   ├── 2022-23.csv
│   │   ├── 2021-22.csv
│   │   └── 2020-21.csv
│   ├── ucl_results/
│   │   ├── 2024-25.csv
│   │   ├── 2023-24.csv
│   │   └── 2022-23.csv
│   ├── fixtures/
│   │   ├── england/          # openfootball — PL fixtures all seasons
│   │   └── champions-league/ # openfootball — UCL fixtures all seasons
│   ├── xg/
│   │   ├── understat_202122.csv
│   │   ├── understat_202223.csv
│   │   ├── understat_202324.csv
│   │   └── understat_202425.csv
│   ├── player_stats/
│   │   ├── fbref_202223_standard.csv
│   │   ├── fbref_202223_shooting.csv
│   │   ├── fbref_202324_standard.csv
│   │   └── fbref_202324_shooting.csv
│   ├── elo/
│   │   ├── club_elo_2024.csv
│   │   └── club_elo_2025.csv
│   ├── datahub/
│   │   ├── pl_2024-25_live.csv  # updates daily
│   │   └── pl_2023-24.csv
│   └── .gitkeep
├── processed/               # feature-engineered data goes here
│   └── .gitkeep
└── cache/                   # MCP server TTL cache goes here
    └── .gitkeep
```

---

## Quick Reference — All Sources

| Dataset | URL | Cost | Key Required |
|---|---|---|---|
| PL Results + Odds | `football-data.co.uk/mmz4281/XXYY/E0.csv` | $0 | No |
| UCL Results + Odds | `football-data.co.uk/mmz4281/XXYY/UCL.csv` | $0 | No |
| PL Fixtures | `github.com/openfootball/england` | $0 | No |
| UCL Fixtures | `github.com/openfootball/champions-league` | $0 | No |
| xG Data | `pip install soccerdata` (Understat) | $0 | No |
| Player Stats | `pip install soccerdata` (FBref) | $0 | No |
| Club ELO | `pip install soccerdata` (ClubElo) | $0 | No |
| Live PL CSVs | `datahub.io/football/english-premier-league` | $0 | No |

**Total cost: $0. Total setup time: ~2 minutes. Run: `make download-data`**
