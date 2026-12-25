# Baseline of the engine behaviour

Recorded with `simulate.py` at engine commit `f1b07ee` (Python 3.14.6), seed 2026, 50 random decks
(shuffles of the cards 1-9), policies `first`, `last`, `active`, `random`, at most 200 turns per game.

The baseline records **what the code does**, not what the rules say. It contains known quirks on purpose,
for example 45 of the 200 games where `play_a_game.py` would report a start deck that differs from the real one
(see the `reported` field). A change in the results is something to explain, not automatically a failure.

## Files

`sim-seed2026-<policy>.json` holds a `manifest` (parameters, engine commit, Python version and `games_sha256`, the
SHA-256 of all games) and the `games`. Every game lists, turn by turn, the full menu of outcomes
(deck hash and actions), the picked menu index and the deck, hero and monster life after the turn.

## Check the current code against the baseline

```
python compare.py --check      # re-run the 4 baselines with the current code, compare game by game
python compare.py --replay     # feed every recorded state (about 6500) to the current engine, compare the outcome decks
```

Both exit with 0 if everything is reproduced and with 1 otherwise.

- `--check` is the strict test: every game, every menu and pick must be identical. After a deliberate change of
  behaviour it reports the first game and turn which differ and the kind of the difference (menu order, action text,
  other outcome decks, another pick, ...). It also compares the states both runs visited.
- `--replay` is the test which survives a change of the menu order. The games drift apart after such a change, but
  every recorded state still has a recorded set of outcome decks which the engine must generate again.
  It takes about 2 seconds.

Two result files can be compared directly: `python compare.py A.json B.json` (`--game INDEX` for one game).

If the results differ, decide whether the change is intended. A deliberate change of behaviour is followed by
re-recording the baseline (`simulate.py ... --out tests/baseline/...`) in its own commit.

The reproducibility of the engine itself is checked by `python simulate.py --seed 2026 --decks 20 --policy random --verify`.
