# How far can the solver go? Measured limits (2026-12-26)

Measured with `autosolve.py` after the engine speed-up (Task 3), with the real menu rule of the game (the monster
may not "do nothing" when it has another outcome). Times are for one run on the development PC.
"Beam 1000" is `--method beam --beam-width 1000`; "NRPA" plays 8,000 or 50,653 games. All numbers are in the
appendix table below.

## What can be proven (exact search)

| deck | cards | `shortest` | `safest` |
|---|---|---|---|
| `1A6A2A7A3A` | 5 | 8 turns, hero 1.5 (0.7 s) | 10 turns, hero 3.0 (5.7 s) |
| `2A6A1A7A3A8A` | 6 | 12 turns, hero 1.0 (14 s) | 19 turns, hero 3.0 (210 s, 1.39 million decks) |
| `1A6A2A7A3A8A4A` | 7 | not found in 2 million decks (122 s) | not found in 2 million decks (220 s) |
| 9 cards (seed 2026, decks 0-4) | 9 | not found in 1 million decks (about 70 s each) | not tried |

Up to 6 cards the answer is exact, but `safest` of 6 cards needs 1.39 million decks, more than the default
`--max-states` (1 million): run it with `--max-states 1500000` or more, else it says `not proven`. From 7 cards on, the exact search with a cap of 1-2 million decks ends before the
first win. So the exact search proves things for decks of 6 cards or less, and only the anytime searches work above.

## How good are the lines of beam search and NRPA

- Beam search found a win for **all 10** nine-card decks (seed 2026, decks 0-9), in 3 seconds on average for `shortest` (about 10 seconds for `safest`) with
  width 1000: `shortest` games of 11 to 19 turns, `safest` games of 11 to 42 turns with hero life 1.5 to 4.0.
  A width of 5000 is 4-6 times slower and gives about the same turns.
- On the decks that the exact search finished, beam 1000 found the exact `shortest` game (5 and 6 cards). For
  `safest` it is not always the best: 6 cards, exact hero 3.0, beam 10000 found 2.5.
- NRPA (8,000 games) found a win in 9 of 10 nine-card decks, but the games are long (16 to 30 turns for
  `shortest`) and it takes about 75 seconds per deck. With 50,653 games it wins 10 of 10, but still with longer
  games than beam, and 4 to 7 minutes per deck. On the 6-card deck it found no win at all.
- Conclusion of the numbers: beam search is better than NRPA here, in quality and in time, for these decks.

## What I recommend

A: stop here. Exact search for decks of up to 6 cards, beam search (width 1000, then 5000) for bigger decks, NRPA kept as
the second opinion. The next useful step is then the scored policy (option D), because the same score can rank
the menu and can replace `default_score` of the beam search (this is a better beam, and a better menu).

## Decision (2026-12-26)

The user chose A: stop here. Exact search for decks of up to 6 cards, beam search for bigger decks, NRPA as the
second opinion. No A* search and no compiled engine for now. The tuned scoring policy (option D) can be a separate plan.

## The old depth-first solver against the exact solver

This section is the comparison of the two solvers. It was measured on 2026-12-26 (Task 8 of the auto-solver plan).
Keep it: it explains why the three solver baselines in `tests/baseline/solver/` were re-recorded.

**The two solvers.**
- *Old solver* (`find_shortest_by_recursion.py` before commit `da9edd0`): depth-first search with one "seen" set for all
  branches. It reaches a deck first by an arbitrary, often long path and then refuses the shorter path later, so it is
  not exhaustive. It also let the monster "do nothing" at every monster turn, which the game forbids
  (`game.order_menu`). So some of its lines cannot be played in the real game. It only knew `shortest`.
- *Exact solver* (`autosolve.py`, `--method bfs`, the default): breadth-first search. The first visit of a deck is by a
  shortest path, so the result is the true optimum, with the menu rule of the game. `proven` means exactly that.

**How to read the table.**
- `turns` = the number of turns of the game. `hero` = the hero life at the win (higher is safer).
- `shortest` = fewest turns, then most hero life. `safest` = most hero life, then fewest turns.
- `proven` = the exact optimum. `not proven` = the search stopped at the cap (`--max-states`) or it is a heuristic
  (beam search), so the line is real and playable but a better one may exist.
