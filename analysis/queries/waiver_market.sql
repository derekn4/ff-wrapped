-- One row per completed pre-playoff waiver claim, with the competing claims Sleeper reported as
-- failed because "This player was claimed by another owner." in the same waiver run
-- (same player, same status_updated_ms). Losing bids are only as complete as the API history:
-- claims withdrawn before processing never appear. overbid_vs_next = winning bid minus the
-- highest losing bid (0 when won on waiver priority at an equal bid); NULL when uncontested.
WITH wins AS (
 SELECT t.transaction_id,t.week,t.status_updated_ms,t.faab_bid,p.roster_id,p.player_id
 FROM transactions t JOIN transaction_players p USING(league_id,transaction_id)
 WHERE t.type='waiver' AND t.status='complete' AND t.is_pre_playoffs=1 AND p.action='adds'
), losses AS (
 SELECT t.transaction_id,t.status_updated_ms,t.faab_bid,p.roster_id,p.player_id
 FROM transactions t JOIN transaction_players p USING(league_id,transaction_id)
 WHERE t.type='waiver' AND t.status='failed' AND t.is_pre_playoffs=1 AND p.action='adds'
  AND json_extract(t.metadata_json,'$.notes') LIKE '%claimed by another owner%'
)
SELECT w.transaction_id,w.week,w.roster_id,trim(s.team_name) team_name,w.player_id,pl.full_name,
 CASE WHEN pl.position='DB' THEN 'WR' ELSE pl.position END position,w.faab_bid,
 count(l.transaction_id) losing_claims,max(l.faab_bid) max_losing_bid,
 CASE WHEN count(l.transaction_id)>0 THEN w.faab_bid-max(l.faab_bid) END overbid_vs_next,
 group_concat(trim(ls.team_name)||' $'||l.faab_bid,'; ' ORDER BY l.faab_bid DESC,ls.team_name) losing_bids
FROM wins w JOIN rosters_snapshot s USING(roster_id) LEFT JOIN players pl USING(player_id)
LEFT JOIN losses l ON l.player_id=w.player_id AND l.status_updated_ms=w.status_updated_ms
LEFT JOIN rosters_snapshot ls ON ls.roster_id=l.roster_id
GROUP BY w.transaction_id,w.roster_id,w.player_id
ORDER BY losing_claims DESC,w.faab_bid DESC;
