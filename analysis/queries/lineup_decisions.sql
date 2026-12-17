-- One row per roster-week. Hindsight-optimal lineup from every player on that week's
-- Sleeper matchup roster (bench included) with this league's slots:
-- QB, RB x2, WR x2, TE, FLEX x2 (RB/WR/TE), K, DEF. Greedy fill is optimal for this
-- structure: best players at each dedicated slot first, then best two remaining flex-eligible.
-- Actual score uses official team_weeks.points (includes commissioner custom_points), but
-- optimal_points and bench_points_left use the lineup score (sum of starters) so overrides do
-- not inflate "decision" numbers. Hindsight only: no projections, injuries or kickoff locks.
WITH pw AS (
 SELECT w.roster_id,w.week,w.player_id,w.is_starter,w.points,
  CASE WHEN p.position='DB' THEN 'WR' ELSE p.position END pos
 FROM player_weeks w JOIN players p USING(league_id,player_id)
 WHERE w.is_complete=1 AND w.week BETWEEN 1 AND 14
), ranked AS (
 SELECT *,row_number() OVER(PARTITION BY roster_id,week,pos ORDER BY points DESC,player_id) pos_rank FROM pw
), dedicated AS (
 SELECT *,CASE pos WHEN 'QB' THEN pos_rank<=1 WHEN 'RB' THEN pos_rank<=2 WHEN 'WR' THEN pos_rank<=2
  WHEN 'TE' THEN pos_rank<=1 WHEN 'K' THEN pos_rank<=1 WHEN 'DEF' THEN pos_rank<=1 ELSE 0 END is_dedicated FROM ranked
), flex AS (
 SELECT *,row_number() OVER(PARTITION BY roster_id,week ORDER BY points DESC,player_id) flex_rank
 FROM dedicated WHERE is_dedicated=0 AND pos IN ('RB','WR','TE')
), optimal AS (
 SELECT roster_id,week,sum(points) optimal_points FROM (
  SELECT roster_id,week,points FROM dedicated WHERE is_dedicated=1
  UNION ALL SELECT roster_id,week,points FROM flex WHERE flex_rank<=2) GROUP BY roster_id,week
), lineup AS (
 SELECT roster_id,week,sum(points) lineup_points FROM lineup_slots GROUP BY roster_id,week
), swaps AS (
 -- Best single legal bench-for-starter swap (same slot eligibility), for naming the blunder.
 SELECT l.roster_id,l.week,l.slot,l.player_id starter_id,l.points starter_pts,b.player_id bench_id,b.points bench_pts,
  b.points-l.points gain,
  row_number() OVER(PARTITION BY l.roster_id,l.week ORDER BY b.points-l.points DESC,b.player_id) rn
 FROM lineup_slots l JOIN pw b ON b.roster_id=l.roster_id AND b.week=l.week AND b.is_starter=0
  AND (b.pos=l.slot OR (l.slot='FLEX' AND b.pos IN ('RB','WR','TE')))
)
SELECT t.week,t.roster_id,trim(s.team_name) team_name,t.opponent_roster_id,trim(o.team_name) opponent,
 round(t.points,2) points,round(l.lineup_points,2) lineup_points,round(op.optimal_points,2) optimal_points,
 round(op.optimal_points-l.lineup_points,2) bench_points_left,
 round(100.0*l.lineup_points/op.optimal_points,1) lineup_efficiency_pct,
 round(t.opponent_points,2) opponent_points,round(t.league_median,2) league_median,t.h2h_result,t.median_result,
 CASE WHEN t.h2h_result='L' AND t.points-l.lineup_points+op.optimal_points>t.opponent_points THEN 1 ELSE 0 END optimal_flips_h2h_loss,
 CASE WHEN t.median_result='L' AND t.points-l.lineup_points+op.optimal_points>t.league_median THEN 1 ELSE 0 END optimal_flips_median_loss,
 sp.slot swap_slot,ps.full_name swap_started,round(sp.starter_pts,2) swap_started_points,
 pb.full_name swap_benched,round(sp.bench_pts,2) swap_benched_points,round(max(sp.gain,0),2) best_single_swap_gain,
 CASE WHEN t.h2h_result='L' AND sp.gain>t.opponent_points-t.points THEN 1 ELSE 0 END single_swap_flips_h2h_loss
FROM team_weeks t JOIN rosters_snapshot s USING(league_id,roster_id)
JOIN rosters_snapshot o ON o.league_id=t.league_id AND o.roster_id=t.opponent_roster_id
JOIN lineup l ON l.roster_id=t.roster_id AND l.week=t.week
JOIN optimal op ON op.roster_id=t.roster_id AND op.week=t.week
LEFT JOIN swaps sp ON sp.roster_id=t.roster_id AND sp.week=t.week AND sp.rn=1
LEFT JOIN players ps ON ps.player_id=sp.starter_id LEFT JOIN players pb ON pb.player_id=sp.bench_id
WHERE t.is_complete=1 AND t.week BETWEEN 1 AND 14
ORDER BY bench_points_left DESC,t.week,t.roster_id;
