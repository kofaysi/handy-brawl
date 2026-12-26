"""
Solve a deck by itself: the line with the fewest turns (`shortest`) or the line that ends with the most hero life
(`safest`).

The rulebook forces the monster (it takes the first row that changes something, the closest or furthest target);
every real choice belongs to the one player. So a deck is a puzzle for one player, and the deck hash is the
whole state of it. The search is a breadth-first search over decks with one "seen" set: the first visit of a deck
is by a shortest path, so a later arrival can only be longer.
One detail: game.play() does not record the start deck in hb.game_turns, so the game accepts one return to the
start deck; the search never goes back to it, because a return can only make a line longer. The optimum is the same.

A result says whether it is `proven`: the exact optimum (inside `max_depth`, when one is given). A search that
stopped at `max_states` decks proves nothing.
"""

import argparse
import math
import os
import random
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass

import deck
import game
import handybrawl as hb
import simulate

OBJECTIVES = ('shortest', 'safest')
DEFAULT_MAX_STATES = 1_000_000


@dataclass(frozen=True)
class Solution:
    start: str                    # the start deck hash
    objective: str                # 'shortest' or 'safest'
    found: bool                   # a winning game has been found
    proven: bool                  # the answer is the exact optimum (inside max_depth), see the module text
    turns: int | None             # turns of the game found
    hero: float | None            # hero life at the end of the game found
    monster: float | None         # monster life at the end of the game found (0 for a win)
    chain: tuple[str, ...]        # the deck hashes from the start deck to the final one, () if not found
    states: int                   # distinct decks seen
    depth: int                    # the number of layers (turns) that have been expanded

    def to_dict(self) -> dict:
        d = dict(self.__dict__)
        d['chain'] = list(self.chain)
        return d


def after_turn(d: deck.Deck) -> deck.Deck:
    """A fresh deck with the cards of `d` after its top card went to the bottom (as game.play does after a choice).
    The copy has no `prev` and no `actions`: a search keeps many decks and must not keep their histories alive."""
    return deck.Deck([[card[0], card[1]] for card in hb.back_shift(d.cards)])


def successors(d: deck.Deck) -> list[deck.Deck]:
    """
    The decks that can follow the deck `d` at the start of the next turn: the options of the menu of game.play(),
    in its order. The monster may not choose "do nothing" when it has another outcome (game.order_menu).
    """
    outcomes = hb.play_card(d)
    lowest = game.order_menu(outcomes)
    return [after_turn(o) for o in outcomes[lowest:]]


def outcome(status: dict) -> str | None:
    """'win', 'loss' or None (the game goes on). All cards exhausted at once is a loss (book p. 5)."""
    if status['monster'] == 0 and status['hero'] > 0:
        return 'win'
    if status['hero'] == 0 or status['monster'] == 0:
        return 'loss'
    return None


def _chain(parent: dict, last: str) -> tuple[str, ...]:
    chain = []
    while last is not None:
        chain.append(last)
        last = parent[last]
    return tuple(reversed(chain))


def _answer(start, objective, parent, wins, states, depth, proven) -> Solution:
    if not wins:
        return Solution(start, objective, False, proven, None, None, None, (), states, depth)
    if objective == 'shortest':
        best = min(wins, key=lambda w: (w[2], -w[1]))
    else:
        best = min(wins, key=lambda w: (-w[1], w[2]))
    final, hero, turns = best
    monster = hb.get_status(deck.Deck(final))['monster']
    return Solution(start, objective, True, proven, turns, hero, monster, _chain(parent, final), states, depth)


def _check(start_hash: str, objective: str) -> str:
    if objective not in OBJECTIVES:
        raise ValueError(f'Unknown objective {objective!r}. Use one of: {", ".join(OBJECTIVES)}.')
    return deck.validate_hash(start_hash.strip().upper())


