-- Weeks where the official score differs from the sum of started players (commissioner custom_points).
-- Recomputes that week's result, league median and all-play record using the lineup-only score.
-- The data records THAT a custom score was set, not WHY.
WITH lineup AS (SELECT roster_id,week,sum(points) lineup_points FROM lineup_slots GROUP BY roster_id,week),
tw AS (
 SELECT t.*,l.lineup_points FROM team_weeks t JOIN lineup l USING(roster_id,week)
 WHERE t.is_complete=1 AND t.week BETWEEN 1 AND 14
), flagged AS (SELECT * FROM tw WHERE abs(points-lineup_points)>0.005),
alt AS (  -- every team's score that week with the overridden team's lineup-only score substituted
 SELECT f.roster_id flagged_roster,f.week,x.roster_id,CASE WHEN x.roster_id=f.roster_id THEN f.lineup_points ELSE x.points END pts
 FROM flagged f JOIN tw x ON x.week=f.week
), alt_median AS (
 SELECT flagged_roster,week,avg(pts) alt_median FROM (
  SELECT *,row_number() OVER(PARTITION BY flagged_roster,week ORDER BY pts) rn FROM alt) WHERE rn IN (6,7) GROUP BY flagged_roster,week
)
SELECT f.week,f.roster_id,trim(s.team_name) team_name,trim(o.team_name) opponent,
 round(f.points,2) official_points,round(f.lineup_points,2) lineup_points,round(f.points-f.lineup_points,2) override_points,
 round(f.opponent_points,2) opponent_points,f.h2h_result,
 CASE WHEN f.lineup_points>f.opponent_points THEN 'W' WHEN f.lineup_points<f.opponent_points THEN 'L' ELSE 'T' END h2h_result_without_override,
 round(f.league_median,2) league_median,f.median_result,round(m.alt_median,2) median_without_override,
 CASE WHEN f.lineup_points>m.alt_median THEN 'W' ELSE 'L' END median_result_without_override,
 f.all_play_wins,(SELECT count(*) FROM alt a WHERE a.flagged_roster=f.roster_id AND a.week=f.week AND a.roster_id<>f.roster_id AND a.pts<f.lineup_points) all_play_wins_without_override,
 (SELECT count(*) FROM tw x WHERE x.week=f.week AND x.points>f.points) teams_outscoring_official,
 (SELECT count(*) FROM tw x WHERE x.week=f.week AND x.roster_id<>f.roster_id AND x.points>f.lineup_points) teams_outscoring_lineup_only
FROM flagged f JOIN rosters_snapshot s USING(league_id,roster_id)
JOIN rosters_snapshot o ON o.league_id=f.league_id AND o.roster_id=f.opponent_roster_id
JOIN alt_median m ON m.flagged_roster=f.roster_id AND m.week=f.week
ORDER BY f.week;
