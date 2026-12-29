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

import sys
from concurrent.futures import ProcessPoolExecutor

import autosolve
import cards
import characters
import simulate

Pair = tuple[str, str]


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
        sol = autosolve.solve_beam(start_hash, objective, beam_width, max_depth)
    except Exception as e:   # noqa: BLE001 - one bad order must not stop the run
        return {'hash': start_hash, 'outcome': 'error', 'turns': None, 'hero': None, 'states': None,
                'error': f'{type(e).__name__}: {e}'}
    if sol.found:
        return {'hash': start_hash, 'outcome': 'win', 'turns': sol.turns, 'hero': sol.hero, 'states': sol.states}
    return {'hash': start_hash, 'outcome': 'no_win', 'turns': None, 'hero': None, 'states': sol.states}


def _summarise(results: list[dict]) -> dict:
    wins = [r for r in results if r['outcome'] == 'win']
    best = min(enumerate(wins), key=lambda iw: (iw[1]['turns'], -iw[1]['hero'], iw[0]), default=(None, None))[1]
    return {
        'orders': len(results),
        'wins': len(wins),
        'no_win': sum(r['outcome'] == 'no_win' for r in results),
        'errors': sum(r['outcome'] == 'error' for r in results),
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
    pool = ProcessPoolExecutor(max_workers=workers) if workers > 1 else None
    try:
        # lazy and in task order: a pair is summarised (and reported) as soon as its last order is in
        stream = pool.map(solve_order, tasks, chunksize=4) if pool else map(solve_order, tasks)
        out = {}
        for k, pair in enumerate(pairs):
            per_order = [next(stream) for _ in range(orders)]
            out[pair] = _summarise(per_order)
            if keep is not None:
                keep[pair] = per_order
            if progress:
                print(f'pair {k + 1}/{len(pairs)} done', file=sys.stderr, flush=True)
    finally:
        if pool:
            pool.shutdown()
    return out