def _search(start_hash, objective, max_states, max_depth, prune=None) -> tuple:
    """
    The layered search. `prune(layer) -> layer` (optional) cuts a layer before it is expanded (beam search).

    :return: (start_hash, parent map, wins, depth, capped); wins are (hash, hero, turns) in discovery order
    """
    start = deck.Deck(start_hash)
    parent = {start_hash: None}
    wins = []
    status = hb.get_status(start)
    first = outcome(status)
    if first == 'win':
        wins.append((start_hash, status['hero'], 0))
    layer = [start] if first is None else []
    depth = 0
    capped = False
    while layer and (max_depth is None or depth < max_depth):
        if objective == 'shortest' and wins:
            break
        following = []
        for d in layer:
            for new in successors(d):
                key = new.hash_str
                if key in parent:
                    continue
                if len(parent) >= max_states:
                    capped = True
                    break
                parent[key] = d.hash_str
                status = hb.get_status(new)
                result = outcome(status)
                if result == 'win':
                    wins.append((key, status['hero'], depth + 1))
                elif result is None:
                    following.append(new)
            if capped:
                break
        depth += 1
        if capped:
            break
        layer = prune(following) if prune else following
    return start_hash, parent, wins, depth, capped


def solve(start_hash: str, objective: str = 'shortest', max_states: int = DEFAULT_MAX_STATES,
          max_depth: int | None = None) -> Solution:
    """
    Search the game exactly.

    :param start_hash: the start deck, e.g. '1A6A2A8A3A' (cards 1-9, each card once)
    :param objective: 'shortest' (fewest turns, then the most hero life) or
                      'safest' (the most hero life, then the fewest turns)
    :param max_states: stop after this many distinct decks (the result is then not proven)
    :param max_depth: look at games of at most this many turns (the result is then exact inside this bound)
    :raises ValueError: for a hash that cannot be solved or an unknown objective
    """
    start_hash = _check(start_hash, objective)
    start_hash, parent, wins, depth, capped = _search(start_hash, objective, max_states, max_depth)
    return _answer(start_hash, objective, parent, wins, len(parent), depth, proven=not capped)


def default_score(d: deck.Deck) -> tuple[float, float]:
    """The score of a deck for the beam search, lower is better: the monster's life, then minus the hero's life."""
    status = hb.get_status(d)
    return status['monster'], -status['hero']


def solve_beam(start_hash: str, objective: str = 'shortest', beam_width: int = 1000, max_depth: int = 60,
               max_states: int = DEFAULT_MAX_STATES,
               score: Callable[[deck.Deck], tuple] = default_score) -> Solution:
    """
    Beam search: the exact layered search, but only the `beam_width` decks with the lowest `score` of each layer go
    on (a stable sort: the engine's order breaks ties, so the result is deterministic). It is fast and gives a
    line for decks that are too big for solve(), but it can miss the best line or any line: `proven` is always False.

    :raises ValueError: for a hash that cannot be solved, an unknown objective or a width below 1
    """
    if beam_width < 1:
        raise ValueError('The beam width must be at least 1.')
    start_hash = _check(start_hash, objective)

    def prune(layer):
        return sorted(layer, key=score)[:beam_width]

    start_hash, parent, wins, depth, _ = _search(start_hash, objective, max_states, max_depth, prune)
    return _answer(start_hash, objective, parent, wins, len(parent), depth, proven=False)


def game_score(objective: str, result: str | None, turns: int, status: dict) -> float:
    """
    The score of a whole game for NRPA (higher is better). A win beats everything else: `shortest` rewards few
    turns, then hero life; `safest` rewards hero life, then few turns. A game that is not won scores minus the
    monster's life (nearer to a win is better).
    """
    if result == 'win':
        if objective == 'shortest':
            return 1000 - 10 * turns + status['hero']
        return 1000 + 10 * status['hero'] - 0.01 * turns
    return -status['monster']


NRPA_ALPHA = 1.0
NRPA_MAX_CACHE = 200_000


def _softmax(weights: list[float]) -> list[float]:
    top = max(weights)
    e = [math.exp(w - top) for w in weights]
    total = sum(e)
    return [x / total for x in e]


