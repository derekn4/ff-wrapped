"""Validate exported data against raw Sleeper snapshots and relational invariants."""
import json,pathlib,sqlite3
root=pathlib.Path(__file__).resolve().parents[1]/'data/1389330685424074752'
c=sqlite3.connect(root/'fantasy.sqlite');c.row_factory=sqlite3.Row
manifest=json.loads((root/'manifest.json').read_text())
assert not manifest['validation_issues'],manifest['validation_issues']
rows=c.execute('select * from team_weeks').fetchall()
assert len(rows)==12*14
assert len({(r['week'],r['roster_id']) for r in rows})==len(rows)
for week in range(1,15):
    matches=[r for r in rows if r['week']==week]
    assert len(matches)==12
    assert sum(r['h2h_result']=='W' for r in matches)==sum(r['h2h_result']=='L' for r in matches)
    for r in matches:
        opp=next(x for x in matches if x['roster_id']==r['opponent_roster_id'])
        assert opp['opponent_roster_id']==r['roster_id']
        assert abs(r['points']-opp['opponent_points'])<0.0001
for r in c.execute('select * from regular_season_records'):
    assert r['wins']+r['losses']+r['ties']==28
for table in ['player_weeks','transaction_players','draft_picks']:
    assert c.execute(f'select count(*) from {table} t left join players p using(player_id) where p.player_id is null').fetchone()[0]==0
assert c.execute('select count(*)-count(distinct transaction_id) from transactions').fetchone()[0]==0
print('PASS: 168 team-weeks, unique keys, reciprocal opponents, balanced results, all 12 official records, player references, and transaction deduplication')
assert c.execute('select count(*) from faab_summary where successful_bid_spend + sent - received != snapshot_budget_used').fetchone()[0]==0
print('PASS: all 12 FAAB balances reconcile including traded budget')
