# Step 1: Parameterize the league

**Goal:** no script, query or assert assumes this specific Sleeper league. The output for the existing league must not change.

## 1a. League directory instead of a hardcoded ID
Add a shared `--league-dir` argument (default `data/1389330685424074752` so current commands keep working), or a small `scripts/common.py` with `league_dir(args)`.

| File | Line | Current |
|---|---|---|
| `scripts/analyze_wrapped.py` | 6 | `DATA=ROOT/'data/1389330685424074752'` |
| `scripts/build_duckdb.py` | 10 | `DEFAULT = ROOT / 'data/1389330685424074752/fantasy.sqlite'` |
| `scripts/collect.py` | 124 | `--league-id` default |
| `scripts/collect_injuries.py` | 404 | `--league-id` default |
| `scripts/validate.py` | 3 | hardcoded root |
| `scripts/validate_injuries.py` | 5 | hardcoded root |

Outputs also need to be per league:
- `analyze_wrapped.py` writes `analysis/results.json` and `analysis/README.md`. Move them to `analysis/<league>/`, or take `--output`.
- `export_site.py` and `receipts.py` read `analysis/results.json` and write `docs/data/`. Take the same paths as arguments.

## 1b. Week cutoff from data, not literals
The queries hardcode `BETWEEN 1 AND 14` and `coalesce(..., 15)` in 11 files:
`acquisitions`, `draft_value`, `injuries`, `injury_players`, `lineup_decisions`, `luck_ledger`,
`median_impact`, `player_contributions`, `score_overrides`, `trades`, `weekly_stories`.

Option A (preferred): replace the literals with a subquery against `leagues`:
```sql
w.week BETWEEN 1 AND (SELECT regular_season_end_week FROM leagues)
coalesce(a.next_event_week, (SELECT regular_season_end_week FROM leagues) + 1)
```
Option B: named parameters (`:end_week`), bound in `analyze_wrapped.py` (`c.execute(sql, {'end_week': ...})`).
Option B breaks `tests/test_wrapped.py`, which runs the SQL with no parameters, so A is simpler. With A, the test fixtures need a `leagues` table (one row, `regular_season_end_week=14`).

## 1c. Playoff slots and team count
- `median_impact.sql` and `playoff_counterfactual.sql` hardcode `<=6` and `median_rank=6` / `h2h_rank=6`.
  Read `playoff_teams` from `json_extract((SELECT settings_json FROM leagues), '$.playoff_teams')`. Sleeper stores it there. Step 2 must write the same key for Yahoo.
- `score_overrides.sql` computes the median with `rn IN (6,7)`, which only works for 12 teams. Replace it with a general median: `rn IN ((n+1)/2, (n+2)/2)`, where `n` is the team count.

## 1d. Asserts in `analyze_wrapped.py` (lines ~55–62, 90)
| Assert | Change to |
|---|---|
| `last_completed_week==14 and regular_season_end_week==14` | `last_completed_week == regular_season_end_week` (season finished) |
| `settings['playoff_teams']==6` | remove it, or check against the value queries use |
| `len(schedule_luck)==12` | `== number of rosters` |
| `bracket==qualifiers` | run only when a winners bracket exists (see step 4) |
| `len({...})==12` (unresolved tie) | `== number of rosters` |
| `scope` `weeks:[1,14]`, `playoff_slots:6` | from league settings |
| README text "Weeks 1–14 · all 12 teams" | interpolate |

## 1e. Lineup slot structure (`lineup_decisions.sql`)
It hardcodes QB 1, RB 2, WR 2, TE 1, FLEX 2 (RB/WR/TE), K 1, DEF 1, and maps `DB` to `WR`. Generalize by:
- deriving slot counts from `leagues.positions_json` (a CTE over `json_each`), and
- supporting the slots both platforms use: `FLEX` (RB/WR/TE), `SUPER_FLEX` (QB/RB/WR/TE), `WRRB_FLEX`, `REC_FLEX`.

The greedy fill is only optimal for nested flex structures (dedicated slots first, then flex). If the Yahoo league uses only `FLEX`, the current logic is enough once counts come from data. Check the Yahoo roster positions before generalizing further.

## Verification
1. Before editing, copy `analysis/results.json`, `analysis/README.md` and `docs/data/*.json` to the scratchpad.
2. Rerun `collect.py --offline`, `collect_injuries.py --offline`, `analyze_wrapped.py`, `receipts.py --write` and `export_site.py`.
3. Diff against the copies: no changes allowed.
4. Run `tests/test_wrapped.py` (after adding the fixture's `leagues` table) and all `validate*.py` scripts.