def solve_nrpa(start_hash: str, objective: str = 'shortest', level: int = 3, iterations: int = 20, seed: int = 0,
               max_rollouts: int | None = None, max_turns: int = 60) -> Solution:
    """
    Nested rollout policy adaptation: random games whose choices are learned from the best game found so far.
    A policy maps a move (deck before the turn, deck after the turn) to a weight; a rollout plays one game by
    choosing among the menu options with the probability exp(weight); level L repeats level L-1 `iterations` times
    and pulls the policy toward the best game. The answer is the best game of the whole run. `proven` is always
    False. Only random.Random(seed) is used, so the same arguments give the same line.
    A run plays iterations ** level games (8,000 by default); `max_rollouts` (default: no cap) cuts it shorter.

    :raises ValueError: for a hash that cannot be solved, an unknown objective or a bad number
    """
    start_hash = _check(start_hash, objective)
    if level < 0 or iterations < 1 or (max_rollouts is not None and max_rollouts < 1) or max_turns < 1:
        raise ValueError('level must be 0 or more; iterations, max_rollouts and max_turns at least 1.')
    start = deck.Deck(start_hash)
    status = hb.get_status(start)
    first = outcome(status)
    if first is not None:
        won = first == 'win'
        return Solution(start_hash, objective, won, False, 0 if won else None, status['hero'] if won else None,
                        status['monster'] if won else None, (start_hash,) if won else (), 1, 0)

    rng = random.Random(seed)
    menus: dict[str, list[deck.Deck]] = {}
    known: set[str] = set()
    rollouts = 0
    best = {'score': -math.inf}

    def menu(d):
        key = d.hash_str
        if key not in menus:
            if len(menus) >= NRPA_MAX_CACHE:
                menus.clear()
            menus[key] = successors(d)
            known.add(key)
        return menus[key]

    def rollout(policy):
        d, here = start, start_hash
        visited = {start_hash}
        steps, chain = [], [start_hash]
        result, st = None, status
        while len(steps) < max_turns:
            options = [o for o in menu(d) if o.hash_str not in visited]
            if not options:
                break
            hashes = [o.hash_str for o in options]
            probs = _softmax([policy.get((here, h), 0.0) for h in hashes])
            x, k = rng.random(), len(options) - 1
            for j, p in enumerate(probs):
                x -= p
                if x < 0:
                    k = j
                    break
            steps.append((here, hashes, k))
            d, here = options[k], hashes[k]
            visited.add(here)
            chain.append(here)
            st = hb.get_status(d)
            result = outcome(st)
            if result:
                break
        score = game_score(objective, result, len(steps), st)
        if score > best['score']:
            best.update(score=score, result=result, turns=len(steps), status=st, chain=tuple(chain))
        return score, steps

    def adapt(policy, steps):
        new = dict(policy)
        for here, hashes, k in steps:
            probs = _softmax([policy.get((here, h), 0.0) for h in hashes])
            new[(here, hashes[k])] = new.get((here, hashes[k]), 0.0) + NRPA_ALPHA
            for h, p in zip(hashes, probs, strict=True):
                new[(here, h)] = new.get((here, h), 0.0) - NRPA_ALPHA * p
        return new

    def nrpa(lvl, policy):
        nonlocal rollouts
        if lvl == 0:
            rollouts += 1
            return rollout(policy)
        policy = dict(policy)
        top = (-math.inf, [])
        for _ in range(iterations):
            if max_rollouts is not None and rollouts >= max_rollouts:
                break
            result = nrpa(lvl - 1, policy)
            if result[0] >= top[0]:
                top = result
            policy = adapt(policy, top[1])
        return top

    nrpa(level, {})
    if best.get('result') == 'win':
        st = best['status']
        return Solution(start_hash, objective, True, False, best['turns'], st['hero'], st['monster'],
                        best['chain'], len(known), best['turns'])
    return Solution(start_hash, objective, False, False, None, None, None, (), len(known), best.get('turns', 0))


def chooser(solution: Solution) -> Callable[[game.Menu], int]:
    """
    A `choose(menu)` for game.play() that follows the game of `solution`: it takes the menu index whose outcome
    leads to the next deck of the chain. A menu that is not on the line is an error, never a silent other choice.
    """
    chain = solution.chain

    def choose(menu: game.Menu) -> int:
        here = menu.played.hash_str
        if here not in chain or here == chain[-1]:
            raise LookupError(f'The deck {here} is not on the line of the solution (start {solution.start}).')
        want = chain[chain.index(here) + 1]
        for i in menu.candidates:
            if after_turn(menu.decks[i]).hash_str == want:
                return i
        raise LookupError(f'No menu option of the deck {here} leads to {want}.')

    return choose


def _turns(n: int) -> str:
    return f'{n} turn' if n == 1 else f'{n} turns'


