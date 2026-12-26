"""
Solve a deck for zero (0) monster life by finding the lowest number of turns
and so the highest life score for hero.

This script keeps its name, its arguments and its result file. The search itself is autosolve.solve(): an exact
breadth-first search over decks that plays by the menu of the game (the monster may not "do nothing" when it
has another outcome). The old depth-first search was not exhaustive and offered the monster "do nothing", so its
games could not be played; see docs/study/2026-12-26-solver-state-space.md.

The time grows quickly with the number of cards: a deck of 5 cards takes about a second, 6 cards about 10 seconds,
7 cards or more can be too much for an exact search. For big decks use `autosolve.py --method beam`.

Examples:
    python find_shortest_by_recursion.py --hash 1A6A2A8A3A
    python find_shortest_by_recursion.py --hash 1A6A2A8A3A --max-turns 9
    python find_shortest_by_recursion.py --hash 1A6A2A8A3A --out results/solve-1A6A2A8A3A.json

--max-turns: only the games with FEWER turns than this are looked at (default 12).
Only the cards 1-9 (the warrior and the ogre), each card once, can be solved.
The result file is a pure function of (hash, max-turns, engine code): no time stamps, so two runs are
byte-identical. The time taken is printed only.
"""

import argparse
import os
import pprint
import sys
import time

import autosolve
import deck
import simulate

DEFAULT_MAX_TURNS = 12


def solve(start_hash, max_turns=DEFAULT_MAX_TURNS, max_states=autosolve.DEFAULT_MAX_STATES):
    """
    Search the game with the least turns and, among those, the highest life of the hero.
    The search looks at the games shorter than `max_turns` turns.

    :param start_hash: the hash of the start deck, e.g. '1A6A2A8A3A'
    :param max_turns: the bound of the search (the games with fewer turns are looked at)
    :param max_states: the search stops after this many decks; the result then has `'proven': False`
    :return: {'start', 'max_turns', 'found', 'turns', 'hero', 'monster', 'chain'}; `chain` is the list of the
             deck hashes of the best game, from the start deck to the final one ([] and None values if not found).
             The key `proven` (False) is there only when the search was stopped by `max_states`: it is left out
             of an exact result, so the recorded baselines stay the same.
    :raises ValueError: if the hash is not a deck that can be solved
    """
    sol = autosolve.solve(start_hash, 'shortest', max_states=max_states, max_depth=max_turns - 1)
    result = {'start': sol.start, 'max_turns': max_turns, 'found': sol.found, 'turns': sol.turns,
              'hero': sol.hero, 'monster': sol.monster, 'chain': list(sol.chain)}
    if not sol.proven:
        result['proven'] = False
        result['states'] = sol.states
    return result


def make_parser():
    p = argparse.ArgumentParser(
        description='Find the game with the least turns and the highest hero life, that exhausts the monster.')
    p.add_argument('--hash', metavar='HASH', help='the start deck, e.g. 1A6A2A8A3A (cards 1-9, each card once)')
    p.add_argument('--seed', type=int, help='seed of the run, with --deck-index: the same deck as simulate.py')
    p.add_argument('--deck-index', type=int, help='number of the deck of the seed, with --seed')
    p.add_argument('--max-turns', type=int, default=DEFAULT_MAX_TURNS,
                   help=f'search the games with fewer than this number of turns (default {DEFAULT_MAX_TURNS})')
    p.add_argument('--max-states', type=int, default=autosolve.DEFAULT_MAX_STATES,
                   help='stop after this many decks; the result is then not proven '
                        f'(default {autosolve.DEFAULT_MAX_STATES})')
    p.add_argument('--out', help='write the result as JSON to this file')
    return p


def main(argv=None):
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
    if args.out is not None and not args.out.strip():
        parser.error('--out needs a file name')
    if args.max_turns < 1:
        parser.error('--max-turns must be at least 1')
    if args.max_states < 1:
        parser.error('--max-states must be at least 1')
    try:
        start_hash = deck.validate_hash(start_hash.strip().upper())
    except ValueError as e:
        parser.error(str(e))

    t_start = time.time()
    result = solve(start_hash, args.max_turns, args.max_states)
    t_end = time.time()

    if result['found']:
        print('The game with the least turns and the highest hero life flows the following:')
        pprint.pprint(result['chain'])
        print(f"{autosolve._turns(result['turns'])}, hero life {result['hero']}, monster life {result['monster']}")
        if result.get('proven') is False:
            print(f"not proven: the search stopped at {result['states']} decks, a better game may exist")
    elif result.get('proven') is False:
        print(f"no winning game found, but not proven: the search stopped at {result['states']} decks "
              '(raise --max-states, or use autosolve.py --method beam)')
    else:
        print(f'no winning game found with fewer than {autosolve._turns(args.max_turns)} '
              '(the search is exact: there is none inside this bound)')
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(simulate.canonical_json(result) + '\n')
        print('result written to', args.out)
    # print the time of the search in milliseconds (printed only: it is not part of the result file)
    print('The time of execution of above program is :', (t_end - t_start) * 10**3, 'ms')
    return 0


if __name__ == '__main__':
    sys.exit(main())
