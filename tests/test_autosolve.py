"""Guards: autosolve.py solves a deck exactly (breadth-first search over decks)."""
import json
import os
import subprocess
import sys

import pytest

import autosolve
import deck
import game
import handybrawl as hb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def brute(start_hash, limit):
    """A plain search without any visited set: every path of at most `limit` turns of the menus of game.play().
    Returns the list of (turns, hero) of every win reached (the same win may be listed many times)."""
    wins = []

    def walk(d, turns):
        if turns == limit:
            return
        outcomes = hb.play_card(d)
        lowest = game.order_menu(outcomes)  # the menu of the game: a monster may not "do nothing"
        for outcome in outcomes[lowest:]:
            nxt = hb.make_copy(outcome)
            nxt.set_cards(hb.back_shift(nxt.cards))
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


@pytest.mark.parametrize('h, limit, turns, hero', [('1A2A6A', 3, 3, 1.5), ('1A6A2A', 5, 5, 2.0)])
def test_tiny_deck_matches_a_plain_search(h, limit, turns, hero):
    assert shortest_of(brute(h, limit)) == (turns, hero)
    sol = autosolve.solve(h, 'shortest')
    assert (sol.found, sol.proven, sol.turns, sol.hero) == (True, True, turns, hero)
    assert sol.chain[0] == h and len(sol.chain) == turns + 1
    assert sol.monster == 0


def test_safest_matches_a_plain_search_inside_a_depth_bound():
    best_hero, turns = safest_of(brute('1A6A2A', 7))
    assert (best_hero, turns) == (2.0, 5)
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
    # 1A6A: the search runs out of decks (10 of them) and no game of it is won
    assert brute('1A6A', 12) == []
    sol = autosolve.solve('1A6A', 'safest')
    assert (sol.found, sol.proven, sol.states) == (False, True, 10)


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
        autosolve.solve('37A6A')
    with pytest.raises(ValueError):
        autosolve.solve('1A1A')


def test_objectives_are_checked():
    with pytest.raises(ValueError):
        autosolve.solve('1A6A', 'fastest')


# ---------------------------------------------------------------- Task 2: play the solution, command line

@pytest.mark.parametrize('h, objective, kwargs', [
    ('1A6A2A', 'shortest', {}), ('1A6A2A7A', 'safest', {}), ('1A2A6A', 'safest', {})])
def test_playing_the_solution_reaches_the_predicted_result(h, objective, kwargs):
    sol = autosolve.solve(h, objective, **kwargs)
    assert sol.found
    result = game.play(deck.Deck(h), autosolve.chooser(sol))
    assert result.outcome == 'win'
    assert len(result.turns) == sol.turns
    assert hb.get_status(result.final)['hero'] == sol.hero


def test_chooser_refuses_a_menu_off_the_line():
    sol = autosolve.solve('1A6A2A')
    other = deck.Deck('1A2A6A')
    menu = game.Menu(hb.play_card(other), other, 'hero', 0, [0, 1])
    with pytest.raises(LookupError):
        autosolve.chooser(sol)(menu)


def test_cli_prints_proven_and_writes_a_result_file(tmp_path, capsys):
    out1, out2 = tmp_path / 'a.json', tmp_path / 'b.json'
    assert autosolve.main(['--hash', '1A6A2A', '--objective', 'safest', '--out', str(out1)]) == 0
    text = capsys.readouterr().out
    assert 'found a win in' in text and '(proven)' in text
    assert json.loads(out1.read_text(encoding='utf-8'))['found'] is True
    autosolve.main(['--hash', '1A6A2A', '--objective', 'safest', '--out', str(out2)])
    assert out1.read_bytes() == out2.read_bytes()


def test_cli_says_not_proven_when_the_cap_stops_it(capsys):
    assert autosolve.main(['--hash', '1A6A2A7A3A', '--objective', 'safest', '--max-states', '500']) == 1
    text = capsys.readouterr().out
    assert 'not proven: stopped at 500 decks' in text
    assert 'no win exists' not in text


def test_cli_plays_the_line(capsys):
    assert autosolve.main(['--hash', '1A2A6A', '--play']) == 0
    assert 'Welcome to the new game' in capsys.readouterr().out


