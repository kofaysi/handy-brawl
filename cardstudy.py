"""
Card value study: which cards and options of a card are used in the winning lines that the beam search finds.

Stage 1 of docs/superpowers/plans/2026-12-30-card-value-study.md. The searches are autosolve.solve_beam() and the
start orders are pairs.order_hash(): no game logic is copied here. A won line is replayed with game.play() and
autosolve.chooser(), and the turns are kept as small records (see replay()); the metrics read only those records.

The beam finds wins, it does not prove optimal play, and the objective is "shortest", so damage is favoured and
defence actions look unused. "Not chosen in the line found" does not mean "useless".
"""

import argparse
import json
import os
import statistics
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import autosolve
import characters
import deck
import game
import handybrawl as hb
import pairs
import simulate

Pair = pairs.Pair

# Thresholds of the suspects (proposals, to be corrected by the user; see the plan, Task 3).
DEAD_OPTION_MIN_OFFERED = 20     # a family offered at least this many times at a real choice and never taken
DEAD_CARD_MIN_SHARE = 0.9        # a card with at least this share of its plays without effect ...
DEAD_CARD_MIN_PLAYS = 20         # ... and at least this many plays
CARRY_FACTOR = 2.0               # a card carries its set when its share of the damage is this many times the average


def event_code(event) -> str:
    """The kind of an event, with its reaction when it has one: 'hit', 'move_up', 'rotate:block', ..."""
    return f'{event.kind}:{event.reaction}' if event.reaction else event.kind


class _Snapshots(game.Listener):
    """Keeps, for every deck whose top card is played, the event codes of every outcome of its (last) menu.
    The engine appends to the action lists of the decks later, so the codes are copied when the menu is shown."""

    def __init__(self):
        self.menus: dict[str, list[list[str]]] = {}

    def menu_shown(self, menu):
        self.menus[menu.played.hash_str] = [[event_code(e) for e in d.actions] for d in menu.decks]


def replay(start_hash: str, chain) -> list[dict]:
    """
    Replay the line `chain` (the deck hashes from the start deck to the final one, as in autosolve.Solution) and
    return one record per turn:
        n, actor ('6A'), card (6), section ('A'), side ('hero'/'monster'),
        real_choice (the menu had more than one candidate, so the line made a choice),
        picked (the menu index taken), options (the event codes of every menu entry, in menu order),
        events (the event codes of the entry taken), hero, monster (life after the turn),
        hero_delta, monster_delta (the change of life in this turn, negative = life lost).
    """
    chain = tuple(chain)
    line = autosolve.Solution(start_hash, 'shortest', True, False, len(chain) - 1, None, None, chain, 0, 0)
    snapshots = _Snapshots()
    result = game.play(deck.Deck(start_hash), autosolve.chooser(line), snapshots)
    status = hb.get_status(deck.Deck(start_hash))
    hero, monster = status['hero'], status['monster']
    records = []
    for t in result.turns:
        picked = t['picks'][-1]
        options = snapshots.menus[t['before']]
        # a candidate is a menu entry that may be taken: the monster may not "do nothing" (entry 0)
        n_candidates = len(options) - t['lowest']
        records.append({
            'n': t['n'], 'actor': t['actor'], 'card': int(t['actor'][:-1]), 'section': t['actor'][-1],
            'side': t['side'], 'real_choice': not t['auto'] and n_candidates > 1, 'picked': picked,
            'options': options, 'events': options[picked], 'hero': t['hero'], 'monster': t['monster'],
            'hero_delta': t['hero'] - hero, 'monster_delta': t['monster'] - monster,
        })
        hero, monster = t['hero'], t['monster']
    return records


# ---------------------------------------------------------------- the metrics (they read replay() records only)

def signature(codes) -> str:
    """The key of an option: its event codes, sorted, with counts: 'hit', 'hit*2', 'hit+move_up'. Card positions are
    not part of it (a menu entry is a whole deck: the same option targets many cards)."""
    return '+'.join(c if n == 1 else f'{c}*{n}' for c, n in sorted(Counter(codes).items()))


