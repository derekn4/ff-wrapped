# League of Sickos — site foundation

A buildless, responsive pre-playoff Wrapped for Nika mühl fans, styled as a grungy, hand-made zine. Everything needed to host lives in this folder. No framework, API key, image file, analytics or install step is required. The one font (Gaegu) is self-hosted in `fonts/`, and the page makes no network requests beyond its own HTML, CSS, JS, JSON and font files.

## Local preview

From the repository root:

```sh
python3 -m http.server 8000 --directory docs
```

Open http://localhost:8000. Serve over HTTP; opening `index.html` with `file://` prevents browsers from loading JSON.

## Publish with GitHub Pages

1. Commit and push this project to your intended GitHub repository.
2. Open that repository's **Settings → Pages**.
3. Set **Source** to **Deploy from a branch**.
4. Select the branch containing this folder and the **/docs** folder. Save.
5. Wait for GitHub Pages to publish and use the URL GitHub displays.

No domain or repository name is hard-coded. All site URLs are relative, so `https://USERNAME.github.io/REPOSITORY/` works. `.nojekyll` keeps the site plain static files. Only `docs/` becomes the website; do not move the raw database or exports into this folder. If the GitHub repository itself is public, files outside `docs/` will still be visible through GitHub, so choose its contents/visibility deliberately.

This work prepares files only; it does not create a repository or publish the site.

## Add a finding

Edit `data/stories.json`. Copy one existing object, assign a unique `id`, and fill all its fields:

```json
{
  "id": "new-story",
  "category": "Matchups",
  "title": "A short editorial headline.",
  "team": "Actual team or player name",
  "value": "12.34",
  "unit": "what the number measures",
  "color": "yellow",
  "stamp": "SHORT LABEL",
  "summary": "The verified finding in plain language.",
  "method": "Calculation, scope, and material limitations.",
  "source": "weekly_stories",
  "status": "ready"
}
```

Each story is written in four layers, each with its own job (avoid repeating one layer in the next):

- **Card (`summary`):** one finding and a teaser, about 15–25 words. The validator enforces 12–26.
- **Story (`narrative`, `verdict`):** short sections whose headings carry the story on their own, about 100–150 words for big investigations and less for small curiosities. Lead with specific incidents (a matchup, a benching, a transaction), not aggregates.
- **Receipts (`evidence`):** 3–6 numbers, each with a context line (rank, baseline or comparison). **Don't hand-write these.** They're built from `analysis/results.json` by `scripts/receipts.py`, and the validator fails if the JSON differs. After editing that script, run `python3 scripts/receipts.py --write`.
- **Fine print (`explainers`, `method`):** plain-language questions and answers first. The formulas (`tex`, rendered as MathML), limitations and research query sit in a collapsed "Show the math, sources and limits" section. Say which numbers are observed, estimated, hindsight or counterfactual.

```json
"narrative": [{"heading": "The 0.18-point heartbreak.", "text": "In Week 7 they outscored eight other teams and still lost."}],
"verdict": "Optional one-line editorial verdict.",
"runner_up": "faith hurts sometimes (+2.09)",
"explainers": [{"question": "How do we measure schedule luck?", "answer": "Plain English first.", "tex": "\\text{Luck} = W - E"}]
```

Pending stories render as black "LOCKED" teaser cards, and their dialog explains the chapter is still locked (unless a narrative is supplied).

Categories automatically become filters. Colors: `green`, `purple`, `pink`, `orange`, `yellow`, `blue`, `paper`. Status: `ready` or `pending`. Use a query key from `analysis/results.json` as `source` (multiple keys separated by ` · `). Use `pending` for any finding whose evidence doesn't exist yet. Injury stories use `est_points_lost_core`, a gross estimate. Avoid calling schedule luck overall luck or FAAB return optimal bidding.

The `id` selects the detail dialog. Use short titles and units, although cards adapt to longer copy. Values are editorial strings so signs and units can be styled deliberately. JSON text is escaped before rendering. No HTML is accepted in story content.

## Refresh research and aggregates

Run from the repository root:

```sh
python3 scripts/analyze_wrapped.py
python3 scripts/export_site.py
python3 scripts/validate_site.py
node --check docs/app.js
```

`export_site.py` builds `data/league.json` from the existing research results using an allowlist of public team aggregates. It excludes transaction IDs, player rows and raw API data. It does not rewrite editorial story copy: review and update story numbers and prose when research changes. The validator catches stale aggregate fields, missing story fields/query sources and the main award values. It also recomputes every `evidence` value of every ready story from `analysis/results.json` (`expected()` in `scripts/validate_site.py`): a new or relabelled evidence row must be added there, or validation fails. It cannot fact-check narrative prose.

Before publishing, preview narrow and wide layouts, try each story filter, open/close a detail dialog (including Escape), change all leaderboard metrics and search for a team. A no-match message is intentional. Native dialogs trap keyboard focus and restore it on close; animation respects reduced-motion preferences.

## Files

- `index.html`: page structure, navigation, hero, explanation.
- `style.css`: responsive design tokens and styling.
- `app.js`: filters, story dialogs, leaderboard sorting and search.
- `data/stories.json`: editable findings and methodology.
- `data/league.json`: generated team-level aggregates.

## Design notes

The three user-supplied artworks are mood references only and are **not published**: they live in the repository-root `references/` folder, outside `docs/`. Nothing on the site copies or embeds them. The look is rebuilt from scratch:

