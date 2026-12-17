"""Validate the static site content and its connection to research results.

Every receipt (label, value and ranking context) of every ready story must match the row that
scripts/receipts.py builds from analysis/results.json, so story numbers cannot silently drift
from the research. Headline values are checked here too. Narrative prose is reviewed by hand.
"""
import json, re
from pathlib import Path
AVATARS = ['chickenburrito1','miami','onjah','jettas','faith','mcchuds','clankerdraft','luke','jeantynal','puka','chubahut','ganjas']
ALLOWED_IMAGES = {'img/jsn.jpg', 'img/sleeper.png', 'og-image.jpg', 'apple-touch-icon.png'}  # SVG lettering in img/ is not raster | {f'img/avatars/{a}.png' for a in AVATARS}  # user-supplied: Saint JSN, Sleeper logo, league avatars (game)
ROOT=Path(__file__).resolve().parents[1]
read=lambda p:json.loads((ROOT/p).read_text())
s=read('docs/data/stories.json'); league=read('docs/data/league.json'); R=read('analysis/results.json')

def one(table,**kw):
    rows=[r for r in R[table] if all(r.get(k)==v for k,v in kw.items())]
    assert len(rows)==1,(table,kw,len(rows)); return rows[0]
f2=lambda x:f'{x:.2f}'
sgn=lambda x:(f'+{x:.2f}' if x>=0 else f'−{abs(x):.2f}')
money=lambda x:f'${x:,}'

assert len({x['id'] for x in s})==len(s), 'Duplicate story IDs'
for story in s:
    for key in ['id','category','title','team','value','unit','color','stamp','summary','method','source','status']:
        assert isinstance(story[key],str) and story[key].strip(), (story['id'],key)
    assert story['color'] in ['green','purple','pink','orange','yellow','blue','paper']
    assert story['status'] in ['ready','pending']
    for query in story['source'].split(' · '): assert query in R, (story['id'],query)
    if story['status']=='ready':
        nar=story.get('narrative')
        assert isinstance(nar,list) and 1<=len(nar)<=6,(story['id'],'narrative')
        for sec in nar:
            assert isinstance(sec,dict) and set(sec)=={'heading','text'} and all(isinstance(v,str) and v.strip() for v in sec.values()),(story['id'],sec)
        assert isinstance(story.get('evidence'),list) and story['evidence'],(story['id'],'evidence')
        assert 12<=len(story['summary'].split())<=26,(story['id'],'card teaser should be about 15-25 words')
        for x in story.get('explainers',[]):
            assert set(x)<={'question','answer','tex'} and x.get('question','').strip() and x.get('answer','').strip(),(story['id'],x)
    for e in story.get('evidence',[]): assert set(e)=={'label','value','context'} and all(isinstance(v,str) and v.strip() for v in e.values()),(story['id'],e)
    for k in ('verdict',):
        if k in story: assert isinstance(story[k],str) and story[k].strip()
    if 'runner_up' in story: assert isinstance(story['runner_up'],str) and story['runner_up'].strip()
    blob=json.dumps(story,ensure_ascii=False)
    assert not re.search(r'<[a-zA-Z/]',blob),(story['id'],'HTML not allowed')
assert league['scope']==R['scope'], 'Re-run export_site.py'
assert len(league['teams'])==12
for team in league['teams']:
    for key,value in team.items():
        matching=[row for table in R.values() if isinstance(table,list) for row in table if isinstance(row,dict) and row.get('roster_id')==team['roster_id'] and key in row]
        assert any(row[key]==value for row in matching),(team['team_name'],key,'outdated aggregate')

