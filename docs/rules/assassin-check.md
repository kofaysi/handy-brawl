# Rules check: the Assassin (cards 46-50)

Status: checked and decided, not playable yet (2026-12-30). Task 1 of `docs/superpowers/plans/2026-12-30-assassin-tangled-hair.md`.
Same format as `verdancy-check.md`. The cards do not exist in `cards.py` yet (`characters.LAST_CARD` is 45).

- `gamerules/Rulebook_-_2.5_-_EN.pdf`: The Assassin pp. 37-38 (Pay the cost and activate, Skyfall, Backstab, Poison).
  Also: Pyromancer pp. 17-21 (Pay the cost, Fireball, Ablaze: the Assassin cost "works exactly the same way"),
  Huntress p. 12 (Dodge), Heal, Rotate, Double actions pp. 9-10, Damage and Block pp. 5-6, 10, Reactions p. 7,
  Trap p. 13, Invulnerability p. 16 (p. 40). The text layer has no icons: icons were read from page images
  (PDF page 19 at 110 dpi).
- **The plan says that pp. 45-48 hold the "Pink (Assassin) and Light Brown (Tangled Hair) action references". They do
  not.** p. 45 is the Ooze (a later set): its Skyfall section is the *monster* version of Skyfall (see R19-R20); pp. 47-48
  are only the list of characters. Nothing there changes the Assassin rules of pp. 37-38.
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf`: PDF page 3 holds the help card "Orissi - the Assassin" (life: wounded
  and exhausted only; Fire Cost, Dodge, Skyfall), page 4 the pink action card (Backstab, Poison, Maneuver, Heal,
  Resurrect, Teleport). Help card wording: Backstab "Choose 1 card that was used to pay the cost and damage the card in
  front of it. Ignore the block on that card if there is one." Poison "Damage any wounded card. Ignore the block on that
  card if there is one."
- `gamerules/2.5_-_a4.pdf`: PDF page 11 = sides A/B (46-50 in the first two rows, 46-48 on the top row), PDF page 12 =
  sides C/D (the sheet is mirrored left to right: 48, 47, 46 on the top row, 51, 50, 49 on the second). Read at 200
  dpi, every card again at 300 dpi; the rotate/flip icons of cards 51 at 500 dpi.

Reading the cards. The Assassin cards are pink. **Life**: the health icon is a leaf. A and B show the half-pink leaf
(= wounded), C and D the white leaf (= exhausted). There is **no healthy section** (help card: "wounded, exhausted").
The yellow strip at the top (A, C) or bottom (B, D, printed upside down) marks the reaction of the section; the
reaction is the yellow icon on the health row followed by an arrow and its actions. The red circle with a swirl and a
number is the **cost** (`F2` = pay 2); the yellow circle with the same swirl is **dodge**, which is also the resource that
pays the cost (R1). A white circle = any card, black = enemy, pink = ally. Icons: dagger = Backstab (`bs`), potion with a
skull = Poison (`ps`), hourglass = delay, stopwatch = quicken, circle with a red star = maneuver (`man`), card with a
round arrow = rotate (`rot`), card with an ellipse around it = flip, hands with a heart = resurrect (`res`), two
swapped cards = teleport (`tp`), the double chevron = Skyfall (`sf`; on the lower half, printed upside down, it looks
like "^^"). A red "!" on a rotate or flip (the upside-down "i" on B and D) = mandatory (as in earlier sets). The red "≠"
between two icons is the double action (p. 9). The lower half (B, D) is printed upside down: the row next to the leaf is
row 1, and the icons of a row are read from right to left.

Notation of Table C: `dg->rot` = reaction dodge followed by a rotate, `sf->rot` = Skyfall followed by a rotate, `F2` pay the
cost 2 (the dodge-cost), then the actions after the arrow; `d1`/`q2` delay 1 / quicken 2 (colour in brackets: A = ally
(pink), E = enemy (black)); `bs`, `ps`, `man`, `rot`, `flip`, `res` (white = any), `tp` (both = pink+black). A row without
`F` has no cost.

## Summary

| Table | ok | fix | decided | doubt | rows |
|---|---|---|---|---|---|
| Rules (R) | 4 | 9 | 8 | 0 | 21 |
| Card data (C) | 0 | 20 | 0 | 0 | 20 |

R9 was the one doubt for the user; answered 2026-12-30 (the block negates the damage of Skyfall).

New errata: E43 (R9), E44 (R4), E45 (R15), E46 (R10), E47 (R7).

Doubt asked and answered by the user on 2026-12-30: R9 (does the block of the damaged monster card negate the damage of Skyfall? Yes). Every other point
was settled by the book, the help card or the printed cards, or by an earlier answer (E24, E23, E4).

## Table R: rules

| Id | Rule (page, quote) | Engine | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | p. 37 Pay the cost: "See Pyromancer's Pay the cost and activate section ... This resource system works exactly the same way, but instead of paying with [fire] reactions, player must pay with [dodge] instead." Pyromancer p. 17: "find exactly X other cards with [the icon] in their active section and rotate them"; the top card cannot pay its own cost (p. 18 step 2); "If the player cannot pay or doesn't want to, they must choose the last row". | `pay fire` pays with `fire_sources` (cards whose section has the reaction `fire`) and rotates each by its `fire` row. There is no cost that is paid with the `dodge` reaction. | `test_assassin_actions.py` | fixed | claude: fix. A second cost, `pay dodge`, with the same code path: sources = the OTHER cards of the same set whose active section has `dodge`; each rotates by its own dodge row (the rotate after the arrow); exactly X; `Deck.paid` holds their numbers for Backstab. It cannot be expressed as `pay_fire` (that reads the `fire` reaction). The Pyromancer sets and the Assassin never mix in a real deck. |
| R2 | p. 37: "[dodge] reactions can be still used in a regular way as well (see Huntress' Dodge section)". Huntress p. 12: a card with an active dodge may negate the effect of an action that targets it; then the actions after the arrow are done. | `reactions['dodge']` is offered by `hit_deck`, `move_deck` (enemy targets), `arrow`. | existing | ok | The Assassin dodge rows are all "dg -> rot", same shape as the Huntress. A card that pays the cost and rotates cannot dodge in that section any more (it is rotated). |
| R3 | p. 38 Backstab: "Choose **exactly one** card with [dodge] that was used to pay [the] cost and damage the card that is in front of it (closer to the top of the deck). Remember this effect cannot damage active cards (usually the top card of the deck)." "Backstab always has a cost related to it." | No `backstab`. `fireball_deck` does the same kind of choice among the paid cards. | `test_assassin_actions.py` | fixed | claude: fix. One result per paid card P (by card number, wherever it is now): damage the card at place(P)-1, if that place is above P and is not the active card (place 0 of the deck being played), not exhausted, not invulnerable (p. 16). Any card (white): an ally in front is damaged too. A paid card with nothing to damage gives no result. |
| R4 | The icon in "card with [dodge] that was used to pay": after paying, the card has rotated (the rotate after the dodge arrow), and on every printed card the other face of the pair (A/B, C/D) shows no dodge (46 A -> B none, 47 A -> B Skyfall, 48 A -> B none, 49 B -> A Skyfall, 50 A -> B none; D -> C the same). | `Deck.paid` holds card numbers. | Task 3 | decided | claude: the card, not the icon. If the icon had to be visible after paying, a Backstab could never be played. A card is a valid choice when it paid the cost of this row. E44. |
| R5 | p. 38: "This action ignores enemy [block] reaction. You deal damage without triggering it." Help card: "Ignore the block on that card if there is one." p. 10: a block works "in range of [a hit] that is targeting an ally card". | `hit_deck`, `arrow_deck`, `claws`, areas use the target's block (`reaction_results(..., 'shield')`). | `test_assassin_actions.py` | fixed | claude: fix. Backstab and Poison never offer or force a block: no card's block is used, the monster block is not "a must" for them. They do **not** bypass anything else: the card's on-damage reaction (Verdancy, p. 35), invulnerability (p. 16), the exhausted rule (p. 6) and Wall/Weight (no movement) still apply. The book names only the block; no other enemy reaction exists in the sets so far. |
| R6 | p. 38 Double: "Two backstabs can be grouped together. To activate both of them, choose **two different** cards that were used to pay the cost. See Double Actions." p. 9: "the second action's target must be closer to the top of the deck than first action's target." E24 (Pyromancer fireball): the paying card of the second one is closer to the top. | `fireball_deck`: after the first use, `d.paid` keeps only the cards above the one used. The `!=` between two equal actions is only a way to write the data (two consecutive actions). | `test_assassin_actions.py` | fixed | claude: fix as E24: after the first backstab, only paid cards at places above the first paid card can be used. Each action may be skipped (hero actions are optional, p. 3). Data: `bs, bs`. |
| R7 | p. 38 Poison: "Damage any **wounded** card in the deck. This action ignores enemy [block] reaction." White icon = any card. No range, no cost-card. | No `poison`. | `test_assassin_actions.py` | fixed | claude: fix. One result per wounded card at a place >= 1 that can be targeted (not invulnerable, p. 16); it may be an ally (an Assassin card on A or B is wounded). The active card is not offered: the book says "in the deck" but every other damage action counts from the card after the active one and the nested-activation rule (p. 6) sets the active card apart (provisional, the answer cannot change a reasonable game). Block bypass as R5. E47. |
| R8 | p. 5-6 Damage: "find a section with a lower life level and rotate it to that section. ... If there are multiple sections with the same health level to choose from, you can pick any." "You cannot deal damage to cards that are already [exhausted]." | `damage_card`: one result per section of the next lower life. | Task 3 | ok | For the Assassin: A and B are wounded; damage on a wounded card gives exhausted C or D (the player picks, E3). There is no healthy card, so no hit gives "wounded". Skyfall, Backstab and Poison use `damage_card`. |
| R9 | p. 37 Skyfall: "deal damage to the last card that you moved over." The book is silent about a card that has a **block** and is the card moved over. Backstab and Poison say they ignore it, Skyfall does not. p. 10: a block "may be used to negate damage targeted at itself". p. 13 (Trap) and E23: the damage of a trap, fireball or ablaze is negated by the block of that card only (a monster must use it). p. 45 (Ooze, Trap): "If after resolving Skyfall, a different reaction becomes active such as Block, it can be immediately used to negate Trap damage." | n/a (Skyfall does not exist). | `test_assassin_actions.py` | decided | user, 2026-12-30: the block of the card that is moved over negates the damage of Skyfall, as for the trap (E23); a monster must use it (so its block rotates and nobody is damaged), a hero card may choose. Skyfall still stops the movement. Matters against Tangled Hair: cards 52-54 have a block on most sections. E43. |
| R10 | Heroes of the Assassin set have **no healthy section**: A and B are wounded, C and D exhausted (help card: "Life: wounded, exhausted"). Book p. 37-38 has no Health distribution section. p. 3: "starting position" = the section with the dot (A). Heal p. 9: "Choose any card in the deck and rotate it to its starting position (circle in top right corner)." | `cardmodel.validate_card` demands face A healthy and all three lives in a card. `revive_deck` returns a wounded card to A and an exhausted one to A. | `test_assassin_actions.py` | fixed | claude: fix. The data-model check allows a hero card whose A is wounded and that has no healthy section. A card starts on A, so the deck starts with every Assassin card wounded (the "most fragile hero"). A heal on a wounded B returns it to A (still wounded); a resurrect returns an exhausted card to A (wounded, not healthy). E46. |
| R11 | p. 38 Maneuver (Huntress p. 11): "rotate any other ally card in a way that its health level doesn't increase (it may stay the same or decrease)". | `maneuver_deck` compares the life of the two sections. | existing | ok | For the Assassin A <-> B and C <-> D never change the life: every maneuver is allowed on any other ally card. Teleport (`tp`, pink+black = both) as in the Pyromancer (`teleport_deck`). |
| R12 | p. 3: a hero row is optional, the rotate and the flip ("!") are mandatory. Every printed Assassin row that ends in rotate or flip has the red "!". p. 14: flip = A <-> C and B <-> D (user, vampire-check R1). | `play_hero_row`, `MANDATORY_ACTIONS`. | existing | ok | The flips are on 46 D row 1, 50 C row 1; a flip makes an A/B card exhausted (C/D), so the row costs the card. |
| R13 | p. 37 Skyfall: "Whenever a card with [Skyfall] is being moved over a different card, you may activate this reaction to immediately stop the movement and deal damage to the last card that you moved over." "You may activate the reaction at any point of the movement, but you have to move at least one space." "After activating the reaction, the remaining movement points are lost." | n/a. The cards are moved one place at a time by `_move_over_traps` (delay, quicken, push, pull). | `test_assassin_actions.py` | fixed | claude: fix. See the map of the movement paths in R14. Each place the card passes is a place where it may stop: after 1, 2, ... places, never after 0; the stop gives one result next to the result that goes on. The stop damages the card the mover has just passed over (the card that took the place the mover left: for a delay it is now in front of the mover, for a quicken behind it). |
| R14 | Map of every code path that moves a card (Table R step 1 of Task 3b). | `handybrawl._move_over_traps(d, i, steps)`: stepwise, one place at a time, with the trap per step and the heavy stop; called by `adjust_deck` (delay, quicken: any card up to X) and `move_deck` (push: closest enemy to the bottom; pull: furthest card behind the active card; both a must to the full end place). `move_card(d, i, j)`: one piece of that move, and the move of a card that is already at its end place (nothing to pass). `teleport_deck`: swaps two cards at once (`cards[i], cards[j] = ...`), not stepwise. `back_shift` (`game.py`, `autosolve.py`): the top card goes to the bottom at the end of the turn, a game step, not an action. `deck.set_cards` in `_damage_row_decks`, `inspire_deck`, `_swarm_row_decks`: copies of the tail of a nested activation, no movement. | `test_assassin_actions.py` | decided | Skyfall hooks into `_move_over_traps` only (so delay, quicken, push and pull of any set trigger it). Teleport never does (p. 37: "you can't trigger this reaction when moving cards with Teleport"). `back_shift` never does: p. 7 "a Reaction can never be activated on the top card", and the end-of-turn move is not an action. The `move_card` of a card at its end place passes nothing. |
| R15 | The printed cards: **every** Skyfall is followed by an arrow and a rotate with the "!" (46 C, 47 B, 48 D, 49 A, 50 C). Book p. 37 and the help card describe the stop and the damage only. The Ooze p. 45 says its Skyfall differs only in the points listed there. | n/a. | `test_assassin_actions.py` | decided | claude: after the stop and the damage the card that moved rotates (the actions after the arrow, as for dodge, p. 12: "activate all actions after the arrow"). The rotate comes after the damage (the p. 45 example for the trap shows that a new reaction of the rotated card can matter for what follows). E45. |
| R16 | p. 37: "Skyfall may be activated no matter if the movement was initiated by an **ally** (Quicken/Delay) or an **enemy** (Push/Pull)." | `_move_over_traps` does not know who moves. | `test_assassin_actions.py` | fixed | claude: fix. The hook does not look at the mover: the Assassin's own delay or quicken of an Assassin card, and a monster's push or pull of one, both give the stop. A card that cannot be moved (heavy, invulnerable, a Wall in the way) is not moved, so Skyfall never starts. |
| R17 | p. 37: "You may activate the reaction on an **exhausted** card to stop the movement in a desired place, even though you will deal no damage." | n/a. | `test_assassin_actions.py` | fixed | claude: fix. The card moved over may be exhausted (or invulnerable): the stop is allowed, no damage. The mover itself may be exhausted: reactions of exhausted sections still count (a card on an exhausted face that shows Skyfall: 46 C, 48 D, 50 C are exhausted sections with Skyfall). |
| R18 | p. 7: "a Reaction can never be activated on the top card." The active card is never moved over a card by an action (quicken and the pulled card end behind it). Teleport of the active card (E4) is not stepwise. | n/a. | `test_assassin_actions.py` | decided | A mover at place 0 never exists in `_move_over_traps`, so nothing to add; a test pins it. A card above an inspired card does not exist (p. 7), so only the tail is looked at. |
| R19 | p. 45 (Ooze, Skyfall for a *monster*): "it immediately stops the movement and deals damage to the card" only for a **non-exhausted enemy card**. Trap: "first activate the Skyfall reaction and resolve its damage. Then resolve the damage from the Trap." | n/a. | `test_assassin_actions.py` | decided | The hero version has no such limit (it names the exhausted card as allowed, R17). It is the hero version only: the Ooze (a later set) is out of scope. For a card that passes a trap: Skyfall's damage first, then the trap damage of the same passed card (it may then be negated by a block that became active). |
| R20 | p. 37: Wall (p. 39): "Enemy actions cannot move anything over a card with a Wall feature". | n/a. | Task 4 | decided | Skyfall and Wall interact only through the movement: a card that cannot pass the Wall stops before it (Tangled Hair check, R8). |
| R21 | Webs and Venom (Spider, pp. 23-24) stop the actions of a listed set of icons: "the eight icons of the list on p. 24" (hit, arrow, maneuver, heal, resurrect, fireball, ablaze, claws). Backstab and Poison are not in the list. | `FEATURE_STOPS` in `cardmodel.py` names the actions. | existing | decided | claude: the lists are explicit, so Backstab and Poison are not stopped by Venom (an Assassin deck against the Spider is a stress deck only). The data of the Spider stays as it is. |

## Table C: card data (printed cards v2.5; `cards.py` has no Assassin card yet)

All five cards have the same lives: **A and B wounded, C and D exhausted** (no healthy section, R10). Rows are listed from
row 1 (the first row below the reaction row; the reaction itself is on the health row). Rows with a cost are written
`F<n>: actions`. The code column is "none" for every row: the data is written in Task 3. Every section was read at 300
dpi; the lower halves (B, D) from right to left.

| Id | Section | Life | Reaction | Printed rows | Code | Status | Decision |
|---|---|---|---|---|---|---|---|
| C1 | 46 A | wounded | dg -> rot | F3: bs, bs (double, `!=`), rot / F1: q2 (A) / man | none | fix | claude: write as printed. |
| C2 | 46 B | wounded | none | F2: bs / F1: ps / d2 (A) | none | fix | claude: write as printed. |
| C3 | 46 C | exhausted | sf -> rot | F2: ps / F2: d1 (A), man / q1 (A) | none | fix | claude: write as printed. |
| C4 | 46 D | exhausted | dg -> rot | F3: flip / F2: bs / man, man | none | fix | claude: write as printed. |
| C5 | 47 A | wounded | dg -> rot | F2: bs / F1: ps / d1 (A) | none | fix | claude: write as printed. |
| C6 | 47 B | wounded | sf -> rot | F2: ps, ps / F2: bs / d1 (A) | none | fix | claude: write as printed. |
| C7 | 47 C | exhausted | dg -> rot | F4: res (any), rot / F3: bs, bs (double) / d1 (A), d1 (E) | none | fix | claude: write as printed. |
| C8 | 47 D | exhausted | none | F2: bs / F1: ps / man, d1 (A) | none | fix | claude: write as printed. |
| C9 | 48 A | wounded | dg -> rot | F2: bs / F2: ps / d1 (E), man | none | fix | claude: write as printed. |
| C10 | 48 B | wounded | none | F3: bs / F1: ps / d1 (A), d1 (E) | none | fix | claude: write as printed. |
| C11 | 48 C | exhausted | dg -> rot | F3: tp (both) / F2: ps / q1 (E), d1 (E) | none | fix | claude: write as printed. Teleport colours: pink + black = one ally and one enemy. |
| C12 | 48 D | exhausted | sf -> rot | F4: res (any) / F2: bs, rot / man, d1 (E) | none | fix | claude: write as printed. |
| C13 | 49 A | wounded | sf -> rot | F2: bs / F1: q2 (A), d2 (E) / man, man | none | fix | claude: write as printed. |
| C14 | 49 B | wounded | dg -> rot | F3: d2 (A), man, q2 (A) / F1: ps, rot / d1 (E), man | none | fix | claude: write as printed. |
| C15 | 49 C | exhausted | none | F2: ps, rot / F1: d2 (E) / man | none | fix | claude: write as printed. |
| C16 | 49 D | exhausted | dg -> rot | F4: res (any), rot / F1: bs, rot / d1 (A) | none | fix | claude: write as printed. |
| C17 | 50 A | wounded | dg -> rot | F2: bs / F2: ps / d1 (E), man | none | fix | claude: write as printed. |
| C18 | 50 B | wounded | none | F3: ps, ps / F2: bs, rot / q1 (E), d1 (A), rot | none | fix | claude: write as printed. |
| C19 | 50 C | exhausted | sf -> rot | F3: flip / F1: q2 (A) / man | none | fix | claude: write as printed. |
| C20 | 50 D | exhausted | dg -> rot | F2: bs / F2: ps / man | none | fix | claude: write as printed. |

Counts of what is printed: 10 sections have the reaction dodge (46 A, 46 D, 47 A, 47 C, 48 A, 48 C, 49 B, 49 D, 50 A,
50 D), 5 have Skyfall (46 C, 47 B, 48 D, 49 A, 50 C) and 5 have no reaction (46 B, 47 D, 48 B, 49 C, 50 B). Every row with a
cost has an `F` number from 1 to 4; a row without a cost is a free row (delay, quicken, maneuver). No section has a
feature or a condition other than the cost.
