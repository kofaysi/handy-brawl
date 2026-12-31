# Handy Brawl in terminal

The application (play_a_game.py) is simulating the Handy Brawl game (2022) made by Igor Zuber.
Download the cards and the rules from the files section at https://boardgamegeek.com/boardgame/362692/handy-brawl.

This application is a hobby project by Milan Žroutík <zroutik@e.email>.

The game is represented as a flow of turns.
If one possible turn is evaluated, that turn is made automatically and requires no user interaction.
Otherwise, possible outcome variants are offered to the user to choose from by entering a number.

At the current version, the cards of the warrior (1-5), the ogre (6-9), the huntress (10-14), the vampire (15-18), the pyromancer (19-23), the spider (24-27), the werewolf (28-32), the blood demon (33-36), the Beastmaster (37-41, with her animal cards 40 and 41), the Sentient Verdancy (42-45), the Assassin (46-50), the Tangled Hair (51-54), the Pied Piper (55-59, with the Rats 59) and the Circus Troupe (60-63) can be played.
Other card numbers are refused with a message.
To add an action, a reaction, a feature or a character, see [docs/extending-the-engine.md](docs/extending-the-engine.md).

The deck is visualised by a list of number+character+life triplets.
The top card is on the right.
Before every menu, the application shows the card that is played: its character, its life state,
the features (heavy, block, dodge, trap, invulnerability) and one line per row of actions of the active section.
A block that is used as the answer to a hit is listed in the menu as `block ⟳` and the number of the card,
a dodge of the huntress as `dodge ⟳` and the number.
The huntress actions are shown as `arrow N` (a hit on one of the bottom 3 cards; `arrow 2` is two arrows at two
different cards) and `maneuver` (rotates another card of the deck). In the menu an arrow and a trap show as
`✱` and the number of the card that is hit, a maneuver as `⟳` and the number of the card that is rotated.
At the start of a game with a huntress card, a short legend explains these words.
The vampire actions are shown as `↩ flip` (the card turns over; in the menu `↩` and the number of the card),
`inspire` (an ally card of your choice plays its own actions), `resurrect` (shown as `+` and the number of the card,
like a heal), `<< pull` and `>> push` (a card is moved: `3->1` is the card 3 moved up to the place 1, `4<-1` is the
card 1 moved down to the place 4). The card 18 has the condition Exhaustion, written
`if 2+ other allies exhausted -> ...`: its actions are played only when 2 or more other cards of the same side
are exhausted. Invulnerability is listed with the features: an invulnerable card cannot be targeted or hurt by its
enemies. At the start of a game with a vampire card, a short legend explains these words.
The pyromancer rows start with a cost, written `pay fire N -> ...`: N other cards that show a fire reaction turn over
(the menu shows them as `fire ⟳` and the number of the card) and then the actions after the arrow can be played.
`fireball` damages the two cards next to a card that paid (never the top card), `ablaze` damages every card between
two cards that paid, own cards too (in the menu both show as `✱` and the card). `teleport` swaps two cards
(`1<->3`): two allies, two enemies, or one of each. A pyromancer card that is damaged may turn to either of its two
exhausted sides; the menu shows both. At the start of a game with a pyromancer card, a short legend explains these words.
The spider rows start with `swarm ->`: they are played when a monster is the top card and spider cards are directly
behind it (the most distant first, before the monster acts). The features `webs` and `venom` of a spider card stop a
hero on top of the deck: webs stop `delay`, `quicken` and `teleport`, venom stops hits, pushes, pulls, heals and the like.
At the start of a game with a spider card, a short legend explains these words.
A werewolf card is a hero in its sun sections and a monster in its moon section; the two are enemies, and the moon
sections are enemies of every other monster too. The colour of an icon shows its target (black = enemy, yellow = own
sun card, white = any). `claws N` damages all enemy cards in range N, the most distant first. A healthy werewolf card
that is damaged may turn to either of its two wounded sections. At the start of a game with a werewolf card, a short
legend explains these words.
The blood demon rows start with the condition Rage, written `if N+ rage on other allies -> ...`: the row is played only
when the other demon cards show N or more rage counters (the dots in their health icons). `void` turns the closest enemy
card that is not exhausted to its exhausted side (the menu shows ` void` and the card), `death` ends the game with a loss
(`DEATH`); no block or dodge can stop either. A wounded demon card that is damaged may turn to either of its two exhausted
sections. At the start of a game with a demon card, a short legend explains these words.
The Sentient Verdancy cards carry an on-damage reaction, written `on damage ...` in the card text: when such a card is
damaged (and is not the top card), it first plays all the actions after it as if it were the top card (the cards above
it are left out), then the damage is done; the menu marks these actions with `damage` (`damage ✱ 6`). A block or a dodge
that stops the damage stops the reaction too. `claws I` / `claws II` damage every enemy card at the odd or even places,
counted from the card after the acting one. `heavy` (Weight) cards cannot be moved by enemy cards. A healthy Verdancy
card that is damaged may turn to either of its two wounded sections. At the start of a game with a Verdancy card, a
short legend explains these words.
The Assassin cards (46-50) pay their cost with the dodge of other cards (`pay dodge N -> ...`: N other cards that show a
dodge turn over, shown as `dodge ⟳ card`). `backstab` damages the card in front of a card that paid, `poison` any wounded
card; the block of the damaged card does not stop either. `skyfall`: a card that is moved over another card may stop and
damage it (a block of that card stops the damage), then it turns over (`skyfall ⟳ card`). An Assassin card has no healthy
side. The Tangled Hair is a monster set: card 51 is its timer (Invulnerable, a Wall that enemy cards cannot move anything
over, exhausted on all its sections; A -> B -> D -> C, on C it is `death`), the cards 52-54 have mandatory rows (`!`, a
rotate or a flip) and blocks that rotate or flip the card. In a real game card 51 starts at the bottom of the deck on
side A (the random decks of `simulate.py`, `pairs.py` and `study.py` do it). A short legend of each explains these words.
The Pied Piper cards (55-58) have a modifier reaction (`modifier +N` or `-N`): before an action with a number (hit, delay,
quicken, push, pull, claws) is resolved you may use the modifier of a Piper card; the number changes by N (never below 0,
infinity stays) and the card rotates, shown as `⟳ card` (the modifier of an exhausted side does not rotate). A card modifies
an action once, and an enemy chooses its row before the modifiers. `hypnosis` lets an exhausted enemy card act for you (its
conditional rows are skipped), `summon the Rats` turns the Rats card (59, a monster card: you win only when it is exhausted
too, on its healthy side it is `death`) to its healthy side. The Circus Troupe cards (60-63) have a suit; each row starts with
a suit (`if the next Circus card is ♥ -> ...`) and is played only if the next closest Circus Troupe card shows that suit. A
short legend of each explains these words too.
The Beastmaster cards (37-39) have placeholders: `slot (an action assist)` may become the action of an
`assist -> ...` row of an animal card (40, 41) that is not the top card, and the reaction `slot (a block or dodge
assist) -> ...` may become the block of card 40 or the dodge of card 41. The animal card pays the cost first (it
rotates or flips, the menu shows `assist ⟳ 4`) and assists at most once in a turn. The animal cards are always
exhausted; on top they play only their last row, or none. At the start of a game with a Beastmaster card, a short
legend explains these words.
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
The huntress words `arrow` and `maneuver` and the vampire word `inspire` have no symbol; they are written as words.
`↩ flip` is the flip of the vampire; `resurrect` is shown with `+`.
When the output goes to a file or a pipe that cannot show a symbol, the symbol is replaced by `?`
(the word of the action stays).

