# Handy Brawl in terminal

The  application (play_a_game.py) is simulating the Handy Brawl game (2022) made by Igor Zuber.
Download the cards and the rules from the files section at https://boardgamegeek.com/boardgame/362692/handy-brawl.

This application is a hobby project by Milan Žroutík <zroutik@e.email>.

The game is represented as a flow of turns.
If one possible turn is evaluated, that turn is made automatically and requires no user interaction.
Otherwise, possible outcome variants are offered to the user to choose from by entering a number.

At the current version, only cards for the warrior and the ogre character (in the range from 1 to 9) are properly implemented.

The deck is visualised by a list of number+character+life triplets.
Cards from top to bottom are displayed from right to left.
Before every menu, the application shows the card that is played: its character, its life state,
the features (heavy, block) and one line per row of actions of the active section.
A block that is used as the answer to a hit is listed in the menu as `block ⟳` and the number of the card.
The cards in the deck are still shown only by number and section, so the rules and the card overview
are still needed to play the game properly.
Actions leading to the resulting outcome variant are listed.  

Example of the card that is played:
```
Playing 1A (warrior, healthy):
  row 1:  ✱ hit 2 any
  row 2:  <- delay 2 any    ⟳ rotate
```
Symbols: `✱ hit`, `<- delay`, `-> quicken`, `+ heal`, `>> push`, `<< pull`, `⟳ rotate`.
When the output goes to a file or a pipe that cannot show a symbol, the symbol is replaced by `?`
(the word of the action stays).

Example of the displayed outcome variants (a hit on card 2, and a block that turns card 2 over):
- 1 :  3D⬓  7B◼  2C◻  6C◻  1A◼  5A◼  9D⬓  8D⬓  4A◼  ( ✱ 2)
- 2 :  3D⬓  7B◼  2C◻  6C◻  1A◼  5A◼  9D⬓  8D⬓  4A◼  (block ⟳ 2)

Oth the other hand, the hash for a deck is a string consisting of alternating integers and characters [A, B, C, D].
and represents the list of cards from top to bottom.
Card numbers are represented by integers and the sections of the cards by letters.
Lower case letters and spaces are accepted.
Omitted letters represent the section 'A' of the card. (Spaces between numbers are mandatory in such a case.)

Valid hash examples:

- 5A9A4A8A3A7A2A6A1A
- 5A 9A 4A 8A 3A 7A 2A 6A 1A
- 5 9 4 8 3 7 2 6 1

The user shall enter the starting deck as a hash, top card first. 

## Setup

Python 3.10 or newer (`.python-version` pins the version used for development, 3.14).

```
python -m venv .venv
.venv\Scripts\activate          (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python play_a_game.py
```

## Reproducible simulation (no interaction)

`simulate.py` plays complete games without a keyboard. The start decks are seeded shuffles of the cards 1-9,
the menu choices are taken by a policy (`first`, `last`, `active`, `random`; the random one is seeded too).
The results are written to JSON (the full menu of every turn included), so a later change of the code can be
compared with an earlier run.

```
python simulate.py --seed 2026 --decks 50 --policy active
python simulate.py --hash 1A6A2A7A3A8A4A9A5A --policy random --seed 7 --out results/one.json
python simulate.py --seed 2026 --decks 20 --policy random --verify
```

`--verify` repeats the run in sub-processes with different `PYTHONHASHSEED` values and requires byte-identical
results. Ad-hoc results go to `results/` (not tracked by git).

## Tests

`pip install -r requirements-dev.txt` and then `pytest` (guards the baseline, the reproducibility and the equivalence of `play_a_game.py` and `simulate.py`).

`pytest` runs the fast tier. The slow tier re-runs the solver on three short decks and compares it with the recorded
results in `tests/baseline/solver/` (about 1 minute):

```
pytest -m slow -q
```

The solver baseline depends on the engine rules: when the rules change it fails, and is re-recorded in its own commit
(`python find_shortest_by_recursion.py --hash <h> --out tests/baseline/solver/solver-<h>.json`, see `tests/baseline/README.md`).
