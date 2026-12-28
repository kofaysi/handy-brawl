# Rules check: huntress (cards 10-14)

Status: the huntress is playable since the commit "feat: the huntress is playable".

This file compares the engine (`handybrawl.py`, `registry.py`, `deck.py`) and the card data (`cards.py`)
with the official rules, version 2.5, for the five huntress cards. Same format as `warrior-ogre-check.md`.

- `gamerules/Rulebook_-_2.5_-_EN.pdf` (page numbers below are the numbers printed on the pages;
  one PDF page holds two printed pages),
- `gamerules/2.5_-_a4.pdf` (the printed cards: PDF page 3 = sides A/B of cards 10-14, PDF page 4 = sides C/D),
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf` (the help card "Kisah - Huntress").

Code line numbers are from commit `1289faf`.
A trial deck like `4A 11A 6B 7A` lists the cards from the top; "place" is counted from 0 (the active card).
The trial decks were played with `handybrawl.play_card` directly: `deck.validate_hash` still refuses the huntress
until she was added to `characters.IMPLEMENTED` (Task 8, done).

Status: `ok` = the code does what the book says (checked by reading and by a small trial run),
`diff` = the code does something else, `unclear` = the book does not say it clearly,
`untested` = looks right, but was not run,
`intended` = the code is kept on purpose (user decision),
`fixed` = changed to match v2.5 (set later, after the fix).
`Decision` is the decision of the user at the gate: `bug` = fix the engine or data to match v2.5,
`intended` = keep the code. It is empty until the user has answered.

Decided rules of Part A that also hold for the huntress (they are not asked again): the hero may skip any action
or do only the mandatory rotate (R4, R5); a hero hit may target any non-exhausted card in range when the icon
is white (R19); a hero block is optional, a monster block is mandatory (R21, R24, R25); delay and quicken may pass
heavy cards and keep every distance 1..X (R27, R28); the hero heal with a white icon takes any wounded card (R33).

## Summary

| Table | ok | diff | fixed | intended | unclear | untested | rows |
|---|---|---|---|---|---|---|---|
| Rules (R) | 11 | 0 | 10 | 1 | 0 | 0 | 22 |
| Card data (C) | 6 | 0 | 14 | 0 | 0 | 0 | 20 |

The 14 card rows that differed (all `fixed` now) were three kinds of difference only (see "Card data, the three kinds" below):
hit colour (8 sides), heal colour (3 sides), delay target `hero` (8 sides, some sides have two kinds).

Decisions of the user (2026-12-27, asked one at a time):

- Bug (fix to match v2.5): R1, R3, R5, R8, R9, R13 (with R14, R15, R16, R17), and the card data kinds K1, K2, K3
  (14 sides: C2, C3, C5, C6, C7, C8, C10, C11, C12, C13, C14, C18, C19, C20).
- Intended (keep the code): R12 (a dodge only works against hit, push and pull).
- The fix order is in "Fix plan" below.

## Fix plan

Fix groups of Task 7, in this order (each with its failing test first, from the book). All five are done
(2026-12-27); the column `Code location` of a `fixed` row describes the code before the fix, the history of the finding.

1. Card data K1, K2, K3 (14 sides; the delay of `HERO_TARGET` sides starts to work, which changes decks with a
   huntress only: cards 1-9 do not change).
2. Dodge: R8 + R9 (hit_deck: only the targeted card may dodge, a dodge card never removes other hits).
3. Arrow: R1 + R3 (hero targets in the bottom 3; double arrow with different targets, second closer to the top).
4. Maneuver: R5 (the last card).
5. Trap: R13-R17 (the feature name, the pass-over rule for every card on the way, the block of the moved card,
   the stop at a heavy card, also for the pull and push of monsters). Needs a design note first (the move is done
   step by step now: one result per end place).
   Design note (done): one helper `_move_over_traps(d, i, steps)` moves ONE card one place per step.
   At each step the card passes over exactly one card (also the card that was in its end place). The trap fires
   when the passed card shows `trap` on its face-up section, is of the other side than the moved card (an ally of
   the trap takes no damage) and the moved card is not exhausted. Then the moved card resolves the damage
   (`_trap_damage`) before it goes on: its own block only (a must on a monster card, a choice on a hero card,
   p. 10), else `hit_card`. If the damage (or the rotation of the block) made the moved card show `heavy` that it did
   not show before, the move ends at that spot, whoever moves it (Task 10.5, vampire R13: also a monster that pulls
   its own ally stops there). The helper returns, per step, every deck where the move may end. `adjust_deck`
   (delay/quicken, the player may stop after any step) keeps every step as a result, in the old order (quicken:
   the furthest place first). `move_deck` (push/pull, the whole way is a must) keeps only the end of the whole
   way and the heavy stops. Events: one move event per piece of the move between two traps, then the `hit` or
   the block's `rotate`; a move that passes no trap keeps exactly its one old event, so decks without a trap card
   give the same results in the same order (`compare.py --check` and `--replay`). The trap card that is moved
   itself is never passed over, so it damages nobody; step 2 (the top card to the bottom) is not an action and
   never looks at traps. The dodge is not asked for the trap damage (R12).

## Table R: rules

| Id | Rule (rulebook page) | Code location (file:function) | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | Arrow: "Choose any one card from the bottom 3 cards of the deck and damage it" (p. 11). The example: "Last card is a HERO card. You can damage it, but it's probably not the best idea." So a hero card among the bottom 3 is a legal target. | `handybrawl.py:arrow_deck` l.520-572, l.549 `if d.side(i) == 'monster'`: only monster cards are targets. Trial: `10A 6D 8B 1A` (1A is the last card) offers no arrow on 1A. | `test_huntress_arrow_may_damage_a_hero_card_among_the_bottom_3_cards`, `test_huntress_arrow_never_targets_the_active_card_in_a_deck_of_3_cards`, `test_huntress_arrow_on_a_hero_card_with_a_block_may_use_the_block_or_take_the_damage` | fixed | bug. The arrow may also target a hero card in the bottom 3 cards (never the active card). Fixed in the commit "fix: arrow may target a hero in the bottom 3 cards, the double arrow takes two different cards". |
| R2 | Arrow and block: "If a targeted enemy has an active block, they must use it to negate the damage. Another block cannot assist in negating damage inflicted on another card" (p. 11); p. 11 example: the target with a block is rotated and takes no damage, other monsters with a block do not help. | `handybrawl.py:arrow_deck` l.550-556: only the block of the target itself, mandatory, no damage. Trial: `10A 1A 6B 8B 7D` and `10A 6D 8B 1A` (6D = a block without arrow: no damage, no rotation). | `test_huntress_arrow_target_block_negates_the_damage_other_blocks_do_not_help`, `test_huntress_arrow_on_a_hero_card_with_a_block_may_use_the_block_or_take_the_damage` | ok | |
| R3 | Double arrow: "Two arrow actions that must target different cards (targeting only one card is allowed)" (help card); "if both of them are activated, the second action's target must be closer to the top of the deck than first action's target" (p. 9, Double actions). Damage is resolved from the card closest to the bottom (p. 4). So with 3 targets: 3 results with one arrow and 3 results with two arrows. | `handybrawl.py:arrow_deck` l.543, l.548, l.560: `target_list` is one iterator (`reversed(range(...))`). The inner loop `for j in target_list` uses it up, so the outer loop ends after the first card. Trial: `12B 1A 6B 8B 7D` (bottom 3: 6B, 8B, 7D) gives only the hit on the last card (7D to 7C); no hit on 6B or 8B, no two-card result. | `test_huntress_double_arrow_takes_different_cards_the_second_closer_to_the_top`, `test_huntress_double_arrow_never_damages_the_same_card_twice`, `test_huntress_double_arrow_each_arrow_resolves_its_own_block` | fixed | bug. Double arrow: one arrow on any of the 3 cards, or two arrows on two different cards, the second closer to the top. Fixed in the commit "fix: arrow may target a hero in the bottom 3 cards, the double arrow takes two different cards". |
| R4 | Maneuver: "You may rotate any other card in the deck, but in such a way that its health level doesn't increase (it may stay the same or decrease)" (p. 12). "Other" = never the card itself (p. 5). | `handybrawl.py:maneuver_deck` l.494-517: `lives.index(current) >= lives.index(rotated)`: same or lower health is allowed, higher is not. | `test_huntress_maneuver_rotating_to_a_lower_health_is_allowed`, `test_huntress_maneuver_never_raises_the_health` | ok | |
| R5 | Maneuver may take "any other card in the deck" (p. 12): the last card of the deck is a legal target. | `handybrawl.py:maneuver_deck` l.509 `range(1, len(d.cards) - 1)`: the last card is skipped. Trial: `11B 6A 7A 1A` (the hero 1A is the last card): the double maneuver of 11B offers nothing. | `test_huntress_maneuver_may_rotate_the_last_card_of_the_deck` | fixed | bug. The maneuver may also rotate the last card of the deck. Fixed in the commit "fix: the maneuver may rotate the last card of the deck". |
| R6 | Maneuver icon is green = the colour of the set = allies only (p. 5, Targeting). The p. 12 example also speaks about the own cards ("usually not a good move"). | `handybrawl.py:maneuver_deck` l.511 `d.is_ally(i)`: only cards of the side of the top card. | `test_huntress_maneuver_is_for_allies_only` | ok | |
| R7 | Two maneuver icons next to each other without the "not equal" sign (11 B): two separate optional actions. The "different card" rule belongs to the sign (p. 9). | `handybrawl.py:play_hero_row` l.666-689: each action is done or skipped, left to right. The same card may be rotated twice. Trial: `11B 1A 2A 6A 7A 8A` offers the two maneuvers on 1A and 2A. | planned | ok | |
| R8 | Dodge, a monster hit: "a defensive reaction which can be activated in reaction to any action that targets a card with active dodge" (p. 12). Only the card that is targeted may dodge: the monster hits the closest non-exhausted hero in range (p. 9). "Unlike block it cannot assist other cards" (p. 12). | `handybrawl.py:hit_deck` l.344-358: the loop plays the dodge of the first hero card with dodge among all cards in range, not of the target. Trial: `8A 1A 11A 6A` (ogre hit 4): the closest hero is 1A, but the engine offers "11A dodges" (`8B 1A 11B 6A`). | `test_huntress_dodge_belongs_to_the_targeted_card_only`, `test_huntress_dodge_of_the_target_is_one_more_result_next_to_the_damage` | fixed | bug. Only the card that is targeted may dodge. |
| R9 | Dodge, a hero hit: the dodge only protects the card that has it; it must never stop the hits of the hero on other cards. | `handybrawl.py:hit_deck` l.344-348, l.360: `dodge_found` is set again on every pass of the loop, so only the closest card in range decides. If it has a dodge (even an ally), the hero's hit gives no result at all. Trial: `4A 11A 6B 7A` offers no hit; `4A 1A 6B 7A` (1A without dodge) offers hits on 6B and 7A. | `test_huntress_dodge_card_never_removes_the_hits_of_the_hero_on_other_cards` | fixed | bug. A dodge on a card must not remove the other hits of the hero. |
| R10 | Dodge: the player may use it or not; after it the actions after the arrow are done (rotate), "don't change that card's position" (p. 10 Reactions, p. 12). After the rotate the card has no active dodge. | `handybrawl.py:hit_deck` l.344-358 and `move_deck` l.186-188: the dodge result is one more result next to the damage result; `play_reaction` rotates the card. Trial: `8A 11A 1A 6A` gives both "11 dodges" and "11 is hit". | planned | ok | |
| R11 | Dodge against push and pull: "It can negate ANY targeting action, e.g. hit, push or pull" (p. 12). | `handybrawl.py:move_deck` l.186-188: the card that is moved may dodge, the movement is then not done. Trial: `8C 1A 11A 6A` (pull 6): results "pulled", "11 dodges the pull" (11B, then the hit on 1A). | planned | ok | |
| R12 | Dodge against any other targeting action, also the actions of the own side (delay, quicken, maneuver, heal on a card with an active dodge): "ANY targeting action" (p. 12). Rare: the player would target an own card only to turn it by the dodge. | `handybrawl.py:adjust_deck`, `maneuver_deck`, `revive_deck`: no dodge result. Not tried: no printed example. | planned | intended | intended. Dodge only against hit, push and pull. Keep the code. |
| R13 | Trap: "If an enemy card is moved in any way OVER a card with trap feature, that enemy card suffers damage" (p. 13). One damage per trap. | `handybrawl.py:_trap_triggers` l.27-32: looks for `'traps'` but the feature is `'trap'`, so it never fires. `adjust_deck` l.112-117 also asks `not d.is_ally(j)` for the trap card, which is the wrong way round (the trap card is a hero, an ally of the hero who moves). Trial: `4A 10A 6A 8A` (quicken 8A over the trap card 10A, trap active on 10A): 8A moves, no damage. | `test_huntress_trap_damages_an_enemy_card_quickened_over_it`, `test_huntress_trap_damages_an_enemy_card_delayed_over_it` | fixed | bug. Implement the trap as p. 13 says; R14-R17 are decided together with R13. Fixed in the commit "fix: the trap hurts enemy cards that are moved over it (p. 13)". |
| R14 | Trap, "moved in any way": also a monster that pulls or pushes its ally monster over a trap (vampire pull 3 ally). Allies of the trap card never take damage (p. 13). | `handybrawl.py:move_deck` l.153-201: no trap check at all. | `test_huntress_trap_never_damages_an_ally_card_of_the_trap`, `test_huntress_trap_damages_a_monster_pulled_by_its_ally_monster`, `test_huntress_trap_never_damages_a_hero_pulled_over_it` | fixed | bug. Same decision as R13. Fixed in the commit "fix: the trap hurts enemy cards that are moved over it (p. 13)". |
| R15 | Trap: "One trap inflicts one damage, but single movement may result in triggering more traps"; every card passed over counts, not only the place where the card stops (p. 13). | `handybrawl.py:adjust_deck` l.112-117 looks at the card in the end place `j` only. | `test_huntress_trap_two_traps_in_one_movement_give_two_damages` | fixed | bug. Same decision as R13. Fixed in the commit "fix: the trap hurts enemy cards that are moved over it (p. 13)". |
| R16 | Trap: "Triggering the trap doesn't end movement, but before continuing movement the card must first resolve taking damage". A block on the monster card that is moved must be used to negate the trap damage; blocks of other cards cannot (p. 13). | `handybrawl.py:adjust_deck` l.115 `hit_card`: the damage is made directly, the block of the moved card is not asked. | `test_huntress_trap_block_of_the_moved_monster_must_negate_the_damage_other_blocks_do_not_help` | fixed | bug. Same decision as R13. Fixed in the commit "fix: the trap hurts enemy cards that are moved over it (p. 13)". |
| R17 | Trap: "if as a result of enemy card moving over a trap, the enemy card is damaged and now has an active heavy feature, HERO must stop moving that card at that exact spot" (p. 13, example 1-6). Trap damages only in step 1 of the turn, not when a card goes to the bottom in step 2. | `handybrawl.py:adjust_deck` l.112-117: no stop. Step 2 is not an action, so the second part is `ok`. | `test_huntress_trap_stops_the_move_when_the_moved_card_shows_an_active_heavy`, `test_huntress_trap_does_nothing_in_step_2_of_the_turn` | fixed | bug. Same decision as R13. Fixed in the commit "fix: the trap hurts enemy cards that are moved over it (p. 13)". |
| R18 | Delay and quicken with a black (enemy), green (ally) or white (any) icon: "Move target card up to X spaces" (p. 7); Weight: "Cards with that icon cannot be moved by enemy cards (allies may still change its position)" (p. 11). Decided in Part A: R26-R30. | `handybrawl.py:adjust_deck` l.78-125: `'ally'` = cards of the side of the top card, `'enemy'` = the other side without heavy, `'any'` = both. Trial: `11B 1A 2A 6A 7A 8A` (quicken 2 enemy moves 6A and 8A, not the heavy 7A; 1A and 2A stay). | planned | ok | |
| R19 | Hit, range 1, white icon (huntress cards 11 A, 13 A, ...): any non-exhausted card in range (p. 9; help card: "Damage any non-exhausted card in range X"). Decided in Part A: R19, R21. The data difference is in the table C (kind K1). | `handybrawl.py:hit_deck` l.276-368 (target colour `t`). | planned | ok | |
| R20 | Heal, white icon: "Choose any card in the deck and rotate it to its starting position" (p. 9); help card: "Return any wounded card to its starting position". Decided in Part A: R33. The data difference is in the table C (kind K2). | `handybrawl.py:revive_deck` l.394-425: `'any'` takes any wounded card, also a monster. | planned | ok | |
| R21 | The hero picks one row, does the actions from left to right, may skip any, the rotate is mandatory (p. 3). Decided in Part A: R3-R6. | `handybrawl.py:play_hero_row` l.666-689. | planned | ok | |
| R22 | The trap card does not damage a card that it moves itself: "never inflicts damage when being moved itself" (p. 13). Trap damage only in step 1 (p. 13). | `handybrawl.py:adjust_deck`, `move_deck`: the trap is looked up only on the card that is passed over, and only inside an action (step 1). | `test_huntress_trap_card_moved_itself_damages_nobody`, `test_huntress_trap_does_nothing_in_step_2_of_the_turn` | ok | |

The rows R13-R17 are one decision: R13 asks "fix the trap as p. 13 says". If the user answers A, the fix task
implements R13-R17 together (in one group, with the tests for each sentence of p. 13).

## Table C: card data (cards 10-14)

Every section of cards 10-14 in `cards.py` (l.73-103) compared with the printed cards in `2.5_-_a4.pdf`.
Checked: life (leaf full / half / empty), feature (trap), dodge reaction and what follows it, rows and their order,
action, number, target colour (white = any, black = enemy, green = ally).
"rot" = rotate (mandatory). "dodge -> rot" = dodge reaction followed by rotate.
The lower sections (B, D, and C of the second page) are read upside down on the printed card: the first row is the
lowest one.

| Id | Card and section | Printed card | `cards.py` (line) | Test | Status | Decision |
|---|---|---|---|---|---|---|
| C1 | 10 A | healthy, trap; row 1: arrow, rot; row 2: delay 2 (green), maneuver | l.74, same as printed | planned | ok | |
| C2 | 10 B | healthy, trap; row 1: quicken 2 (black), maneuver, rot; row 2: **heal (white = any)** | l.75: `heal(ALLY)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_heal_white_returns_any_wounded_card_also_a_monster_to_its_starting_position` | fixed | bug (see K2). |
| C3 | 10 C | exhausted, trap; row 1: maneuver; row 2: **hit 1 (white = any)**; row 3: delay 1 (white) | l.76: `hit(1, ENEMY)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_hit_white_damages_any_card_in_range_also_an_own_hero_card` | fixed | bug (see K1). |
| C4 | 10 D | wounded, trap; row 1: arrow, arrow (double); row 2: maneuver; row 3: quicken 1 (white) | l.77, same as printed | planned | ok | |
| C5 | 11 A | healthy, dodge -> rot; row 1: arrow, rot; row 2: quicken 2 (black), maneuver, rot; row 3: **hit 1 (white = any)**, rot | l.80-81: `hit(1, ENEMY)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_hit_white_damages_any_card_in_range_also_an_own_hero_card` | fixed | bug (see K1). |
| C6 | 11 B | healthy; row 1: **delay 2 (green = ally)**; row 2: quicken 2 (black); row 3: maneuver, maneuver | l.82: `delay(2, HERO_TARGET)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_delay_green_moves_an_ally_card_up_to_x_places_also_past_a_heavy_card` | fixed | bug (see K3). |
| C7 | 11 C | wounded; row 1: **hit 1, hit 1 (both white = any)**, rot; row 2: quicken 2 (black), maneuver | l.83: `hit(1, ENEMY)` twice | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_hit_white_damages_any_card_in_range_also_an_own_hero_card` | fixed | bug (see K1). |
| C8 | 11 D | exhausted; row 1: **hit 1 (white = any)**, maneuver, **delay 2 (green = ally)** | l.84: `hit(1, ENEMY)`, `delay(2, HERO_TARGET)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_hit_white_damages_any_card_in_range_also_an_own_hero_card`, `test_huntress_delay_green_moves_an_ally_card_up_to_x_places_also_past_a_heavy_card` | fixed | bug (see K1, K3). |
| C9 | 12 A | healthy, dodge -> rot; row 1: maneuver, quicken 2 (black), rot; row 2: delay 1 (white), rot | l.87, same as printed | planned | ok | |
| C10 | 12 B | healthy, trap; row 1: arrow, arrow (double); row 2: **delay 2 (green = ally)**, maneuver | l.88: `delay(2, HERO_TARGET)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_delay_green_moves_an_ally_card_up_to_x_places_also_past_a_heavy_card` | fixed | bug (see K3). |
| C11 | 12 C | wounded, trap; row 1: **delay 2 (green = ally)**, arrow; row 2: maneuver | l.89: `delay(2, HERO_TARGET)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_delay_green_moves_an_ally_card_up_to_x_places_also_past_a_heavy_card` | fixed | bug (see K3). |
| C12 | 12 D | exhausted, trap; row 1: **delay 2 (green = ally)**, quicken 2 (black); row 2: maneuver, **hit 1 (white = any)** | l.90-91: `delay(2, HERO_TARGET)`, `hit(1, ENEMY)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_hit_white_damages_any_card_in_range_also_an_own_hero_card`, `test_huntress_delay_green_moves_an_ally_card_up_to_x_places_also_past_a_heavy_card` | fixed | bug (see K1, K3). |
| C13 | 13 A | healthy, trap; row 1: maneuver, rot; row 2: **hit 1 (white = any)**; row 3: delay 1 (white) | l.94: `hit(1, ENEMY)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_hit_white_damages_any_card_in_range_also_an_own_hero_card` | fixed | bug (see K1). |
| C14 | 13 B | healthy; row 1: arrow, rot; row 2: maneuver, **hit 1 (white = any)**, rot; row 3: quicken 2 (black) | l.95: `hit(1, ENEMY)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_hit_white_damages_any_card_in_range_also_an_own_hero_card` | fixed | bug (see K1). |
| C15 | 13 C | exhausted, trap; row 1: arrow; row 2: maneuver; row 3: delay 1 (white) | l.96, same as printed | planned | ok | |
| C16 | 13 D | wounded; row 1: arrow; row 2: quicken 2 (black), maneuver | l.97, same as printed | planned | ok | |
| C17 | 14 A | healthy, dodge -> rot; row 1: arrow, rot; row 2: quicken 2 (black), rot | l.100, same as printed | planned | ok | |
| C18 | 14 B | healthy; row 1: arrow, arrow (double); row 2: **delay 2 (green = ally)**, maneuver; row 3: **heal (white = any)** | l.101: `delay(2, HERO_TARGET)`, `heal(ALLY)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_heal_white_returns_any_wounded_card_also_a_monster_to_its_starting_position`, `test_huntress_delay_green_moves_an_ally_card_up_to_x_places_also_past_a_heavy_card` | fixed | bug (see K2, K3). |
| C19 | 14 C | wounded, trap; row 1: **delay 2 (green = ally)**, quicken 2 (black); row 2: maneuver, **hit 1 (white = any)** | l.102: `delay(2, HERO_TARGET)`, `hit(1, ENEMY)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_hit_white_damages_any_card_in_range_also_an_own_hero_card`, `test_huntress_delay_green_moves_an_ally_card_up_to_x_places_also_past_a_heavy_card` | fixed | bug (see K1, K3). |
| C20 | 14 D | exhausted; row 1: arrow; row 2: **delay 2 (green = ally)**; row 3: **heal (white = any)** | l.103: `delay(2, HERO_TARGET)`, `heal(ALLY)` | `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card`, `test_huntress_heal_white_returns_any_wounded_card_also_a_monster_to_its_starting_position`, `test_huntress_delay_green_moves_an_ally_card_up_to_x_places_also_past_a_heavy_card` | fixed | bug (see K2, K3). |

