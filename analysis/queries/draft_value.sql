-- One row per draft pick. Starter points for the DRAFTING roster only while it still held the
-- player from the draft: weeks before the first completed pre-playoff add/drop/trade event for that
-- roster-player (that event's week is excluded, conservatively). Reacquired players do not count.
-- value_vs_round_avg compares with the mean of all picks in the same round: a descriptive
-- yardstick, not a projection-based expected value.
WITH first_event AS (
 SELECT p.roster_id,p.player_id,min(t.week) first_event_week
 FROM transactions t JOIN transaction_players p USING(league_id,transaction_id)
 WHERE t.status='complete' AND t.is_pre_playoffs=1 GROUP BY p.roster_id,p.player_id
), picks AS (
 SELECT d.pick_no,d.round,d.draft_slot,d.roster_id,d.player_id,pl.full_name,pl.position,f.first_event_week,
  (SELECT coalesce(sum(w.points),0) FROM player_weeks w WHERE w.roster_id=d.roster_id AND w.player_id=d.player_id AND w.is_starter=1
    AND w.is_complete=1 AND w.week BETWEEN 1 AND 14 AND w.week<coalesce(f.first_event_week,15)) starter_points,
  (SELECT count(*) FROM player_weeks w WHERE w.roster_id=d.roster_id AND w.player_id=d.player_id AND w.is_starter=1
    AND w.is_complete=1 AND w.week BETWEEN 1 AND 14 AND w.week<coalesce(f.first_event_week,15)) starts
 FROM draft_picks d LEFT JOIN players pl USING(league_id,player_id)
 LEFT JOIN first_event f ON f.roster_id=d.roster_id AND f.player_id=d.player_id
)
SELECT p.pick_no,p.round,p.roster_id,trim(s.team_name) team_name,p.player_id,p.full_name,p.position,p.first_event_week,
 p.starts,round(p.starter_points,2) starter_points,
 round(avg(p.starter_points) OVER(PARTITION BY p.round),2) round_avg_points,
 round(p.starter_points-avg(p.starter_points) OVER(PARTITION BY p.round),2) value_vs_round_avg
FROM picks p JOIN rosters_snapshot s USING(roster_id)
ORDER BY value_vs_round_avg DESC,p.pick_no;
