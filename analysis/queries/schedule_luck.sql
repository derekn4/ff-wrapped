-- Random opponent from the other 11 teams each week; ties count as half a win.
SELECT r.roster_id, trim(s.team_name) team_name, r.h2h_W, r.h2h_L, r.h2h_T,
 round(r.points_for,2) points_for, round(r.points_against,2) points_against,
 round((r.all_play_wins+0.5*r.all_play_ties)*r.weeks/r.all_play_games,4) expected_h2h_wins,
 round(r.h2h_W+0.5*r.h2h_T-(r.all_play_wins+0.5*r.all_play_ties)*r.weeks/r.all_play_games,4) schedule_luck_wins,
 r.wins official_wins, r.losses official_losses, r.median_W
FROM regular_season_records r JOIN rosters_snapshot s USING(league_id,roster_id)
ORDER BY schedule_luck_wins DESC;
