"""Guards: find_shortest_by_recursion.py is a solver with arguments and a result file (fast decks only)."""
import json
import os

import pytest

import find_shortest_by_recursion as solver

REFERENCE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'solver_reference')
FAST_HASH = '1A6A2A8A3A'  # 5 cards, about a second


def reference(d_hash):
    with open(os.path.join(REFERENCE_DIR, f'{d_hash}.json'), encoding='utf-8') as f:
        return json.load(f)


def test_solve_matches_the_recorded_old_result():
    # the reference was recorded by the old script, on the same engine, before it became a solver
    ref = reference(FAST_HASH)
    result = solver.solve(FAST_HASH)
    assert result['found'] is True
    assert result['start'] == FAST_HASH
    assert result['max_turns'] == 12
    for key in ('turns', 'hero', 'monster', 'chain'):
        assert result[key] == ref[key], key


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
    assert 'no winning game found with fewer than 1 turns' in capsys.readouterr().out
    assert json.loads(out.read_text(encoding='utf-8'))['found'] is False


def test_out_file_is_written_and_stable(tmp_path):
    first, second = tmp_path / 'a.json', tmp_path / 'b.json'
    assert solver.main(['--hash', FAST_HASH, '--out', str(first)]) == 0
    assert solver.main(['--hash', FAST_HASH, '--out', str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    written = json.loads(first.read_text(encoding='utf-8'))
    assert written['found'] is True and written['chain'] == reference(FAST_HASH)['chain']


def test_result_depends_on_max_turns_as_documented():
    # the search is not exhaustive (visited decks are skipped, the bound is exclusive): pin what it does today
    for max_turns in (8, 9):
        assert solver.solve(FAST_HASH, max_turns)['found'] is False, max_turns
    result = solver.solve(FAST_HASH, 12)
    assert (result['found'], result['turns'], result['hero']) == (True, 8, 1.5)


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
