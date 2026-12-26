"""Guards: find_shortest_by_recursion.py is a solver with arguments and a result file (fast decks only)."""
import json
import os

import pytest

import autosolve
import deck
import find_shortest_by_recursion as solver

REFERENCE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'solver_reference')
FAST_HASH = '1A6A2A8A3A'  # 5 cards, about a second


def reference(d_hash):
    with open(os.path.join(REFERENCE_DIR, f'{d_hash}.json'), encoding='utf-8') as f:
        return json.load(f)


def test_solve_agrees_with_the_recorded_old_result_on_turns_and_hero():
    # the reference was recorded by the old depth-first script. Its chain is not compared: one step of it was a
    # "monster does nothing" that the game menu forbids. The number of turns and the life are the same.
    ref = reference(FAST_HASH)
    result = solver.solve(FAST_HASH)
    assert result['found'] is True
    assert result['start'] == FAST_HASH
    assert result['max_turns'] == 12
    for key in ('turns', 'hero', 'monster'):
        assert result[key] == ref[key], key


def test_solution_chain_is_a_legal_game():
    chain = solver.solve(FAST_HASH)['chain']
    assert chain[0] == FAST_HASH and len(chain) == 9
    for here, after in zip(chain, chain[1:], strict=False):
        assert after in {d.hash_str for d in autosolve.successors(deck.Deck(here))}


def test_already_finished_start_deck_needs_zero_turns(capsys):
    result = solver.solve('1A6C')
    assert (result['found'], result['turns'], result['chain']) == (True, 0, ['1A6C'])
    solver.main(['--hash', '1A6C'])
    assert '0 turns, hero life 1.0' in capsys.readouterr().out


def test_message_has_the_right_singular_and_plural(capsys):
    assert autosolve._turns(1) == '1 turn' and autosolve._turns(2) == '2 turns'
    solver.main(['--hash', FAST_HASH, '--max-turns', '1'])
    out = capsys.readouterr().out
    assert 'fewer than 1 turn ' in out and '1 turns' not in out


def test_solve_twice_gives_the_same_result():
    # the module state (the chain of decks hb.game_turns) must not leak from one call to the next
    assert solver.solve(FAST_HASH) == solver.solve(FAST_HASH)


def test_no_win_inside_the_limit_is_reported():
    result = solver.solve(FAST_HASH, max_turns=1)
    assert result['found'] is False
    assert result['chain'] == []
    assert result['turns'] is None and result['hero'] is None and result['monster'] is None


@pytest.mark.parametrize('bad', ['1A1A', '', '10A6A'])
def test_bad_hash_exits_2(bad):
    with pytest.raises(SystemExit) as e:
        solver.main(['--hash', bad])
    assert e.value.code == 2


def test_hash_or_seed_is_required():
    with pytest.raises(SystemExit) as e:
        solver.main([])
    assert e.value.code == 2


def test_no_win_exits_0_with_a_message(capsys, tmp_path):
    out = tmp_path / 'r.json'
    assert solver.main(['--hash', FAST_HASH, '--max-turns', '1', '--out', str(out)]) == 0
    assert 'no winning game found with fewer than 1 turn ' in capsys.readouterr().out
    assert json.loads(out.read_text(encoding='utf-8'))['found'] is False


def test_out_file_is_written_and_stable(tmp_path):
    first, second = tmp_path / 'a.json', tmp_path / 'b.json'
    assert solver.main(['--hash', FAST_HASH, '--out', str(first)]) == 0
    assert solver.main(['--hash', FAST_HASH, '--out', str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    written = json.loads(first.read_text(encoding='utf-8'))
    assert written['found'] is True and written['turns'] == 8 and len(written['chain']) == 9


def test_max_turns_is_an_exact_bound():
    # the search is exact now: it looks at the games of FEWER than max_turns turns, and the best game takes 8
    assert solver.solve(FAST_HASH, 8)['found'] is False
    for max_turns in (9, 12):
        result = solver.solve(FAST_HASH, max_turns)
        assert (result['found'], result['turns'], result['hero']) == (True, 8, 1.5), max_turns


def test_empty_out_name_exits_2():
    with pytest.raises(SystemExit) as e:
        solver.main(['--hash', FAST_HASH, '--out', ''])
    assert e.value.code == 2


def test_all_cards_exhausted_is_not_a_win():
    # R13 (book p. 5): when all cards are exhausted at once, the game is a LOSS (as game.py plays it).
    # 1D7D has both sides exhausted in one turn: the old search counted that as a win.
    result = solver.solve('1D7D')
    assert result['found'] is False
    assert result['chain'] == []


def test_capped_search_is_not_reported_as_exact(capsys, tmp_path):
    # review finding: a search stopped by the cap on decks must never say "there is none"
    result = solver.solve(FAST_HASH, max_states=50)
    assert result['found'] is False and result['proven'] is False
    out = tmp_path / 'r.json'
    assert solver.main(['--hash', FAST_HASH, '--max-states', '50', '--out', str(out)]) == 0
    text = capsys.readouterr().out
    assert 'not proven' in text and 'there is none' not in text
    assert json.loads(out.read_text(encoding='utf-8'))['proven'] is False


def test_proven_result_has_no_proven_key_so_the_baselines_stay_the_same():
    result = solver.solve(FAST_HASH)
    assert 'proven' not in result
    assert 'proven' not in solver.solve(FAST_HASH, max_turns=1)


def test_found_but_not_proven_is_said(capsys):
    # the cap stops the search inside the layer of the first win: it is a win, but maybe not the best one
    result = solver.solve('1A6A2A7A3A', max_states=15000)
    assert result['found'] is True and result['proven'] is False
    solver.main(['--hash', '1A6A2A7A3A', '--max-states', '15000'])
    assert 'not proven' in capsys.readouterr().out
