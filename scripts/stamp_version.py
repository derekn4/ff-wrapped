"""Stamp a content-based version into docs/ so visitors never mix old and new files.

GitHub Pages serves everything with `Cache-Control: max-age=600` and that can't be changed, so:
- style.css and app.js are linked as `?v=<version>`: a changed file gets a new URL, which no cache has seen.
- app.js reads <meta name="site-version"> and adds the same `?v=` to its JSON fetches.
- docs/version.json holds the version. Open pages poll it (uncached) and offer a reload when it changes.

Run after editing anything in docs/ and before committing:
    python3 scripts/stamp_version.py
validate_site.py fails if the stamp is out of date.
"""
import hashlib, json, re, sys
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / 'docs'
SKIP = {'index.html', 'version.json', 'README.md', '.nojekyll'}


def compute():
    h = hashlib.sha256()
    for p in sorted(DOCS.rglob('*')):
        if p.is_file() and p.name not in SKIP and not p.name.startswith('.'):
            h.update(str(p.relative_to(DOCS)).encode()); h.update(p.read_bytes())
    return h.hexdigest()[:10]


def stamped(html, v):
    html = re.sub(r'href="\./style\.css(\?v=[^"]*)?"', f'href="./style.css?v={v}"', html)
    html = re.sub(r'src="\./app\.js(\?v=[^"]*)?"', f'src="./app.js?v={v}"', html)
    html = re.sub(r'og-image\.jpg(\?v=[^"]*)?"', f'og-image.jpg?v={v}"', html)  # link previews refetch a changed card
    meta = f'<meta name="site-version" content="{v}">'
    if 'name="site-version"' in html:
        html = re.sub(r'<meta name="site-version" content="[^"]*">', meta, html)
    else:
        html = html.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n' + meta, 1)
    return html


def current_stamp():
    m = re.search(r'<meta name="site-version" content="([^"]*)">', (DOCS / 'index.html').read_text())
    return m.group(1) if m else None


if __name__ == '__main__':
    v = compute()
    index = DOCS / 'index.html'
    index.write_text(stamped(index.read_text(), v))
    (DOCS / 'version.json').write_text(json.dumps({'version': v}) + '\n')
    print('Stamped site version', v)
