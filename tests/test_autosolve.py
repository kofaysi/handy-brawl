"""Guards: autosolve.py solves a deck exactly (breadth-first search over decks)."""
import json
import os
import subprocess
import sys

import pytest

import autosolve
import deck
import handybrawl as hb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def brute(start_hash, limit):
    """A plain search without any visited set: every path of at most `limit` turns.
    Returns the list of (turns, hero) of every win reached (the same win may be listed many times)."""
    wins = []

    def walk(d, turns):
        if turns == limit:
            return
        for outcome in hb.play_card(d):
            nxt = hb.make_copy(outcome)
            nxt.cards = hb.back_shift(nxt.cards)
            status = hb.get_status(nxt)
            if status['hero'] == 0 or status['monster'] == 0:
                if status['monster'] == 0 and status['hero'] > 0:
                    wins.append((turns + 1, status['hero']))
                continue
            walk(nxt, turns + 1)

    walk(deck.Deck(start_hash), 0)
    return wins


def shortest_of(wins):
    least = min(t for t, _ in wins)
    return least, max(h for t, h in wins if t == least)


def safest_of(wins):
    best = max(h for _, h in wins)
    return best, min(t for t, h in wins if h == best)


@pytest.mark.parametrize('h, limit, turns, hero', [('1A6A', 6, 6, 0.5), ('1A2A6A', 3, 3, 1.5)])
def test_tiny_deck_matches_a_plain_search(h, limit, turns, hero):
    assert shortest_of(brute(h, limit)) == (turns, hero)
    sol = autosolve.solve(h, 'shortest')
    assert (sol.found, sol.proven, sol.turns, sol.hero) == (True, True, turns, hero)
    assert sol.chain[0] == h and len(sol.chain) == turns + 1
    assert sol.monster == 0


def test_safest_matches_a_plain_search_inside_a_depth_bound():
    best_hero, turns = safest_of(brute('1A6A2A', 7))
    sol = autosolve.solve('1A6A2A', 'safest', max_depth=7)
    assert (sol.hero, sol.turns) == (best_hero, turns)
    assert sol.proven is True


@pytest.mark.slow
def test_known_numbers_of_the_5_card_deck():
    assert autosolve.solve('1A6A2A8A3A', 'shortest').turns == 8
    assert autosolve.solve('1A6A2A8A3A', 'safest').hero == 3.0


def test_already_won_deck_needs_zero_turns():
    assert hb.get_status(deck.Deck('1A6C')) == {'hero': 1.0, 'monster': 0.0}
    sol = autosolve.solve('1A6C')
    assert (sol.found, sol.proven, sol.turns, sol.chain) == (True, True, 0, ('1A6C',))


def test_deck_without_a_win_is_proven_unwinnable_when_exhausted():
    # the only hero card is exhausted: a loss before any card is played
    sol = autosolve.solve('1C6A')
    assert (sol.found, sol.proven, sol.turns, sol.chain) == (False, True, None, ())


def test_cap_stops_without_a_false_proof():
    sol = autosolve.solve('1A6A2A7A3A', 'safest', max_states=500)
    assert sol.proven is False
    assert sol.states >= 500
    # nothing can win in 2 turns: a statement inside the bound, so it is proven
    short = autosolve.solve('1A6A2A7A3A', 'shortest', max_depth=2)
    assert (short.found, short.proven) == (False, True)


def test_result_does_not_depend_on_hash_seed():
    code = ("import json, autosolve; "
            "print(json.dumps(autosolve.solve('1A6A2A', 'safest').to_dict(), sort_keys=True))")
    outputs = []
    for seed in ('1', '2'):
        env = dict(os.environ, PYTHONHASHSEED=seed, PYTHONPATH=ROOT)
        run = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, env=env, cwd=ROOT)
        assert run.returncode == 0, run.stderr
        outputs.append(run.stdout)
    assert outputs[0] == outputs[1]
    assert json.loads(outputs[0])['found'] is True


def test_invalid_hash_is_refused():
    with pytest.raises(ValueError):
        autosolve.solve('10A6A')
    with pytest.raises(ValueError):
        autosolve.solve('1A1A')


def test_objectives_are_checked():
    with pytest.raises(ValueError):
        autosolve.solve('1A6A', 'fastest')
