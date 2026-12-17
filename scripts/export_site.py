"""Export only curated, public-facing aggregates. Run from any directory."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
x = json.loads((ROOT/'analysis/results.json').read_text())
keys = ['roster_id','team_name','h2h_W','h2h_L','h2h_T','points_for','expected_h2h_wins','schedule_luck_wins']
teams=[]
for t in x['schedule_luck']:
    row={k:t[k] for k in keys}
    for table, fields in [('faab_managers',['successful_bid_spend','paid_waiver_points','paid_waiver_inclusive_points','paid_points_per_100_faab']),('activity',['completed_transactions']),('playoff_counterfactual',['median_rank','h2h_rank','qualified_with_median','qualified_without_median'])]:
        source=next(a for a in x[table] if a['roster_id']==t['roster_id'])
        row.update({k:source[k] for k in fields})
    teams.append(row)
out={'scope':x['scope'],'teams':teams}
(ROOT/'docs/data/league.json').write_text(json.dumps(out,indent=2)+'\n')
print(f'Exported {len(teams)} teams to docs/data/league.json')
