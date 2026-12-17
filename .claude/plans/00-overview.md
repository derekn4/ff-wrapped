# Porting a Yahoo league into Fantasy Football Wrapped: overview

## Goal
Build a second Wrapped site for a league hosted on Yahoo Fantasy, reusing the existing analysis and site code. The current Sleeper league (`1389330685424074752`) must keep producing identical output.

## Architecture this relies on
```
collect.py (Sleeper)  ─┐
collect_yahoo.py (new)─┴─> data/<league>/fantasy.sqlite  (normalized tables)
                              │
collect_injuries.py ──────────┤  adds injury tables (player ID mapping per platform)
build_duckdb.py ──────────────┤  optional copy into DuckDB
analyze_wrapped.py ───────────┴─> analysis/results.json  (runs analysis/queries/*.sql)
receipts.py / export_site.py ──> docs/data/{stories,league}.json
docs/ ─────────────────────────> static GitHub Pages site
```
Platform-specific code lives only in the collector and the injury ID mapping. Everything downstream reads
the normalized tables (`leagues`, `managers`, `rosters_snapshot`, `team_weeks`, `player_weeks`,
`lineup_slots`, `transactions`, `transaction_players`, `faab_transfers`, `faab_summary`,
`regular_season_records`, `drafts`, `draft_picks`, `players`, bracket tables).

## Steps
| # | File | Summary | Estimate | Needs Yahoo access? |
|---|------|---------|----------|---------------------|
| 1 | [01-parameterize-league.md](01-parameterize-league.md) | Remove the hardcoded league ID, week 14, 12 teams and 6 playoff slots | ~1–2 h | No |
| 2 | [02-yahoo-collector.md](02-yahoo-collector.md) | New `scripts/collect_yahoo.py` that writes the same tables | 1–2 days | Yes |
| 3 | [03-injury-id-mapping.md](03-injury-id-mapping.md) | Map Yahoo player IDs to nflverse `gsis_id` (nflverse already has `yahoo_id`) | ~2–3 h | No (after step 2's data) |
| 4 | [04-platform-gaps.md](04-platform-gaps.md) | Handle features Yahoo lacks: median games, failed bids, overrides, brackets | ~½ day | No |
| 5 | [05-site-and-stories.md](05-site-and-stories.md) | Site for multiple leagues, plus receipts, validation and stories for the new league | ½–1 day + writing | No |

Do the steps in order. Step 1 is safe to start right away and makes steps 2–5 smaller.

## Global acceptance criteria
- Sleeper league: `analysis/results.json`, `docs/data/league.json` and `docs/data/stories.json` match the current output byte for byte after every step.
- `python -m unittest tests/test_wrapped.py`, `scripts/validate.py`, `scripts/validate_injuries.py` and `scripts/validate_site.py` all pass for both leagues.
- Yahoo credentials are never committed.

## Prerequisites from the user
- A Yahoo developer app (client ID and secret) from https://developer.yahoo.com/apps/ with Fantasy Sports read permission.
- The Yahoo league ID (the number in the league's URL) and season.
- The Yahoo league's roster slots, playoff team count and whether it plays median games.
