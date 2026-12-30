# Study of the menu policies with the Assassin and the Tangled Hair (cards 46-54)

Written on 2026-12-30 with `study.py` (the option `--characters`). The policies are naive (`first`, `last`, `active` = the
first menu line that does something, `random`), so this is a **policy study and a test of the engine, not a balance
result** and not a search for the best play (for that see `autosolve.py`). Earlier study: `2026-12-29-beastmaster-verdancy.md`.

Command:

    python study.py --seeds 2026 2027 2028 --decks 25 --characters assassin,tangled-hair --out docs/study/2026-12-30-assassin-tangled-hair.md

The real pair: all five Assassin cards against all four Tangled Hair cards (9 cards; the random start decks put card 51 on
the bottom, as the book says on p. 40). "Other" is a game that did not end in 200 turns. No game was stuck and none ran
into the turn limit. The naive policies almost never win: the loop timer of card 51 (A -> B -> D -> C, Death on C) ends the
game by itself in about 36 turns.

### assassin, tangled-hair

| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |
|:--|--:|--:|--:|--:|--:|--:|
| first | 75 | 0 | 75 | 0 | 0 | - |
| last | 75 | 0 | 75 | 0 | 0 | - |
| active | 75 | 1 | 74 | 0 | 0 | 17.0 |
| random | 75 | 0 | 75 | 0 | 0 | - |