def test_cli_exit_code_is_1_without_a_win(capsys):
    assert autosolve.main(['--hash', '1A6A']) == 1
    assert 'no win exists (proven)' in capsys.readouterr().out


def test_cli_singular_turn_text(capsys):
    assert autosolve._turns(1) == '1 turn' and autosolve._turns(2) == '2 turns' and autosolve._turns(0) == '0 turns'


@pytest.mark.parametrize('argv', [['--hash', '1A6A', '--seed', '1'], ['--hash', '1A6A', '--max-states', '0'],
                                  ['--hash', '37A6A'], ['--seed', '1'], []])
def test_cli_refuses_bad_arguments(argv):
    with pytest.raises(SystemExit) as e:
        autosolve.main(argv)
    assert e.value.code == 2


def test_successors_follow_the_menu_of_the_game():
    # a monster top card may not "do nothing" when it has another outcome (the menu starts at index 1)
    monster_deck = deck.Deck('6A2A1B')
    assert '2A1B6A' not in {s.hash_str for s in autosolve.successors(monster_deck)}
    # a hero may do nothing: the deck of "do nothing" is offered
    hero_deck = deck.Deck('1A6A2A')
    assert '6A2A1A' in {s.hash_str for s in autosolve.successors(hero_deck)}


# ---------------------------------------------------------------- Task 4: beam search

@pytest.mark.parametrize('h', ['1A6A', '1A2A6A', '1A6A2A'])
@pytest.mark.parametrize('objective', ['shortest', 'safest'])
def test_beam_with_a_huge_width_equals_the_exact_search(h, objective):
    exact = autosolve.solve(h, objective)
    beam = autosolve.solve_beam(h, objective, beam_width=10 ** 6)
    assert (beam.found, beam.turns, beam.hero, beam.chain) == (exact.found, exact.turns, exact.hero, exact.chain)
    assert beam.proven is False


def test_beam_line_is_a_real_game():
    exact = autosolve.solve('1A6A2A7A3A', 'shortest')
    sol = autosolve.solve_beam('1A6A2A7A3A', 'shortest', beam_width=2000)
    assert sol.found and sol.turns >= exact.turns
    result = game.play(deck.Deck('1A6A2A7A3A'), autosolve.chooser(sol))
    assert result.outcome == 'win'
    assert len(result.turns) == sol.turns
    assert hb.get_status(result.final)['hero'] == sol.hero


def test_beam_never_claims_a_proof_and_is_deterministic():
    first = autosolve.solve_beam('1A6A2A7A', 'safest', beam_width=100)
    assert first == autosolve.solve_beam('1A6A2A7A', 'safest', beam_width=100)
    assert first.proven is False
    short = autosolve.solve_beam('1A6A2A7A3A', 'shortest', max_depth=2)
    assert (short.found, short.proven) == (False, False)


@pytest.mark.parametrize('h', ['1A6A2A7A', '2A1A6A7A'])
def test_beam_never_beats_the_exact_optimum(h):
    exact = autosolve.solve(h, 'safest')
    for width in (20, 200):
        sol = autosolve.solve_beam(h, 'safest', beam_width=width)
        if sol.found:
            assert (-sol.hero, sol.turns) >= (-exact.hero, exact.turns)


def test_beam_rejects_a_width_below_one():
    with pytest.raises(ValueError):
        autosolve.solve_beam('1A6A2A', beam_width=0)


def test_cli_beam_says_not_proven(capsys):
    assert autosolve.main(['--hash', '1A6A2A', '--method', 'beam', '--beam-width', '100']) == 0
    text = capsys.readouterr().out
    assert 'found a win in' in text and 'not proven' in text and 'beam' in text


# ---------------------------------------------------------------- Task 5: NRPA

def test_game_score_orders_the_outcomes():
    score = autosolve.game_score
    win = lambda objective, turns, hero: score(objective, 'win', turns, {'hero': hero, 'monster': 0.0})  # noqa: E731
    assert win('shortest', 5, 1.0) > win('shortest', 6, 4.0)
    assert win('shortest', 5, 1.0) > win('shortest', 5, 0.5)
    lost = score('shortest', 'loss', 30, {'hero': 0.0, 'monster': 0.5})
    assert win('shortest', 59, 0.5) > lost and win('safest', 59, 0.5) > lost
    assert score('shortest', None, 60, {'hero': 2.0, 'monster': 0.5}) > score('shortest', None, 60,
                                                                           {'hero': 2.0, 'monster': 1.5})
    assert win('safest', 12, 3.0) > win('safest', 6, 2.5)
    assert win('safest', 6, 2.0) > win('safest', 12, 2.0)


