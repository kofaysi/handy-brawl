"""
Pair analysis: every hero set against every monster set.

For each pair (a hero set and a monster set, 9 cards today) the script samples random start orders, searches each
order with the beam search of autosolve.py and counts the wins found. The beam proves nothing: a win found is a
real game, "no win found" is not "no win exists", so the win rate is a lower bound. The same arguments give
byte-identical results for any number of workers (no time stamps; the orders are seeded and collected in a fixed
order). The games are searched by autosolve.solve_beam(): no game logic is copied here.

Example:
    python pairs.py --orders 200 --seed 2026 --out docs/study/2026-12-30-pairs.md
    python pairs.py --orders 20 --pairs warrior,ogre beastmaster,verdancy
"""

import argparse
import os
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import autosolve
import cards
import characters
import simulate

Pair = tuple[str, str]

# the beam stops when it has seen this many decks (autosolve's default); such a search is not a finished one
MAX_STATES = autosolve.DEFAULT_MAX_STATES

# ProcessPoolExecutor refuses more workers than this on Windows
MAX_WORKERS = 61


def _sets(side: str) -> list[str]:
    names = [n for n in characters.IMPLEMENTED if cards.CARDS[min(characters.CHARACTERS[n])].side == side]
    return sorted(names, key=lambda n: min(characters.CHARACTERS[n]))


def hero_sets() -> list[str]:
    """The implemented characters whose first card is a hero card, in card order."""
    return _sets('hero')


def monster_sets() -> list[str]:
    """The implemented characters whose first card is a monster card, in card order."""
    return _sets('monster')


def all_pairs() -> list[Pair]:
    """Every hero set with every monster set, hero-major."""
    monsters = monster_sets()
    return [(hero, monster) for hero in hero_sets() for monster in monsters]


def order_hash(seed: int, pair: Pair, index: int) -> str:
    """The start deck number `index` of `pair`: every card of both sets once, all in section A, seeded."""
    hero, monster = pair
    return simulate.random_deck_hash(f'{seed}:{hero}:{monster}', index, (hero, monster))


def solve_order(task: tuple[str, str, int, int]) -> dict:
    """Search one start order with the beam. `task` is (start_hash, objective, beam_width, max_depth).
    Never raises: an exception becomes an 'error' result."""
    start_hash, objective, beam_width, max_depth = task
    try:
        sol = autosolve.solve_beam(start_hash, objective, beam_width, max_depth, max_states=MAX_STATES)
    except Exception as e:   # noqa: BLE001 - one bad order must not stop the run
        return {'hash': start_hash, 'outcome': 'error', 'turns': None, 'hero': None, 'states': None,
                'error': f'{type(e).__name__}: {e}'}
    if sol.found:
        return {'hash': start_hash, 'outcome': 'win', 'turns': sol.turns, 'hero': sol.hero, 'states': sol.states}
    # solve_beam does not say that it stopped at the cap, but it has then seen exactly max_states decks
    return {'hash': start_hash, 'outcome': 'no_win', 'turns': None, 'hero': None, 'states': sol.states,
            'capped': sol.states >= MAX_STATES}


def _summarise(results: list[dict], objective: str = 'shortest') -> dict:
    wins = [r for r in results if r['outcome'] == 'win']
    if objective == 'safest':   # the most hero life, then the fewest turns, then the lowest index
        def rank(iw):
            return (-iw[1]['hero'], iw[1]['turns'], iw[0])
    else:                       # the fewest turns, then the most hero life, then the lowest index
        def rank(iw):
            return (iw[1]['turns'], -iw[1]['hero'], iw[0])
    best = min(enumerate(wins), key=rank, default=(None, None))[1]
    return {
        'orders': len(results),
        'wins': len(wins),
        'no_win': sum(r['outcome'] == 'no_win' for r in results),
        'errors': sum(r['outcome'] == 'error' for r in results),
        'capped': sum(bool(r.get('capped')) for r in results),
        'turns': sorted(r['turns'] for r in wins),
        'hero': sorted(r['hero'] for r in wins),
        'best': best,
    }


def analyse(pairs, orders, seed, beam_width, max_depth, objective, workers, progress, keep=None) -> dict[Pair, dict]:
    """
    Search `orders` random start orders of every pair. Returns pair -> {'orders', 'wins', 'no_win', 'errors',
    'turns' (sorted, wins only), 'hero' (sorted, wins only), 'best' (the best win or None)}. If `keep` is a dict,
    the per-order results are stored in it as keep[pair] = [result, ...] in index order.
    """
    pairs = list(pairs)
    tasks = [(order_hash(seed, pair, i), objective, beam_width, max_depth) for pair in pairs for i in range(orders)]
    workers = min(workers, MAX_WORKERS)
    pool = ProcessPoolExecutor(max_workers=workers) if workers > 1 else None
    try:
        # lazy and in task order: a pair is summarised (and reported) as soon as its last order is in
        stream = pool.map(solve_order, tasks, chunksize=4) if pool else map(solve_order, tasks)
        out = {}
        for k, pair in enumerate(pairs):
            per_order = [next(stream) for _ in range(orders)]
            out[pair] = _summarise(per_order, objective)
            if keep is not None:
                keep[pair] = per_order
            if progress:
                print(f'pair {k + 1}/{len(pairs)} done', file=sys.stderr, flush=True)
    finally:
        if pool:
            pool.shutdown()
    return out


