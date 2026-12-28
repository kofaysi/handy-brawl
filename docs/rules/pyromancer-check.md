# Rules check: pyromancer (cards 19-23)

Status: the pyromancer is playable since the commit "feat: the pyromancer is playable" (Tasks 3-6 of `docs/superpowers/plans/2026-12-28-remaining-characters.md`).

This file compares the engine (`handybrawl.py`, `registry.py`, `deck.py`) and the card data (`cards.py`) with the
official rules, version 2.5, for the five pyromancer cards. Same format as `vampire-check.md`.

- `gamerules/Rulebook_-_2.5_-_EN.pdf`: the pyromancer pp. 17-21 (printed page numbers; one PDF page holds two),
  Damage pp. 5-6, Hit/Heal/Rotate/Double actions pp. 8-9, Reactions p. 10, Maneuver (Huntress) p. 10-11,
  Invulnerability p. 16.
- `gamerules/2.5_-_a4.pdf`: the printed cards (PDF page 5 = sides A/B of cards 19-27, PDF page 6 = sides C/D;
  read at 300 dpi, the icons that mattered at 600 dpi).
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf`: the help card "Leo - Pyromancer".

Reading the cards: the colour of the circle or of the icon decides the target (white = any card, black = enemy,
orange = ally, the same as in `vampire-check.md`). The lower sections (B, D) are printed upside down (E6): the row
next to the health icon is the first row. A teleport icon shows two cards: black+black = two enemies,
orange+black = one of each (`both`), orange+orange = two allies (checked at 600 dpi on 19 C).
Code line numbers are from commit `cda0840` (after Task 1).

Status: `ok` = the code does what the book/card says, `fix` = book and card agree with each other and the code
differs (decision: `claude: fix`, the user may reverse it), `doubt` = the book is unclear or silent (a provisional
ruling stands until the user answers), `fixed` = changed (set after the fix).

## Summary

| Table | ok | fix | doubt | rows |
|---|---|---|---|---|
| Rules (R) | 12 | 0 (8 fixed) | 0 | 20 |
| Card data (C) | 6 | 0 (14 fixed) | 0 | 20 |

New errata: E23, E24, E25 (`rulebook-errata.md`). E2, E4 and E5 are used here.
The three doubts were answered by the user on 2026-12-28: R6 (E24) the paying card of the second fireball is closer to the top
(the "Double actions" rule); R12 (E4) the active card may be teleported, the new top card then goes to the bottom without
acting; R17 (E23) a hero card's block is optional against the pyromancer's own ablaze or fireball. Only R12 changed the engine.

## Fix plan

1. (Task 3) The cost `pay fire` and the reaction `fire`: R1, R2, R3, R4.
2. (Task 4) `fireball` and `ablaze`: R5-R9, R17 (and R6).
3. (Task 5) `teleport`: R12 (the active card may be moved, answered); `resurrect` with a target: R14; card data C1-C20.
4. The flip of 19 D, 23 A, 21 C is the action `flip` of the vampire (done): only the data changes (C4).
5. The webs/venom gate for the pyromancer's actions is Task 7 (R19).

## Table R: rules

| Id | Rule (rulebook page, short quote) | Code location | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | Pay the cost (p. 17): "you must find exactly X other cards with [fire] in their active section and rotate them." Actions after the arrow "can only be activated after the player pays". A row that starts with a cost is played only if it is paid (p. 18, step 4: "If the player cannot pay or doesn't want to, they must choose the last row"). | `pay fire` has no handler: `registry.play_action` raises `NotImplementedError` (the data of all 20 sections uses it). Trial: `19A 1A 2A` (outside `IMPLEMENTED`). | `tests/rules/test_pyromancer_actions.py` (Task 3) | fixed | claude: fix. Build `pay_fire_deck`: one deck for every choice of exactly X sources. The hero may also take another row or do nothing (p. 4). The plan's wording "use the row without a cost" means "take a row that has no cost". |
| R2 | The reaction `fire` (gold icon, followed by a mandatory rotate, p. 17): "Fire Energy icons visible in active sections ... can be used to pay the cost". Only an *active* section counts; the rotation of the paying card is the action after the arrow. | `deck.Section.reactions['fire']` exists in the data, no code reads it. | Task 3 | fixed | claude: fix. A source is another card of the deck that is an ally of the top card and shows `fire`. It rotates by its own `fire` actions (rotate). Cards above an inspired tail do not exist (p. 7). |
| R3 | The top card cannot pay its own cost (p. 18 step 2: "the top card cannot use its own to pay the cost"). | none | Task 3 | fixed | claude: fix. |
| R4 | The paid cards are rotated even if the next action finds no target (the cost is paid first, p. 17 step 6: "Once the cost has been paid, player may perform the actions"). The player may use only some of the actions after the arrow (hero actions are optional, R4/R5 of `warrior-ogre-check.md`). | none | Task 3 | fixed | claude: fix. |
| R5 | Fireball (p. 19): "Choose exactly one card with [fire] that was used to pay [the] cost and damage both cards adjacent to it. This effect doesn't damage the top card of the deck." Also damages ally cards (p. 19 example step 3). | no handler (`fireball` in `ACTION_SPECS` only). | Task 4 | fixed | claude: fix. The card that paid is remembered by its number (`Deck.paid`). If the paid card is the card behind the top card, the card in front of it is the top card and is not damaged. |
| R6 | Two fireballs (`!=` between them, p. 19 and Double actions p. 9): "choose two different cards that were used to pay the cost"; the second target "must be closer to the top of the deck than first action's target". | none | Task 4 | ok | answered by the user (2026-12-28), E24: the two paying cards are different; the second is closer to the top than the first. The set of damaged cards does not depend on the order, so only the number of menu lines changes. |
| R7 | Ablaze (p. 20): "Choose any two (different) cards with [fire] that were used to pay [the] cost and damage every card in between them." Also own cards (p. 20 example step 5). Ablaze always has a cost. | no handler | Task 4 | fixed | claude: fix. One deck per pair of paid cards; nothing between them = no deck (the action changes nothing). |
| R8 | Several targets damaged at once: "start resolving it from the ones closest to the bottom of the deck" (p. 6). Needed for fireball, ablaze and the blocks. | `hit_deck` and `arrow_deck` do this; the new actions must too. | Task 4 | ok | The order matters only for the blocks and for a card that is hit twice. |
| R9 | Invulnerability (p. 16): "cannot be damaged at all (not even by area effects like Pyromancer's Ablaze)". The same card is not moved by teleport (p. 21). | `deck.can_be_targeted`/`is_invulnerable` exist (vampire). `teleport_deck` uses them. | Task 4 | ok | The new actions must call `is_invulnerable` for every card they damage. |
| R10 | Damage with two possible sections (p. 17, "Health distribution"; p. 5 Damage): the player picks the section. B is wounded, C and D are exhausted on all five cards. | `handybrawl.damage_card` (Task 1). | `tests/rules/test_damage_choice.py` | ok | Done in Task 1 (E3). |
| R11 | Teleport (p. 21): "Swap places of any two different cards ... of a specified type", it "can swap both ally and enemy cards depending on the icon colors": two allies, two enemies, one of each. Cards swap instantly. | `handybrawl.teleport_deck(d, t)`: the three kinds are done (`ally`, `enemy`, `both`); the `todo` comment about `any` is old. | `test_teleport_*` in `test_pyromancer_actions.py` (Task 5) | ok | The data uses `ENEMY`, `BOTH`, `ALLY` (checked on the card: see C table). Only the comment goes away. |
| R12 | Teleport and the active card: the book says "any two different cards in the deck" and does not say whether the active (top) card is one of them. Quicken says it excludes itself (p. 8), maneuver says "any other card" (p. 10). | `teleport_deck` starts at `i = 0`: it may move the top card. | Task 5 | fixed | answered by the user (2026-12-28): the book gives no reason against it, so "any two different cards" includes the top card. The turn still ends with "move the top card to the bottom": the card that is on top after the swap goes to the bottom without acting. |
| R13 | Maneuver (Huntress p. 10): "rotate any other card in the deck, but in such a way that its health level doesn't increase". The icon is orange (ally). | `handybrawl.maneuver_deck`: ally cards, the rotation may not raise the life level. Used already by the huntress. | `tests/rules/test_huntress_actions.py` | ok | |
| R14 | Resurrect (p. 19): "Choose any card in the deck and rotate it to its starting position". The help card: "Return any [exhausted] card". The icon is white (any). The vampire's is teal (closest ally, p. 14), E5. | `revive_deck(d, a, t)`: `t` is ignored for `resurrect`; a hero may take any exhausted *ally* only. | Task 5 | fixed | claude: fix. `resurrect(ANY)`: any exhausted card of the deck (also a monster card), one deck for each; `resurrect(ALLY)`: unchanged. |
| R15 | Heal (p. 8): "HERO: Choose any card in the deck and rotate it to its starting position". Help card: "Return any [wounded] card". Colour white (any), p. 5: white = any card. All pyromancer heals are white on the print. | `revive_deck`: `heal` with `t == 'any'` takes wounded cards of both sides (as the warrior). The data has `heal(ALLY)` everywhere: wrong (C table). | `test_pyromancer_heal_*` (Task 5) | fixed | claude: fix (data only). |
| R16 | Hit (p. 8): "HERO: Choose any card in range X and damage it"; help card: "Damage any non-exhausted card in range X". All pyromancer hits are white (any). | `hit_deck(r, 'any')`: as the warrior. | `test_warrior_ogre_actions.py` | ok | The ranges on the cards: 2, 3, 4, 5, 6, inf (C table). |
| R17 | Blocks against fireball and ablaze (p. 20, 21): "if a targeted enemy card has an active [block], that reaction must be activated, preventing [damage] to that card only." Said only for enemy / MONSTER cards. A hero card with a block is not mentioned; the general rule (p. 10) says a block "may be used to negate damage targeted at itself". | none yet | Task 4 | ok | answered by the user (2026-12-28), E23: a monster card with a block must use it (that card only); a hero card with a block may use it (an extra menu line). |
| R18 | Rotate and flip are mandatory (the red `!`, p. 9 "Rotate this card"). `flip` (p. 14): A<->C, B<->D (`vampire-check.md` R1). The flips are on 19 D, 21 C, 23 A, 23 D. | `handybrawl._play_flip` (vampire). | `test_vampire_actions.py` | ok | 19 D: the last icon of row 1 is a flip, not a rotate (C table). |
| R19 | Webs and venom (spider, pp. 22-23) stop the pyromancer's actions: hit, maneuver, heal, resurrect, fireball, ablaze (rotation) or delay, quicken, teleport (position), but not paying the cost and not reactions. | `registry.is_stopped` (never true today, E2). | Task 7 | ok | Task 7 owns it. The pay-cost handler must not go through the gate (only the actions after it do). |
| R20 | Delay and quicken (p. 8, white): "any card in range X". Hero: the card that moves is the player's choice. | `handybrawl.move_deck`/`adjust_deck`. | `test_warrior_ogre_actions.py` | ok | Used by every pyromancer section. |

## Table C: card data (printed card v2.5 against `cards.py`)

Notation: `F2` = pay fire 2; `rot` = rotate; `flip` = flip; `heal*` = heal printed **white** (any); `man` = maneuver
(orange); `d2` = delay 2; `q1` = quicken 1; `tp(x)` = teleport; `fb` = fireball; `ab` = ablaze; `hit4` = hit 4 (white);
`res*` = resurrect, white (any). "fire:" = the card has the fire reaction in this section (gold icon, followed by rot).
Rows are listed from the first row (the one next to the health icon). The code column shows only what differs.

| Id | Section | Life | fire: | Printed rows | Code | Status | Decision |
|---|---|---|---|---|---|---|---|
| C1 | 19 A | healthy | yes | F2 heal* heal* rot / F1 man man d2 rot / d1 q1 | `heal(ALLY)` twice | fixed | claude: fix (R15). |
| C2 | 19 B | wounded | no | F3 ab rot / F2 hit3 hit3 / d1 q1 rot | same | ok | |
| C3 | 19 C | exhausted | no | F3 tp(ENEMY) hit2 / F2 tp(BOTH) rot / tp(ALLY) rot | same | ok | |
| C4 | 19 D | exhausted | yes | F4 res* **flip** / man d2 | `resurrect(ALLY)`, `rotate()` | fixed | claude: fix (R14, R18): resurrect any, then flip. |
| C5 | 20 A | healthy | no | F2 ab / F1 hit4 / heal* man rot | `heal(ALLY)` | fixed | claude: fix (R15). |
| C6 | 20 B | wounded | yes | F2 ab rot / F1 fb / d1 q1 | same | ok | |
| C7 | 20 C | exhausted | yes | F4 hit6 hit6 hit6 / F2 res* heal* rot / d1 q1 | `heal(ALLY)` | fixed | claude: fix (R15). |
| C8 | 20 D | exhausted | no | F2 fb rot / F1 hit3 / heal* man | `heal(ALLY)` | fixed | claude: fix (R15). |
| C9 | 21 A | healthy | no | F2 fb rot / F1 heal* heal* rot / heal* man rot | `heal(ALLY)` three times | fixed | claude: fix (R15). |
| C10 | 21 B | wounded | yes | F2 res* rot / F1 **d2 q2** / heal* man | `delay(1)`, `quicken(1)`, `heal(ALLY)` | fixed | claude: fix (R15; the numbers on the print are 2 and 2, same glyph as 22 D row 2). |
| C11 | 21 C | exhausted | no | F3 flip / F2 tp(BOTH) / d2 man rot | same | ok | |
| C12 | 21 D | exhausted | yes | F3 res* / F2 ab / heal* rot | `resurrect(ALLY)`, `heal(ALLY)` | fixed | claude: fix (R14, R15). |
| C13 | 22 A | healthy | yes | F2 tp(BOTH) / **F1** tp(ALLY) / d1 q1 | cost 2 on row 2 | fixed | claude: fix (cost 1). |
| C14 | 22 B | wounded | no | F2 hit5 heal* / F1 tp(ENEMY) rot / man heal* | `heal(ALLY)` twice | fixed | claude: fix (R15). |
| C15 | 22 C | exhausted | yes | F2 fb man rot / F1 **hit inf** rot / man man | `hit(1, ANY)` | fixed | claude: fix (the burst shows the infinity sign, as 24 C and 26 C). |
| C16 | 22 D | exhausted | no | F2 ab / F1 d2 q2 / d1 q1 rot | same | ok | |
| C17 | 23 A | healthy | yes | F3 fb != fb / F2 ab heal* flip / d1 man | `heal(ALLY)` | fixed | claude: fix (R15). |
| C18 | 23 B | wounded | no | F2 res* rot / F2 hit5 rot / tp(ALLY) | `resurrect(ALLY)` | fixed | claude: fix (R14). |
| C19 | 23 C | exhausted | yes | F2 ab / F1 heal* d1 rot / q1 man | `heal(ALLY)` | fixed | claude: fix (R15). |
| C20 | 23 D | exhausted | no | F2 hit3 flip / tp(ALLY) rot | same | ok | |

Lives: A healthy, B wounded, C and D exhausted on all five cards (health icons: full flame, half flame, empty flame
twice). The card number in the corner of the print and the help card agree with the data (19-23).
The fire reaction is on 19 A, 19 D, 20 B, 20 C, 21 B, 21 D, 22 A, 22 C, 23 A, 23 C: the code agrees on every section.
No feature, no block and no dodge is printed on any pyromancer card.