def family_of(code: str) -> str:
    """The action family of an event code (the table of the plan, Task 1; the source is the event alone)."""
    if ':' in code:
        return 'reaction'
    return {'hit': 'hit', 'move_down': 'delay', 'move_up': 'quicken', 'revive': 'heal', 'rotate': 'rotate',
            'flip': 'rotate', 'swap': 'swap', 'none': 'none', 'stay': 'none'}.get(code, 'other')


def families(codes) -> set[str]:
    return {family_of(c) for c in codes}


def option_table(records) -> dict:
    """(card, section) -> {'plays', 'choices' (real choices), 'options': signature -> {'offered', 'picked'}}.
    An option is offered, and counted once per play, at every real choice whose menu holds it."""
    table: dict = {}
    for r in records:
        entry = table.setdefault((r['card'], r['section']), {'plays': 0, 'choices': 0, 'options': {}})
        entry['plays'] += 1
        if not r['real_choice']:
            continue
        entry['choices'] += 1
        for sig in {signature(o) for o in r['options']}:
            entry['options'].setdefault(sig, {'offered': 0, 'picked': 0})['offered'] += 1
        entry['options'][signature(r['events'])]['picked'] += 1
    return table


def family_table(records) -> dict:
    """(card, section) -> family -> {'offered', 'picked'}: at the real choices of the card and section, how many
    menus held an option with the family, and how many times the option taken had it."""
    table: dict = {}
    for r in records:
        if not r['real_choice']:
            continue
        entry = table.setdefault((r['card'], r['section']), {})
        offered = set().union(*(families(o) for o in r['options']))
        taken = families(r['events'])
        for fam in offered:
            cell = entry.setdefault(fam, {'offered': 0, 'picked': 0})
            cell['offered'] += 1
            cell['picked'] += fam in taken
    return table


def dead_option_suspects(table: dict, min_offered: int = DEAD_OPTION_MIN_OFFERED) -> list:
    """[((card, section), family, offered)] for the families offered at least `min_offered` times and never taken.
    "Do nothing" is not an option of the card, so the family 'none' is skipped."""
    return [(key, fam, cell['offered'])
            for key, entry in sorted(table.items())
            for fam, cell in sorted(entry.items())
            if fam != 'none' and cell['offered'] >= min_offered and cell['picked'] == 0]


def effect_table(records) -> dict:
    """card -> {'side', 'plays', 'no_effect', 'monster_lost', 'hero_lost'}. A play has no effect when the option
    taken is "do nothing" or "stay" (or empty) and neither life changed; a rotation alone counts as an effect.
    The life lost is summed over the plays of the card (a monster card's damage is the hero life lost on its turn)."""
    table: dict = {}
    for r in records:
        e = table.setdefault(r['card'], {'side': r['side'], 'plays': 0, 'no_effect': 0,
                                         'monster_lost': 0.0, 'hero_lost': 0.0})
        e['plays'] += 1
        silent = all(c in ('none', 'stay') for c in r['events'])
        e['no_effect'] += silent and r['hero_delta'] == 0 and r['monster_delta'] == 0
        e['monster_lost'] += max(0.0, -r['monster_delta'])
        e['hero_lost'] += max(0.0, -r['hero_delta'])
    return table


def dead_card_suspects(table: dict, min_share: float = DEAD_CARD_MIN_SHARE,
                       min_plays: int = DEAD_CARD_MIN_PLAYS) -> list:
    """[(card, share of its plays without effect)] for the cards with at least `min_plays` plays and `min_share`."""
    return [(card, e['no_effect'] / e['plays']) for card, e in sorted(table.items())
            if e['plays'] >= min_plays and e['no_effect'] / e['plays'] >= min_share]


