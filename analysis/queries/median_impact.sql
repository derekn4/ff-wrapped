-- Per team: how the weekly league-median game moved the playoff race (6 playoff teams,
-- standings = win pct then points for; same rule as playoff_counterfactual.sql).
-- "Rescues" are H2H losses where the median game still produced a win; "taxes" are H2H wins
-- paired with a median loss. Closest misses show the single weeks that could have flipped a seed.
WITH tw AS (SELECT * FROM team_weeks WHERE is_complete=1 AND week BETWEEN 1 AND 14),
st AS (
 SELECT r.roster_id,trim(s.team_name) team_name,r.h2h_W,r.h2h_L,r.median_W,r.median_L,r.wins,r.losses,round(r.points_for,2) points_for,
  rank() OVER(ORDER BY (r.wins+0.5*r.ties)*1.0/(r.wins+r.losses+r.ties) DESC,round(r.points_for,2) DESC) median_rank,
  rank() OVER(ORDER BY (r.h2h_W+0.5*r.h2h_T)*1.0/r.weeks DESC,round(r.points_for,2) DESC) h2h_rank
 FROM regular_season_records r JOIN rosters_snapshot s USING(league_id,roster_id)
), cut AS (
 SELECT (SELECT wins FROM st WHERE median_rank=6) sixth_official_wins,(SELECT points_for FROM st WHERE median_rank=6) sixth_official_pf,
        (SELECT h2h_W FROM st WHERE h2h_rank=6) sixth_h2h_wins,(SELECT points_for FROM st WHERE h2h_rank=6) sixth_h2h_pf
), closest_h2h_loss AS (
 SELECT roster_id,week,round(-margin,2) loss_margin,row_number() OVER(PARTITION BY roster_id ORDER BY -margin,week) rn FROM tw WHERE h2h_result='L'
), closest_median_miss AS (
 SELECT roster_id,week,round(league_median-points,2) miss,row_number() OVER(PARTITION BY roster_id ORDER BY league_median-points,week) rn FROM tw WHERE median_result='L'
)
SELECT st.*,st.median_rank<=6 qualified_with_median,st.h2h_rank<=6 qualified_without_median,
 (SELECT count(*) FROM tw WHERE tw.roster_id=st.roster_id AND h2h_result='L' AND median_result='W') median_rescues,
 (SELECT count(*) FROM tw WHERE tw.roster_id=st.roster_id AND h2h_result='W' AND median_result='L') median_taxes,
 (SELECT group_concat(week,',') FROM (SELECT week FROM tw WHERE tw.roster_id=st.roster_id AND h2h_result='L' AND median_result='W' ORDER BY week)) rescue_weeks,
 (SELECT group_concat(week,',') FROM (SELECT week FROM tw WHERE tw.roster_id=st.roster_id AND h2h_result='W' AND median_result='L' ORDER BY week)) tax_weeks,
 cut.sixth_official_wins-st.wins official_wins_behind_6th,cut.sixth_h2h_wins-st.h2h_W h2h_wins_behind_6th,
 hl.week closest_h2h_loss_week,hl.loss_margin closest_h2h_loss_margin,
 mm.week closest_median_miss_week,mm.miss closest_median_miss
FROM st CROSS JOIN cut
LEFT JOIN closest_h2h_loss hl ON hl.roster_id=st.roster_id AND hl.rn=1
LEFT JOIN closest_median_miss mm ON mm.roster_id=st.roster_id AND mm.rn=1
ORDER BY st.median_rank;
