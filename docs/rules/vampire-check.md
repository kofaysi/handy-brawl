# Rules check: vampire (cards 15-18)

Status: the vampire is playable since the commit "feat: the vampire is playable".

This file compares the engine (`handybrawl.py`, `registry.py`, `deck.py`) and the card data (`cards.py`)
with the official rules, version 2.5, for the four vampire cards. Same format as `huntress-check.md`.

- `gamerules/Rulebook_-_2.5_-_EN.pdf` (page numbers below are the numbers printed on the pages;
  one PDF page holds two printed pages),
- `gamerules/2.5_-_a4.pdf` (the printed cards: PDF page 3 = sides A/B of cards 15-18, PDF page 4 = sides C/D),
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf` (the help card "Marius - Vampire").

Code line numbers are from commit `2d01be4`.
A trial deck like `16A 15C 1A 2A` lists the cards from the top; "place" is counted from 0 (the active card).
The trial decks were played with `handybrawl.play_card` directly: `deck.validate_hash` refuses the vampire until
she is added to `characters.IMPLEMENTED` (done in Task 10.6).

Status: `ok` = the code does what the book says (checked by reading and by a small trial run),
`diff` = the code does something else, `unclear` = the book does not say it clearly,
`untested` = looks right, but was not run,
`intended` = the code is kept on purpose (user decision),
`fixed` = changed to match v2.5 (set later, after the fix).
`Decision` is the decision of the user at the gate: `bug` = fix the engine or data to match v2.5,
`intended` = keep the code. It is empty until the user has answered.

Decided rules that also hold for the vampire (they are not asked again):
Part A (`warrior-ogre-check.md`): the monster takes the first row that changes another card (R7); a monster rotate
is mandatory (R8); the monster block is mandatory, uses the furthest block in range and protects only monster
cards (R21, R24, R25); pull and push (R31, R32); heavy cards may be passed (R27, R28).
Inspire (`inspire-and-factions.md`, decided 2026-12-27): "other closest ally" is one candidate, the first ally card
behind the active card; the inspired card plays with the normal monster rules; the cards above it do not exist.
Huntress (`huntress-check.md`): the trap hurts enemy cards that are moved over it (p. 13).

## Summary

| Table | ok | diff | fixed | intended | unclear | untested | rows |
|---|---|---|---|---|---|---|---|
| Rules (R) | 9 | 0 | 4 | 0 | 0 | 0 | 13 |
| Card data (C) | 11 | 0 | 5 | 0 | 0 | 0 | 16 |

Decisions of the user (2026-12-27, asked one at a time): `bug` for R1, R10, R11, R13, C2, C6, C9, C13 (with R10),
C16. Every other row is `ok` (R12: the resurrect is tried with the fix of R11). C2, C6, C9, C16 are `fixed` (Task 10.2); R10 and C13 are `fixed` (Task 10.3). R11 is `fixed`, R12 `ok` (Task 10.4). R13 is `fixed` (Task 10.5).

## Fix plan

Fix groups of Task 10, in this order (each with its failing test first, from the book):

1. Card data: C2 (15 B row 2 ends with flip), C6 (16 B row 1: inspire, inspire, rotate), C9 (17 A row 2: pull 5 ally,
   rotate), C16 (18 D row 2: hit inf), C13 (18 A: feature Invulnerability instead of heavy).
2. The flip action (R1): a handler that turns the face A <-> C and B <-> D; the actor is the card that acts (also an
   inspired card); a menu text. Rows with a flip: 15 A, 15 B, 17 B, 17 D, 18 B.
3. (done, Task 10.3) The feature Invulnerability (R10): in `cardmodel.FEATURES`; no enemy action may target the card or damage it (hit,
   arrow, delay, quicken, push, pull of an enemy, the trap damage); allies still may.
4. The condition Exhaustion (R11): rename `wounded_count` to `exhausted_count` with the meaning "X or more other
   exhausted ally cards in the whole deck" (the data keeps 2); the nested action list is played only if it is met; a
   monster that does not meet it uses the next row. (done, Task 10.4)
   Design note: the handler `exhausted` gives no deck when the count is too low, so `play_card` takes the next row;
   an inspired card is played on a tail of the deck, the cards above it ride along in `Deck.above` and are counted.
   The menu shows only the events of the actions after it (resurrect = `revive`, rotate, flip); no new event.
5. (done, Task 10.5) Trap and the monster pull (R13): the pull of a monster ally stops where the trap damage made the card heavy.
   Design note: `_move_over_traps` no longer looks at the mover; the move ends when the damage (or the block's rotation)
   made the moved card show `heavy` that it did not show before.


## Table R: rules

| Id | Rule (rulebook page) | Code location (file:function) | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | Flip: "Flip THIS card along the long edge" (p. 14). The printed cards show side A on the top half and B on the bottom half of one face, C and D on the back. The back sheet (PDF page 4) has its columns in mirror order, so the card turns around the long (vertical) edge: the top half stays the top half. So a flip gives A <-> C and B <-> D. | `handybrawl.py:play_card` etc.: the action `flip` has no handler. `registry.play_action` raises `NotImplementedError`. Trial: `15A 1A 2A` stops with "The action 'flip' is not implemented yet." The flip is on 15 A, 15 B (see C2), 17 B, 17 D, 18 B (the row of 18 B). | `tests/rules/test_vampire_actions.py`: `test_vampire_flip_*` (5 tests), `tests/test_events.py`, `tests/test_display_actions.py` | fixed | bug. Build the flip: A <-> C and B <-> D (the top half stays the top half). Fixed in the commit "feat: the flip action turns a card A<->C and B<->D" (`handybrawl.py:_play_flip`, `flip_card`, `flip`; event kind `flip`, text ' ↩ N'). |
| R2 | The flip icon has the red "!" (mandatory) like the rotate; a monster does every action of its row anyway (p. 3). | `handybrawl.py:play_card` (a monster plays all actions of the row). | planned | ok | |
| R3 | Inspire: "Find another closest (ally) card in the deck, this is now the inspired card" (p. 15); help card: "Activate other closest ally card from the middle of the deck." Decided with the user on 2026-12-27 (`inspire-and-factions.md`). | `handybrawl.py:inspire_deck` l.673-702: the first ally card behind the top card (a monster stops after the first one). It is a stand-in for the new amount `closest`; that comes with the close task. Trial: `16A 15C 1A 2A`. | planned | ok | |
| R4 | Inspire, the inspired card: "Activate it as if it was now the top card of the deck (as if cards above it didn't exist)"; ranges are counted "from its actual position in the deck"; "After you perform inspire, do not put the inspired card to the bottom of the deck, come back to the top card and continue with resolving other actions after inspire" (p. 15). | `handybrawl.py:inspire_deck` l.694-699 (`_tail`, `play_card` on the tail, the cards above are kept as they are), the rest of the row of the top card goes on. Trial: `16A 15C 1A 2A`: 15C plays "hit 1, hit 1, rotate" on 1A (1A: A -> D -> C), 15C -> 15D, then 16A is rotated to 16B. | planned | ok | |
| R5 | Inspire: "In case an action row has two or more consecutive inspire actions, they will target the same card" (p. 15; card 16 B). | `handybrawl.py:inspire_deck`: every inspire looks for the closest ally again. Inside one row nothing moves an ally in front of the inspired card (a pull puts a card behind the active card, the inspired card is the active one), so the closest ally is always the same card. By reading: same result. | planned | ok | |
| R6 | Pull: "Move the furthest card in range X behind the active one" (p. 8); the vampire pulls allies (teal icon). | `handybrawl.py:move_deck` l.153-201 (pull = negative range, the furthest first; the exhausted-enemy rule is only for the enemy pull). Trial: `15B 1A 2A 16A 15C`: 16A (place 3) is pulled to place 1; the second pull changes nothing. | planned | ok | |
| R7 | Push: "Move the closest card in range X to the bottom of the deck" (p. 8). Decided in Part A: R32. The vampire has `push 2`, `push 3`, `push 5`, `push inf`. | `handybrawl.py:move_deck`. | planned | ok | |
| R8 | Hit of a monster: the closest non-exhausted enemy in range X (p. 9). Two hits in a row, `hit inf` (cards 15 A, 15 C, 17 B, 18 A). Decided in Part A: R7-R25. | `handybrawl.py:hit_deck`. Trial: `16A 15C 1A 2A` (two hits, the second hit takes the same card). | planned | ok | |
| R9 | The block of card 18 (sides A, B and D; no action after the arrow): "Monster - Must activate the furthest block that is in range of a hit that is targeting an ally card (including self) to negate received damage" (p. 10). Decided in Part A: R25. | `handybrawl.py:hit_deck`. The data has `shield=[]` on 18 A, 18 B and 18 D (printed: the block icon on those three sides, C has none). | planned | ok | |
| R10 | Invulnerability (feature, diamond with a person, p. 16): "A card with that feature cannot be targeted by any enemy action and cannot be damaged at all (not even by area effects like Pyromancer's Ablaze). Allies can still target cards with Invulnerability feature." Printed on card 18 A only. | The feature does not exist in the engine (`cardmodel.FEATURES` has `heavy`, `venom`, `webs`, `trap`). The data of 18 A has `heavy`: wrong feature (see C13). So the hero can hit, delay or quicken 18 A. | `tests/rules/test_vampire_actions.py`: `test_vampire_18a_has_invulnerability_and_18b_18d_stay_heavy`, `test_vampire_hit_of_a_hero_does_not_target_18a`, `test_vampire_the_block_of_18a_still_protects_other_monster_cards`, `test_vampire_arrow_does_not_target_18a`, `test_vampire_double_arrow_does_not_target_18a`, `test_vampire_delay_and_quicken_of_a_hero_do_not_move_18a`, `test_vampire_hero_push_and_pull_of_enemies_do_not_move_18a`, `test_vampire_teleport_of_a_hero_does_not_swap_18a`, `test_vampire_allies_may_target_18a_pull_ally_brings_it_next_to_the_active_card`, `test_vampire_trap_does_not_damage_18a_pulled_over_it` | fixed | bug. Add the feature Invulnerability: no enemy action may target or damage the card. Put it on 18 A instead of heavy (with C13). Fixed in the commit "feat: the feature Invulnerability, card 18 A has it": `cardmodel.FEATURES`, `deck.Deck.is_invulnerable` / `can_be_targeted` used by `hit_deck`, `arrow_deck`, `adjust_deck` (delay, quicken), `move_deck` (push, pull), `teleport_deck` and `_trap_triggers` (no trap damage); allies may still target the card. |
| R11 | Condition "Exhaustion" (red icon with the tombstone and "2+", cards 18 A, 18 B, 18 D, row 1): "The condition is met only if X or more other exhausted ally cards are present in the deck" (p. 16). All cards of the deck count, also the ones above the active card (p. 15 example, step 3). If it is met the row is played; a monster "must activate the first row of actions for which the condition is met" and that changes something (p. 10); else the next row. The resurrects after it each take the closest exhausted ally below the active card (p. 15, step 4-5). | Card data: `wounded_count(2, ...)` = the action `wounded` with the amount `'>2'`: the name says wounded (the book says exhausted) and `>2` means "more than 2" (the book: "2 or more"). The action has no handler: `play_action` raises `NotImplementedError`. Trial: `18A 15C 17C 1A` stops with "The action 'wounded' is not implemented yet." | `tests/rules/test_vampire_actions.py`: `test_vampire_18_condition_data_is_exhausted_2_or_more`, `test_vampire_18a_condition_not_met_plays_row_2`, `test_vampire_18a_inspired_counts_the_exhausted_ally_above_it`, `test_vampire_18a_condition_met_resurrects_the_closest_exhausted_allies`, `test_vampire_18a_one_exhausted_ally_is_not_enough`, `test_vampire_18a_exhausted_enemies_do_not_count`, `test_vampire_18b_condition_met_ends_with_the_flip`, `test_vampire_18d_condition_met_rotates_to_18c`, `test_vampire_condition_counts_the_cards_hidden_above_an_inspired_card`, `test_vampire_condition_met_but_only_the_card_itself_changes_uses_the_next_row`, `test_vampire_decks_play_to_the_end` | fixed | bug. Build the condition as the book says: 2 or more OTHER exhausted ally cards anywhere in the deck; rename it to exhausted. Fixed in the commit "feat: the condition Exhaustion (2 or more other exhausted allies) for card 18": `cardmodel.exhausted_count` (the action `exhausted`, amount 2), `handybrawl.exhausted_condition_deck` and `exhausted_allies`; the cards above an inspired card count through `Deck.above` (set by `_tail`). |
| R12 | Resurrect: "Choose the closest [exhausted ally] card in the deck and rotate it to its starting position" (p. 14); almost the same as heal, but for exhausted cards. | `handybrawl.py:revive_deck` l.455-480, `revive_card`: the closest exhausted ally, section A. Not tried: the only cards with a resurrect are the rows of card 18 behind the condition R11. | `tests/rules/test_vampire_actions.py`: `test_vampire_18a_condition_met_resurrects_the_closest_exhausted_allies`, `test_vampire_18a_inspired_counts_the_exhausted_ally_above_it`, `test_vampire_18b_condition_met_ends_with_the_flip`, `test_vampire_18d_condition_met_rotates_to_18c` | ok | Tried with the fix of R11 (Task 10.4): each resurrect takes the closest exhausted ally below the active card; a resurrect without a target is skipped. |
| R13 | A monster pulls its own ally over a trap card of the hero (huntress `trap`, p. 13): the pulled card takes 1 damage. If it now shows an active heavy feature "HERO must stop moving that card" (p. 13): the book says HERO, so a monster pull does not stop. The code does not stop (allies may move heavy cards, p. 11). It happens only with a heavy face that is reached by the damage (the ogre 6 A -> 6 D by `pull ally` of 7 C). Not possible with the vampire cards (18 B -> 18 D are both heavy). | `handybrawl.py:_move_over_traps`, `move_deck`. | `tests/rules/test_huntress_actions.py`: `test_vampire_r13_a_card_pulled_by_a_monster_stops_at_the_trap_that_made_it_heavy`, `test_vampire_r13_the_block_rotation_that_makes_a_pulled_card_heavy_also_stops_it`, `test_vampire_r13_a_pulled_card_that_does_not_show_heavy_after_the_damage_goes_on` | fixed | bug (user, 2026-12-27). A card that a monster pulls over a trap also stops at the spot where the damage made it heavy. Fixed in the commit "fix: a card that a monster pulls stops at the trap that made it heavy": `_move_over_traps` stops when the card newly shows heavy, whoever moves it. |

## Table C: card data (cards 15-18)

Every section of cards 15-18 in `cards.py` (l.105-130) compared with the printed cards in `2.5_-_a4.pdf`.
Checked: life (tombstone full / half / empty), feature, block, rows and their order, action, number, target colour
(white = any, black = enemy, teal = ally). The lower sections (B, D, and the lower half of the back sheet) are read
upside down: the first row is the lowest one.
"rot" = rotate (mandatory), "flip" = flip (mandatory). The numbers are the range or the power of the action.
Side C of card 15 is the wounded side, D the exhausted side. Cards 15 and 16: A, B healthy, C wounded, D exhausted;
cards 17 and 18: A, B healthy, C exhausted, D wounded. The code has the same lives in all 16 sections.

| Id | Card and section | Printed card | `cards.py` (line) | Test | Status | Decision |
|---|---|---|---|---|---|---|
| C1 | 15 A | healthy; row 1: hit 1, hit 1, flip; row 2: hit 6, rot | l.106, same as printed | planned | ok | |
| C2 | 15 B | healthy; row 1: pull 3 ally, pull 3 ally; row 2: hit 3, hit 3, hit 3, **flip** | l.107: the last icon is `rotate()` | `tests/rules/test_vampire_actions.py`: `test_vampire_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_vampire_15b_row_2_hits_three_times_and_flips_to_15d` | fixed | bug. Fixed: the last icon of row 2 is `flip()`. |
| C3 | 15 C | wounded; row 1: hit 1, hit 1, rot; row 2: hit 5 | l.108, same as printed | planned | ok | |
| C4 | 15 D | exhausted; row 1: push 3; row 2: hit 5 | l.109, same as printed | planned | ok | |
| C5 | 16 A | healthy; row 1: inspire, rot | l.112, same as printed | planned | ok | |
| C6 | 16 B | healthy; row 1: **inspire, inspire**, rot | l.113: `inspire(ALLY), rotate()` (one inspire) | `tests/rules/test_vampire_actions.py`: `test_vampire_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_vampire_16b_two_inspires_in_a_row_activate_the_same_ally_twice` | fixed | bug. Fixed: row 1 is `inspire, inspire, rotate`. |
| C7 | 16 C | wounded; row 1: push 2; row 2: hit 5 | l.114, same as printed | planned | ok | |
| C8 | 16 D | exhausted; row 1: inspire | l.115, same as printed | planned | ok | |
| C9 | 17 A | healthy; row 1: pull 3 (enemy), hit 1, push 3, rot; row 2: **pull 5 ally (teal), rot** | l.118: row 2 is `hit(5, ENEMY), rotate()` | `tests/rules/test_vampire_actions.py`: `test_vampire_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_vampire_17a_row_2_pulls_the_furthest_ally_in_range_5_and_rotates` | fixed | bug. Fixed: row 2 is `pull(5, ALLY), rotate()`. |
| C10 | 17 B | healthy; row 1: hit inf, hit inf, flip | l.119, same as printed | planned | ok | |
| C11 | 17 C | exhausted; row 1: hit 5; row 2: pull 5 ally | l.120, same as printed | planned | ok | |
| C12 | 17 D | wounded; row 1: pull 5 ally, flip; row 2: pull inf ally | l.121, same as printed | planned | ok | |
| C13 | 18 A | healthy, block (no action after it), **Invulnerability**; row 1: condition exhausted 2+, resurrect x3, rot; row 2: hit inf, push 5 | l.124-125: the feature is `heavy`, wrong (see R10); the condition is R11 | `tests/rules/test_vampire_actions.py`: `test_vampire_18a_has_invulnerability_and_18b_18d_stay_heavy`, `test_vampire_18_condition_data_is_exhausted_2_or_more`, `test_vampire_18a_condition_met_resurrects_the_closest_exhausted_allies` | fixed | bug (with R10). Fixed: the feature is `invulnerability`; the block stays; 18 B and 18 D keep `heavy`. The condition row: fixed with R11 (Task 10.4, `exhausted_count(2, ...)`). |
| C14 | 18 B | healthy, block, heavy; row 1: condition exhausted 2+, resurrect x3, flip; row 2: push inf, push inf | l.126-127, same as printed (the condition: R11) | `tests/rules/test_vampire_actions.py`: `test_vampire_18_condition_data_is_exhausted_2_or_more`, `test_vampire_18b_condition_met_ends_with_the_flip` | ok | The condition part: fixed with R11 (Task 10.4, `exhausted_count(2, ...)`). |
| C15 | 18 C | exhausted; row 1: push inf, push inf | l.128, same as printed | planned | ok | |
| C16 | 18 D | wounded, block, heavy; row 1: condition exhausted 2+, resurrect x3, rot; row 2: **hit inf** | l.129-130: row 2 is `push(INF, ENEMY)` | `tests/rules/test_vampire_actions.py`: `test_vampire_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_vampire_18d_condition_met_rotates_to_18c` | fixed | bug. Fixed: row 2 is `hit(INF, ENEMY)`. Row 1 (the condition): fixed with R11 (Task 10.4, `exhausted_count(2, ...)`). |

The tombstone lives, the blocks and the other features (heavy on 18 B and 18 D) are the same as printed in all
16 sections. Condition rows: only the name and the amount differ (R11).