def test_nrpa_finds_the_exact_line_of_a_tiny_deck():
    sol = autosolve.solve_nrpa('1A2A6A', 'shortest', level=2, iterations=20, seed=0)
    assert sol.found and sol.turns == 3 and sol.proven is False
    result = game.play(deck.Deck('1A2A6A'), autosolve.chooser(sol))
    assert result.outcome == 'win' and len(result.turns) == 3
    assert hb.get_status(result.final)['hero'] == sol.hero


@pytest.mark.parametrize('seed', range(5))
def test_nrpa_never_beats_the_exact_search(seed):
    exact = autosolve.solve('1A6A2A', 'shortest')
    sol = autosolve.solve_nrpa('1A6A2A', 'shortest', level=1, iterations=20, seed=seed)
    assert sol.proven is False
    if sol.found:
        assert sol.turns >= exact.turns
        if sol.turns == exact.turns:
            assert sol.hero <= exact.hero


def test_nrpa_is_deterministic_for_a_seed():
    one = autosolve.solve_nrpa('1A6A2A', 'safest', level=1, iterations=15, seed=3)
    assert one == autosolve.solve_nrpa('1A6A2A', 'safest', level=1, iterations=15, seed=3)
    code = ("import json, autosolve; "
            "print(json.dumps(autosolve.solve_nrpa('1A6A2A', 'safest', level=1, iterations=15, seed=3).to_dict(),"
            " sort_keys=True))")
    outputs = []
    for hash_seed in ('1', '2'):
        env = dict(os.environ, PYTHONHASHSEED=hash_seed, PYTHONPATH=ROOT)
        run = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, env=env, cwd=ROOT)
        assert run.returncode == 0, run.stderr
        outputs.append(run.stdout)
    assert outputs[0] == outputs[1]
    assert json.loads(outputs[0]) == one.to_dict()


def test_nrpa_stops_at_the_rollout_budget():
    sol = autosolve.solve_nrpa('1A6A2A7A3A', 'shortest', max_rollouts=1)
    assert isinstance(sol, autosolve.Solution) and sol.proven is False


def test_nrpa_start_deck_already_won_or_lost():
    assert autosolve.solve_nrpa('1A6C').turns == 0
    assert autosolve.solve_nrpa('1C6A').found is False


def test_nrpa_checks_its_arguments():
    for kwargs in ({'level': -1}, {'iterations': 0}, {'max_rollouts': 0}, {'max_turns': 0}):
        with pytest.raises(ValueError):
            autosolve.solve_nrpa('1A6A2A', **kwargs)


def test_cli_nrpa_says_not_proven(capsys):
    assert autosolve.main(['--hash', '1A2A6A', '--method', 'nrpa', '--level', '2', '--iterations', '20',
                           '--rollouts', '500']) == 0
    text = capsys.readouterr().out
    assert 'found a win in' in text and 'not proven' in text and 'nrpa' in text


def test_found_win_inside_a_depth_bound_is_not_called_plain_proven(capsys):
    # review finding: with --max-depth the optimum is exact only inside the bound
    assert autosolve.main(['--hash', '1A6A2A7A', '--objective', 'safest', '--max-depth', '12']) == 0
    text = capsys.readouterr().out
    assert 'proven inside 12 turns' in text and '(proven)' not in text


def test_nrpa_default_budget_is_iterations_to_the_power_of_level(monkeypatch):
    # review finding: the default cap of 5000 cut the 8,000 games of the default run (and the docs say 8,000)
    count = []
    real = autosolve.game_score
    monkeypatch.setattr(autosolve, 'game_score', lambda *a, **k: count.append(1) or real(*a, **k))
    autosolve.solve_nrpa('1A6A2A', 'shortest', level=2, iterations=80)
    assert len(count) == 80 ** 2
