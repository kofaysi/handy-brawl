# Study of the menu policies with the Beastmaster and the Sentient Verdancy (cards 1-45)

Written on 2026-12-29 with `study.py` (the option `--characters`). The policies are naive (`first`, `last`, `active` = the
first menu line that does something, `random`), so this is a test of the engine, not a search for the best play.
For the best play see `autosolve.py`. Earlier study: `2026-12-28-all-characters.md` (cards 1-36).

Command:

    python study.py --seeds 2026 2027 --decks 25 --characters warrior,ogre warrior,vampire ... beastmaster,verdancy --out report.md

Every hero set (warrior, huntress, pyromancer, werewolf, Beastmaster) is played against every monster set (ogre,
vampire, spider, blood demon, Sentient Verdancy): 25 sets, each a full hero set against a full monster set (a real
deck). Seeds 2026, 2027; 25 decks per seed; at most 200 turns per game. "Other" in the tables is a game that did not end
in 200 turns. The 9 sets with a new character are `beastmaster, *` and `*, verdancy`; the 16 other sets are here again
to compare (see "The old sets" below).

### warrior, ogre

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 4 | 45 | 1 | 0 | 38.2 |
| random | 50 | 0 | 50 | 0 | 0 | - |

### warrior, vampire

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 2 | 44 | 0 | 4 | 86.5 |
| random | 50 | 0 | 50 | 0 | 0 | - |

### warrior, spider

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### warrior, demon

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### warrior, verdancy

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 46 | 4 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### huntress, ogre

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 9 | 41 | 0 | 0 | 23.8 |
| random | 50 | 0 | 50 | 0 | 0 | - |

### huntress, vampire

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 11 | 38 | 1 | 0 | 46.5 |
| random | 50 | 0 | 50 | 0 | 0 | - |

### huntress, spider

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 12 | 36 | 2 | 0 | 16.1 |
| random | 50 | 1 | 49 | 0 | 0 | 27.0 |

### huntress, demon

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 5 | 45 | 0 | 0 | 14.0 |
| random | 50 | 0 | 50 | 0 | 0 | - |

### huntress, verdancy

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 46 | 4 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### pyromancer, ogre

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 49 | 0 | 1 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### pyromancer, vampire

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### pyromancer, spider

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### pyromancer, demon

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### pyromancer, verdancy

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 1 | 48 | 1 | 0 | 55.0 |
| random | 50 | 0 | 50 | 0 | 0 | - |

### werewolf, ogre

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### werewolf, vampire

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 3 | 29 | 17 | 1 | 44.0 |
| random | 50 | 0 | 50 | 0 | 0 | - |

### werewolf, spider

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 49 | 1 | 0 | - |

### werewolf, demon

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### werewolf, verdancy

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 15 | 33 | 2 | 0 | 35.0 |
| random | 50 | 1 | 49 | 0 | 0 | 10.0 |

### beastmaster, ogre

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 1 | 49 | 0 | 0 | 17.0 |
| random | 50 | 0 | 50 | 0 | 0 | - |

### beastmaster, vampire

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 1 | 49 | 0 | 0 | 80.0 |
| random | 50 | 0 | 50 | 0 | 0 | - |

### beastmaster, spider

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 49 | 1 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### beastmaster, demon

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### beastmaster, verdancy

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 1 | 47 | 2 | 0 | 32.0 |
| random | 50 | 0 | 50 | 0 | 0 | - |

## What the numbers say

- No game crashed: 5000 games in all (25 sets, 4 policies, 50 games each), no `error` outcome. "Other" holds only
  games that ran out of the 200 turns (6 games, all with `active`, all of old sets).
- **The Beastmaster** wins 3 of 1000 games: one each against the ogre (17 turns), the vampire (80 turns) and the
  Verdancy (32 turns), all with `active`. `first`, `last` and `random` never win with her. Her hand cards need an
  animal card in the right place to fill a slot, and a naive menu line does not plan that; 6 hits are enough to
  exhaust her 3 hand cards (the animal cards start exhausted). The naive play is not the whole story: `autosolve.py
  --method beam --beam-width 200` finds a win in 12 of 15 decks (seed 2026, decks 0-2 of every monster set; wins in 12 to
  45 turns, against the vampire 43 to 45 turns; no win found in 2 spider decks and 1 demon deck), and a win in 18 turns
  for the printed order `37A38A39A40A41A42A43A44A45A`. So the set is playable and winnable, but not with these policies.
- **The Verdancy** is hard for the naive play: the warrior and the huntress never win against it (0 of 200 each), the
  pyromancer once, the Beastmaster once. The werewolf is the exception: 15 of 50 with `active` (mean 35 turns) and 1 with
  `random`, its best result against any monster set. A guess, not tested: the claws of the werewolf damage several
  Verdancy cards in one action, and the on-damage reactions of the Verdancy play out before the damage, so one action can
  exhaust more cards than the Verdancy repairs.
- Stuck games (the game comes back to a deck it has seen, E18) are more common with the Verdancy (4, 4, 1, 2, 2 games of
  50 with `active`) than with most old monster sets.

## The old sets

The 16 old sets give the same numbers as in `2026-12-28-all-characters.md` except 5 rows: `pyromancer, ogre`,
`pyromancer, vampire`, `pyromancer, demon`, `werewolf, vampire` (all `active`) and `werewolf, spider` (`random`).
These rows changed before this plan, with the ruling E4 (a teleport may swap the top card, commit 8698f5f): the
study.py of commit bdb7def (the start of this plan) gives the same numbers as this study for these rows. The
Beastmaster and the Verdancy changed nothing for the cards 1-36.

## What this study does not show

The decks are random shuffles of the 9 cards of a hero set and a monster set, all in section A, so the numbers can say
something about the balance only for the naive policies; a human player or the solver does much better (see above). The
rules checks (`docs/rules/beastmaster-check.md`, `docs/rules/verdancy-check.md`) and the tests of `tests/rules/` decide
whether a rule is right. Mixed decks (cards of many characters in one deck) are stress tests of the engine only, they
are not in this study.
