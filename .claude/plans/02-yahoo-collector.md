# Step 2: Yahoo collector (`scripts/collect_yahoo.py`)

**Goal:** fetch a Yahoo league and write `data/yahoo-<league_id>/fantasy.sqlite` and `tables/*.csv` with the **same table names and columns** that `scripts/collect.py` produces, so step 1's parameterized analysis runs on it unchanged.

## Authentication
- Yahoo's Fantasy API requires OAuth 2.0, even for reads. Sleeper's needs none.
- Register an app at https://developer.yahoo.com/apps/ (Fantasy Sports: Read). Use redirect URI `oob` or `https://localhost`.
- Use `yahoo_oauth` (token storage and refresh) and, optionally, `yahoo_fantasy_api` for typed wrappers. Put them in a new `requirements-yahoo.txt`. The existing collectors are stdlib only, so keep this dependency isolated.
- Store tokens in `secrets/yahoo_oauth.json` and add `secrets/` to `.gitignore` **before** the first run.
- First run opens a browser to log in. Later runs refresh silently.

## Raw caching (match `collect.py`'s pattern)
- Request with `?format=json` and save every response to `data/<league>/raw/yahoo/<path>.json`, with a `.meta.json` sidecar (`url`, `fetched_at_utc`).
- `--offline` rebuilds from the raw files only. Raw files must contain no tokens.

## Keys and IDs
- League key: `{game_key}.l.{league_id}`. `game_key` changes every season (look it up via `game/nfl` or `games;game_codes=nfl;seasons=YYYY`).
- Team key: `{league_key}.t.{n}`. Use `n` (int) as `roster_id`.
- Player key: `{game_key}.p.{player_id}`. Store the numeric `player_id` as text in `player_id` and keep the full key in `players.yahoo_player_key`.
- Defense: Yahoo team defenses have their own player IDs and `display_position = DEF`.

## Table mapping
| Table | Yahoo resource | Mapping notes |
|---|---|---|
| `leagues` | `league/{key}/settings` | `name`, `season`; `regular_season_end_week = playoff_start_week - 1`; `last_completed_week` = min(end, `current_week` - 1 if the season is in progress); `median_game` = 0 unless confirmed (step 4); `starting_faab` = `faab_budget`; write `settings_json` with at least a `playoff_teams` key (= `num_playoff_teams`) so step 1's queries work; `scoring_json` = `stat_modifiers`; `positions_json` = expanded list from `roster_positions`, mapping `W/R/T` to `FLEX`, `W/R` to `WRRB_FLEX`, `W/T` to `REC_FLEX`, `Q/W/R/T` to `SUPER_FLEX`, `D` and `DEF` to `DEF`, skipping `BN` and `IR`. Add `platform='yahoo'`. |
| `managers` | `league/{key}/teams` (managers sub-resource) | `user_id` = manager `guid`; `display_name` = `nickname`; `team_name` = team `name`. |
| `rosters_snapshot` | `league/{key}/standings` | `roster_id`, `owner_id` (guid), `team_name`, and `wins`, `losses`, `ties`, `fpts` from `team_standings`. |
| `roster_players_snapshot` | `team/{tk}/roster` (current) | `is_starter` = selected position not `BN` or `IR`; `is_reserve` = `IR`; `is_taxi` = 0. |
| `team_weeks` | `league/{key}/scoreboard;week=N` | Each matchup has two teams with `team_points.total`. Compute `h2h_result`, `league_median`, `median_result` (only if `median_game`), `all_play_wins/ties` and `margin` with the **same code** as `collect.py` (factor it into a shared helper). Set `custom_points` to NULL and `reported_points` to `points`. `matchup_id` = index within the week. |
| `player_weeks` | `team/{tk}/roster;week=N/players/stats;type=week;week=N` | One call per team per week (about 168 for 12 teams × 14 weeks). Points = `player_points.total`. `is_starter` = `selected_position.position` not `BN` or `IR`. |
| `lineup_slots` | same response | Starters in Yahoo's slot order. `slot` uses the step-1 mapping (`W/R/T` to `FLEX`). Check: the sum of starter points equals `team_points.total` for every team-week; log any mismatch. |
| `transactions` | `league/{key}/transactions` (paged with `;start=`/`;count=`) | Yahoo types are `add`, `drop`, `add/drop`, `trade` and `commish`. **Type mapping:** if an added player's `source_type == 'waivers'` the row is `waiver`, `freeagents` is `free_agent`, `trade` stays `trade`, a pure `drop` is `free_agent` (matching Sleeper, which records drops as free_agent moves). `status` = `successful` becomes `complete`. `faab_bid` = `faab_bid` when present. **Week:** Yahoo gives a Unix `timestamp`, not a week. Fetch `game/{game_key}/game_weeks` for week start and end dates and assign the week whose window contains the timestamp (times in US/Eastern). Pre-week-1 moves become week 0. `created_ms` and `status_updated_ms` = timestamp × 1000. |
| `transaction_rosters`, `transaction_players` | same | `action` = `adds` for `transaction_data.type == 'add'`, `drops` for `drop`. Roster = destination team for adds, source team for drops. |
| `faab_transfers` | none | Yahoo trades can't include FAAB. Leave empty. |
| `faab_summary` | derived | Same formulas as `collect.py`. `snapshot_budget_used` = `faab_budget` minus the team's `faab_balance`, when available. |
| `regular_season_records` | derived | Same code as `collect.py`. Check it against `rosters_snapshot` standings and add mismatches to `validation_issues`. |
| `drafts`, `draft_picks` | `league/{key}/draftresults` | `pick`, `round`, `team_key` to `roster_id`, `player_key` to `player_id`. Auction: `cost`. Add `picked_by`/`roster_id` columns with the names `draft_value.sql` expects (check that query). |
| `players` | `league/{key}/players;player_keys=...` (batches of 25) | `full_name` = `name.full`, `position` = `display_position` normalized (`DEF`, `K`, take the first of comma lists like `WR,TE` for position grouping, keep the full list in `fantasy_positions_json`), `team` = `editorial_team_abbr`, `status`. |
| `winners_bracket`, `losers_bracket` | none | See step 4. |

## Manifest
Write `manifest.json` in the same shape as `collect.py` (`league_id`, `name`, `season`, `regular_season_end_week`, `last_completed_week`, `tables`, `validation_issues`), plus `"platform": "yahoo"` and `"league_key"`.

## Code organization
- Move `collect.py`'s table-writing block (SQLite, CSV and type inference, lines ~94–110) and the team-week scoring and record logic into `scripts/collect_common.py`, used by both collectors. Confirm the Sleeper output stays byte for byte identical after the move.
- Respect rate limits: sleep about 0.5 s between calls, retry with backoff on 999 and 429 errors (Yahoo uses HTTP 999 for throttling).

## Verification
- Standings: derived H2H records equal Yahoo's `team_standings` for every team.
- Points: the sum of `team_weeks.points` per team equals Yahoo's `points_for`.
- Every `transaction_players.player_id` and `player_weeks.player_id` has a `players` row.
- `--offline` rebuild produces identical tables.
- `analyze_wrapped.py --league-dir data/yahoo-<id>` runs (median and bracket parts may be skipped until step 4).