# ---------------------------------------------------------------- the table

def _count(n: int, word: str, plural: str | None = None) -> str:
    return f'{n} {word}' if n == 1 else f'{n} {plural or word + "s"}'


def format_table(result: dict[Pair, dict], orders: int, beam_width: int, max_depth: int, objective: str) -> str:
    """The Markdown text of an analysis: no time stamps, the same result gives the same text."""
    with_errors = any(r['errors'] for r in result.values())
    head = ['Hero', 'Monster', 'Cards', 'Orders', 'Wins found', 'Win rate (at least)', 'Fewest turns',
            'Median turns', 'Most hero life', 'Best order']
    if with_errors:
        head.append('Errors')
    lines = [f'Pairs of a hero set and a monster set. {_count(orders, "random start order")} per pair; '
             f'beam search, width {beam_width}, at most {_count(max_depth, "turn")}, objective {objective}.',
             '',
             '| ' + ' | '.join(head) + ' |',
             '|' + '|'.join(['---'] * len(head)) + '|']
    for (hero, monster), r in result.items():
        n_cards = len(characters.CHARACTERS[hero]) + len(characters.CHARACTERS[monster])
        if r['wins']:
            cells = [f'{100 * r["wins"] / r["orders"]:.1f}%', str(min(r['turns'])),
                     f'{statistics.median(r["turns"]):.1f}', f'{max(r["hero"]):.1f}', f'`{r["best"]["hash"]}`']
        else:
            searched = r['orders'] - r['errors']
            said = f'no win found in {_count(searched, "order")}' if searched else 'no order could be searched'
            cells = [said, '-', '-', '-', '-']
        row = [hero, monster, str(n_cards), str(r['orders']), str(r['wins'])] + cells
        if with_errors:
            row.append(str(r['errors']))
        lines.append('| ' + ' | '.join(row) + ' |')
    note = ('The win rate is a lower bound found by the beam search, not a proof. '
            '"No win found" does not mean that no win exists. '
            f'Games longer than {_count(max_depth, "turn")} are not seen.')
    capped = sum(r.get('capped', 0) for r in result.values())
    if capped:
        note += (f' {_count(capped, "search", "searches")} stopped at the cap of {MAX_STATES:,} decks before they '
                 'were finished and are '
                 'counted as "no win found".')
    lines += ['', note]
    return '\n'.join(lines) + '\n'


# ---------------------------------------------------------------- command line

def make_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description='Search random start orders of every hero set against every '
                                            'monster set with the beam search and count the wins found.')
    p.add_argument('--orders', type=int, default=200, help='random start orders per pair (default 200)')
    p.add_argument('--seed', type=int, default=2026)
    p.add_argument('--beam-width', type=int, default=1000)
    p.add_argument('--max-depth', type=int, default=60, help='the most turns of a game that is looked at')
    p.add_argument('--objective', choices=autosolve.OBJECTIVES, default='shortest')
    p.add_argument('--workers', type=int, default=os.cpu_count() or 1, help='processes (default: all cores)')
    p.add_argument('--pairs', nargs='+', metavar='HERO,MONSTER',
                   help='the pairs, each written like warrior,ogre (default: every hero set with every monster set)')
    p.add_argument('--out', help='write the table to this file (Markdown); it is printed in any case')
    p.add_argument('--json', help='write the result of every order to this file')
    return p


def _parse_pairs(parser: argparse.ArgumentParser, texts: list[str] | None) -> list[Pair]:
    if texts is None:
        return all_pairs()
    heroes, monsters = hero_sets(), monster_sets()
    chosen: list[Pair] = []
    for text in texts:
        names = [c.strip() for c in text.split(',')]
        if len(names) != 2 or not all(names):
            parser.error(f'a pair is written HERO,MONSTER, for example warrior,ogre; got {text!r}')
        for name in names:
            if name not in characters.CHARACTERS:
                parser.error(f'unknown character {name!r}; known: {", ".join(characters.CHARACTERS)}')
            if name not in characters.IMPLEMENTED:
                parser.error(f'the character {name!r} is not implemented yet')
        hero, monster = names
        if hero not in heroes:
            parser.error(f'{hero!r} is not a hero set; the hero sets are: {", ".join(heroes)}')
        if monster not in monsters:
            parser.error(f'{monster!r} is not a monster set; the monster sets are: {", ".join(monsters)}')
        if (hero, monster) in chosen:
            parser.error(f'the pair {hero},{monster} is listed twice')
        chosen.append((hero, monster))
    return chosen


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
    chosen = _parse_pairs(parser, args.pairs)
    started = time.monotonic()
    kept: dict[Pair, list[dict]] = {}
    result = analyse(chosen, args.orders, args.seed, args.beam_width, args.max_depth, args.objective, args.workers,
                     progress=True, keep=kept)
    print(f'done in {time.monotonic() - started:.0f} s on {args.workers} worker(s)', file=sys.stderr)
    text = format_table(result, args.orders, args.beam_width, args.max_depth, args.objective)
    print(text)
    if args.out:
        _write(args.out, text)
    if args.json:
        parameters = {'orders': args.orders, 'seed': args.seed, 'beam_width': args.beam_width,
                      'max_depth': args.max_depth, 'objective': args.objective}
        data = {'parameters': parameters, 'pairs': {f'{h},{m}': kept[(h, m)] for h, m in chosen}}
        _write(args.json, simulate.canonical_json(data) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
