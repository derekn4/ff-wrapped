SELECT w.roster_id,trim(s.team_name) team_name,w.player_id,p.full_name,p.position,
 sum(w.is_starter) starts,round(sum(CASE WHEN w.is_starter=1 THEN w.points ELSE 0 END),2) starter_points,
 round(sum(CASE WHEN w.is_starter=0 THEN w.points ELSE 0 END),2) bench_points,
 max(CASE WHEN w.is_starter=0 THEN w.points END) biggest_bench_week,
 d.pick_no,d.round draft_round
FROM player_weeks w JOIN rosters_snapshot s USING(roster_id) LEFT JOIN players p USING(player_id)
LEFT JOIN draft_picks d ON d.player_id=w.player_id AND d.roster_id=w.roster_id
WHERE w.is_complete=1 AND w.week BETWEEN 1 AND 14
GROUP BY w.roster_id,w.player_id ORDER BY starter_points DESC;