def effect_share(table: dict, sets: dict | None = None, factor: float = CARRY_FACTOR) -> dict:
    """card -> {'set', 'dealt', 'share', 'carrying'}. `dealt` is the damage of the card: the monster life lost on
    the plays of a hero card, the hero life lost on the plays of a monster card. `share` is its part of the damage
    of its set (the character: `sets` is name -> card numbers, default characters.CHARACTERS); the card carries the
    set when its share is at least `factor` times the average share 1/len(set)."""
    sets = characters.CHARACTERS if sets is None else sets
    owner = {n: name for name, numbers in sets.items() for n in numbers}
    dealt = {c: (e['monster_lost'] if e['side'] == 'hero' else e['hero_lost']) for c, e in table.items()}
    out = {}
    for card in sorted(table):
        name = owner[card]
        total = sum(dealt.get(n, 0.0) for n in sets[name])
        share = dealt[card] / total if total else 0.0
        out[card] = {'set': name, 'dealt': dealt[card], 'share': share,
                     'carrying': bool(total) and dealt[card] * len(sets[name]) >= factor * total}
    return out


def action_profile(records_by_hero: dict) -> dict:
    """hero set -> {'turns' (hero turns), 'share' (family -> share of those turns whose option taken had it),
    'hit_only' (turns with nothing but hits, apart from the rotation of the card itself and "do nothing"),
    'timing' (turns with a delay or a quicken)}. Monster turns are not counted."""
    out = {}
    for hero, records in records_by_hero.items():
        mine = [families(r['events']) for r in records if r['side'] == 'hero']
        n = len(mine)
        names = sorted(set().union(*mine)) if mine else []
        share = {f: sum(f in fs for fs in mine) / n for f in names}
        for f in ('hit', 'delay', 'quicken', 'heal', 'rotate', 'swap', 'reaction'):
            share.setdefault(f, 0.0)
        out[hero] = {'turns': n, 'share': share,
                     'hit_only': sum(fs - {'rotate', 'none'} == {'hit'} for fs in mine) / n if n else 0.0,
                     'timing': sum(bool(fs & {'delay', 'quicken'}) for fs in mine) / n if n else 0.0}
    return out


# ---------------------------------------------------------------- the runner

def study_order(task: tuple[str, str, int, int]) -> dict:
    """Search one start order with the beam and replay the win. `task` is (start_hash, objective, beam_width,
    max_depth), as for pairs.solve_order, and the numbers are the same. Never raises: an exception becomes an
    'error' result. The result has 'records' (replay(), [] when there is no win) and 'chain' ([] when no win)."""
    start_hash, objective, beam_width, max_depth = task
    try:
        sol = autosolve.solve_beam(start_hash, objective, beam_width, max_depth, max_states=pairs.MAX_STATES)
        if not sol.found:
            return {'hash': start_hash, 'outcome': 'no_win', 'turns': None, 'hero': None, 'states': sol.states,
                    'capped': sol.states >= pairs.MAX_STATES, 'chain': [], 'records': []}
        records = replay(start_hash, sol.chain)
        if len(records) != sol.turns or (records[-1]['hero'], records[-1]['monster']) != (sol.hero, sol.monster):
            raise RuntimeError(f'the replay of {start_hash} does not end where the search said it does')
        return {'hash': start_hash, 'outcome': 'win', 'turns': sol.turns, 'hero': sol.hero, 'states': sol.states,
                'chain': list(sol.chain), 'records': records}
    except Exception as e:   # noqa: BLE001 - one bad order must not stop the run
        return {'hash': start_hash, 'outcome': 'error', 'turns': None, 'hero': None, 'states': None,
                'error': f'{type(e).__name__}: {e}', 'chain': [], 'records': []}


def analyse(chosen, orders, seed, beam_width, max_depth, objective, workers, progress) -> dict[Pair, list[dict]]:
    """Search `orders` random start orders of every pair; returns pair -> [study_order() result, ...] in index order.
    The same arguments give the same result for any number of workers."""
    chosen = list(chosen)
    tasks = [(pairs.order_hash(seed, pair, i), objective, beam_width, max_depth)
             for pair in chosen for i in range(orders)]
    workers = min(workers, pairs.MAX_WORKERS)
    pool = ProcessPoolExecutor(max_workers=workers) if workers > 1 else None
    try:
        stream = pool.map(study_order, tasks, chunksize=2) if pool else map(study_order, tasks)
        out = {}
        for k, pair in enumerate(chosen):
            out[pair] = [next(stream) for _ in range(orders)]
            if progress:
                print(f'pair {k + 1}/{len(chosen)} done', file=sys.stderr, flush=True)
    finally:
        if pool:
            pool.shutdown()
    return out


