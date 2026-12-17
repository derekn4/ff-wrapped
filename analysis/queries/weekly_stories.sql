SELECT w.week,w.roster_id,trim(s.team_name) team_name,trim(o.team_name) opponent,
 round(w.points,2) points,round(w.opponent_points,2) opponent_points,round(w.margin,2) margin,
 w.h2h_result,w.median_result,w.all_play_wins,
 CASE WHEN abs(w.margin)<=5 THEN 1 ELSE 0 END nailbiter,
 CASE WHEN w.h2h_result='L' AND w.median_result='W' THEN 1 ELSE 0 END high_score_loss,
 CASE WHEN w.h2h_result='W' AND w.median_result='L' THEN 1 ELSE 0 END low_score_win
FROM team_weeks w JOIN rosters_snapshot s ON s.roster_id=w.roster_id
JOIN rosters_snapshot o ON o.roster_id=w.opponent_roster_id
WHERE w.is_complete=1 AND w.week BETWEEN 1 AND 14 ORDER BY abs(w.margin),w.week,w.roster_id;
