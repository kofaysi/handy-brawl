# Baseline of the engine behaviour

Recorded with `simulate.py` at engine commit `58f06d2` (Python 3.14.6), seed 2026, 50 random decks
(shuffles of the cards 1-9), policies `first`, `last`, `active`, `random`, at most 200 turns per game.

The baseline records **what the code does**, not what the rules say. It contains known quirks on purpose.
A change in the results is something to explain, not automatically a failure.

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

## The sanity pass

`python sanity.py` runs, one after the other, everything that says "the engine still does what it did" (about 1 minute):

| # | command | what it proves |
|---|---------|----------------|
| 1 | `pytest -m slow -q` | slow tier: solver baseline, 20 mixed decks of all characters under 4 policies |
| 2 | `compare.py --check` | the 4 baselines are reproduced game by game |
| 3 | `compare.py --replay` | every recorded state (about 5500) is reproduced by the engine |
| 4 | `simulate.py --seed 2026 --decks 20 --policy random --verify` | a plain run is byte-identical for every `PYTHONHASHSEED` |
| 5 | the same with `--characters <all 10> --cards-per-character 1` | stress: mixed decks of 10 cards, same check |

It stops at the first failure and prints that step's output (`--keep-going` runs the rest, `--only 2 3` picks steps,
`--list` prints them). A step that runs longer than `--timeout` seconds (default 900) is killed with its sub-processes
and counts as failed, so a runaway run cannot fill the memory of the PC.

The decks of step 5 are for stress only, they are not real decks (a real deck is one hero set against one monster set,
9 cards). Do not take all 45 cards in one deck, nor 2 cards of every character (20 cards): one menu has hundreds of
thousands of outcomes (werewolf inspire chains) and 20 games of 200 turns do not finish (see the README,
"Reproducible simulation").

Baselines of cards 1-18 stay as recorded. Baselines for the newer characters are recorded separately, in their own
commit (not part of this pass).

## Slow tier: the solver baseline

`solver/solver-<hash>.json` holds the result of `find_shortest_by_recursion.py` (default `--max-turns 12`) for three decks:

| deck | cards | result | time of the recording |
|------|-------|--------|-----------------------|
| `1A6A2A8A3A` | 5 | 8 turns, hero life 1.5 | about 1 s |
| `2A6A1A7A3A8A` | 6 | no game with fewer than 12 turns (the best game takes 12: the old baseline's 11 turns was not a legal game) | about 15 s |
| `1A6A2A7A3A8A` | 6 | 11 turns, hero life 1.0 | about 9 s |

The solver is exact now (`autosolve.solve`, breadth-first, with the menu of the game: the monster may not "do
nothing"). It was re-recorded on 2026-12-26: the old depth-first solver was not exhaustive and its games contained
steps that the game forbids (see `docs/study/2026-12-26-solver-state-space.md`). The old 7-card baseline
(`1A6A2A7A3A8A4A`) was dropped: an exact search does not finish for 7 cards (2 million decks without a win), so it
cannot be reproduced; the 6-card deck `1A6A2A7A3A8A` replaced it. The seeded decks of `simulate.py` have 9 cards:
use `autosolve.py --method beam` for them.
The files pin the default run (`--max-turns 12`).

```
pytest -m slow -q                 # about 1 minute: re-runs the solver for every file and compares
pytest tests/test_solver_baseline.py -m slow -q   # the same, only this file
```

The slow tests are skipped by `pytest` (`pytest.ini`: `addopts = -m "not slow"`; a `-m` on the command line replaces it).
Without `-m slow` the file `tests/test_solver_baseline.py` alone collects nothing.

The solver baseline depends on the **engine rules**: it changes whenever the rules or the order of the outcomes change
(cards, `handybrawl.py`, `game.py`). Then the test fails; decide whether the change is intended and re-record
**in its own commit**, one file per deck:

```
python find_shortest_by_recursion.py --hash 1A6A2A8A3A --out tests/baseline/solver/solver-1A6A2A8A3A.json
python find_shortest_by_recursion.py --hash 2A6A1A7A3A8A --out tests/baseline/solver/solver-2A6A1A7A3A8A.json
python find_shortest_by_recursion.py --hash 1A6A2A7A3A8A --out tests/baseline/solver/solver-1A6A2A7A3A8A.json
```