def to_json_data(result: dict, orders, seed, beam_width, max_depth, objective) -> dict:
    """The JSON form of analyse(): the parameters and, per pair, every order with its line and its turn records."""
    parameters = {'orders': orders, 'seed': seed, 'beam_width': beam_width, 'max_depth': max_depth,
                  'objective': objective}
    return {'parameters': parameters, 'pairs': {f'{h},{m}': per_order for (h, m), per_order in result.items()}}


# ---------------------------------------------------------------- the report (from the JSON only, no search)

# The pairs that the book prints, one for each hero set (docs/study/2026-12-30-pairs.md). Whether the Assassin is
# printed with the Tangled Hair has not been checked, so that pair is not marked.
BOOK_PAIRS = {('warrior', 'ogre'), ('huntress', 'vampire'), ('pyromancer', 'spider'), ('werewolf', 'demon'),
              ('beastmaster', 'verdancy')}

CAVEAT = (
    'The beam search finds wins, it does not prove optimal play, and the objective is the fewest turns, so damage '
    'is favoured and defence actions (delay, quicken, heal, the reactions) are expected to look unused. "Not chosen '
    'in the line found" does not mean that a card is useless. Every card is played in rotation, so "never played" '
    'is not a signal; the signals are the options taken at a real choice and the effect of the plays. A second, '
    'smaller run with the objective `safest` (hero life) shows whether the defence actions appear when they matter.')


def _pct(x: float) -> str:
    return f'{100 * x:.1f}%'


def _matrix(title: str, heroes, monsters, cell, fmt) -> list[str]:
    """One matrix: `cell(hero, monster)` is a number or None; the pairs of the book get a *."""
    lines = [f'**{title}**', '', '| Hero \\ Monster | ' + ' | '.join(monsters) + ' | mean |',
             '|' + '|'.join(['---'] * (len(monsters) + 2)) + '|']
    cols: dict = {m: [] for m in monsters}
    everything = []
    for h in heroes:
        values, row = [], []
        for m in monsters:
            v = cell(h, m)
            values.append(v)
            row.append('-' if v is None else fmt(v) + ('*' if (h, m) in BOOK_PAIRS else ''))
            if v is not None:
                cols[m].append(v)
                everything.append(v)
        present = [v for v in values if v is not None]
        mean = fmt(statistics.fmean(present)) if present else '-'
        lines.append(f'| {h} | ' + ' | '.join(row) + f' | {mean} |')
    col_means = [fmt(statistics.fmean(cols[m])) if cols[m] else '-' for m in monsters]
    total = fmt(statistics.fmean(everything)) if everything else '-'
    lines.append('| mean | ' + ' | '.join(col_means) + f' | {total} |')
    return lines + ['']


