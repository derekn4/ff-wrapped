-- One row per team: the pieces of luck that are outside a manager's control once lineups lock.
-- Uses official scores (team_weeks.points, which includes two commissioner custom_points weeks).
-- opponent_heat = how far above their own season average opponents scored against this team.
-- close games are decided by <=5 points; median near misses are within 5 points of the league median.
WITH tw AS (
 SELECT * FROM team_weeks WHERE is_complete=1 AND week BETWEEN 1 AND 14
), avgs AS (
 SELECT roster_id,avg(points) avg_points FROM tw GROUP BY roster_id
), league AS (SELECT avg(points) league_avg_points FROM tw),
lineup AS (SELECT roster_id,week,sum(points) lp FROM lineup_slots WHERE week BETWEEN 1 AND 14 GROUP BY roster_id,week),
lineup_luck AS (  -- sensitivity: same schedule, but scores without the commissioner custom_points
 SELECT a.roster_id,
  sum(CASE WHEN a.lp>(SELECT lp FROM lineup o WHERE o.roster_id=t.opponent_roster_id AND o.week=a.week) THEN 1.0 ELSE 0 END)
  -sum((SELECT count(*) FROM lineup b WHERE b.week=a.week AND b.roster_id<>a.roster_id AND b.lp<a.lp)
      +0.5*(SELECT count(*) FROM lineup b WHERE b.week=a.week AND b.roster_id<>a.roster_id AND b.lp=a.lp))/11.0 luck
 FROM lineup a JOIN tw t ON t.roster_id=a.roster_id AND t.week=a.week GROUP BY a.roster_id
)
SELECT t.roster_id,trim(s.team_name) team_name,
 r.h2h_W,r.h2h_L,r.h2h_T,r.median_W,r.median_L,r.wins official_wins,r.losses official_losses,
 r.all_play_wins,r.all_play_games-r.all_play_wins-r.all_play_ties all_play_losses,
 round((r.all_play_wins+0.5*r.all_play_ties)*r.weeks/r.all_play_games,2) expected_h2h_wins,
 round(r.h2h_W+0.5*r.h2h_T-(r.all_play_wins+0.5*r.all_play_ties)*r.weeks/r.all_play_games,2) schedule_luck_wins,
 round(ll.luck,2) schedule_luck_wins_lineup_only,
 round(r.points_for,2) points_for,round(r.points_against,2) points_against,
 rank() OVER(ORDER BY r.points_for DESC) points_for_rank,
 rank() OVER(ORDER BY r.points_against DESC) points_against_rank,
 round(r.points_against/r.weeks,2) points_against_per_week,
 round((SELECT league_avg_points FROM league),2) league_avg_points_per_week,
 round(sum(t.opponent_points-oa.avg_points),2) opponent_heat,
 sum(t.opponent_points-oa.avg_points>0) opponents_above_own_avg,
 sum(t.h2h_result='L' AND abs(t.margin)<=5) close_losses,
 sum(t.h2h_result='W' AND abs(t.margin)<=5) close_wins,
 sum(t.h2h_result='L' AND t.median_result='W') above_median_losses,
 sum(t.h2h_result='W' AND t.median_result='L') below_median_wins,
 sum(t.median_result='L' AND t.league_median-t.points<=5) median_near_misses,
 sum(t.median_result='W' AND t.points-t.league_median<=5) median_squeakers,
 sum(t.h2h_result='L' AND t.all_play_wins>=8) losses_with_top4_score,
 sum((SELECT o.all_play_wins FROM tw o WHERE o.week=t.week AND o.roster_id=t.opponent_roster_id)=11) faced_weekly_high_score,
 group_concat(CASE WHEN t.h2h_result='L' AND t.median_result='W' THEN t.week END,',' ORDER BY t.week) above_median_loss_weeks,
 group_concat(CASE WHEN t.h2h_result='W' AND t.median_result='L' THEN t.week END,',' ORDER BY t.week) below_median_win_weeks
FROM tw t JOIN regular_season_records r USING(league_id,roster_id)
JOIN rosters_snapshot s USING(league_id,roster_id)
JOIN avgs oa ON oa.roster_id=t.opponent_roster_id
JOIN lineup_luck ll ON ll.roster_id=t.roster_id
GROUP BY t.roster_id ORDER BY schedule_luck_wins;
