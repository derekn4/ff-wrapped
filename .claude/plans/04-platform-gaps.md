# Step 4: Features Yahoo does not provide

**Goal:** the analysis runs cleanly when a platform lacks some data. Missing features produce empty results and are marked unavailable, instead of failing an assert or showing wrong numbers.

Add a `capabilities` object to the manifest, written by each collector, for example:
```json
{"median_game": false, "failed_waiver_claims": false, "custom_points": false, "playoff_bracket": false}
```
`analyze_wrapped.py` reads it and records it in `results.json` under `scope.capabilities`, so `receipts.py`, `validate_site.py` and the site can hide stories.

## Gaps
### Median games
- Sleeper: `settings.league_average_match` turns on a second weekly game against the league median.
- Yahoo: confirm in the league's settings. As far as we know, Yahoo has no built-in median game.
- If absent: `team_weeks.median_result` is NULL (the shared code already does this when `median_game` is 0), and `median_W/L/T` are 0.
- `median_impact.sql`: `qualified_with_median` equals `qualified_without_median`. The "playoffs without median" story is meaningless, so skip it.
- `playoff_counterfactual.sql`: still valid as the H2H standings table. Keep it.
- `lineup_decisions.sql`: `optimal_flips_median_loss` is always 0. Fine.
- Remove the median story from `stories.json` for this league.

### Failed or losing waiver claims
- Sleeper lists failed waiver transactions with notes ("claimed by another owner"). `waiver_market.sql` and `waiver_market_losses.sql` use them for bidding wars.
- Yahoo's transaction feed appears to list only successful moves. Confirm by checking whether any non-successful `status` values appear in the raw data.
- If absent: `losing_claims` is always 0 and `overbid_vs_next` NULL. `bidding_wars_lost` and `losing_bid_total` are 0. Skip the "bidding wars" story. Keep FAAB efficiency and value over replacement, which use winning bids only.

### Commissioner score overrides
- Sleeper: `custom_points`. Yahoo: none, but commissioner stat corrections change player points directly.
- `score_overrides.sql` returns no rows if team points equal the starter sum. If step 2's check finds mismatches, they're probably stat-correction timing. Note them; don't call them overrides.

### Playoff brackets
- `analyze_wrapped.py` asserts that Sleeper's `winners_bracket` teams equal the computed qualifiers.
- Yahoo has no bracket endpoint. Options:
  - **A:** skip the assert when `playoff_bracket` is false, and instead check the computed qualifiers against Yahoo's `team_standings.playoff_seed` (present in standings once the playoffs are set). Recommended.
  - **B:** rebuild the bracket from playoff-week scoreboards. More work, and not needed for the pre-playoff Wrapped.
- Yahoo tiebreakers may differ from "win %, then points for" (see the comment in `playoff_counterfactual.sql`). Read the tiebreaker setting and document any difference.

### FAAB transfers in trades
- Not possible on Yahoo. `faab_transfers` stays empty. Nothing else to do.

### Multi-player waiver claims
- `analyze_wrapped.py` asserts `players_in_transaction == 1` for adds. Yahoo `add/drop` has one add and one drop, so it should hold. If not, allocate the bid evenly and drop the assert.

## Verification
- `analyze_wrapped.py` completes for the Yahoo league with no assert errors.
- `results.json.scope.capabilities` is present for both leagues.
- Sleeper output unchanged (capabilities all true, so no behavior changes).
