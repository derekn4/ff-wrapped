#!/usr/bin/env python3
"""Validate the injury timeline tables built by scripts/collect_injuries.py. Stdlib only."""
import collections, hashlib, json, pathlib, sqlite3

root = pathlib.Path(__file__).resolve().parents[1] / 'data/1389330685424074752'
manifest = json.loads((root / 'manifest.json').read_text())
assert 'injuries' in manifest, 'manifest has no injuries section: run scripts/collect_injuries.py --offline'
inj = manifest['injuries']
for key, meta in inj['sources'].items():
    data = (root / meta['file']).read_bytes()
    assert hashlib.sha256(data).hexdigest() == meta['sha256'], key + ' raw file changed since build'
c = sqlite3.connect((root / 'fantasy.sqlite').as_uri() + '?mode=ro', uri=True)
c.row_factory = sqlite3.Row
one = lambda q: c.execute(q).fetchone()[0]
for t in inj['tables']:
    assert one(f'select count(*) from "{t}"') == manifest['tables'][t]['rows'], t
weeks = one('select regular_season_end_week from leagues')
nondef = one("select count(*) from players where position != 'DEF'")
cov = inj['coverage']
assert cov['injury_report_weeks'] == list(range(1, weeks + 1)), cov['injury_report_weeks']
assert not cov['games_missing_snap_counts'], cov['games_missing_snap_counts']
assert cov['league_players_matched'] / cov['league_non_def_players'] >= 0.98, 'ID match rate below 98%'
print(f"PASS: raw sha256, row counts, injury reports Weeks 1-{weeks}, snap counts for all games, "
      f"{cov['league_players_matched']}/{cov['league_non_def_players']} league players mapped to gsis_id")

assert one('select count(*) from player_week_availability') == nondef * weeks
assert one('select count(*) from (select distinct player_id, week from player_week_availability)') == nondef * weeks
assert one('select count(*) from injury_reports r left join players p using(player_id) where r.player_id is not null and r.is_league_player=1 and p.player_id is null') == 0
held = {(r['player_id'], r['week']): r for r in c.execute("select pw.* from player_weeks pw join players p using(player_id) where p.position != 'DEF'")}
av = {(r['player_id'], r['week']): r for r in c.execute('select * from player_week_availability')}
for k, h in held.items():
    a = av[k]
    assert (a['roster_id'], a['is_starter'], a['fantasy_points']) == (h['roster_id'], h['is_starter'], h['points']), k
assert sum(a['roster_id'] is not None for a in av.values()) == len(held)
assert one('select count(*) from player_week_availability where played=0 and coalesce(fantasy_points,0)!=0') == 0
assert one('select count(*) from player_week_availability where nfl_bye=1 and coalesce(fantasy_points,0)!=0') == 0
assert one('select count(*) from player_week_availability where injury_absence=1 and played=1') == 0
print(f'PASS: {nondef}x{weeks} unique player-weeks, fantasy roster/starter/points match player_weeks, no points while '
      'marked not-played or on bye, injury absences never played')

tw = list(c.execute('select * from team_week_injuries'))
assert len(tw) == one('select count(*) from team_weeks') and len({(r['week'], r['roster_id']) for r in tw}) == len(tw)
agg = collections.defaultdict(lambda: [0, 0, 0, 0.0])
for a in av.values():
    if a['roster_id'] is None:
        continue
    g = agg[(a['week'], a['roster_id'])]
    g[0] += 1
    g[1] += a['injury_absence']
    g[2] += bool(a['injury_absence'] and a['is_core_for_roster'])
    g[3] += (a['est_points_lost'] or 0) if a['injury_absence'] and a['is_core_for_roster'] else 0
for r in tw:
    g = agg[(r['week'], r['roster_id'])]
    assert (r['rostered_players'], r['injury_absences'], r['core_starter_absences']) == tuple(g[:3]), (r['week'], r['roster_id'])
    assert abs(r['est_points_lost_core'] - g[3]) < 0.02
print('PASS: team_week_injuries covers every roster-week and reconciles with player_week_availability')
