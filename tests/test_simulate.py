"""Guards: simulate.py gives the same result for the same seed, whatever the process or the run size."""
import simulate


def test_verify_is_reproducible():
    # re-runs the simulation in sub-processes with different PYTHONHASHSEED values
    assert simulate.main(['--seed', '1', '--decks', '3', '--policy', 'random', '--verify']) == 0


def test_deck_does_not_depend_on_run_size():
    small = simulate.run(5, 3, 'random', 200, progress=False)
    large = simulate.run(5, 8, 'random', 200, progress=False)
    assert simulate.canonical_json(small) == simulate.canonical_json(large[:3])