def format_report(data: dict, min_offered: int = DEAD_OPTION_MIN_OFFERED, dead_min_share: float = DEAD_CARD_MIN_SHARE,
                  dead_min_plays: int = DEAD_CARD_MIN_PLAYS, carry_factor: float = CARRY_FACTOR) -> str:
    """The Markdown text of a run (the JSON of to_json_data(), loaded), without a search and without time stamps:
    the same data gives the same text."""
    par = data['parameters']
    by_pair = {tuple(k.split(',')): v for k, v in data['pairs'].items()}
    heroes = [h for h in pairs.hero_sets() if any(p[0] == h for p in by_pair)]
    monsters = [m for m in pairs.monster_sets() if any(p[1] == m for p in by_pair)]
    all_records = [r for per_order in by_pair.values() for o in per_order for r in o['records']]
    wins = sum(o['outcome'] == 'win' for v in by_pair.values() for o in v)
    searched = sum(len(v) for v in by_pair.values())
    errors = sum(o['outcome'] == 'error' for v in by_pair.values() for o in v)

    def of_wins(h, m, key):
        got = [o[key] for o in by_pair.get((h, m), []) if o['outcome'] == 'win']
        return statistics.median(got) if got else None

    def rate(h, m):
        per_order = by_pair.get((h, m))
        return sum(o['outcome'] == 'win' for o in per_order) / len(per_order) if per_order else None

    lines = ['# Card value study (stage 1: usage in the winning lines)', '',
             f'{pairs._count(len(by_pair), "pair")}, {par["orders"]} random start orders per pair '
             f'(seed {par["seed"]}), beam search width {par["beam_width"]}, '
             f'at most {par["max_depth"]} turns, objective {par["objective"]}. '
             f'{wins} wins found in {searched} orders' + (f', {errors} orders could not be searched' if errors else '')
             + '. ' + (f'Wall time: {data["run"]["seconds"]} s on {data["run"]["workers"]} worker(s). '
                       if 'run' in data else '') + 'The lines of the wins are replayed and counted.', '',
             '## Caveat', '', CAVEAT, '', '## Pairs', '']
    lines += _matrix('Win rate (a lower bound)', heroes, monsters, rate, _pct)
    lines += _matrix('Median turns of the wins', heroes, monsters, lambda h, m: of_wins(h, m, 'turns'),
                     lambda v: f'{v:.1f}')
    lines += _matrix('Median hero life at the end of the wins', heroes, monsters,
                     lambda h, m: of_wins(h, m, 'hero'), lambda v: f'{v:.1f}')
    lines += ['The pairs marked * are printed in the book (the five of the pair study; whether the Assassin is printed '
              'with the Tangled Hair has not been checked). The others are "possible in the book".', '']

    by_hero = {h: [r for (hh, _), v in by_pair.items() if hh == h for o in v for r in o['records']] for h in heroes}
    profile = action_profile(by_hero)
    lines += ['## Action profile of the hero sets', '',
              'Share of the hero turns of the winning lines whose option taken has the family '
              '(events only: delay is a move_down, quicken a move_up, heal a revive). "hit only" is a turn with '
              'nothing but hits (and the rotation of the card itself); "delay or quicken" is a turn with either.', '',
              '| Hero | Hero turns | hit | delay | quicken | heal | rotate | swap | reaction | hit only | '
              'delay or quicken |', '|' + '|'.join(['---'] * 11) + '|']
    for h in heroes:
        p = profile[h]
        if not p['turns']:
            lines.append(f'| {h} | 0 | ' + ' | '.join(['-'] * 9) + ' |')
            continue
        fam = ' | '.join(_pct(p['share'][f]) for f in ('hit', 'delay', 'quicken', 'heal', 'rotate', 'swap', 'reaction'))
        lines.append(f'| {h} | {p["turns"]} | {fam} | {_pct(p["hit_only"])} | {_pct(p["timing"])} |')
    lines.append('')

    effect = effect_table(all_records)
    share = effect_share(effect, factor=carry_factor)
    dead_cards = dict(dead_card_suspects(effect, dead_min_share, dead_min_plays))
    options = option_table(all_records)
    fams = family_table(all_records)
    dead_options = dead_option_suspects(fams, min_offered)
    average = {name: 1 / len(numbers) for name, numbers in characters.CHARACTERS.items()}

    lines += ['## Suspects (open, to discuss: none of them is a finding yet)', '', '**Dead options**', '']
    lines += [f'- card {c} section {sec}: {fam}, offered {n} times, never taken' for (c, sec), fam, n in dead_options] \
        or ['- none']
    lines += ['', '**Dead cards**', '']
    lines += [f'- card {c} ({share[c]["set"]}): {_pct(x)} of its {effect[c]["plays"]} plays without effect'
              for c, x in dead_cards.items()] or ['- none']
    lines += ['', '**Cards that carry their set**', '']
    lines += [f'- card {c} ({s["set"]}): {_pct(s["share"])} of the damage of its set, the average is '
              f'{_pct(average[s["set"]])}' for c, s in share.items() if s['carrying']] or ['- none']

    lines += ['', '## Cards', '',
              'Damage dealt: the monster life lost on the plays of a hero card, the hero life lost on the plays of a '
              'monster card, summed over all the winning lines. Share: its part of the damage of its set.', '',
              '| Card | Set | Side | Plays | No effect | Damage dealt | Share of set | Flags |',
              '|---|---|---|---|---|---|---|---|']
    for c, e in sorted(effect.items()):
        flags = ', '.join(f for f, on in (('carrying', share[c]['carrying']), ('dead card?', c in dead_cards)) if on)
        lines.append(f'| {c} | {share[c]["set"]} | {e["side"]} | {e["plays"]} | {_pct(e["no_effect"] / e["plays"])} | '
                     f'{share[c]["dealt"]:.1f} | {_pct(share[c]["share"])} | {flags} |')
    lines += ['', '## Options taken at the real choices', '',
              'For each card and section: the plays, the real choices, and for each action family how many times the '
              'menu offered an option with it and how many times the option taken had it (taken/offered). '
              '"Do nothing" is not listed.', '',
              '| Card | Section | Plays | Real choices | Families taken/offered | Suspects |',
              '|---|---|---|---|---|---|']
    suspects = {(key, fam) for key, fam, _ in dead_options}
    for (c, sec), o in sorted(options.items()):
        cells = fams.get((c, sec), {})
        shown = ', '.join(f'{f} {x["picked"]}/{x["offered"]}' for f, x in sorted(cells.items()) if f != 'none')
        bad = ', '.join(f for f in sorted(cells) if ((c, sec), f) in suspects)
        lines.append(f'| {c} | {sec} | {o["plays"]} | {o["choices"]} | {shown} | {bad} |')

    lines += ['', '## Thresholds', '',
              f'- dead option: a family offered at least {min_offered} times at real choices and never taken',
              f'- dead card: at least {_pct(dead_min_share).replace(".0%", "%")} of its plays without effect, '
              f'with at least {dead_min_plays} plays',
              f'- carrying: its share of the damage of its set is at least {carry_factor:.1f} times the average share '
              'of the set', '']
    return '\n'.join(lines)


