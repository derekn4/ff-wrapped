"""Boundary/ownership checks run the actual acquisition SQL against a tiny fixture."""
import sqlite3,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class AcquisitionTests(unittest.TestCase):
 def test_drops_reacquisitions_trade_and_failed_claim(self):
  c=sqlite3.connect(':memory:');c.row_factory=sqlite3.Row
  c.executescript('''
  CREATE TABLE transactions(league_id TEXT, transaction_id TEXT,type TEXT,week INTEGER,faab_bid INTEGER,status_updated_ms INTEGER,created_ms INTEGER,status TEXT,is_pre_playoffs INTEGER);
  CREATE TABLE transaction_players(league_id TEXT,transaction_id TEXT,roster_id INTEGER,player_id TEXT,action TEXT);
  CREATE TABLE rosters_snapshot(roster_id INTEGER,team_name TEXT);
  CREATE TABLE players(player_id TEXT,full_name TEXT,position TEXT);
  CREATE TABLE player_weeks(roster_id INTEGER,player_id TEXT,is_starter INTEGER,is_complete INTEGER,week INTEGER,points REAL);
  INSERT INTO rosters_snapshot VALUES(1,'Team'); INSERT INTO players VALUES('p','Player','WR');
  ''')
  events=[('a','waiver',1,20,'complete','adds'),('b','waiver',2,0,'failed','drops'),('c','trade',4,0,'complete','drops'),('d','waiver',6,5,'complete','adds'),('e','free_agent',8,0,'complete','drops'),('f','free_agent',8,0,'complete','adds')]
  for i,(tid,typ,w,bid,status,action) in enumerate(events):
   c.execute('insert into transactions values(?,?,?,?,?,?,?,?,?)',('L',tid,typ,w,bid,i,i,status,1))
   c.execute('insert into transaction_players values(?,?,?,?,?)',('L',tid,1,'p',action))
  for week in range(1,15):c.execute('insert into player_weeks values(1,\'p\',1,1,?,10)',(week,))
  rows={r['transaction_id']:dict(r) for r in c.execute((ROOT/'analysis/queries/acquisitions.sql').read_text())}
  self.assertEqual(set(rows),{'a','d','f'})
  self.assertEqual(rows['a']['conservative_starter_points'],20) # weeks 2,3, failed drop ignored
  self.assertEqual(rows['a']['inclusive_starter_points'],30)
  self.assertEqual(rows['a']['next_event_week'],4) # traded away
  self.assertEqual(rows['d']['conservative_starter_points'],10) # week 7 only
  self.assertEqual(rows['f']['conservative_starter_points'],60) # weeks 9–14

