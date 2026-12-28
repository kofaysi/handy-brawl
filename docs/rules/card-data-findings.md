# Card data findings

Closed on 2026-12-28. The check of the cards 31, 33, 35 and 36 (`werewolf-check.md` C14, `demon-check.md` C2, C6, C7, C10,
C14, C15) found that the printed cards are right and the code data was wrong: card 31 B is exhausted, and all four demon
cards are A healthy, B wounded, C and D exhausted. The data is fixed, `UNCHECKED` in `tests/test_card_invariants.py` is
empty, and every card now shows every life (errata E20, answered).
