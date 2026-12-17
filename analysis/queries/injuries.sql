-- One row per fantasy team: injury exposure Weeks 1-14 from team_week_injuries (nflverse-derived).
-- Main measure est_points_lost_core = for each core player's injury-absence week while on this roster,
-- his average in weeks he played (GROSS: not net of whoever started instead). Counts are shown for contrast.
-- Injury absence includes IR (RES R01/R48) and PUP (R04) by interpretation, designated Out/Doubtful/
-- Questionable non-plays and continuing injuries. Dropped injured players stop counting for the old team.
SELECT t.roster_id,trim(s.team_name) team_name,
 round(sum(t.est_points_lost_core),2) est_points_lost_core,
 rank() OVER(ORDER BY sum(t.est_points_lost_core) DESC) core_points_lost_rank,
 round(sum(t.est_points_lost_all),2) est_points_lost_all,
 sum(t.core_starter_absences) core_starter_absences,
 sum(t.injury_absences) injury_absences,
 sum(t.injured_reserve_absences) injured_reserve_absences,
 sum(t.started_while_out) started_while_out,
 sum(t.questionable_played) questionable_played,
 sum(t.est_points_lost_core>0) weeks_with_core_loss,
 round(max(t.est_points_lost_core),2) worst_week_core_points_lost,
 (SELECT x.week FROM team_week_injuries x WHERE x.roster_id=t.roster_id ORDER BY x.est_points_lost_core DESC,x.week LIMIT 1) worst_week
FROM team_week_injuries t JOIN rosters_snapshot s USING(league_id,roster_id)
WHERE t.week BETWEEN 1 AND 14
GROUP BY t.roster_id ORDER BY est_points_lost_core DESC;
