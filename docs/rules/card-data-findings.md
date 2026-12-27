# Card data findings

The check in `cardmodel.validate_card` found cards whose faces show no wounded life (or no healthy life,
or no exhausted life). `hit_card` looks for the next life on the faces of the card. If the face is not
there, the lookup fails. The card data is not changed. The user checks these cards against the book in
the characters plan.

The cards are listed in `UNCHECKED` in `tests/test_card_invariants.py`. Remove a number from that set when
its data is fixed.

Problem text for each card: `card N: the faces must show every life (healthy, wounded, exhausted)`.

| Card | Name | Side | Lives on faces A, B, C, D | Missing |
| --- | --- | --- | --- | --- |
| 31 | cursed | hero | healthy, healthy, wounded, wounded | exhausted |
| 33 | demon | monster | healthy, healthy, exhausted, exhausted | wounded |
| 35 | demon | monster | healthy, healthy, exhausted, exhausted | wounded |
| 36 | demon | monster | healthy, exhausted, healthy, exhausted | wounded |

All four cards have a healthy face A. No card from 1 to 9 fails.