- "Old solver" values are the baselines before commit `5b5ea4b` (`--max-turns 12`). The old solver had no `safest`,
  so that column is empty for it.
- Two different 6-card decks appear in this study: `2A6A1A7A3A8A` (here) and `1A6A2A7A3A8A` (the new baseline).

| deck | cards | objective | old solver | exact solver | what it means |
|---|---|---|---|---|---|
| `1A6A2A8A3A` | 5 | `shortest` | 8 turns, hero 1.5 | 8 turns, hero 1.5 (proven) | Both agree. |
| `1A6A2A8A3A` | 5 | `safest` | - | 10 turns, hero 3.0 (proven) | Two more turns give twice the hero life (1.5 against 3.0). |
| `2A6A1A7A3A8A` | 6 | `shortest` | 11 turns, hero 2.0 | 12 turns, hero 1.0 (proven) | The old line was not a legal game (a monster "do nothing"). The real best is 12. |
| `2A6A1A7A3A8A` | 6 | `safest` | - | 19 turns, hero 3.0 (proven, 129 s) | Needs `--max-states 1500000` or more. |
| `1A6A2A7A3A8A4A` | 7 | `shortest` | 11 turns, hero 2.0 | no win in 3 million decks (not proven, 219 s) | The exact search is too small for 7 cards. The old value cannot be checked. |
| `1A6A2A7A3A8A4A` | 7 | `safest` | - | no win in 3 million decks (not proven, 221 s) | The same. |
| `1A6A2A7A3A8A4A` | 7 | `shortest`, beam 1000 | - | 11 turns, hero 3.0 (not proven, 1.3 s) | A legal game: at most 11 turns are needed. |
| `1A6A2A7A3A8A4A` | 7 | `safest`, beam 1000 | - | 11 turns, hero 3.0 (not proven, 7.7 s) | Hero 3.0 is possible; a higher value may exist. |

**What follows from it.** (1) A baseline that pins a wrong optimum is misleading, so the old 6-card value (11) was
replaced by the proven 12. (2) The 7-card deck cannot be solved exactly in Python: each extra card multiplies the
number of decks by 3 to 5. Use `--method beam` there. (3) The old 7-card baseline was dropped, and the 6-card deck
`1A6A2A7A3A8A` (11 turns, hero 1.0) took its place in `tests/baseline/solver/`.

**How to measure it again** (from the repo root; the times are for one development PC):

```
.venv/Scripts/python autosolve.py --hash 1A6A2A8A3A --objective shortest
.venv/Scripts/python autosolve.py --hash 2A6A1A7A3A8A --objective safest --max-states 3000000
.venv/Scripts/python autosolve.py --hash 1A6A2A7A3A8A4A --method beam --beam-width 1000
```

The old values can be read from git: `git show 5b5ea4b^:tests/baseline/solver/solver-<hash>.json`.

## Appendix: all runs

