#!/usr/bin/env python3
"""Build a week-by-week 2026 injury timeline for the league. Stdlib only (Python 3.9+).

Sources (public nflverse GitHub releases, CC-BY 4.0 data):
  injuries        -> official NFL injury reports (game status + practice participation) per week
  weekly_rosters  -> NFL roster status per player per week (ACT/RES/INA..., IR codes), sleeper_id/gsis_id/pfr_id
  snap_counts     -> PFR snap counts per player per game (the "did he play" signal)
  schedules       -> games per week (bye detection)

Downloads are saved under data/<league>/raw/injuries/ with a .meta.json sidecar (url, fetched_at_utc,
sha256, bytes). --offline rebuilds from those files and verifies their sha256. The files are parsed as CSV
data only. Output: CSVs in tables/, the same tables added to fantasy.sqlite (so scripts/build_duckdb.py
imports them into DuckDB unchanged), and an "injuries" section plus table entries in manifest.json.
Run after scripts/collect.py (which rewrites fantasy.sqlite and manifest.json), then build_duckdb.py.
"""
import argparse, collections, csv, datetime as dt, gzip, hashlib, io, json, pathlib, re, sqlite3, statistics, time, unicodedata, urllib.request

REL = 'https://github.com/nflverse/nflverse-data/releases/download/'
SOURCES = {  # key -> (url template, local file name template)
    'injuries': (REL + 'injuries/injuries_{season}.csv.gz', 'injuries_{season}.csv.gz'),
    'weekly_rosters': (REL + 'weekly_rosters/roster_weekly_{season}.csv.gz', 'roster_weekly_{season}.csv.gz'),
    'snap_counts': (REL + 'snap_counts/snap_counts_{season}.csv.gz', 'snap_counts_{season}.csv.gz'),
    'schedules': (REL + 'schedules/games.csv.gz', 'games.csv.gz'),
}
# NFL roster status_description_abbr codes treated as injury-related reserve lists. R01 = Reserve/Injured,
# R48 = Reserve/Injured (designated for return), R04 = Reserve/PUP. Other RES codes (e.g. R05, R27, R33, R40)
# are not documented by nflverse; they count only as a *continuing* injury (see classify()).
IR_CODES = {'R01', 'R48'}
PUP_CODES = {'R04'}
DESIGNATIONS = {'Out', 'Doubtful', 'Questionable'}
SOURCE_TAG = 'nflverse-data'


def meta_path(path):
    return path.with_name(path.name.split('.')[0] + '.meta.json')


