-- Completed adds only. Every subsequent add/drop for that roster-player ends attribution.
-- Conservative: count only weeks strictly after add leg and strictly before next event leg.
-- Inclusive sensitivity: acquisition leg included, removal leg excluded; NOT kickoff-verified.
WITH events AS (
 SELECT t.transaction_id,t.type,t.week,t.faab_bid,t.status_updated_ms,t.created_ms,
 p.roster_id,p.player_id,p.action,
 lead(t.week) over(partition by p.roster_id,p.player_id order by coalesce(t.status_updated_ms,t.created_ms),t.transaction_id,p.action) next_event_week
 FROM transactions t JOIN transaction_players p USING(league_id,transaction_id)
 WHERE t.status='complete' AND t.is_pre_playoffs=1
), adds AS (
 SELECT * FROM events WHERE action='adds' AND type IN ('waiver','free_agent')
)
SELECT a.transaction_id,a.roster_id,trim(s.team_name) team_name,a.player_id,p.full_name,
 CASE WHEN p.position='DB' THEN 'WR' ELSE p.position END position,a.type,
 a.week acquisition_week,a.next_event_week,a.faab_bid,
 (SELECT count(*) FROM transaction_players x WHERE x.transaction_id=a.transaction_id AND x.action='adds') players_in_transaction,
 round(coalesce(sum(CASE WHEN w.week>a.week THEN w.points ELSE 0 END),0),2) conservative_starter_points,
 count(CASE WHEN w.week>a.week THEN 1 END) conservative_starts,
 round(coalesce(sum(w.points),0),2) inclusive_starter_points,
 count(w.week) inclusive_starts
FROM adds a JOIN rosters_snapshot s USING(roster_id) LEFT JOIN players p USING(player_id)
LEFT JOIN player_weeks w ON w.roster_id=a.roster_id AND w.player_id=a.player_id AND w.is_starter=1 AND w.is_complete=1
 AND w.week>=a.week AND w.week<coalesce(a.next_event_week,15) AND w.week BETWEEN 1 AND 14
GROUP BY a.transaction_id,a.roster_id,a.player_id
ORDER BY conservative_starter_points DESC;