def make_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description='Search random start orders of hero and monster sets with the beam '
                                            'search, replay every win and keep the turns of the winning lines.')
    p.add_argument('--orders', type=int, default=100, help='random start orders per pair (default 100)')
    p.add_argument('--seed', type=int, default=2026)
    p.add_argument('--beam-width', type=int, default=1000)
    p.add_argument('--max-depth', type=int, default=60, help='the most turns of a game that is looked at')
    p.add_argument('--objective', choices=autosolve.OBJECTIVES, default='shortest')
    p.add_argument('--workers', type=int, default=os.cpu_count() or 1, help='processes (default: all cores)')
    p.add_argument('--pairs', nargs='+', metavar='HERO,MONSTER',
                   help='the pairs, each written like warrior,ogre (default: every hero set with every monster set)')
    p.add_argument('--json', help='write the result of every order, with its line and turns, to this file')
    p.add_argument('--out', help='write the report (Markdown) to this file')
    p.add_argument('--from-json', help='do not search: write the report from this stored JSON file (needs --out)')
    return p


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def main(argv=None) -> int:
    parser = make_parser()
    args = parser.parse_args(argv)
    for option in ('orders', 'beam_width', 'max_depth', 'workers'):
        if getattr(args, option) < 1:
            parser.error(f'--{option.replace("_", "-")} must be at least 1')
    if args.from_json:
        if not args.out:
            parser.error('--from-json needs --out')
        with open(args.from_json, encoding='utf-8') as f:
            _write(args.out, format_report(json.load(f)))
        return 0
    chosen = pairs._parse_pairs(parser, args.pairs)
    started = time.monotonic()
    result = analyse(chosen, args.orders, args.seed, args.beam_width, args.max_depth, args.objective, args.workers,
                     progress=True)
    seconds = round(time.monotonic() - started)
    print(f'done in {seconds} s on {args.workers} worker(s)', file=sys.stderr)
    data = to_json_data(result, args.orders, args.seed, args.beam_width, args.max_depth, args.objective)
    data['run'] = {'seconds': seconds, 'workers': args.workers}
    if args.json:
        _write(args.json, simulate.canonical_json(data) + '\n')
    if args.out:
        _write(args.out, format_report(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
