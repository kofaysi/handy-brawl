# Study of the menu policies with the Pied Piper and the Circus Troupe (cards 55-63)

Written on 2026-12-31 with `study.py` (the option `--characters`). The policies are naive (`first`, `last`, `active` = the
first menu line that does something, `random`), so this is a **policy study and a test of the engine, not a balance
result** and not a search for the best play (for that see `autosolve.py`). Earlier study:
`2026-12-30-assassin-tangled-hair.md`.

Command:

    python study.py --seeds 2026 2027 2028 --decks 25 --characters pied-piper,circus-troupe --out docs/study/2026-12-31-pied-piper-circus-troupe.md

The real pair: all five Piper cards (with the Rats, card 59, a monster card) against all four Circus Troupe cards (9 cards).
"Other" is a game that did not end in 200 turns. No game was stuck.

Seeds 2026, 2027, 2028; 25 decks per seed; at most 200 turns per game.

### pied-piper, circus-troupe

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 75 | 0 | 58 | 0 | 17 | - |
| last | 75 | 0 | 75 | 0 | 0 | - |
| active | 75 | 0 | 75 | 0 | 0 | - |
| random | 75 | 0 | 75 | 0 | 0 | - |

Reading the table:

- The naive policies never win against the Circus Troupe: the hero rows are optional, and the first row of a Circus Troupe
  card that plays (a `hit inf` of the partner suit) hurts the Piper cards. This says nothing about the strength of the
  Piper with a good player (the Piper acts by control: hypnosis, teleport, the modifiers).
- `first` (the hero does nothing; the monster takes the first option of its menu, which is the one where every modifier of
  the Piper is used against the damage) cannot end 17 of the 75 games: the modifiers are a free defence (a card that
  rotates and is rotated back by the next use), so a game where the hero never acts can go on for ever. The other
  policies ended every game.

## Cost of the modifiers (measured on 2026-12-31, seeds 2026, 20 decks per cell, 200 turns at most)

A monster action with a number (hit, delay, quicken, push, pull, claws) is played once for every way to use the modifier
cards (`handybrawl.modifier_options`), and each action of a row is modified on its own, so the menus of a monster turn are
larger than before: up to 650 outcomes in one turn of the Spider against the Piper, a few seconds each. The 20-deck runs of
the Piper against each monster set (the Piper is the hero set; wall time of the whole run, one process):

| Monster set | first | last | active | random |
|:--|--:|--:|--:|--:|
| ogre | 56 s | 2 s | 15 s | 4 s |
| vampire | 7 s | 3 s | 11 s | 4 s |
| spider | 146 s | 15 s | 712 s | 18 s |
| demon | 5 s | 1 s | 5 s | 2 s |
| verdancy | 289 s | 9 s | 24 s | 15 s |
| tangled-hair | 10 s | 2 s | 10 s | 4 s |
| circus-troupe | 25 s | 1 s | 4 s | 1 s |

The Spider cell of `active` (712 s, 3 games at the turn limit, one stuck) is the worst: the Spider rows with several pulls
and delays, each modified. A mixed stress deck with one card of every character (14 cards) is not affected (8 s for 20
games). The cost is the number of legal ways to use the modifiers, including the uses on an infinite number (a modifier
on `hit inf` changes nothing but turns the Piper card). A pruning of those uses would make the engine faster but would take
options away from the player; the user decided to keep all of them (2026-12-31, `docs/rules/pied-piper-check.md` R11).