def fetch(url, path, offline):
    if offline:
        meta = json.loads(meta_path(path).read_text())
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != meta['sha256']:
            raise ValueError('sha256 mismatch for ' + str(path))
        return data, meta
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'fantasy-data-export/1.0'})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    gzip.decompress(data)  # must be a valid gzip stream before it is saved
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    meta = {'url': url, 'fetched_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
            'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
    meta_path(path).write_text(json.dumps(meta) + '\n')
    return data, meta


def read_csv(data):
    return list(csv.DictReader(io.StringIO(gzip.decompress(data).decode('utf-8'))))


def norm_name(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', s)
    return re.sub(r'[^a-z]', '', s)


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def build(league_id, base, offline):
    root = pathlib.Path(base).resolve() / league_id
    rawdir = root / 'raw' / 'injuries'
    db = root / 'fantasy.sqlite'
    src = sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)
    src.row_factory = sqlite3.Row
    league = dict(src.execute('select * from leagues').fetchone())
    season, end = league['season'], league['regular_season_end_week']
    weeks = list(range(1, end + 1))
    players = {r['player_id']: dict(r) for r in src.execute('select * from players')}
    pweeks = [dict(r) for r in src.execute('select * from player_weeks')]
    rosters = sorted({r['roster_id'] for r in src.execute('select roster_id from team_weeks')})
    slots = [dict(r) for r in src.execute('select * from lineup_slots')]
    src.close()
    sleeper_raw = json.loads((root / 'raw' / 'players' / 'nfl.json').read_text())

    raw, metas = {}, {}
    for key, (url, name) in SOURCES.items():
        data, meta = fetch(url.format(season=season), rawdir / name.format(season=season), offline)
        raw[key] = read_csv(data)
        metas[key] = dict(meta, file=str((rawdir / name.format(season=season)).relative_to(root)))

    inj = [r for r in raw['injuries'] if r['season'] == season and r['game_type'] == 'REG' and int(r['week']) in weeks]
    wr = [r for r in raw['weekly_rosters'] if r['season'] == season and r['game_type'] == 'REG' and int(r['week']) in weeks]
    snaps = [r for r in raw['snap_counts'] if r['season'] == season and r['game_type'] == 'REG' and int(r['week']) in weeks]
    games = [r for r in raw['schedules'] if r['season'] == season and r['game_type'] == 'REG' and int(r['week']) in weeks]

    # ---- schedules: team -> week -> game
    team_game = {}
    for g in games:
        for t in (g['home_team'], g['away_team']):
            team_game[(t, int(g['week']))] = g
    teams = sorted({t for t, _ in team_game})
    # ---- weekly roster (one row per gsis/week; the source has a rare duplicate -> keep first)
    roster_wk, sleeper_to_gsis, gsis_info, dup = {}, collections.defaultdict(set), {}, 0
    for r in wr:
        k = (r['gsis_id'], int(r['week']))
        if k in roster_wk:
            dup += 1
            continue
        roster_wk[k] = r
        gsis_info.setdefault(r['gsis_id'], r)
        if r['sleeper_id']:
            sleeper_to_gsis[r['sleeper_id']].add(r['gsis_id'])
    pfr_to_gsis = {r['pfr_id']: r['gsis_id'] for r in wr if r['pfr_id']}
    # Teams on bye have no weekly roster rows that week: carry the team forward (else back) to detect byes.
    team_by_week = collections.defaultdict(dict)
    for (g, w), r in roster_wk.items():
        team_by_week[g][w] = r['team']

    def infer_team(g, w):
        known = team_by_week.get(g, {})
        prior = [x for x in known if x < w]
        later = [x for x in known if x > w]
        return known[max(prior)] if prior else known[min(later)] if later else None
    inj_wk = {(r['gsis_id'], int(r['week'])): r for r in inj}
    snap_wk, snap_unmapped = {}, set()
    for r in snaps:
        g = pfr_to_gsis.get(r['pfr_player_id'])
        if not g:
            snap_unmapped.add(r['pfr_player_id'])
            continue
        tot = sum(num(r[c]) or 0 for c in ('offense_snaps', 'defense_snaps', 'st_snaps'))
        prev = snap_wk.get((g, int(r['week'])))
        if prev is None or tot > prev['total']:
            snap_wk[(g, int(r['week']))] = {'total': tot, 'offense_snaps': num(r['offense_snaps']), 'offense_pct': num(r['offense_pct']),
                                            'st_snaps': num(r['st_snaps']), 'team': r['team'], 'game_id': r['game_id']}
    snap_games = {r['game_id'] for r in snaps}
    missing_snap_games = sorted(g['game_id'] for g in games if g['game_id'] not in snap_games)

    # ---- ID mapping: Sleeper player_id -> gsis_id
    name_idx = collections.defaultdict(set)
    for g, r in gsis_info.items():
        name_idx[(norm_name(r['full_name']), r['position'])].add(g)
    gsis_to_sleeper = {}
    for sid, gs in sleeper_to_gsis.items():
        for g in gs:
            gsis_to_sleeper.setdefault(g, sid)
    for sid, info in sleeper_raw.items():  # Sleeper's own gsis_id for players nflverse could not tie to a sleeper_id
        g = (info.get('gsis_id') or '').strip()
        if g:
            gsis_to_sleeper.setdefault(g, sid)
    idmap, method = {}, collections.Counter()
    for pid, p in players.items():
        if p['position'] == 'DEF':
            continue
        cand = sleeper_to_gsis.get(pid, set())
        sg = (sleeper_raw.get(pid, {}).get('gsis_id') or '').strip()
        if len(cand) == 1:
            idmap[pid], m = next(iter(cand)), 'nflverse_sleeper_id'
        elif sg:
            idmap[pid], m = sg, 'sleeper_gsis_id'
        else:
            hits = name_idx.get((norm_name(p['full_name']), p['position']), set())
            if len(hits) == 1:
                idmap[pid], m = next(iter(hits)), 'name_position'
            else:
                m = 'unmatched'
        method[m] += 1
    for pid, g in idmap.items():
        gsis_to_sleeper[g] = pid  # league mapping wins
    tables = collections.defaultdict(list)

    def add(t, **row):
        tables[t].append(dict(league_id=league_id, season=season, **row))

    # ---- injury_reports: every official report row for the season (all NFL players)
    for r in sorted(inj, key=lambda r: (int(r['week']), r['team'], r['full_name'])):
        sid = gsis_to_sleeper.get(r['gsis_id'])
        add('injury_reports', week=int(r['week']), player_id=sid, gsis_id=r['gsis_id'], is_league_player=sid in players,
            full_name=r['full_name'], position=r['position'], nfl_team=r['team'],
            report_status=r['report_status'] or None, report_primary_injury=r['report_primary_injury'] or None,
            report_secondary_injury=r['report_secondary_injury'] or None, practice_status=r['practice_status'] or None,
            practice_primary_injury=r['practice_primary_injury'] or None,
            practice_secondary_injury=r['practice_secondary_injury'] or None, source=SOURCE_TAG + ':injuries')

    # ---- player_week_availability: every non-DEF league player x week
    held = {(r['player_id'], r['week']): r for r in pweeks}
    avail = {}
    for pid in sorted(players, key=lambda x: (players[x]['full_name'], x)):
        p = players[pid]
        if p['position'] == 'DEF':
            continue
        g = idmap.get(pid)
        prev_injured = False
        last_injury = None
        for w in weeks:
            rw = roster_wk.get((g, w)) if g else None
            ir = inj_wk.get((g, w)) if g else None
            sn = snap_wk.get((g, w)) if g else None
            team = (rw or {}).get('team') or (ir or {}).get('team') or (sn or {}).get('team') or (infer_team(g, w) if g else None)
            if team == 'LAR':
                team = 'LA'
            game = team_game.get((team, w)) if team else None
            pw = held.get((pid, w))
            status, code = (rw or {}).get('status'), (rw or {}).get('status_description_abbr')
            rs = (ir or {}).get('report_status') or None
            if g is None:
                played = None
            elif sn is not None:
                played = sn['total'] > 0
            elif game is not None and game['game_id'] in snap_games:
                played = False
            else:
                played = None
            on_nfl_roster = rw is not None and status in ('ACT', 'RES', 'INA', 'EXE')
            if not team:
                reason = 'no_nfl_team'
            elif game is None:
                reason = 'bye'
            elif played:
                reason = 'played'
            elif played is None:
                reason = 'unknown'
            elif status == 'RES' and code in IR_CODES:
                reason = 'injured_reserve'
            elif status == 'RES' and code in PUP_CODES:
                reason = 'pup'
            elif rs in DESIGNATIONS:
                reason = 'designated_' + rs.lower()
            elif prev_injured and status in ('ACT', 'INA', 'RES'):
                reason = 'continuing_injury'
            elif status in ('CUT', 'DEV', 'RET', 'TRD', 'TRC', 'TRT') or rw is None:
                reason = 'not_on_active_roster'
            elif status == 'EXE':
                reason = 'exempt'
            elif status == 'RES':
                reason = 'reserve_other'
            else:
                reason = 'did_not_play_other'
            injury_absence = reason in ('injured_reserve', 'pup', 'designated_out', 'designated_doubtful',
                                        'designated_questionable', 'continuing_injury')
            if injury_absence:
                if rs in DESIGNATIONS and ir.get('report_primary_injury'):
                    last_injury = ir['report_primary_injury']
                prev_injured = True
            elif reason == 'played':
                prev_injured, last_injury = False, None
            # bye / unknown weeks keep the running state
            pts = pw['points'] if pw else None
            zero_nonbye = None
            if pw is not None:
                zero_nonbye = (pts == 0) and game is not None
            row = dict(week=w, player_id=pid, full_name=p['full_name'], position=p['position'], gsis_id=g,
                       nfl_team=team, nfl_game_id=game['game_id'] if game else None, nfl_bye=bool(team) and game is None,
                       nfl_roster_status=status, nfl_roster_status_code=code,
                       report_status=rs, practice_status=(ir or {}).get('practice_status') or None,
                       report_primary_injury=(ir or {}).get('report_primary_injury') or (ir or {}).get('practice_primary_injury') or (last_injury if injury_absence else None) or None,
                       played=played, offense_snaps=(sn or {}).get('offense_snaps'), offense_pct=(sn or {}).get('offense_pct'),
                       st_snaps=(sn or {}).get('st_snaps'), availability=reason, injury_absence=injury_absence,
                       roster_id=pw['roster_id'] if pw else None, is_starter=bool(pw['is_starter']) if pw else None,
                       fantasy_points=pts, league_zero_points_nonbye=zero_nonbye)
            avail[(pid, w)] = row

    # ---- player value: mean fantasy points in weeks played (any fantasy roster)
    played_pts = collections.defaultdict(list)
    for (pid, w), r in avail.items():
        if r['fantasy_points'] is not None and (r['played'] or (r['played'] is None and r['fantasy_points'] != 0)):
            played_pts[pid].append(r['fantasy_points'])
    value = {pid: statistics.mean(v) for pid, v in played_pts.items()}
    # Positional starter benchmark: median score of started players at that position in weeks they played.
    pos_scores = collections.defaultdict(list)
    for s in slots:
        r = avail.get((s['player_id'], s['week']))
        if r and r['played'] and s['points'] is not None:
            pos_scores[r['position']].append(s['points'])
    bench = {pos: statistics.median(v) for pos, v in pos_scores.items()}
    # Start share per (roster, player) over healthy weeks held (played, non-bye).
    share = collections.defaultdict(lambda: [0, 0])
    for r in avail.values():
        if r['roster_id'] is not None and r['played']:
            s = share[(r['roster_id'], r['player_id'])]
            s[0] += 1
            s[1] += bool(r['is_starter'])

    def core(rid, pid):
        healthy, starts = share.get((rid, pid), (0, 0))
        if healthy >= 2:
            return starts / healthy >= 0.5
        v = value.get(pid)
        return v is not None and v >= bench.get(players[pid]['position'], float('inf'))

    for (pid, w), r in sorted(avail.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        rid = r['roster_id']
        r['player_value_ppg'] = round(value[pid], 4) if pid in value else None
        r['is_core_for_roster'] = core(rid, pid) if rid is not None else None
        r['est_points_lost'] = round(value[pid], 4) if (rid is not None and r['injury_absence'] and pid in value) else None
        add('player_week_availability', **r)

    # ---- team_week_injuries
    for w in weeks:
        for rid in rosters:
            rows = [r for r in tables['player_week_availability'] if r['week'] == w and r['roster_id'] == rid]
            out = [r for r in rows if r['injury_absence']]
            core_out = [r for r in out if r['is_core_for_roster']]
            dead = [r for r in out if r['is_starter']]
            add('team_week_injuries', week=w, roster_id=rid, rostered_players=len(rows),
                injury_absences=len(out), injured_reserve_absences=sum(r['availability'] in ('injured_reserve', 'pup') for r in out),
                designated_players=sum(r['report_status'] in DESIGNATIONS for r in rows),
                questionable_played=sum(r['report_status'] == 'Questionable' and bool(r['played']) for r in rows),
                core_starter_absences=len(core_out), started_while_out=len(dead),
                est_points_lost_core=round(sum(r['est_points_lost'] or 0 for r in core_out), 2),
                est_points_lost_all=round(sum(r['est_points_lost'] or 0 for r in out), 2),
                absences_unvalued=sum(r['est_points_lost'] is None for r in out),
                unknown_availability=sum(r['availability'] == 'unknown' for r in rows),
                league_zero_points_nonbye=sum(bool(r['league_zero_points_nonbye']) for r in rows),
                core_out_players=', '.join(f"{r['full_name']} ({r['availability'].replace('designated_', '')})" for r in core_out) or None,
                started_while_out_players=', '.join(r['full_name'] for r in dead) or None)

    # ---- write CSV + SQLite + manifest
    def value_of(v):
        return int(v) if isinstance(v, bool) else v
    schema = {}
    out_dir = root / 'tables'
    conn = sqlite3.connect(db, timeout=30)
    try:
        conn.execute('BEGIN IMMEDIATE')
        for name, rows in tables.items():
            keys = list(dict.fromkeys(k for row in rows for k in row))
            types = []
            for k in keys:
                vals = [r[k] for r in rows if r.get(k) is not None]
                types.append('INTEGER' if vals and all(isinstance(v, (bool, int)) for v in vals) else
                             'REAL' if vals and all(isinstance(v, (int, float)) for v in vals) else 'TEXT')
            values = [[value_of(r.get(k)) for k in keys] for r in rows]
            conn.execute('DROP TABLE IF EXISTS "' + name + '"')
            conn.execute('CREATE TABLE "' + name + '" (' + ','.join('"' + k + '" ' + t for k, t in zip(keys, types)) + ')')
            conn.executemany('INSERT INTO "' + name + '" VALUES (' + ','.join('?' for _ in keys) + ')', values)
            with (out_dir / (name + '.csv')).open('w', newline='') as f:
                w = csv.writer(f)
                w.writerow(keys)
                w.writerows(values)
            schema[name] = {'rows': len(rows), 'columns': keys}
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    league_players = [pid for pid in players if players[pid]['position'] != 'DEF']
    held_pids = {r['player_id'] for r in pweeks if players[r['player_id']]['position'] != 'DEF'}
    unmatched = sorted(players[p]['full_name'] + ' (' + str(players[p]['position']) + ', ' + p + ')' for p in league_players if p not in idmap)
    avail_rows = tables['player_week_availability']
    held_rows = [r for r in avail_rows if r['roster_id'] is not None]
    disagreements = [r for r in held_rows if r['played'] is False and r['fantasy_points'] not in (None, 0)]
    coverage = {
        'weeks': [min(weeks), max(weeks)],
        'injury_report_weeks': sorted({int(r['week']) for r in inj}),
        'injury_report_rows': len(inj),
        'weekly_roster_rows': len(wr), 'weekly_roster_duplicate_rows_dropped': dup,
        'snap_count_rows': len(snaps), 'snap_count_unmapped_pfr_ids': len(snap_unmapped),
        'reg_games': len(games), 'games_missing_snap_counts': missing_snap_games,
        'league_non_def_players': len(league_players), 'league_players_matched': len(idmap),
        'match_methods': dict(method), 'unmatched_players': unmatched,
        'held_player_weeks': len(held_rows),
        'held_player_weeks_unknown_availability': sum(r['availability'] == 'unknown' for r in held_rows),
        'injury_report_rows_mapped_to_sleeper': sum(r['player_id'] is not None for r in tables['injury_reports']),
        'played_false_but_nonzero_fantasy_points': len(disagreements),
        'held_players_matched': len(held_pids & set(idmap)), 'held_players': len(held_pids),
    }
    manifest_path = root / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest['tables'].update(schema)
    manifest['injuries'] = {
        'built_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'offline_rebuild': offline,
        'script': 'scripts/collect_injuries.py', 'sources': metas, 'license': 'nflverse data, CC-BY 4.0',
        'tables': sorted(schema), 'coverage': coverage,
        'positional_starter_benchmark_ppg': {k: round(v, 2) for k, v in sorted(bench.items())},
        'method': {
            'played': 'Any offense/defense/special-teams snap in nflverse snap_counts (PFR) for that game. NULL when the player is unmatched or the game lacks snap data.',
            'injury_absence': 'Team had a game, player did not play, and (NFL roster status RES with code R01/R48 [IR] or R04 [PUP]) or official report status Out/Doubtful/Questionable that week, or a continuing injury (no game played since an earlier injury absence, still on the NFL roster).',
            'player_value_ppg': 'Mean league fantasy points (player_weeks.points) over weeks the player played, across all fantasy rosters; only weeks the player was on a fantasy roster have points.',
            'is_core_for_roster': 'Player started for that fantasy roster in >=50% of the weeks he played while on it (needs >=2 such weeks); otherwise player_value_ppg >= median started score at his position.',
            'est_points_lost': 'player_value_ppg for each injury-absence week while on a fantasy roster. Gross, not net of the replacement who started instead.',
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'tables': {k: v['rows'] for k, v in schema.items()}, 'coverage': coverage}, indent=2))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--league-id', default='1389330685424074752')
    ap.add_argument('--output', default=str(pathlib.Path(__file__).resolve().parents[1] / 'data'))
    ap.add_argument('--offline', action='store_true', help='rebuild from saved raw/injuries files')
    a = ap.parse_args()
    build(a.league_id, a.output, a.offline)