Summary count: 6 rows `ok` (C1, C4, C9, C15, C16, C17), 14 rows `fixed` (were `diff`). The lives, the trap features, the dodge
reactions, the mandatory rotates and the order of the rows are the same as printed in all 20 sections;
only the target colours differ.

### Card data, the three kinds

The 14 `diff` rows are three kinds of difference. They are asked as three questions (not 14).

| Kind | What the printed card shows | What `cards.py` has | Sides | Effect in the game today | Decision |
|---|---|---|---|---|---|
| K1 hit colour | hit 1 on a **white** icon = any card in range (same as the warrior hit, C37 of Part A) | `hit(1, ENEMY)` | 10 C, 11 A, 11 C (two hits), 11 D, 12 D, 13 A, 13 B, 14 C (8 sides, 9 hit icons). Every huntress hit is white. | The huntress hit can only take a monster, never an own hero (the white icon says any card). | bug. Change all 8 sides to hit 1 with target any (white). Fixed in the commit "fix: huntress card data follows the printed v2.5 cards (hit and heal white = any, delay green = ally)"; test `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card` and `test_huntress_hit_white_damages_any_card_in_range_also_an_own_hero_card`. |
| K2 heal colour | heal on a **white** icon = any wounded card (monsters too, as the warrior heal, R33) | `heal(ALLY)` | 10 B, 14 B, 14 D (3 sides) | The huntress heal cannot heal a wounded monster. (Not a big loss, but the rule R33 says "any card".) | bug. Change 10 B, 14 B and 14 D to heal with target any (white). Fixed in the commit "fix: huntress card data follows the printed v2.5 cards (hit and heal white = any, delay green = ally)"; test `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card` and `test_huntress_heal_white_returns_any_wounded_card_also_a_monster_to_its_starting_position`. |
| K3 delay target | delay 2 on a **green** icon = ally cards (the colour of the set), same as 10 A | `delay(2, HERO_TARGET)`: the target `'hero'` is not tested by `adjust_deck` (`'ally'`, `'any'`, `'enemy'` only), so the delay finds no card | 11 B, 11 D, 12 B, 12 C, 12 D, 14 B, 14 C, 14 D (8 sides) | **The delay never happens.** Trial: `11B 1A 2A 6A 7A 8A` has no result for the row `delay 2`. 10 A has `delay(2, ALLY)` and works. | bug. Change the 8 sides to delay 2 with target ally (green), like 10 A; remove the unused target `HERO_TARGET`. Fixed in the commit "fix: huntress card data follows the printed v2.5 cards (hit and heal white = any, delay green = ally)" (`HERO_TARGET` removed); test `test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card` and `test_huntress_delay_green_moves_an_ally_card_up_to_x_places_also_past_a_heavy_card`. |

Correction (2026-12-27, from the user at the gate): the hit of 14 C is white, not black. It was misread at a low
resolution and checked again at 400 dpi (the printed card 14 C, row 2: maneuver, hit 1 white). So all huntress hits
are white and K1 has 8 sides. The green circle with the red cross is the maneuver icon (book p. 12), not a heal.
