-- One row per losing waiver bid: failed claims Sleeper labels "claimed by another owner",
-- matched to the winning claim in the same waiver run (same player, same status_updated_ms).
-- Claims that failed for roster-size reasons are excluded. Only bids the API retained are visible.
SELECT l.transaction_id,l.week,lp.roster_id,trim(s.team_name) team_name,lp.player_id,pl.full_name,l.faab_bid,
 wp.roster_id winner_roster_id,trim(ws.team_name) winner_team_name,w.faab_bid winning_bid
FROM transactions l JOIN transaction_players lp ON lp.league_id=l.league_id AND lp.transaction_id=l.transaction_id AND lp.action='adds'
JOIN transaction_players wp ON wp.player_id=lp.player_id AND wp.action='adds'
JOIN transactions w ON w.transaction_id=wp.transaction_id AND w.type='waiver' AND w.status='complete' AND w.status_updated_ms=l.status_updated_ms
JOIN rosters_snapshot s ON s.roster_id=lp.roster_id JOIN rosters_snapshot ws ON ws.roster_id=wp.roster_id
LEFT JOIN players pl ON pl.player_id=lp.player_id
WHERE l.type='waiver' AND l.status='failed' AND l.is_pre_playoffs=1
 AND json_extract(l.metadata_json,'$.notes') LIKE '%claimed by another owner%'
ORDER BY l.faab_bid DESC,l.week;