Example of the displayed outcome variants (a hit on card 2, and a block that turns card 2 over):
- 1 :  3D⬓  7B◼  2C◻  6C◻  1A◼  5A◼  9D⬓  8D⬓  4A◼  ( ✱ 2)
- 2 :  3D⬓  7B◼  2C◻  6C◻  1A◼  5A◼  9D⬓  8D⬓  4A◼  (block ⟳ 2)

On the other hand, the hash for a deck is a string consisting of alternating integers and characters [A, B, C, D].
Card numbers are represented by integers and the sections of the cards by letters.
Lower case letters and spaces are accepted.
Omitted letters represent the section 'A' of the card. (Spaces between numbers are mandatory in such a case.)

Valid hash examples:

- 5A9A4A8A3A7A2A6A1A
- 5A 9A 4A 8A 3A 7A 2A 6A 1A
- 5 9 4 8 3 7 2 6 1

## Entering a deck

The hash is written from the top card to the bottom card. The screen shows the deck the other way, with the top card on the right.

To type a deck as the screen shows it, start the line with `<` and write the top card last.
These two lines are the same deck:

- `1 6 2 7 3 8 4 9 5`
- `< 5 9 4 8 3 7 2 6 1`

You can also paste a deck line from the screen (the line with the symbols `◼ ⬓ ◻`) as it is. No `<` is needed.
To continue from a point of a game, paste the line after "The new deck to play is:".
A menu line can be pasted too, but it shows the deck before the top card goes to the bottom.
Text after a `(` in a pasted line is ignored.
If the symbols were replaced by `?` (a pipe or a log), start the line with `<`. The `?` is then ignored.