class LineupDecisionTests(unittest.TestCase):
 def test_optimal_lineup_flex_and_single_swap(self):
  c=sqlite3.connect(':memory:');c.row_factory=sqlite3.Row
  c.executescript('''
  CREATE TABLE players(league_id TEXT,player_id TEXT,full_name TEXT,position TEXT);
  CREATE TABLE player_weeks(league_id TEXT,roster_id INTEGER,week INTEGER,player_id TEXT,is_starter INTEGER,points REAL,is_complete INTEGER);
  CREATE TABLE lineup_slots(league_id TEXT,roster_id INTEGER,week INTEGER,slot TEXT,player_id TEXT,points REAL);
  CREATE TABLE team_weeks(league_id TEXT,week INTEGER,roster_id INTEGER,opponent_roster_id INTEGER,points REAL,opponent_points REAL,league_median REAL,h2h_result TEXT,median_result TEXT,is_complete INTEGER);
  CREATE TABLE rosters_snapshot(league_id TEXT,roster_id INTEGER,team_name TEXT);
  INSERT INTO rosters_snapshot VALUES('L',1,'A'),('L',2,'B');
  ''')
  # roster 1 starts: QB 10, RB 5,5, WR 5,5, TE 5, FLEX 1 (RB r3), FLEX 1 (WR w3), K 1, DEF 1 = 39
  # bench: RB 20 (DB/WR-style position check uses WR), TE 9 -> best lineup puts RB20 and TE9 in.
  starters=[('q','QB',10,'QB'),('r1','RB',5,'RB'),('r2','RB',5,'RB'),('w1','WR',5,'WR'),('w2','WR',5,'WR'),('t1','TE',5,'TE'),('r3','RB',1,'FLEX'),('w3','DB',1,'FLEX'),('k','K',1,'K'),('d','DEF',1,'DEF')]
  bench=[('rb','RB',20),('te','TE',9),('q2','QB',30)]
  for pid,pos,pts,slot in starters:
   c.execute("insert into players values('L',?,?,?)",(pid,pid,pos));c.execute("insert into player_weeks values('L',1,1,?,1,?,1)",(pid,pts));c.execute("insert into lineup_slots values('L',1,1,?,?,?)",(slot,pid,pts))
  for pid,pos,pts in bench:
   c.execute("insert into players values('L',?,?,?)",(pid,pid,pos));c.execute("insert into player_weeks values('L',1,1,?,0,?,1)",(pid,pts))
  c.execute("insert into team_weeks values('L',1,1,2,39,60,50,'L','L',1)")
  c.execute("insert into lineup_slots values('L',2,1,'QB','x',60)");c.execute("insert into players values('L','x','x','QB')");c.execute("insert into player_weeks values('L',2,1,'x',1,60,1)")
  c.execute("insert into team_weeks values('L',1,2,1,60,39,50,'W','W',1)")
  rows={r['roster_id']:dict(r) for r in c.execute((ROOT/'analysis/queries/lineup_decisions.sql').read_text())}
  r=rows[1]
  # optimal: QB30 + RB20,5 + WR5,5 + TE9 + FLEX(RB5, TE5) + K1 + DEF1 = 86
  self.assertEqual(r['optimal_points'],86);self.assertEqual(r['bench_points_left'],47)
  self.assertEqual(r['best_single_swap_gain'],20);self.assertEqual(r['swap_benched'],'q2')
  self.assertEqual(r['optimal_flips_h2h_loss'],1);self.assertEqual(r['single_swap_flips_h2h_loss'],0) # 39+20=59 < 60
  self.assertEqual(r['optimal_flips_median_loss'],1)

class WaiverMarketTests(unittest.TestCase):
 def test_losing_bids_matched_by_run_and_reason(self):
  c=sqlite3.connect(':memory:');c.row_factory=sqlite3.Row
  c.executescript('''
  CREATE TABLE transactions(league_id TEXT,transaction_id TEXT,type TEXT,status TEXT,week INTEGER,status_updated_ms INTEGER,is_pre_playoffs INTEGER,faab_bid INTEGER,metadata_json TEXT);
  CREATE TABLE transaction_players(league_id TEXT,transaction_id TEXT,roster_id INTEGER,player_id TEXT,action TEXT);
  CREATE TABLE rosters_snapshot(roster_id INTEGER,team_name TEXT);
  CREATE TABLE players(player_id TEXT,full_name TEXT,position TEXT);
  INSERT INTO rosters_snapshot VALUES(1,'A'),(2,'B'),(3,'C');INSERT INTO players VALUES('p','P','RB');
  INSERT INTO transactions VALUES('L','w','waiver','complete',3,100,1,50,'{}'),
   ('L','l1','waiver','failed',3,100,1,40,'{"notes":"This player was claimed by another owner."}'),
   ('L','l2','waiver','failed',3,100,1,45,'{"notes":"Unfortunately, your roster will have too many players after this transaction."}'),
   ('L','l3','waiver','failed',4,200,1,99,'{"notes":"This player was claimed by another owner."}');
  INSERT INTO transaction_players VALUES('L','w',1,'p','adds'),('L','l1',2,'p','adds'),('L','l2',3,'p','adds'),('L','l3',3,'p','adds');
  ''')
  [w]=[dict(r) for r in c.execute((ROOT/'analysis/queries/waiver_market.sql').read_text())]
  self.assertEqual((w['losing_claims'],w['max_losing_bid'],w['overbid_vs_next']),(1,40,10)) # roster-size failure and other run ignored
  losses=[dict(r) for r in c.execute((ROOT/'analysis/queries/waiver_market_losses.sql').read_text())]
  self.assertEqual([(l['transaction_id'],l['winning_bid']) for l in losses],[('l1',50)])

class SiteValidationTests(unittest.TestCase):
 def test_story_evidence_matches_results(self):
  import subprocess,sys
  out=subprocess.run([sys.executable,str(ROOT/'scripts/validate_site.py')],capture_output=True,text=True)
  self.assertEqual(out.returncode,0,out.stderr)

if __name__=='__main__':unittest.main()
