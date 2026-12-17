#!/usr/bin/env python3
"""Fetch public Sleeper data and build normalized SQLite/CSV datasets. Stdlib only."""
import argparse, collections, csv, datetime as dt, json, pathlib, sqlite3, statistics, time, urllib.request
BASE='https://api.sleeper.app/v1/'
def fetch(path, root, offline=False):
    target=root/'raw'/f'{path}.json'
    if offline:
        return json.loads(target.read_text())
    for attempt in range(4):
        try:
            with urllib.request.urlopen(BASE+path, timeout=60) as response: data=json.load(response)
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
            target.with_suffix('.meta.json').write_text(json.dumps({'url':BASE+path,'fetched_at_utc':dt.datetime.now(dt.timezone.utc).isoformat()}))
            return data
        except Exception:
            if attempt==3: raise
            time.sleep(2**attempt)
def result(a,b): return 'W' if a>b else 'L' if a<b else 'T'
def build(league_id, base, offline=False):
    root=pathlib.Path(base)/league_id; root.mkdir(parents=True,exist_ok=True)
    get=lambda p:fetch(p,root,offline)
    league=get(f'league/{league_id}'); state=get('state/nfl')
    settings=league['settings']; end=settings['playoff_week_start']-1
    if end<1: raise ValueError('League does not define a usable playoff cutoff')
    scored=min(end,settings.get('last_scored_leg',0))
    users=get(f'league/{league_id}/users'); rosters=get(f'league/{league_id}/rosters')
    players=get('players/nfl'); drafts=get(f'league/{league_id}/drafts')
    tables=collections.defaultdict(list)
    def add(table,**row): tables[table].append(dict(league_id=league_id,season=league['season'],**row))
    add('leagues',name=league['name'],regular_season_end_week=end,last_completed_week=scored,median_game=settings.get('league_average_match',0),starting_faab=settings.get('waiver_budget'),settings_json=settings,scoring_json=league['scoring_settings'],positions_json=league['roster_positions'])
    um={u['user_id']:u for u in users}
    for u in users: add('managers',user_id=u['user_id'],username=u.get('username'),display_name=u.get('display_name'),team_name=(u.get('metadata') or {}).get('team_name'))
    for r in rosters:
        u=um.get(r.get('owner_id'),{}); s=r.get('settings',{})
        add('rosters_snapshot',roster_id=r['roster_id'],owner_id=r.get('owner_id'),team_name=(u.get('metadata') or {}).get('team_name') or u.get('display_name'),co_owners_json=r.get('co_owners'),**s)
        for p in r.get('players') or []: add('roster_players_snapshot',roster_id=r['roster_id'],player_id=p,is_starter=p in (r.get('starters') or []),is_reserve=p in (r.get('reserve') or []),is_taxi=p in (r.get('taxi') or []))
    totals={r['roster_id']:collections.Counter() for r in rosters}
    for week in range(1,end+1):
        matches=get(f'league/{league_id}/matchups/{week}'); groups=collections.defaultdict(list)
        for m in matches: groups[m.get('matchup_id')].append(m)
        score=lambda m: m['custom_points'] if m.get('custom_points') is not None else m['points']
        median=statistics.median([score(m) for m in matches]) if matches else None
        for m in matches:
            rid=m['roster_id']; pts=score(m); opponents=[x for x in groups[m.get('matchup_id')] if x['roster_id']!=rid] if m.get('matchup_id') is not None else []
            opp=opponents[0] if len(opponents)==1 else None
            complete=week<=scored; h2h=result(pts,score(opp)) if complete and opp else None
            med=result(pts,median) if complete and settings.get('league_average_match') else None
            allwins=sum(pts>score(x) for x in matches if x['roster_id']!=rid) if complete else None
            allties=sum(pts==score(x) for x in matches if x['roster_id']!=rid) if complete else None
            add('team_weeks',week=week,roster_id=rid,matchup_id=m.get('matchup_id'),is_complete=complete,points=pts,reported_points=m['points'],custom_points=m.get('custom_points'),opponent_roster_id=opp['roster_id'] if opp else None,opponent_points=score(opp) if opp else None,h2h_result=h2h,league_median=median,median_result=med,all_play_wins=allwins,all_play_ties=allties,margin=round(pts-score(opp),4) if opp else None)
            if complete:
                t=totals[rid];t['points_for']+=pts;t['weeks']+=1
                if opp:t['points_against']+=score(opp)
                for kind,res in [('h2h',h2h),('median',med)]:
                    if res:t[kind+'_'+res]+=1
                t['all_play_wins']+=allwins;t['all_play_ties']+=allties;t['all_play_games']+=len(matches)-1
            starters=m.get('starters') or []; pp=m.get('players_points') or {}
            for p in m.get('players') or []:
                add('player_weeks',week=week,roster_id=rid,player_id=p,is_starter=p in starters,points=pp.get(p),is_complete=complete)
            for i,p in enumerate(starters):
                add('lineup_slots',week=week,roster_id=rid,slot_index=i,slot=league['roster_positions'][i],player_id=p,points=(m.get('starters_points') or [None]*len(starters))[i])
    # Include week 0 for offseason moves; retain post-cutoff data with explicit scope flag.
    seen={}
    for week in range(0,19):
        for tx in get(f'league/{league_id}/transactions/{week}'):
            tid=tx['transaction_id']
            if tid in seen: continue
            seen[tid]=tx; leg=tx.get('leg',week); scope=0<=leg<=end
            add('transactions',transaction_id=tid,type=tx['type'],status=tx['status'],week=leg,created_ms=tx.get('created'),status_updated_ms=tx.get('status_updated'),creator=tx.get('creator'),is_pre_playoffs=scope,faab_bid=(tx.get('settings') or {}).get('waiver_bid'),metadata_json=tx.get('metadata'))
            for rid in tx.get('roster_ids') or []: add('transaction_rosters',transaction_id=tid,roster_id=rid)
            for action in ['adds','drops']:
                for p,rid in (tx.get(action) or {}).items(): add('transaction_players',transaction_id=tid,roster_id=rid,player_id=p,action=action)
            for n,x in enumerate(tx.get('draft_picks') or []): add('transaction_draft_picks',transaction_id=tid,item_index=n,pick_season=str(x.get('season')),round=x.get('round'),original_roster_id=x.get('roster_id'),previous_owner_id=x.get('previous_owner_id'),new_owner_id=x.get('owner_id'))
            for n,x in enumerate(tx.get('waiver_budget') or []): add('faab_transfers',transaction_id=tid,item_index=n,sender_roster_id=x.get('sender'),receiver_roster_id=x.get('receiver'),amount=x.get('amount'),is_pre_playoffs=scope,status=tx['status'])
    for r in rosters:
        rid=r['roster_id']; t=totals[rid]
        for kind in ['h2h','median']:
            for outcome in ['W','L','T']: t.setdefault(kind+'_'+outcome,0)
        add('regular_season_records',roster_id=rid,**dict(t),wins=t['h2h_W']+t['median_W'],losses=t['h2h_L']+t['median_L'],ties=t['h2h_T']+t['median_T'])
        txs=[x for x in seen.values() if rid in (x.get('roster_ids') or []) and x['status']=='complete' and 0<=x.get('leg',0)<=end]
        spent=sum((x.get('settings') or {}).get('waiver_bid',0) or 0 for x in txs if x['type']=='waiver')
        transfers=[x for x in tables['faab_transfers'] if x['is_pre_playoffs'] and x['status']=='complete']
        received=sum(x['amount'] for x in transfers if x['receiver_roster_id']==rid); sent=sum(x['amount'] for x in transfers if x['sender_roster_id']==rid)
        add('faab_summary',roster_id=rid,starting_budget=settings.get('waiver_budget',0),successful_bid_spend=spent,received=received,sent=sent,inferred_remaining=settings.get('waiver_budget',0)+received-sent-spent,snapshot_budget_used=r.get('settings',{}).get('waiver_budget_used'),completed_transactions=len(txs),waiver_transactions=sum(x['type']=='waiver' for x in txs),trade_transactions=sum(x['type']=='trade' for x in txs),free_agent_transactions=sum(x['type']=='free_agent' for x in txs))
    for d in drafts:
        did=d['draft_id']; detail=get(f'draft/{did}');add('drafts',draft_id=did,details_json=detail)
        for pick in get(f'draft/{did}/picks'):add('draft_picks',**dict(pick,draft_id=did))
        for i,p in enumerate(get(f'draft/{did}/traded_picks') or []):add('draft_traded_picks',draft_id=did,item_index=i,details_json=p)
    for endpoint in ['traded_picks','winners_bracket','losers_bracket']:
        for i,x in enumerate(get(f'league/{league_id}/{endpoint}') or []):add(endpoint,item_index=i,details_json=x)
    referenced={str(row['player_id']) for rows in tables.values() for row in rows if row.get('player_id')}
    for p in sorted(referenced):
        info=players.get(p,{})
        add('players',player_id=p,full_name=info.get('full_name') or ' '.join(filter(None,[info.get('first_name'),info.get('last_name')])) or p,position=info.get('position'),team=info.get('team'),status=info.get('status'),fantasy_positions_json=info.get('fantasy_positions'))
    out=root/'tables';out.mkdir(exist_ok=True)
    db=root/'fantasy.sqlite';db.unlink(missing_ok=True); conn=sqlite3.connect(db)
    schema={}
    for name,rows in tables.items():
        if not rows: continue
        keys=list(dict.fromkeys(k for row in rows for k in row));schema[name]={'rows':len(rows),'columns':keys}
        def value(v):return json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else int(v) if isinstance(v,bool) else v
        types=[]
        for k in keys:
            vals=[r[k] for r in rows if r.get(k) is not None];types.append('INTEGER' if vals and all(isinstance(v,(bool,int)) for v in vals) else 'REAL' if vals and all(isinstance(v,(int,float)) for v in vals) else 'TEXT')
        conn.execute('CREATE TABLE "'+name+'" ('+','.join('"'+k+'" '+typ for k,typ in zip(keys,types))+')')
        values=[[value(r.get(k)) for k in keys] for r in rows]
        conn.executemany('INSERT INTO "'+name+'" VALUES ('+','.join('?' for _ in keys)+')',values)
        with (out/(name+'.csv')).open('w',newline='') as f:
            writer=csv.writer(f);writer.writerow(keys);writer.writerows(values)
    conn.commit();conn.close()
    issues=[]
    for f in tables['faab_summary']:
        f_diff=f['successful_bid_spend']+f['sent']-f['received']-(f['snapshot_budget_used'] or 0)
        if f_diff: issues.append(f"Roster {f['roster_id']} FAAB net-use discrepancy: {f_diff}")
    for r in rosters:
        t=totals[r['roster_id']];s=r['settings']
        for key,calc in [('wins',t['h2h_W']+t['median_W']),('losses',t['h2h_L']+t['median_L']),('ties',t['h2h_T']+t['median_T'])]:
            if settings.get('last_scored_leg')==scored and s.get(key)!=calc:issues.append(f"Roster {r['roster_id']} {key}: derived {calc}, snapshot {s.get(key)}")
    manifest={'league_id':league_id,'name':league['name'],'season':league['season'],'built_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'offline_rebuild':offline,'regular_season_end_week':end,'last_completed_week':scored,'transaction_weeks_fetched':[0,18],'tables':schema,'validation_issues':issues}
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest,indent=2))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--league-id',default='1389330685424074752');parser.add_argument('--output',default='data');parser.add_argument('--offline',action='store_true');args=parser.parse_args();build(args.league_id,args.output,args.offline)