## Setup

Python 3.10 or newer (`.python-version` pins the version used for development, 3.14).

```
python -m venv .venv
.venv\Scripts\activate          (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python play_a_game.py
```

## Reproducible simulation (no interaction)

`simulate.py` plays complete games without a keyboard. The start decks are seeded shuffles of the cards 1-9 (or of the characters named with `--characters`,
for example `--characters huntress,ogre`: the cards 6-14, `--characters warrior,vampire`, `--characters pyromancer,ogre`, `--characters warrior,spider`, `--characters werewolf,ogre`, `--characters warrior,demon`, `--characters huntress,verdancy`, `--characters beastmaster,ogre`, `--characters assassin,tangled-hair` or `--characters pied-piper,circus-troupe`),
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

Stress test with all the characters: the mixed decks are for stress only, they are not real decks (a real deck is one
hero set against one monster set, 9 cards). Use `--cards-per-character 1` (14 cards):

```
python simulate.py --seed 2026 --decks 20 --policy random --verify --characters warrior,huntress,pyromancer,werewolf,beastmaster,ogre,vampire,spider,demon,verdancy,assassin,tangled-hair,pied-piper,circus-troupe --cards-per-character 1
```

`python sanity.py` runs this together with the slow tests and the baseline checks (see `tests/baseline/README.md`).

Do not take all the cards of all 14 characters (63 cards). The engine lists every possible outcome of a turn, and for a
hero row with two or three targeted actions their number grows with the third power of the deck size: one menu can
have hundreds of thousands of outcomes (seconds each, gigabytes for a game), so 20 games of 200 turns do not finish.
This holds for 2 cards of every character (20 cards) too: werewolf inspire chains in large mixed decks (a werewolf
card inspires allies which inspire or fill a slot in turn) can make one menu of more than a million outcomes.

## Solving a deck by itself

The rulebook forces the monster (it takes the first row that changes something; closest or furthest target), so
every real choice is the player's: a deck is a puzzle for one player. `autosolve.py` solves it.

```
python autosolve.py --hash 1A6A2A8A3A                          # fewest turns, then most hero life (exact)
python autosolve.py --hash 1A6A2A8A3A --objective safest       # most hero life at the win, then fewest turns
python autosolve.py --hash 1A6A2A8A3A --play                   # also play the found game like a human game
python autosolve.py --seed 2026 --deck-index 0 --method beam   # 9 cards: fast, not proven
python autosolve.py --seed 2026 --deck-index 0 --method nrpa   # another fast search, slower, usually worse
```

The answer says whether it is `proven`: the exact optimum. The exact search is proven for `shortest` up to 6 cards; `safest` of 6 cards needs more than the default cap
(`--max-states 1500000`). From 7 cards on it stops at `--max-states` decks (default 1 million) and says `not proven`. `--method beam` (width `--beam-width`)
finds a win for 9-card decks in seconds but proves nothing. Measured limits and numbers:
`docs/study/2026-12-26-solver-state-space.md`. `find_shortest_by_recursion.py` is the older name of the exact
search with a bound `--max-turns`.

`study.py` compares the menu policies over seeds (`python study.py --seeds 2026 2027 --decks 50`).

`pairs.py` samples random start orders of every hero set against every monster set (9 cards each), searches each order
with the beam and writes a table of the win rates found, the turns and the hero life of the wins
(`python pairs.py --orders 100 --seed 2026 --out report.md`; `--pairs warrior,ogre` for chosen pairs, `--workers` for
the processes). The rate is a lower bound and "no win found" is not a proof that a pair cannot be won. The result for
all 25 pairs is in `docs/study/2026-12-30-pairs.md`.

## Tests

`pip install -r requirements-dev.txt` and then `pytest` (guards the baseline, the reproducibility and the equivalence of `play_a_game.py` and `simulate.py`).

`pytest` runs the fast tier. The slow tier re-runs the exact solver on three short decks and compares it with the recorded
results in `tests/baseline/solver/` (about 1 minute):

```
pytest -m slow -q
```

The solver baseline depends on the engine rules: when the rules change it fails, and is re-recorded in its own commit
(`python find_shortest_by_recursion.py --hash <h> --out tests/baseline/solver/solver-<h>.json`, see `tests/baseline/README.md`).