| deck | cards | objective | method | budget | found | turns | hero | proven | decks seen | s |
|---|--:|---|---|--:|---|--:|--:|---|--:|--:|
| 1A6A2A7A3A | 5 | safest | beam | 1000 | yes | 10 | 3.0 | no | 32759 | 1.9 |
| 1A6A2A7A3A | 5 | safest | beam | 10000 | yes | 10 | 3.0 | no | 73511 | 5.8 |
| 1A6A2A7A3A | 5 | safest | exact | 3000000 | yes | 10 | 3.0 | yes | 73511 | 5.7 |
| 1A6A2A7A3A | 5 | safest | nrpa | 8000 | yes | 14 | 1.0 | no | 8606 | 5.4 |
| 1A6A2A7A3A | 5 | safest | nrpa | 50653 | yes | 16 | 3.0 | no | 15736 | 21.6 |
| 1A6A2A7A3A | 5 | shortest | beam | 1000 | yes | 8 | 1.5 | no | 9126 | 0.3 |
| 1A6A2A7A3A | 5 | shortest | beam | 10000 | yes | 8 | 1.5 | no | 18076 | 0.7 |
| 1A6A2A7A3A | 5 | shortest | exact | 3000000 | yes | 8 | 1.5 | yes | 18076 | 0.7 |
| 1A6A2A7A3A | 5 | shortest | nrpa | 8000 | yes | 13 | 1.5 | no | 9264 | 4.4 |
| 1A6A2A7A3A | 5 | shortest | nrpa | 50653 | yes | 8 | 1.5 | no | 12867 | 17.2 |
| 2A6A1A7A3A8A | 6 | safest | beam | 1000 | yes | 20 | 2.5 | no | 63375 | 8.5 |
| 2A6A1A7A3A8A | 6 | safest | beam | 10000 | yes | 17 | 2.5 | no | 354507 | 49.8 |
| 2A6A1A7A3A8A | 6 | safest | exact | 3000000 | yes | 19 | 3.0 | yes | 1389995 | 209.9 |
| 2A6A1A7A3A8A | 6 | safest | nrpa | 8000 | no | - | - | no | 10560 | 6.4 |
| 2A6A1A7A3A8A | 6 | safest | nrpa | 50653 | no | - | - | no | 28306 | 32.3 |
| 2A6A1A7A3A8A | 6 | shortest | beam | 1000 | yes | 12 | 1.0 | no | 20649 | 1.8 |
| 2A6A1A7A3A8A | 6 | shortest | beam | 10000 | yes | 12 | 1.0 | no | 107128 | 10.3 |
| 2A6A1A7A3A8A | 6 | shortest | exact | 3000000 | yes | 12 | 1.0 | yes | 228062 | 13.9 |
| 2A6A1A7A3A8A | 6 | shortest | nrpa | 8000 | no | - | - | no | 10560 | 7.7 |
| 2A6A1A7A3A8A | 6 | shortest | nrpa | 50653 | no | - | - | no | 28306 | 30.9 |
| 1A6A2A7A3A8A4A | 7 | safest | beam | 1000 | yes | 11 | 3.0 | no | 144969 | 11.6 |
| 1A6A2A7A3A8A4A | 7 | safest | beam | 10000 | yes | 12 | 4.0 | no | 1000000 | 109.8 |
| 1A6A2A7A3A8A4A | 7 | safest | exact | 2000000 | no | - | - | no | 2000000 | 220.2 |
| 1A6A2A7A3A8A4A | 7 | safest | nrpa | 8000 | yes | 22 | 0.5 | no | 52346 | 30.5 |
| 1A6A2A7A3A8A4A | 7 | safest | nrpa | 50653 | yes | 16 | 1.0 | no | 158204 | 91.3 |
| 1A6A2A7A3A8A4A | 7 | shortest | beam | 1000 | yes | 11 | 3.0 | no | 29372 | 1.7 |
| 1A6A2A7A3A8A4A | 7 | shortest | beam | 10000 | yes | 11 | 3.0 | no | 222572 | 15.1 |
| 1A6A2A7A3A8A4A | 7 | shortest | exact | 2000000 | no | - | - | no | 2000000 | 122.0 |
| 1A6A2A7A3A8A4A | 7 | shortest | nrpa | 8000 | yes | 22 | 0.5 | no | 52346 | 32.5 |
| 1A6A2A7A3A8A4A | 7 | shortest | nrpa | 50653 | yes | 16 | 1.0 | no | 158204 | 99.9 |
| 3A4A1A8A6A7A.. | 9 | safest | beam | 1000 | yes | 11 | 2.5 | no | 160035 | 7.2 |
| 3A4A1A8A6A7A.. | 9 | safest | beam | 5000 | yes | 47 | 4.0 | no | 864573 | 50.9 |
| 3A4A1A8A6A7A.. | 9 | safest | nrpa | 8000 | yes | 20 | 1.0 | no | 76929 | 54.4 |
| 3A4A1A8A6A7A.. | 9 | safest | nrpa | 50653 | yes | 17 | 2.0 | no | 221816 | 197.6 |
| 3A4A1A8A6A7A.. | 9 | shortest | beam | 1000 | yes | 11 | 2.5 | no | 30866 | 1.1 |
| 3A4A1A8A6A7A.. | 9 | shortest | beam | 5000 | yes | 11 | 2.5 | no | 136611 | 4.9 |
| 3A4A1A8A6A7A.. | 9 | shortest | exact | 1000000 | no | - | - | no | 1000000 | 43.8 |
| 3A4A1A8A6A7A.. | 9 | shortest | nrpa | 8000 | yes | 16 | 1.0 | no | 73572 | 56.2 |
| 3A4A1A8A6A7A.. | 9 | shortest | nrpa | 50653 | yes | 17 | 1.5 | no | 225790 | 214.5 |
| 3A5A8A1A2A4A.. | 9 | safest | beam | 1000 | yes | 16 | 4.0 | no | 176425 | 7.0 |
| 3A5A8A1A2A4A.. | 9 | safest | beam | 5000 | yes | 14 | 4.0 | no | 945619 | 34.8 |
| 3A5A8A1A2A4A.. | 9 | safest | nrpa | 8000 | yes | 23 | 1.5 | no | 104089 | 79.9 |
| 3A5A8A1A2A4A.. | 9 | safest | nrpa | 50653 | yes | 17 | 2.0 | no | 289423 | 218.2 |
| 3A5A8A1A2A4A.. | 9 | shortest | beam | 1000 | yes | 13 | 3.0 | no | 54058 | 1.9 |
| 3A5A8A1A2A4A.. | 9 | shortest | beam | 5000 | yes | 12 | 2.5 | no | 213408 | 7.9 |
| 3A5A8A1A2A4A.. | 9 | shortest | exact | 1000000 | no | - | - | no | 1000000 | 79.0 |
| 3A5A8A1A2A4A.. | 9 | shortest | nrpa | 8000 | yes | 23 | 1.5 | no | 104089 | 80.7 |
| 3A5A8A1A2A4A.. | 9 | shortest | nrpa | 50653 | yes | 17 | 2.0 | no | 296063 | 254.0 |
| 4A3A6A7A5A8A.. | 9 | safest | beam | 1000 | yes | 15 | 4.0 | no | 190690 | 12.9 |
| 4A3A6A7A5A8A.. | 9 | safest | beam | 5000 | yes | 15 | 4.0 | no | 901775 | 81.5 |
| 4A3A6A7A5A8A.. | 9 | safest | nrpa | 8000 | yes | 18 | 1.5 | no | 79039 | 50.4 |
| 4A3A6A7A5A8A.. | 9 | safest | nrpa | 50653 | yes | 23 | 1.5 | no | 240534 | 216.4 |
| 4A3A6A7A5A8A.. | 9 | shortest | beam | 1000 | yes | 12 | 2.5 | no | 41547 | 4.6 |
| 4A3A6A7A5A8A.. | 9 | shortest | beam | 5000 | yes | 12 | 2.5 | no | 172567 | 15.4 |
| 4A3A6A7A5A8A.. | 9 | shortest | nrpa | 8000 | yes | 18 | 1.5 | no | 79039 | 58.2 |
| 4A3A6A7A5A8A.. | 9 | shortest | nrpa | 50653 | yes | 23 | 0.5 | no | 211289 | 192.0 |
| 5A7A4A1A2A3A.. | 9 | safest | beam | 1000 | yes | 12 | 3.0 | no | 177459 | 11.6 |
| 5A7A4A1A2A3A.. | 9 | safest | beam | 5000 | yes | 14 | 4.0 | no | 877928 | 76.6 |
| 5A7A4A1A2A3A.. | 9 | safest | nrpa | 8000 | yes | 18 | 1.0 | no | 105448 | 70.7 |
| 5A7A4A1A2A3A.. | 9 | safest | nrpa | 50653 | yes | 13 | 3.0 | no | 322175 | 234.1 |
| 5A7A4A1A2A3A.. | 9 | shortest | beam | 1000 | yes | 12 | 3.0 | no | 44248 | 2.3 |
| 5A7A4A1A2A3A.. | 9 | shortest | beam | 5000 | yes | 12 | 3.0 | no | 176716 | 10.2 |
| 5A7A4A1A2A3A.. | 9 | shortest | exact | 1000000 | no | - | - | no | 1000000 | 85.5 |
| 5A7A4A1A2A3A.. | 9 | shortest | nrpa | 8000 | yes | 18 | 1.0 | no | 105448 | 74.1 |
| 5A7A4A1A2A3A.. | 9 | shortest | nrpa | 50653 | yes | 13 | 3.0 | no | 273180 | 250.5 |
| 5A7A8A1A9A3A.. | 9 | safest | beam | 1000 | yes | 17 | 3.0 | no | 186664 | 12.0 |
| 5A7A8A1A9A3A.. | 9 | safest | beam | 5000 | yes | 36 | 3.0 | no | 780191 | 50.5 |
| 5A7A8A1A9A3A.. | 9 | safest | nrpa | 8000 | yes | 21 | 1.0 | no | 85473 | 65.5 |
| 5A7A8A1A9A3A.. | 9 | safest | nrpa | 50653 | yes | 18 | 1.5 | no | 235614 | 211.7 |
| 5A7A8A1A9A3A.. | 9 | shortest | beam | 1000 | yes | 16 | 1.5 | no | 52520 | 5.2 |
| 5A7A8A1A9A3A.. | 9 | shortest | beam | 5000 | yes | 14 | 2.5 | no | 205754 | 16.2 |
| 5A7A8A1A9A3A.. | 9 | shortest | nrpa | 8000 | yes | 18 | 0.5 | no | 85178 | 69.3 |
| 5A7A8A1A9A3A.. | 9 | shortest | nrpa | 50653 | yes | 17 | 1.0 | no | 223806 | 242.6 |
| 7A3A6A1A2A9A.. | 9 | safest | beam | 1000 | yes | 42 | 3.0 | no | 211820 | 16.5 |
| 7A3A6A1A2A9A.. | 9 | safest | beam | 5000 | yes | 25 | 3.5 | no | 871204 | 61.0 |
| 7A3A6A1A2A9A.. | 9 | safest | nrpa | 8000 | no | - | - | no | 100585 | 78.0 |
| 7A3A6A1A2A9A.. | 9 | safest | nrpa | 50653 | yes | 24 | 1.0 | no | 237916 | 202.8 |
| 7A3A6A1A2A9A.. | 9 | shortest | beam | 1000 | yes | 19 | 2.0 | no | 81331 | 5.8 |
| 7A3A6A1A2A9A.. | 9 | shortest | beam | 5000 | yes | 17 | 2.0 | no | 273251 | 18.1 |
| 7A3A6A1A2A9A.. | 9 | shortest | nrpa | 8000 | no | - | - | no | 100585 | 84.3 |
| 7A3A6A1A2A9A.. | 9 | shortest | nrpa | 50653 | yes | 24 | 1.0 | no | 238746 | 231.4 |
| 7A5A2A4A1A3A.. | 9 | safest | beam | 1000 | yes | 20 | 3.5 | no | 195822 | 7.7 |
| 7A5A2A4A1A3A.. | 9 | safest | beam | 5000 | yes | 27 | 4.0 | no | 931377 | 63.9 |
| 7A5A2A4A1A3A.. | 9 | safest | nrpa | 8000 | yes | 26 | 1.0 | no | 149642 | 127.8 |
| 7A5A2A4A1A3A.. | 9 | safest | nrpa | 50653 | yes | 32 | 2.0 | no | 430978 | 217.1 |
| 7A5A2A4A1A3A.. | 9 | shortest | beam | 1000 | yes | 15 | 2.5 | no | 61883 | 3.7 |
| 7A5A2A4A1A3A.. | 9 | shortest | beam | 5000 | yes | 14 | 3.0 | no | 244443 | 10.0 |
| 7A5A2A4A1A3A.. | 9 | shortest | exact | 1000000 | no | - | - | no | 1000000 | 60.6 |
| 7A5A2A4A1A3A.. | 9 | shortest | nrpa | 8000 | yes | 30 | 1.5 | no | 150308 | 111.2 |
| 7A5A2A4A1A3A.. | 9 | shortest | nrpa | 50653 | yes | 33 | 1.0 | no | 422366 | 369.5 |
| 7A9A6A2A4A5A.. | 9 | safest | beam | 1000 | yes | 18 | 1.5 | no | 172435 | 7.9 |
| 7A9A6A2A4A5A.. | 9 | safest | beam | 5000 | yes | 18 | 2.5 | no | 685452 | 38.3 |
| 7A9A6A2A4A5A.. | 9 | safest | nrpa | 8000 | yes | 27 | 0.5 | no | 96479 | 68.6 |
| 7A9A6A2A4A5A.. | 9 | safest | nrpa | 50653 | yes | 22 | 1.0 | no | 220406 | 214.3 |
| 7A9A6A2A4A5A.. | 9 | shortest | beam | 1000 | yes | 18 | 1.5 | no | 61056 | 1.9 |
| 7A9A6A2A4A5A.. | 9 | shortest | beam | 5000 | yes | 16 | 2.0 | no | 220256 | 7.4 |
| 7A9A6A2A4A5A.. | 9 | shortest | nrpa | 8000 | yes | 27 | 0.5 | no | 96479 | 72.4 |
| 7A9A6A2A4A5A.. | 9 | shortest | nrpa | 50653 | yes | 22 | 1.0 | no | 220406 | 237.4 |
| 8A1A4A2A5A6A.. | 9 | safest | beam | 1000 | yes | 31 | 4.0 | no | 210888 | 14.7 |
| 8A1A4A2A5A6A.. | 9 | safest | beam | 5000 | yes | 15 | 4.0 | no | 948046 | 72.4 |
| 8A1A4A2A5A6A.. | 9 | safest | nrpa | 8000 | yes | 21 | 1.5 | no | 140504 | 80.2 |
| 8A1A4A2A5A6A.. | 9 | safest | nrpa | 50653 | yes | 36 | 1.5 | no | 418114 | 263.3 |
| 8A1A4A2A5A6A.. | 9 | shortest | beam | 1000 | yes | 13 | 2.5 | no | 57570 | 2.6 |
| 8A1A4A2A5A6A.. | 9 | shortest | beam | 5000 | yes | 13 | 2.5 | no | 222257 | 18.2 |
| 8A1A4A2A5A6A.. | 9 | shortest | exact | 1000000 | no | - | - | no | 1000000 | 95.6 |
| 8A1A4A2A5A6A.. | 9 | shortest | nrpa | 8000 | yes | 21 | 1.5 | no | 140504 | 94.9 |
| 8A1A4A2A5A6A.. | 9 | shortest | nrpa | 50653 | yes | 35 | 0.5 | no | 410258 | 438.7 |
| 8A2A3A6A5A9A.. | 9 | safest | beam | 1000 | yes | 13 | 3.0 | no | 171554 | 6.6 |
| 8A2A3A6A5A9A.. | 9 | safest | beam | 5000 | yes | 13 | 3.0 | no | 758491 | 44.6 |
| 8A2A3A6A5A9A.. | 9 | safest | nrpa | 8000 | yes | 27 | 0.5 | no | 101845 | 61.8 |
| 8A2A3A6A5A9A.. | 9 | safest | nrpa | 50653 | yes | 21 | 2.0 | no | 218984 | 197.6 |
| 8A2A3A6A5A9A.. | 9 | shortest | beam | 1000 | yes | 13 | 3.0 | no | 36965 | 1.5 |
| 8A2A3A6A5A9A.. | 9 | shortest | beam | 5000 | yes | 13 | 3.0 | no | 163962 | 5.6 |
| 8A2A3A6A5A9A.. | 9 | shortest | nrpa | 8000 | yes | 27 | 0.5 | no | 101845 | 70.1 |
| 8A2A3A6A5A9A.. | 9 | shortest | nrpa | 50653 | yes | 21 | 2.0 | no | 217336 | 214.5 |
