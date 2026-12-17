# Step 3: Injury pipeline player ID mapping for Yahoo

**Goal:** `scripts/collect_injuries.py` builds the same injury tables for a Yahoo league.

## Current Sleeper-specific code
- `collect_injuries.py:95` loads `raw/players/nfl.json`, the Sleeper player dump.
- Lines ~115–125 build `sleeper_to_gsis` from nflverse weekly rosters (`sleeper_id` column).
- Lines ~151–170 map each league `player_id` to `gsis_id`:
  1. nflverse `sleeper_id` (unique match)
  2. Sleeper's own `gsis_id` field
  3. normalized name + position fallback
- Defenses (`position == 'DEF'`) are skipped.

**Good news:** the nflverse weekly rosters already have a `yahoo_id` column. Verified in
`data/1389330685424074752/raw/injuries/roster_weekly_2026.csv.gz`, whose header includes `gsis_id, espn_id,
sportradar_id, yahoo_id, ..., sleeper_id`. So the Yahoo mapping is mostly the same code with a different column.

## Plan
1. Read `platform` from the `leagues` table (added in step 2; treat a missing value as `sleeper`).
2. Factor the mapping into `map_player_ids(platform, players, ...) -> (idmap, method_counter)`.
3. Yahoo strategy, in order:
   1. `yahoo_id` from nflverse weekly rosters (build `yahoo_to_gsis` the same way as `sleeper_to_gsis`).
   2. Only if coverage is below target: DynastyProcess player ID crosswalk `https://github.com/dynastyprocess/data/raw/master/files/db_playerids.csv` (columns include `yahoo_id`, `sleeper_id`, `gsis_id`). Download it through the existing `fetch()` with sha256 sidecar and `--offline` support. Add it to `SOURCES`.
   3. Name + position fallback (existing `norm_name` index). Yahoo `full_name` sometimes includes suffixes ("Jr.", "II"); confirm `norm_name` strips them.
4. Keep the `method` counter (`nflverse_yahoo_id`, `dynastyprocess`, `name_position`) and write it to the manifest's `injuries` section, as the Sleeper path does.
5. Skip the Sleeper player dump when `platform == 'yahoo'`.

## Validation
- `scripts/validate_injuries.py` passes for the Yahoo league dir (after step 1 parameterizes it).
- Mapped rate: at least 98% of non-DEF rostered players get a `gsis_id`. List unmapped players in `validation_issues`.
- Spot-check five well-known injured players in the Yahoo league against their actual injury timeline.
- Sleeper league output unchanged.
