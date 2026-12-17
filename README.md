# ff-wrapped

A "Wrapped"-style recap site for a fantasy football league: schedule luck, lineup decisions, FAAB value, draft value, trades, injuries and more, published as a static page.

Based on Anish Yakkala's [nika-muhl-wrapped](https://github.com/ayakkala1/nika-muhl-wrapped) (Sleeper), reused with permission. This repo adapts it to also support Yahoo Fantasy leagues. See `.claude/plans/` for the porting plan.

## Pipeline

1. `scripts/collect.py` downloads league data into `data/<league>/` (SQLite and CSV tables).
2. `scripts/collect_injuries.py` adds injury tables from nflverse.
3. `scripts/analyze_wrapped.py` runs `analysis/queries/*.sql` and writes `analysis/results.json`.
4. `scripts/receipts.py` and `scripts/export_site.py` write the site data to `docs/data/`.
5. `docs/` is the static site. Preview it with `python -m http.server 8000 --directory docs`.

League data isn't included. Run the pipeline for your own league to generate it.
