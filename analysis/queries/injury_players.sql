-- One row per roster-player with injury-absence weeks while rostered: who drove each team's injury total.
-- est_points_lost = player_value_ppg per injury-absence week (gross); core flag per the injury dataset.
-- weeks_started_while_out = weeks the manager started him although he did not play due to injury.
SELECT a.roster_id,trim(s.team_name) team_name,a.player_id,a.full_name,a.position,
 count(*) injury_weeks,min(a.week) first_week,max(a.week) last_week,
 group_concat(a.week,',' ORDER BY a.week) weeks,
 group_concat(DISTINCT a.availability) availability_types,
 max(a.is_core_for_roster) is_core,round(max(a.player_value_ppg),2) player_value_ppg,
 round(sum(CASE WHEN a.is_core_for_roster=1 THEN a.est_points_lost ELSE 0 END),2) est_points_lost_core,
 round(sum(coalesce(a.est_points_lost,0)),2) est_points_lost_all,
 sum(a.is_starter=1) weeks_started_while_out,
 (SELECT count(*) FROM player_week_availability h WHERE h.player_id=a.player_id AND h.roster_id=a.roster_id AND h.played=1) healthy_weeks_on_roster,
 max(a.report_primary_injury) primary_injury
FROM player_week_availability a JOIN rosters_snapshot s USING(league_id,roster_id)
WHERE a.injury_absence=1 AND a.roster_id IS NOT NULL AND a.week BETWEEN 1 AND 14
GROUP BY a.roster_id,a.player_id ORDER BY est_points_lost_core DESC,injury_weeks DESC;
