# Step 5: Site for multiple leagues, receipts and stories

**Goal:** each league gets its own Wrapped page from the same `docs/` code, with validated numbers and its own hand-written stories.

## 5a. Data layout
```
docs/data/<league-slug>/league.json
docs/data/<league-slug>/stories.json
docs/data/leagues.json        # [{slug, name, season, platform}], for a picker or index
```
Move the current files to `docs/data/sleeper-2026/` (pick a slug). To avoid breaking existing links, keep `docs/data/stories.json` and `docs/data/league.json` working through a default (see 5b).

## 5b. `docs/app.js`
- Line ~222 fetches `./data/stories.json` and `./data/league.json`. Read the slug from `?league=<slug>` (validate it against `leagues.json`, never build paths from unchecked input), fall back to the default league, and fetch `./data/<slug>/...`.
- Keep the `?v=${SITE_VERSION}` cache-busting.
- Page title, `og:` tags and the league name in `docs/index.html` are currently written for one league. Fill them from `league.json`'s `scope` at runtime, or render one HTML file per league. Note: social previews (`og:`) need static HTML, so if link previews matter, generate `docs/<slug>/index.html` per league in a small build step instead.
- Optional: a simple league switcher in the header when `leagues.json` has more than one entry.
- Hide stories with `"status": "unavailable"` (from step 4 capabilities).

## 5c. `scripts/export_site.py`
- Take `--league-dir`, `--results` and `--out docs/data/<slug>`.
- It assumes `faab_managers` and `playoff_counterfactual` rows exist for every team. Keep that, since step 4 keeps those tables populated.
- Update `docs/data/leagues.json`.

## 5d. `scripts/receipts.py`
- Builds receipts per story id and currently **hardcodes team names** (`'clankerdraft'` at ~65–75, `'On jah'` at ~77–85).
- Change it to look up the team from the story's `team` field in `stories.json`, or from the ranking that defines the story (unluckiest = `schedule_luck[-1]`, etc.).
- Skip receipt builders for stories whose capability is missing.

## 5e. `scripts/validate_site.py`
- `assert len(league['teams'])==12` (line 45): compare to the roster count from results.
- Lines 54–74 check named stories (`lucky`, `unlucky`, `faab`, `median`, `bidding-wars`, `bench`, `trade`, `injury-*`, `hoarders`) and hardcode `team_name='On jah'` (line 64). Make each check conditional on the story existing, and derive teams from results.
- The final message hardcodes "12 research-linked teams". Interpolate it.
- Loop over every league in `docs/data/leagues.json`.

## 5f. Stories for the Yahoo league
- `stories.json` prose (titles, summaries, narratives) is hand-written. Numbers come from `receipts.py`.
- Workflow: run the pipeline, read `analysis/<yahoo-league>/README.md` (generated answers), copy the story skeletons from the Sleeper `stories.json`, drop the ones without capabilities, and write new headlines and narratives.
- `validate_site.py` enforces summary length (12–26 words) and required fields.

## 5g. Share images
- `scripts/share/og-card.html` and `icon.html` may contain league-specific text. Generate one OG card per league if 5b uses per-league HTML.

## Verification
- `python -m http.server 8000 --directory docs`, then open `/` (default league) and `/?league=<yahoo-slug>`. Both render, with no console errors.
- Existing Sleeper URL and cards look the same as before.
- `validate_site.py` passes for both leagues.
- `stamp_version.py` still stamps correctly with the new data paths.
