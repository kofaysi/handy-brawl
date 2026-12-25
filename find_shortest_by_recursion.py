"""
Solve a deck for zero (0) monster life by finding the lowest number of turns
and so the highest life score for hero using recursion.

The search tries every outcome of every turn, so the time grows quickly with the number of cards:
a deck of 5 cards takes about a second, a deck of 7 cards about a minute, a deck of 9 cards much longer.

Examples:
    python find_shortest_by_recursion.py --hash 1A6A2A8A3A
    python find_shortest_by_recursion.py --seed 2026 --deck-index 3 --max-turns 10   # 9 cards: slow
    python find_shortest_by_recursion.py --hash 1A6A2A8A3A --out results/solve-1A6A2A8A3A.json

The search is not exhaustive: it skips the decks it has already visited and its bound shrinks as wins are found,
so the result can depend on --max-turns (a larger value can even give a longer game). The default 12 is the value
of the old script.

Only the cards 1-9 (the warrior and the ogre), each card once, can be solved.
The result file is a pure function of (hash, max-turns, engine code): no time stamps, so two runs are
byte-identical. The time taken is printed only.
"""

import argparse
import os
import pprint
import sys
import time

import deck
import handybrawl as hb
import simulate

DEFAULT_MAX_TURNS = 12


class SearchState:
    """What the recursion shares: the start deck and the best (shortest) winning game found so far."""

    def __init__(self, start, winner_game_length):
        self.start = start
        self.winner_game_length = winner_game_length
        self.winner = None  # the final deck of the best game, None while no winning game has been found


def play_card_recursive(deck, state):
    decks_new = hb.play_card(deck)

    decks_new.sort(key=lambda d: (hb.get_status(d).get('hero'), -hb.get_status(d).get('monster')), reverse=True)

    for deck_i in decks_new:
        deck_i_new = hb.make_copy(deck_i)
        deck_i_new.cards = hb.back_shift(deck_i_new.cards)
        status = hb.get_status(deck_i)

        if deck_i_new.hash_str not in hb.game_turns and deck_i_new.hash_str != state.start.hash_str:
            hb.game_turns[deck_i_new.hash_str] = deck.hash_str
            game_deck_i_new = hb.recreate_game(deck_i_new.hash_str)
            # hb.report_game_status(game_deck_i_new)

            if status.get('hero') == 0 or status.get('monster') == 0:
                # a win needs a hero left: all cards exhausted at once is a LOSS (R13, book p. 5),
                # the same rule as in game.py (outcome = 'win' if monster == 0 and hero > 0)
                if status.get('monster') == 0 and status.get('hero') > 0:
                    hb.report_game_status(game_deck_i_new)
                    if len(game_deck_i_new) - 1 < state.winner_game_length:
                        state.winner_game_length = len(game_deck_i_new) - 1
                        state.winner = hb.make_copy(deck_i_new)
            elif len(game_deck_i_new) < state.winner_game_length:
                # print(len(game_deck_i_new) - 1)
                try:
                    # make a new turn with the deck, expect +1 on len(recreate_game())
                    play_card_recursive(deck_i_new, state)
                except RecursionError:
                    print(deck_i_new.hash_str, ':', status, 'recursion overflow')
    return state.winner


def solve(start_hash, max_turns=DEFAULT_MAX_TURNS):
    """
    Search the game with the least turns and, among those, the highest life of the hero.
    The search looks at the games shorter than `max_turns` turns (as the old script did with its 12).

    :param start_hash: the hash of the start deck, e.g. '1A6A2A8A3A'
    :param max_turns: the bound of the search
    :return: {'start', 'max_turns', 'found', 'turns', 'hero', 'monster', 'chain'}; `chain` is the list of the
             deck hashes of the best game, from the start deck to the final one ([] and None values if not found)
    :raises ValueError: if the hash is not a deck that can be solved
    """
    start_hash = deck.validate_hash(start_hash.strip().upper())
    hb.game_turns.clear()  # the chain of decks of the previous search must not leak into this one
    state = SearchState(deck.Deck(start_hash), max_turns)
    print('Searching for the first possible winning outcome. '
          'Then searching further for the solution with the highest hero\'s life.')

    winner = play_card_recursive(state.start, state)

    result = {'start': start_hash, 'max_turns': max_turns, 'found': winner is not None,
              'turns': None, 'hero': None, 'monster': None, 'chain': []}
    if winner is not None:
        chain = hb.recreate_game(winner.hash_str)
        status = hb.get_status(winner)
        result.update(turns=len(chain) - 1, hero=status['hero'], monster=status['monster'], chain=chain)
    return result


def make_parser():
    p = argparse.ArgumentParser(
        description='Find the game with the least turns and the highest hero life, that exhausts the monster.')
    p.add_argument('--hash', metavar='HASH', help='the start deck, e.g. 1A6A2A8A3A (cards 1-9, each card once)')
    p.add_argument('--seed', type=int, help='seed of the run, with --deck-index: the same deck as simulate.py')
    p.add_argument('--deck-index', type=int, help='number of the deck of the seed, with --seed')
    p.add_argument('--max-turns', type=int, default=DEFAULT_MAX_TURNS,
                   help=f'search the games with fewer than this number of turns (default {DEFAULT_MAX_TURNS}); '
                        'the search is not exhaustive, so the result can depend on this value')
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
    try:
        start_hash = deck.validate_hash(start_hash.strip().upper())
    except ValueError as e:
        parser.error(str(e))

    t_start = time.time()
    result = solve(start_hash, args.max_turns)
    t_end = time.time()

    if result['found']:
        print('The game with the least turns and the highest hero life flows the following:')
        pprint.pprint(result['chain'])
        print(f"{result['turns']} turns, hero life {result['hero']}, monster life {result['monster']}")
    else:
        print(f'no winning game found with fewer than {args.max_turns} turns '
              '(the search skips decks it has already visited, so a different --max-turns may find one)')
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