def _report(sol: Solution, max_depth: int | None, method: str = 'bfs') -> str:
    stopped = f'not proven: stopped at {sol.states} decks' if method == 'bfs' \
        else f'not proven: {method} search, {sol.states} decks seen'
    if sol.found:
        if not sol.proven:
            note = stopped
        elif max_depth is not None:
            note = f'proven inside {_turns(max_depth)}'
        else:
            note = 'proven'
        return f'found a win in {_turns(sol.turns)}, hero life {sol.hero} ({note})'
    if sol.proven:
        inside = f' inside {_turns(max_depth)}' if max_depth is not None else ''
        return f'no win exists{inside} (proven)'
    return f'no win found ({stopped})'


def make_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description='Solve a deck by itself: the game with the fewest turns, or the one that ends with the most '
                    'hero life.')
    p.add_argument('--hash', metavar='HASH', help='the start deck, e.g. 1A6A2A8A3A (cards 1-9, each card once)')
    p.add_argument('--seed', type=int, help='seed of the run, with --deck-index: the same deck as simulate.py')
    p.add_argument('--deck-index', type=int, help='number of the deck of the seed, with --seed')
    p.add_argument('--objective', choices=OBJECTIVES, default='shortest',
                   help='shortest: fewest turns; safest: most hero life (default shortest)')
    p.add_argument('--method', choices=('bfs', 'beam', 'nrpa'), default='bfs',
                   help='bfs: exact (default); beam and nrpa: fast, not proven')
    p.add_argument('--level', type=int, default=3, help='nesting level of --method nrpa (default 3)')
    p.add_argument('--iterations', type=int, default=20, help='iterations per level of --method nrpa (default 20)')
    p.add_argument('--rollouts', type=int, default=None,
                   help='most games played by --method nrpa (default: all of iterations ** level)')
    p.add_argument('--search-seed', type=int, default=0, help='random seed of --method nrpa (default 0)')
    p.add_argument('--beam-width', type=int, default=1000, help='decks kept per layer by --method beam (default 1000)')
    p.add_argument('--max-states', type=int, default=DEFAULT_MAX_STATES,
                   help=f'stop after this many decks (default {DEFAULT_MAX_STATES}); the result is then not proven')
    p.add_argument('--max-depth', type=int, help='look only at games of at most this many turns')
    p.add_argument('--play', action='store_true', help='play the game found, as a human game is printed')
    p.add_argument('--out', help='write the result as JSON to this file')
    return p


def main(argv=None) -> int:
    parser = make_parser()
    args = parser.parse_args(argv)
    if args.hash is not None:
        if args.seed is not None or args.deck_index is not None:
            parser.error('use either --hash or --seed with --deck-index, not both')
        start_hash = args.hash
    elif args.seed is not None and args.deck_index is not None:
        start_hash = simulate.random_deck_hash(args.seed, args.deck_index)
    else:
        parser.error('give the deck: --hash HASH, or --seed S with --deck-index I')
    if args.max_states < 1:
        parser.error('--max-states must be at least 1')
    if args.beam_width < 1:
        parser.error('--beam-width must be at least 1')
    if args.max_depth is not None and args.max_depth < 1:
        parser.error('--max-depth must be at least 1')
    if args.out is not None and not args.out.strip():
        parser.error('--out needs a file name')
    try:
        start_hash = _check(start_hash, args.objective)
    except ValueError as e:
        parser.error(str(e))

    t_start = time.time()
    if args.method == 'beam':
        sol = solve_beam(start_hash, args.objective, args.beam_width, args.max_depth or 60, args.max_states)
    elif args.method == 'nrpa':
        try:
            sol = solve_nrpa(start_hash, args.objective, args.level, args.iterations, args.search_seed,
                             args.rollouts, args.max_depth or 60)
        except ValueError as e:
            parser.error(str(e))
    else:
        sol = solve(start_hash, args.objective, args.max_states, args.max_depth)
    t_end = time.time()

    print(_report(sol, args.max_depth, args.method))
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(simulate.canonical_json(sol.to_dict()) + '\n')
        print('result written to', args.out)
    if args.play and sol.found:
        import play_a_game  # only here: it is the printer of a human game
        game.play(deck.Deck(sol.start), chooser(sol), play_a_game.Printer())
    # the time is printed only: it is not part of the result file
    print(f'The time of the search: {(t_end - t_start) * 1000:.0f} ms')
    return 0 if sol.found else 1


if __name__ == '__main__':
    sys.exit(main())
