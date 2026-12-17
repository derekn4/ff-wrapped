-- One row per completed pre-playoff trade side. Acquired players' starter points for the
-- receiving team count from the week AFTER the trade leg until their next add/drop event for that
-- roster (same conservative boundary as acquisitions.sql), through Week 14. Bench points ignored;
-- FAAB sweeteners listed separately. Rest-of-season only: not playoff value, not counterfactual.
WITH events AS (
 SELECT t.transaction_id,t.type,t.week,p.roster_id,p.player_id,p.action,
  lead(t.week) OVER(PARTITION BY p.roster_id,p.player_id ORDER BY coalesce(t.status_updated_ms,t.created_ms),t.transaction_id,p.action) next_event_week
 FROM transactions t JOIN transaction_players p USING(league_id,transaction_id)
 WHERE t.status='complete' AND t.is_pre_playoffs=1
), got AS (
 SELECT e.*,
  (SELECT coalesce(sum(w.points),0) FROM player_weeks w WHERE w.roster_id=e.roster_id AND w.player_id=e.player_id AND w.is_starter=1
    AND w.is_complete=1 AND w.week>e.week AND w.week<coalesce(e.next_event_week,15)) starter_points,
  (SELECT count(*) FROM player_weeks w WHERE w.roster_id=e.roster_id AND w.player_id=e.player_id AND w.is_starter=1
    AND w.is_complete=1 AND w.week>e.week AND w.week<coalesce(e.next_event_week,15)) starts
 FROM events e WHERE e.type='trade' AND e.action='adds'
), sides AS (
 SELECT t.transaction_id,t.week,r.roster_id FROM transactions t JOIN transaction_rosters r USING(league_id,transaction_id)
 WHERE t.type='trade' AND t.status='complete' AND t.is_pre_playoffs=1
)
SELECT sd.transaction_id,sd.week,sd.roster_id,trim(s.team_name) team_name,
 (SELECT group_concat(pl.full_name,' + ') FROM got g JOIN players pl USING(player_id) WHERE g.transaction_id=sd.transaction_id AND g.roster_id=sd.roster_id) received,
 (SELECT group_concat(pl.full_name,' + ') FROM transaction_players x JOIN players pl USING(player_id) WHERE x.transaction_id=sd.transaction_id AND x.roster_id=sd.roster_id AND x.action='drops') sent,
 (SELECT coalesce(sum(amount),0) FROM faab_transfers f WHERE f.transaction_id=sd.transaction_id AND f.receiver_roster_id=sd.roster_id) faab_received,
 (SELECT coalesce(sum(amount),0) FROM faab_transfers f WHERE f.transaction_id=sd.transaction_id AND f.sender_roster_id=sd.roster_id) faab_sent,
 round((SELECT coalesce(sum(starter_points),0) FROM got g WHERE g.transaction_id=sd.transaction_id AND g.roster_id=sd.roster_id),2) received_starter_points,
 (SELECT coalesce(sum(starts),0) FROM got g WHERE g.transaction_id=sd.transaction_id AND g.roster_id=sd.roster_id) received_starts,
 round((SELECT coalesce(sum(starter_points),0) FROM got g WHERE g.transaction_id=sd.transaction_id AND g.roster_id<>sd.roster_id),2) sent_starter_points_for_partner,
 round((SELECT coalesce(sum(starter_points),0) FROM got g WHERE g.transaction_id=sd.transaction_id AND g.roster_id=sd.roster_id)
      -(SELECT coalesce(sum(starter_points),0) FROM got g WHERE g.transaction_id=sd.transaction_id AND g.roster_id<>sd.roster_id),2) net_starter_points
FROM sides sd JOIN rosters_snapshot s USING(roster_id)
ORDER BY sd.week,sd.transaction_id,net_starter_points DESC;
