"""Guards: simulate.py gives the same result for the same seed, whatever the process or the run size."""
import simulate


def test_verify_is_reproducible():
    # re-runs the simulation in sub-processes with different PYTHONHASHSEED values
    assert simulate.main(['--seed', '1', '--decks', '3', '--policy', 'random', '--verify']) == 0


def test_deck_does_not_depend_on_run_size():
    small = simulate.run(5, 3, 'random', 200, progress=False)
    large = simulate.run(5, 8, 'random', 200, progress=False)
    assert simulate.canonical_json(small) == simulate.canonical_json(large[:3])


def test_random_deck_hash_default_is_unchanged():
    import json
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, 'baseline', 'sim-seed2026-first.json'), encoding='utf-8') as f:
        recorded = json.load(f)['games'][0]['start']
    assert simulate.random_deck_hash(2026, 0) == recorded
    assert simulate.random_deck_hash(2026, 0, characters=('warrior', 'ogre')) == recorded


def test_random_deck_hash_with_characters():
    import deck
    for index in range(5):
        h = simulate.random_deck_hash(7, index, characters=('huntress', 'ogre'))
        numbers = sorted(c[0] for c in deck.hash2deck(h))
        assert numbers == list(range(6, 15))


def test_cli_refuses_a_character_that_is_not_implemented():
    import pytest
    with pytest.raises(SystemExit) as e:
        simulate.main(['--characters', 'huntress,ogre', '--decks', '1', '--quiet'])
    assert e.value.code == 2
    with pytest.raises(SystemExit):
        simulate.main(['--characters', 'knight,ogre', '--decks', '1', '--quiet'])


def test_run_with_characters_uses_the_deck_of_those_characters():
    games = simulate.run(3, 2, 'first', 5, progress=False, characters=('warrior', 'ogre'))
    assert [g['start'] for g in games] == [simulate.random_deck_hash(3, i) for i in range(2)]