- **Crayon lines.** Inline SVG filters at the top of `index.html`: `#crayon` (feTurbulence + feDisplacementMap wobble, then a high-frequency noise mask that eats grain out of the stroke), `#rough` (wobble only, used behind boxes that hold text), `#scrawl` (jittery, chewed headline lettering) and `#boil-1..3` (three redraws flipped by a CSS `steps()` animation so doodles "boil" like hand animation). `#glow` makes the magenta void splatter.
- **Wobbly boxes.** Cards, buttons, stickers and the dialog draw their fill and thick black border on a `::before` layer that gets `filter:url(#rough)`; the text above stays crisp. Hand-drawn corners come from asymmetric `border-radius` values (`--hand`, `--hand2`).
- **Texture.** Paper/crayon grain is an inline SVG-noise data URI (`--grain`), plus a diagonal crayon hatch (`--hatch`) and a squiggle underline (`--squiggle`). No raster images.
- **Lettering.** Body text uses Gaegu (SIL Open Font License 1.1; license in `fonts/OFL.txt`), self-hosted in `fonts/` as Latin-only WOFF2 subsets (~40 KB total, made with fonttools `pyftsubset` from google/fonts `ofl/gaegu`). `size-adjust:128%` in the `@font-face` rules compensates for its small letters. Headlines and labels use system fonts (Impact/Arial Black/Courier). `app.js` splits `[data-letters]` headings into individually tilted letters (words stay unbreakable; screen readers get one plain-text copy). "Bad decisions." style headings are ransom-note letters on clashing paper colors.
- **Doodles.** The hero critters (grinning moon, spiky splat, smoke clouds, magenta blob, acid worm), the void gremlin, drips and the trophy are original inline SVG. Googly-eye pupils follow the pointer.
- **Palette.** Blaze orange `#f2760a`, acid green `#a6f53b`, hot magenta `#ff3db4`, electric blue `#1f3ff2`, lemon `#f6e21c`, tomato `#f2402a`, dusty lavender `#a395e6`, deep black `#0b0a0c`, paper `#fbf3dc`. The leaderboard is the dark "void" section with glowing magenta splatter.
- **Accessibility.** Body text is unfiltered and meets AA contrast on each card color (white text on blue). Focus is a black ring with a yellow halo that shows on every background. `prefers-reduced-motion` stops boiling lines, the ticker marquee, hover motion and pupil tracking. Decorative SVG is `aria-hidden`.

The season and week labels in HTML are specific to the current 2026 edition; review them when making another season's site. The 84-matchup hero figure is the 12-team, 14-week head-to-head scope, not median games. Nothing fetches live Sleeper data in a visitor's browser.

## Bonus round game

"Smack the group chat" at the bottom of the page is an original whack-a-manager game in `app.js` (`setupGame`). Managers' avatars pop out of nine holes for 30 seconds: +10 per smack, +100 for the rare golden football (the QB tackle bonus). Keys 1–9 map to the holes, and the best score is kept in the visitor's own browser (`localStorage`). The avatars in `img/avatars/` were cropped from the league's Sleeper screenshots that the owner supplied. Each smack shows a one-line roast that restates a fact from the stories. If a team changes its avatar or name, update `GAME_TEAMS` in `app.js`; the validator checks the roster and image files match.

## Link previews

`index.html` has Open Graph and Twitter tags, so shared links (iMessage, Slack, Discord) show a title, description and the 1200×630 card in `og-image.jpg`. `apple-touch-icon.png` is the icon and home-screen icon. Both are rendered from `scripts/share/og-card.html` and `scripts/share/icon.html` with headless Chrome (see the commands in those files' history). Open Graph needs absolute URLs, so the tags point at `https://ayakkala1.github.io/nika-muhl-wrapped/`; update them if the site moves. iMessage caches previews, so a link already sent won't update.

## Updates and caching

GitHub Pages caches every file for 10 minutes, and that can't be changed. So after editing anything in `docs/`, run:

```sh
python3 scripts/stamp_version.py
```

This stamps a content hash into `index.html` (`style.css?v=…`, `app.js?v=…`, and `<meta name="site-version">`) and into `version.json`. Changed files get new URLs that no browser has cached, and `app.js` adds the same version to its data requests. Tabs that are already open check `version.json` when they come back into view (and every 5 minutes), and show a "Fresh receipts just dropped" bar with a Reload button when the site has changed. The validator fails if the stamp is out of date. A visitor who opens the page cold within 10 minutes of a deploy may still get the previous `index.html` once; their next visit or the update bar fixes it.

## Hand-drawn lettering

The hero headline and the section headings ("The Regular Season Receipts.", "Smack the group chat.", "Trash talk. Fact checked.") are images in `img/` (`headline.svg`, `h-receipts.svg`, `h-game.svg`, `h-closing.svg`). They're drawn in the style of the owner's own "Chicken" lettering: fat black crayon strokes with stubby twigs, fishbone ticks, tilted letters and a paint smear behind the second line. Each letter is hand-drawn as marker strokes in `scripts/share/lettering.py`. To change a heading's words or add a letter, edit that file, then run:

```sh
python3 scripts/share/lettering.py
python3 scripts/stamp_version.py
```

Every image keeps its words in `alt` text, so screen readers still read the headings. The leaderboard heading stays in Archivo Black (`fonts/archivo-black.woff2`, SIL OFL) for the cleaner streetwear look.

