# Study of the menu policies with all characters (cards 1-36)

Written on 2026-12-28 with `study.py` (the option `--characters`). The policies are naive (`first`, `last`, `active` = the
first menu line that does something, `random`), so this is a test of the engine, not a search for the best play.
For the best play see `autosolve.py`. Earlier study: `2026-12-26-cards-1-9.md`.

Command:

    python study.py --seeds 2026 2027 --decks 25 --characters warrior,ogre warrior,vampire ... werewolf,demon --out report.md

Every hero set (warrior, huntress, pyromancer, werewolf) is played against every monster set (ogre, vampire, spider,
blood demon): 16 sets. Seeds 2026, 2027; 25 decks per seed; at most 200 turns per game.
"Other" in the tables is a game that did not end in 200 turns.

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

### pyromancer, ogre

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### pyromancer, vampire

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 49 | 1 | 0 | - |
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
| active | 50 | 0 | 49 | 1 | 0 | - |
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
| active | 50 | 0 | 44 | 6 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### werewolf, spider

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

### werewolf, demon

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 50 | 0 | 50 | 0 | 0 | - |
| last | 50 | 0 | 50 | 0 | 0 | - |
| active | 50 | 0 | 50 | 0 | 0 | - |
| random | 50 | 0 | 50 | 0 | 0 | - |

## What the numbers say

- No game crashed: 3200 games in all (16 sets, 4 policies), no `error` outcome. The column "Other" holds only games that
  ran out of the 200 turns (4 games of `warrior, vampire` with `active`).
- As in the study of cards 1-9, only `active` wins often. `first`, `last` and `random` win almost never (one game of
  `huntress, spider` with `random`). Their menus are not meant to win.
- The huntress is the only hero set that the naive play wins with against every monster set (5 to 12 wins in 50 games
  with `active`). A likely reason (not tested): her arrows hit the three bottom cards from anywhere in the deck. The warrior
  wins only against the ogre and the vampire; the pyromancer and the werewolf never win against anybody with these policies.
- The spider gives the warrior 0 wins; the huntress beats it fastest (mean 16 turns). Nobody has looked at why.

## Surprises (for a human to look at)

1. **Blood demon: a loss by Death is common.** With `active`, 10 of 50 games of `warrior, demon`, 29 of 50 of
   `huntress, demon` and 4 of 50 of `pyromancer, demon` end with the action Death (the rest by exhaustion). The demon is
   called the hardest set (book p. 29), and Death needs 4 or 5 rage counters on the other demon cards. Counters are only on
   B (1-2), C (2) and D (1): a healthy demon card has none. So the demon is mild at the start and deadly once its cards are
   damaged. This agrees with the book's remark, but nobody has played it on the table yet: worth a game with the physical
   cards.
2. **The huntress wins against the demon** (5 of 50, in 14 turns on average). One guess: with only 4 demon cards in the
   deck her arrows exhaust them quickly, before the rage rows can be met. Not checked.
3. **The pyromancer and the werewolf do not win at all** with these policies. Guesses, not tested: the pyromancer needs
   fire cards to pay her costs, which a naive menu line does not plan for; some werewolf rows hit the werewolf's own sun
   cards (a yellow `hit inf`), which a naive line takes without a plan. Both could be tried with
   `autosolve.py --method beam` on a few decks.
4. `werewolf, vampire` with `active` has 6 stuck games out of 50 (the game returns to a deck it has seen). This is the
   rule of the engine (E18), not a rule of the book.

## What this study does not show

The decks are random shuffles of 9 to 10 cards in section A; the rules checks (`docs/rules/*-check.md`) and the tests of
`tests/rules/` decide whether a rule is right. A game with all 36 cards in one deck is too heavy to play to the end (one
turn may offer thousands of outcomes); the test suite plays decks of two cards of every character to the end and the
first 3 turns of the full 36-card deck.
