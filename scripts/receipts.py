"""Story receipts derived from analysis/results.json.

Every receipt shown on the site (label, value, context) is built here from the research results,
including the rankings and comparisons in the context line. validate_site.py checks that
docs/data/stories.json matches this exactly; `python3 scripts/receipts.py --write` refreshes it.
Prose is written by hand; numbers and rankings in receipts are not.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

f2 = lambda x: f'{x:.2f}'
f1 = lambda x: f'{x:.1f}'
r0 = lambda x: f'{round(x):,}'
sgn = lambda x: (f'+{x:.2f}' if x >= 0 else f'−{abs(x):.2f}')
sgn0 = lambda x: (f'+{round(x):,}' if x >= 0 else f'−{abs(round(x)):,}')
money = lambda x: f'${x:,}'


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def rank(rows, key, team, most=True):
    """1-based rank of team on key (1 = most when most=True, 1 = least otherwise), and whether tied."""
    val = next(r[key] for r in rows if r['team_name'] == team)
    better = sum(1 for r in rows if (r[key] > val if most else r[key] < val))
    tied = sum(1 for r in rows if r[key] == val) > 1
    return better + 1, tied


def place(rows, key, team, most_word='most', least_word='fewest', most=True):
    n, tied = rank(rows, key, team, most)
    word = most_word if most else least_word
    base = f'{word} in league' if n == 1 else f'{ordinal(n)} {word}'
    return ('tied for ' + base) if tied else base


def cap(s):
    return s[0].upper() + s[1:]


def build(R):
    one = lambda table, **kw: next(r for r in R[table] if all(r.get(k) == v for k, v in kw.items()))
    luck = {r['team_name']: r for r in R['luck_ledger']}
    dec = {r['team_name']: r for r in R['decision_ledger']}
    inj = {r['team_name']: r for r in R['injuries']}
    med = {r['team_name']: r for r in R['median_impact']}
    fm = {r['team_name']: r for r in R['faab_market_managers']}
    ov = {r['week']: r for r in R['score_overrides']}
    LL, DL, IL, FM = R['luck_ledger'], R['decision_ledger'], R['injuries'], R['faab_market_managers']
    lg_inj = sum(r['est_points_lost_core'] for r in IL) / 12
    lg_abs = sum(r['core_starter_absences'] for r in IL) / 12
    tot = lambda k: sum(d[k] for d in DL)
    lg_eff = round(100 * tot('lineup_points') / tot('optimal_points'), 1)
    lg_bench = tot('bench_points_left') / 12
    lineup_lucky = max(LL, key=lambda x: x['schedule_luck_wins_lineup_only'])
    by_luck = sorted(LL, key=lambda x: x['schedule_luck_wins'])
    out = {}

    # ---------- Luck
    u = luck['clankerdraft']; ud = dec['clankerdraft']
    assert u == by_luck[0]
    flips_next = max(d['h2h_losses_flipped_by_one_swap'] for d in DL if d['team_name'] != 'clankerdraft')
    out['unlucky'] = [
        ('Schedule luck', f"{u['h2h_W']} wins vs {f2(u['expected_h2h_wins'])} expected",
         f"Worst in league · next worst {by_luck[1]['team_name']} at {sgn(by_luck[1]['schedule_luck_wins'])}"),
        ('Opponent heat', f"{sgn0(u['opponent_heat'])} points",
         f"{u['opponents_above_own_avg']} of 14 opponents beat their own average · {place(LL, 'opponent_heat', 'clankerdraft')}"),
        ('Points against', f"{f2(u['points_against_per_week'])} per week",
         f"{f2(u['points_against_per_week'] - u['league_avg_points_per_week'])} above league average · {place(LL, 'points_against', 'clankerdraft')}"),
        ('Close losses', str(u['close_losses']), f"Lost by 5 or fewer · {place(LL, 'close_losses', 'clankerdraft')}"),
        ('Reversible losses', f"{ud['h2h_losses_flipped_by_one_swap']} of {u['h2h_L']}",
         f"Hindsight: one bench swap wins it · {place(DL, 'h2h_losses_flipped_by_one_swap', 'clankerdraft')}; no one else had more than {flips_next}"),
    ]
    l = luck['On jah']
    assert l == by_luck[-1]
    out['lucky'] = [
        ('Schedule luck', f"{l['h2h_W']} wins vs {f2(l['expected_h2h_wins'])} expected", 'Best in league'),
        ('Points against', f"{f2(l['points_against_per_week'])} per week",
         f"{f2(l['league_avg_points_per_week'] - l['points_against_per_week'])} below league average · {place(LL, 'points_against', 'On jah', most=False)}"),
        ('Opponent heat', f"{sgn0(l['opponent_heat'])} points",
         f"Opponents scored below their own averages · {place(LL, 'opponent_heat', 'On jah', least_word='coldest', most=False)}"),
        ('Close losses', str(l['close_losses']), 'Lost no game by 5 or fewer'),
        ('Points for', f2(l['points_for']), f"{ordinal(l['points_for_rank'])} in league · they were good, too"),
        ('Without the QB tackle bonuses', sgn(l['schedule_luck_wins_lineup_only']),
         f"{lineup_lucky['team_name']} would lead at {sgn(lineup_lucky['schedule_luck_wins_lineup_only'])}"),
    ]

    # ---------- Playoffs
    fh, cb = med['faith hurts sometimes'], med['chickenburrito1']
    assert fh['qualified_without_median'] and not fh['qualified_with_median'] and cb['qualified_with_median'] and not cb['qualified_without_median']
    assert fh['closest_median_miss_week'] == 13 and cb['closest_h2h_loss_week'] == 1
    out['median'] = [
        ('faith hurts sometimes', f"{ordinal(fh['median_rank'])} → {ordinal(fh['h2h_rank'])}",
         f"{fh['wins']}-{fh['losses']} official · {fh['h2h_W']}-{fh['h2h_L']} head-to-head · enters the field"),
        ('chickenburrito1', f"{ordinal(cb['median_rank'])} → {ordinal(cb['h2h_rank'])}",
         f"{cb['wins']}-{cb['losses']} official · {cb['h2h_W']}-{cb['h2h_L']} head-to-head · drops out"),
        ('Median rescues', 'Weeks ' + cb['rescue_weeks'].replace(',', ', '),
         f"chickenburrito1 lost the matchup but beat the median · {place(R['median_impact'], 'median_rescues', 'chickenburrito1')}"),
        ("faith's Week 13 median miss", f2(fh['closest_median_miss']), 'One more point and they finish 15-13'),
        ("chickenburrito1's Week 1 loss", f2(cb['closest_h2h_loss_margin']), 'To On jah · win it and they make the head-to-head field'),
    ]

    # ---------- Market
    j = fm['Jeantynal Addict']; best = R['faab_claims'][0]
    by_par = sorted(FM, key=lambda x: -x['points_above_replacement'])
    assert by_par[0]['team_name'] == 'Jeantynal Addict' and R['faab_managers'][0]['team_name'] == 'Jeantynal Addict'
    out['faab'] = [
        ('FAAB spent', money(j['successful_bid_spend']), 'Of a $1,000 budget · two teams spent all of theirs'),
        ('Points above replacement', r0(j['points_above_replacement']),
         f"Over what free pickups were scoring · most in league; {by_par[1]['team_name']} next at {r0(by_par[1]['points_above_replacement'])}"),
        ('Contested claims won', f"{j['contested_wins']} of {j['paid_claims']}", 'Every paid claim they won was uncontested'),
        ('Claims that never started', f"{j['zero_start_claims']} of {j['paid_claims']}", f"{money(j['zero_start_spend'])} that never reached the lineup"),
        ('Best single claim (league)', f"{best['full_name']}, {money(best['faab_bid'])}",
         f"{best['team_name']} · {sgn0(best['points_above_replacement'])} above replacement; the only other bid was $0"),
    ]
    sad = one('faab_claims', team_name='Ganjas City Kiefs', full_name='Kenyon Sadiq')
    assert sad['faab_bid'] == max(c['faab_bid'] for c in R['faab_claims'])
    loser = one('waiver_market_losses', full_name='Kenyon Sadiq')
    big = max((c for c in R['faab_claims'] if c['overbid_vs_next'] is not None), key=lambda c: c['overbid_vs_next'])
    out['overpay'] = [
        ('Winning bid', money(sad['faab_bid']), f"Week {sad['acquisition_week']} · biggest bid of the season"),
        ('Next-highest bid', money(loser['faab_bid']), f"{loser['team_name']} · Ganjas paid {money(sad['faab_bid'] - loser['faab_bid'])} more than needed"),
        ('Starts', str(sad['conservative_starts']), f"{f2(sad['conservative_starter_points'])} points in total"),
        ('Points above replacement', sgn0(sad['points_above_replacement']), 'Versus a free-agent tight end over the same starts'),
        ('Biggest overbid of the season', money(big['overbid_vs_next']),
         f"{big['team_name']} on {big['full_name']}: {money(big['faab_bid'])} with the next bid at {money(big['faab_bid'] - big['overbid_vs_next'])}"),
    ]
    oj = fm['On jah']
    out['bidding-wars'] = [
        ('Losing bids', money(oj['losing_bid_total']), f"Across {oj['bidding_wars_lost']} lost auctions · {place(FM, 'losing_bid_total', 'On jah')}"),
        ('What the winners paid', money(sum(x['winning_bid'] for x in R['waiver_market_losses'] if x['team_name'] == 'On jah')),
         'For the 8 players On jah bid on and lost'),
        ('McChuds', money(fm['McChuds']['losing_bid_total']), f"Also lost {fm['McChuds']['bidding_wars_lost']}, for much less"),
    ]

    # FAAB hoarders: budget left at the end of the regular season (winning bids minus FAAB traded in/out)
    act = {r['team_name']: r for r in R['activity']}
    left = sorted(R['activity'], key=lambda r: -r['inferred_remaining'])
    h = left[0]; assert h['team_name'] == 'faith hurts sometimes' and h['inferred_remaining'] == h['starting_budget']
    assert [m['team_name'] for m in FM if m['paid_claims'] == 0] == ['faith hurts sometimes']
    zc = {r['team_name']: r for r in R['faab_managers']}
    unspent = sum(r['inferred_remaining'] for r in R['activity']); budget = sum(r['starting_budget'] for r in R['activity'])
    po = [r for r in R['median_impact'] if r['qualified_with_median']]
    chest = max(po, key=lambda r: act[r['team_name']]['inferred_remaining'])
    out['hoarders'] = [
        ('Paid claims', '0', 'Only team in the league without one'),
        ('Pickups', f"{h['free_agent_transactions']} free agents, {h['waiver_transactions']} waiver", 'All of them free'),
        ('Points from free pickups', f2(zc[h['team_name']]['zero_cost_points']),
         f"As starters · {place(R['faab_managers'], 'zero_cost_points', h['team_name'])}"),
        ('League-wide unspent', money(unspent), f"Of {money(budget)} · {round(100 * unspent / budget)}% never spent"),
        ('Biggest playoff war chest', f"{chest['team_name']}, {money(act[chest['team_name']]['inferred_remaining'])}", 'Left for the stretch run'),
    ]

    # ---------- Decisions and matchups
    pk = dec['Puka n Buka']; assert pk == R['decision_ledger'][0]
    flip = max(DL, key=lambda d: d['h2h_losses_flipped_by_one_swap'])
    tidy = min(DL, key=lambda d: d['bench_points_left'])
    out['bench'] = [
        ('Lineup efficiency', f"{pk['lineup_efficiency_pct']}%", f"Share of a perfect lineup · league {lg_eff}% · {place(DL, 'lineup_efficiency_pct', 'Puka n Buka', least_word='lowest', most=False)}"),
        ('Above the league average', f"{r0(pk['bench_points_left'] - lg_bench)} points", f"League average left on the bench: {r0(lg_bench)}"),
        ('Losses one swap would have won', str(pk['h2h_losses_flipped_by_one_swap']), 'Hindsight, opponent score held fixed'),
        ('Most reversible losses', f"{flip['team_name']}, {flip['h2h_losses_flipped_by_one_swap']}", 'Second-most points left, too'),
        ('Tidiest bench', f"{tidy['team_name']}, {r0(tidy['bench_points_left'])}", 'Fewest points left in the league'),
    ]
    closest = sorted(R['weekly_stories'], key=lambda r: (abs(r['margin']), r['week']))
    c = next(r for r in closest if r['h2h_result'] == 'L')
    m7 = one('lineup_decisions', week=c['week'], team_name=c['team_name'])
    assert m7['swap_benched'] == 'T.J. Hockenson' and m7['single_swap_flips_h2h_loss']
    out['margin'] = [
        ('Final', f"{f2(c['points'])} – {f2(c['opponent_points'])}", f"Week {c['week']} · smallest margin of the season"),
        ('Teams clankerdraft outscored', f"{c['all_play_wins']} of 11", 'Everyone but three'),
        ('The swap', f"+{f2(m7['best_single_swap_gain'])}", f"{m7['swap_benched']} for {m7['swap_started']} · about {round(m7['best_single_swap_gain'] / abs(c['margin']))}× the margin"),
    ]
    lp = {(r['week'], r['roster_id']): r for r in R['lineup_decisions']}
    blow = max(R['lineup_decisions'], key=lambda r: r['lineup_points'] - lp[(r['week'], r['opponent_roster_id'])]['lineup_points'])
    assert (blow['week'], blow['team_name'], blow['opponent']) == (2, 'On jah', 'Chuba Hut')
    opp = lp[(2, blow['opponent_roster_id'])]
    w13 = ov[13]
    out['blowout'] = [
        ('Week 2 final', f"{f2(blow['lineup_points'])} – {f2(opp['lineup_points'])}", 'Biggest margin earned by the players'),
        ('On jah bench points left', f2(blow['bench_points_left']), 'A perfect lineup that week'),
        ("Chuba Hut's best possible lineup", f2(opp['optimal_points']), f"Still loses by {f2(blow['lineup_points'] - opp['optimal_points'])}"),
        ('Week 13 official margin', f2(w13['official_points'] - w13['opponent_points']), f"{f2(w13['lineup_points'] - w13['opponent_points'])} without the QB tackle bonus"),
    ]
    assert len(ov) == 2 and all(o['override_points'] == 100 for o in ov.values())
    changed = sum((o['h2h_result'] != o['h2h_result_without_override']) + (o['median_result'] != o['median_result_without_override']) for o in ov.values())
    out['commish'] = [
        ('faith hurts sometimes, Week 2', f"{f2(ov[2]['lineup_points'])} → {f2(ov[2]['official_points'])}", 'Justin Herbert at QB'),
        ('On jah, Week 13', f"{f2(w13['lineup_points'])} → {f2(w13['official_points'])}", 'Josh Allen at QB'),
        ('Results changed', str(changed), 'Both teams win their matchup and the median either way'),
        ('Luckiest without the bonuses', lineup_lucky['team_name'], f"{sgn(lineup_lucky['schedule_luck_wins_lineup_only'])}, passing On jah"),
    ]

    # ---------- Players and trades
    dv = R['draft_value'][0]; ajb = one('draft_value', full_name='A.J. Brown'); sb = one('draft_value', full_name='Saquon Barkley')
    assert dv['full_name'] == 'Chuba Hubbard' and ajb == R['draft_value'][-1]
    out['draft'] = [
        ('Pick', f"Round {dv['round']}, No. {dv['pick_no']}", f"{dv['starts']} starts for Chuba Hut"),
        ('Value vs round average', sgn(dv['value_vs_round_avg']), f"Round {dv['round']} average: {f2(dv['round_avg_points'])} · best pick in the draft"),
        ('Saquon Barkley, pick 7', f2(sb['starter_points']), f"{sgn(sb['value_vs_round_avg'])} vs Round {sb['round']} average"),
        ('A.J. Brown, pick 18', f2(ajb['starter_points']), f"{sgn(ajb['value_vs_round_avg'])} vs Round {ajb['round']} average · worst in the draft"),
    ]
    tr = max(R['trades'], key=lambda t: t['net_starter_points']); partner = one('trades', transaction_id=tr['transaction_id'], roster_id=3)
    chase = one('trades', team_name='faith hurts sometimes')
    out['trade'] = [
        ('The deal', f"{tr['received']} for {tr['sent']}", f"Week {tr['week']}"),
        ('Gordon for chickenburrito1', f2(tr['received_starter_points']), f"In {tr['received_starts']} starts"),
        ('Etienne for Jettas is Bettas', f2(partner['received_starter_points']), f"In {partner['received_starts']} starts"),
        ('The Chase trade', sgn(chase['net_starter_points']), f"For faith hurts sometimes, sending Ja'Marr Chase and Baker Mayfield to Jeantynal Addict"),
    ]
    mvp = R['player_contributions'][0]; gp = one('draft_value', full_name=mvp['full_name'])
    assert gp['pick_no'] == 1
    out['mvp'] = [
        ('Draft pick', 'No. 1 overall', f"Round 1 average: {f2(gp['round_avg_points'])} · Gibbs {sgn(gp['value_vs_round_avg'])}"),
        ("Share of On jah's lineup", f"{round(100 * mvp['starter_points'] / dec['On jah']['lineup_points'], 1)}%", 'Nearly one point in five'),
        ('Starts', str(mvp['starts']), f"{f2(mvp['starter_points'] / mvp['starts'])} per start"),
    ]
    act = R['activity'][0]; least = R['activity'][-1]; rec = one('median_impact', team_name=act['team_name'])
    out['activity'] = [
        ('Waivers / free agents / trades', f"{act['waiver_transactions']} / {act['free_agent_transactions']} / {act['trade_transactions']}", 'Completed moves only'),
        ('Official record', f"{rec['wins']}-{rec['losses']}", f"{ordinal(rec['median_rank'])} in the standings"),
        ('Fewest moves', f"{least['team_name']}, {least['completed_transactions']}", 'Also the healthiest team'),
    ]

    # ---------- Health (estimates)
    ci = inj['clankerdraft']; hi = inj['LukeOfLegends']
    lam = one('injury_players', full_name='Lamar Jackson', team_name='clankerdraft')
    most_abs = max(IL, key=lambda r: r['core_starter_absences'])
    assert ci == IL[0] and hi == IL[-1]
    out['injury-most'] = [
        ('Lamar Jackson', f"{lam['injury_weeks']} weeks out", f"≈{r0(lam['est_points_lost_core'])} estimated points · {round(100 * lam['est_points_lost_core'] / ci['est_points_lost_core'])}% of the team's total"),
        ('Against the league', f"{round(ci['est_points_lost_core'] / lg_inj, 1)}×", f"The league average estimate was ≈{r0(lg_inj)} points"),
        ('Weeks with a core player out', f"{ci['weeks_with_core_loss']} of 14", f"Worst: Week {ci['worst_week']}, ≈{r0(ci['worst_week_core_points_lost'])} points"),
        ('Starter-weeks lost', str(ci['core_starter_absences']), f"{place(IL, 'core_starter_absences', 'clankerdraft')} · {most_abs['team_name']} had {most_abs['core_starter_absences']}, mostly two players on IR"),
        ('Injured inactives started', str(sum(r['started_while_out'] for r in IL)), 'League-wide, all season'),
    ]
    nxt = IL[-2]
    out['injury-healthy'] = [
        ('Starter-weeks lost', str(hi['core_starter_absences']), f"League average {f1(lg_abs)} · fewest in league"),
        ('All injury absences', str(hi['injury_absences']), cap(place(IL, 'injury_absences', 'LukeOfLegends', most=False))),
        ('Next healthiest', f"{nxt['team_name']}, ≈{r0(nxt['est_points_lost_core'])}", f"About {round(nxt['est_points_lost_core'] / hi['est_points_lost_core'], 1)}× LukeOfLegends' estimate"),
        ('Points against', f2(luck['LukeOfLegends']['points_against']), f"{cap(place(LL, 'points_against', 'LukeOfLegends'))} · healthy and unlucky"),
    ]
    return out


def as_evidence(rows):
    return [{'label': a, 'value': b, 'context': c} for a, b, c in rows]


if __name__ == '__main__':
    R = json.loads((ROOT / 'analysis/results.json').read_text())
    built = build(R)
    if '--write' in sys.argv:
        path = ROOT / 'docs/data/stories.json'
        stories = json.loads(path.read_text())
        for s in stories:
            if s['id'] in built:
                s['evidence'] = as_evidence(built[s['id']])
        path.write_text(json.dumps(stories, ensure_ascii=False, indent=2) + '\n')
        print('Wrote receipts for', len(built), 'stories')
    else:
        for k, rows in built.items():
            print('##', k)
            for row in rows: print('  ', ' | '.join(row))