# Headline values
lucky=R['schedule_luck'][0]; unlucky=R['schedule_luck'][-1]; faab=R['faab_managers'][0]
byid={a['id']:a for a in s}
assert byid['lucky']['team']==lucky['team_name'] and byid['lucky']['value']==f"+{lucky['schedule_luck_wins']:.2f}"
assert byid['unlucky']['team']==unlucky['team_name'] and byid['unlucky']['value']==f"{unlucky['schedule_luck_wins']:.2f}".replace('-','−')
assert byid['faab']['team']==faab['team_name'] and byid['faab']['value']==f"{faab['paid_points_per_100_faab']:.2f}"
assert {t['team_name'] for t in league['teams'] if t['qualified_without_median'] and not t['qualified_with_median']}=={byid['median']['team']}
closest=min(R['weekly_stories'],key=lambda r:abs(r['margin']))
assert byid['margin']['value']==f"{abs(closest['margin']):.2f}"
mvp=max(R['player_contributions'],key=lambda r:r['starter_points'])
assert byid['mvp']['value']==f"{mvp['starter_points']:.2f}"
assert byid['activity']['value']==str(max(r['completed_transactions'] for r in R['activity']))
assert byid['overpay']['value']==f2(one('faab_claims',full_name='Kenyon Sadiq')['conservative_starter_points'])
assert byid['bidding-wars']['value']==str(one('faab_market_managers',team_name='On jah')['bidding_wars_lost'])
assert byid['bench']['team']==R['decision_ledger'][0]['team_name'] and byid['bench']['value']==f2(R['decision_ledger'][0]['bench_points_left'])
lp={(r['week'],r['roster_id']):r['lineup_points'] for r in R['lineup_decisions']}
assert byid['blowout']['value']==f2(max(r['lineup_points']-lp[(r['week'],r['opponent_roster_id'])] for r in R['lineup_decisions']))
assert byid['draft']['value']==f2(R['draft_value'][0]['starter_points'])
assert byid['trade']['team']==max(R['trades'],key=lambda t:t['net_starter_points'])['team_name'] and byid['trade']['value']==sgn(max(t['net_starter_points'] for t in R['trades']))
assert byid['injury-most']['team']==R['injuries'][0]['team_name'] and byid['injury-most']['value']==f2(R['injuries'][0]['est_points_lost_core'])
assert byid['injury-healthy']['team']==R['injuries'][-1]['team_name'] and byid['injury-healthy']['value']==f2(R['injuries'][-1]['est_points_lost_core'])
assert R['injury_awards']['status']=='available'
hoard=max(R['activity'],key=lambda r:r['inferred_remaining'])
assert byid['hoarders']['team']==hoard['team_name'] and byid['hoarders']['value']==f"${hoard['inferred_remaining']:,}"
assert all(r['inferred_remaining']==r['starting_budget']-r['snapshot_budget_used'] for r in R['activity']), 'unspent FAAB disagrees with Sleeper budget used'

# Receipts: every row of every ready story must equal the row built from results.json by scripts/receipts.py.
import sys; sys.path.insert(0,str(ROOT/'scripts'))
from receipts import build, as_evidence
B=build(R); checked=0
for story in s:
    if story['status']!='ready': continue
    assert story['id'] in B,(story['id'],'no receipts defined in scripts/receipts.py')
    want=as_evidence(B[story['id']])
    assert story['evidence']==want,(story['id'],'receipts differ from research; run python3 scripts/receipts.py --write',[ (a,b) for a,b in zip(story['evidence'],want) if a!=b] or (len(story['evidence']),len(want)))
    checked+=len(want)

# Cache-busting stamp must match the current files (run scripts/stamp_version.py after editing docs/).
from stamp_version import compute, current_stamp
_v=compute(); assert current_stamp()==_v and json.loads((ROOT/'docs'/'version.json').read_text())['version']==_v, 'Site version stamp is stale: run python3 scripts/stamp_version.py'
_html=(ROOT/'docs'/'index.html').read_text(); assert f'style.css?v={_v}' in _html and f'app.js?v={_v}' in _html, 'Asset links are not version-stamped'

# Site files exist and the site no longer depends on raster images.
for name in ['index.html','style.css','app.js']:
    assert (ROOT/'docs'/name).is_file(),name
for av in AVATARS: assert (ROOT/'docs'/'img'/'avatars'/f'{av}.png').is_file(),('missing game avatar',av)
assert all(f"'{av}'" in (ROOT/'docs'/'app.js').read_text() for av in AVATARS),'game roster out of sync with avatars'
for name in ['index.html','style.css','app.js','data/stories.json']:
    for ref in re.findall(r'[\w./-]+\.(?:png|jpe?g)\b',(ROOT/'docs'/name).read_text(),re.I):
        ref=ref.replace('//ayakkala1.github.io/nika-muhl-wrapped/','')  # absolute Open Graph URLs point at this site
        assert ref.lstrip('./') in ALLOWED_IMAGES,(name,'references an unexpected raster image',ref)
print(f'Passed: {len(s)} stories, {checked} receipts (values and rankings) recomputed from results.json, 12 research-linked teams, headline values, source queries and site files.')
