SELECT f.*,trim(s.team_name) team_name FROM faab_summary f JOIN rosters_snapshot s USING(league_id,roster_id)
ORDER BY completed_transactions DESC;
