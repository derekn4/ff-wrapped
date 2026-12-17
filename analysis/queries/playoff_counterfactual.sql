-- Assumption: standings sorted by win percentage, then points scored.
-- roster_id only stabilizes display if both substantive criteria tie.
WITH ranks AS (
 SELECT r.*,trim(s.team_name) team_name,
 rank() over(order by (r.wins+0.5*r.ties)*1.0/(r.wins+r.losses+r.ties) desc,round(points_for,2) desc) median_rank,
 rank() over(order by (h2h_W+0.5*h2h_T)*1.0/weeks desc,round(points_for,2) desc) h2h_rank
 FROM regular_season_records r JOIN rosters_snapshot s USING(league_id,roster_id)
)
SELECT roster_id,team_name,h2h_W,h2h_L,h2h_T,wins,losses,ties,round(points_for,2) points_for,
 median_rank,h2h_rank,median_rank<=6 qualified_with_median,h2h_rank<=6 qualified_without_median
FROM ranks ORDER BY h2h_rank,roster_id;
