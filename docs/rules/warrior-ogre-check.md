# Rules check: warrior and ogre (cards 1-9)

This file compares the engine (`handybrawl.py`, `game.py`, `deck.py`) and the card data (`cards.py`)
with the official rules, version 2.5:

- `gamerules/Rulebook_-_2.5_-_EN.pdf` (page numbers below are the numbers printed on the pages;
  one PDF page holds two printed pages),
- `gamerules/2.5_-_a4.pdf` (the printed cards; PDF page 1 = sides A/B, page 2 = sides C/D),
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf` (the help cards "Ragnar - Warrior" and "Gonk - Ogre").

Version note: the code's card data was typed from the v2.3 cards; the target is v2.5 (PDFs in gamerules/).

Only the rules used by cards 1-9 are in the table. Line numbers are from commit `e924b29`.
A trial deck like `1A 2A 7A` lists the cards from the top; "place" is counted from 0 (the active card).

Status: `ok` = the code does what the book says (checked by reading and by a small trial run),
`diff` = the code does something else, `unclear` = the book does not say it clearly,
`untested` = looks right, but was not run,
`intended` = the code is kept on purpose (user decision),
`fixed` = changed to match v2.5 (set later, after the fix).
`Decision` is the user's decision of 2026-12-25: `bug` = fix the engine or data to match v2.5, `intended` = keep the code.

## Summary

| Table | ok | diff | fixed | intended | unclear | untested | rows |
|---|---|---|---|---|---|---|---|
| Rules (R) | 25 | 0 | 8 | 1 | 0 | 1 | 35 |
| Card data (C) | 28 | 0 | 10 | 0 | 0 | 0 | 38 |

Decisions (2026-12-25):

- Bug (fix to match v2.5): R4, R5, R13, R19, R21, R27, R28, R33, C4, C8, C9, C15, C21, C22, C29, C34, C37, C38.
- Intended (keep the code): R8 (the monster rotates because the row has a mandatory rotate).
- R10 stays `untested`: not observable with cards 1-9, no action.
- The fix order is in "Fix plan" below.

## Fix plan

Planned fix groups, in this order:

1. R4 + R5: the hero may skip the last action of a row, or do only the rotate.
2. R13: all cards exhausted is a `loss`.
3. R19 + C37, including a block on an own hero card: the hero hit may target any non-exhausted card in range.
4. R21: a hero's own block must not cancel the hero's hit on a monster.
5. R27 + R28: delay may pass a heavy card; quicken keeps every distance 1..X.
6. R33 + C38: the warrior heal may target any wounded card.
7. Card data C4, C8, C9, C15, C21, C22, C29, C34 in one batch.

## Table R: rules

| Id | Rule (rulebook page) | Code location (file:function) | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | Turn order: 1. resolve the top card, 2. move the top card to the bottom, 3. check the end of the game; repeat (p. 3). | `game.py:play` l.135-159 (`play_card`, `back_shift`, `get_status`) | `test_turn_resolves_top_card_then_moves_it_to_the_bottom` | ok | |
| R2 | Setup: all cards in the start section (circle top right = A), shuffled; "if you want to make things easier, make sure that a HERO card is on top" (optional). The deck is not shuffled again and loops (p. 1). | `deck.py:normalize_hash` (default A), `deck.py:validate_hash`, `simulate.py` start deck; top card = index 0 | `test_setup_all_cards_in_section_a_in_given_order_and_loop` | ok | |
| R3 | Hero: "may pick ANY ONE row of actions pointed by white stripe"; "icons in a row are activated one by one from left to right" (p. 3). | `handybrawl.py:play_card` l.804-848 | `test_hero_picks_any_one_row_and_does_its_actions_left_to_right` | ok | |
| R4 | Hero: "Performing an action as the HERO is optional, unless an icon has an additional (!)" (p. 3). So each action can be skipped. | `handybrawl.py:play_card` l.808-822: decks before the last action are kept only as input; results without the last action are lost if the last action has any target. Trial: deck 5A 1A 6A 2A (row: quicken 2, hit 2) gives only "hit" and "quicken + hit"; "quicken only" is missing. The code has a todo about it (l.819-820). | `test_hero_may_skip_any_action_of_the_row_also_the_last_one` | fixed | bug. Hero may skip the last action of a row. Fix together with R5. |
| R5 | Hero: a row may be chosen and only its mandatory rotate done; example: "Both of these actions are optional, but will result in rotating the card, which is mandatory" (p. 3). | `handybrawl.py:play_card` l.828-833: when some result changes other cards, results that change only the active card are removed. Trial: deck 1A 2A 6A has no "rotate only" result (1B 2A 6A). | `test_hero_may_do_only_the_mandatory_rotate_of_a_row` | fixed | bug. Hero may pick a row and do only its rotate. Fix together with R4. |
| R6 | Hero: "Player may also not choose any row" (p. 3). | `handybrawl.py:play_card` l.855-857 (result with action `None`); `game.py:play` l.109-112 puts it first, index 0 | `test_hero_may_choose_no_row` | ok | |
| R7 | Monster: "must pick the FIRST row ... which when resolved would change the state of any other card in the deck at least temporarily" (p. 3, also p. 4 example). Own rotation does not count. | `handybrawl.py:play_card` l.828-837 with `deck_changed` (compares cards 1..end, not the top card); `break` after the first changed row | `test_monster_takes_the_first_row_that_changes_another_card` | ok | |
| R8 | Monster: "If none of the actions in a row would change anything in the game, do nothing and move to 2nd step" (p. 3). So no rotate either. | `handybrawl.py:play_card` l.839-844 keeps the rows that only rotate the monster; `game.py:play` l.115 skips index 0 ("do nothing") for the monster. Trial: deck 7A 6A 8A 9A 2C 1A (hit 4 has no target) is played as 7B (rotated). | planned | intended | intended. The row has a mandatory rotate, so the monster rotates even if nothing is damaged. Keep the code. |
| R9 | Monster: "you must pick the FIRST row" (p. 3); the book says actions are optional only for the HERO ("Performing an action as the HERO is optional", p. 3), so the monster must do every action of the row. Conclusion (not a quote): an action that has no target simply has no effect. | `handybrawl.py:play_card` l.812-814. Trial: 7D 6A 8A 9A 1A: push has no target, hit 5 is done. | `test_monster_must_do_every_action_of_its_row` | ok | |
| R10 | Monster: "When checking if an action would change sth, ignore the reactions" (p. 3). | `handybrawl.py:play_card` l.828-837 counts results of reactions too. For cards 1-9 a hero block is always on a card that is also a valid hit target, so the choice of row is the same. Not observable with cards 1-9: the block of a hero always also changes a card (it rotates), so both readings choose the same row. | `test_monster_plays_row_2_when_row_1_changes_nothing_and_a_hero_has_a_block` (only checks that row 2 is played) | untested | not observable with cards 1-9, no action. |
| R11 | Step 2: "Simply move the top card to the bottom of the deck" (p. 4). | `game.py:play` l.140 `back_shift` (`handybrawl.py:back_shift` l.78-91) | `test_step2_top_card_goes_to_the_bottom_of_the_deck` | ok | |
| R12 | Win: all MONSTER cards exhausted. Lose: all HERO cards exhausted (p. 5, step 3). | `game.py:play` l.154-159; `handybrawl.py:get_status` l.524-538 (exhausted = 0 points) | `test_all_monsters_exhausted_is_a_win_right_after_the_turn`, `test_all_monsters_exhausted_at_the_start_is_a_win`, `test_all_heroes_exhausted_is_a_loss_right_after_the_turn`, `test_a_living_monster_and_a_living_hero_do_not_end_the_game` | ok | |
| R13 | All cards exhausted: the book lists it under "You lose when" (p. 5); "(consider this a thematic win)" is only an extra note. | `game.py:play` l.154-157 gave `draw`; now gives `loss` | `test_all_cards_exhausted_at_the_same_time_is_a_loss`, `test_all_cards_exhausted_one_card_per_side_is_a_loss` | fixed | bug. Count "all cards exhausted" as a LOSS (book p. 5, "You lose when"). The outcome `draw` no longer exists. |
| R14 | Targeting by icon background: white = any card, black = enemies, set colour = allies (p. 5). | Third item of each action in `cards.py`; used by `handybrawl.py:adjust_deck` (delay, quicken), `move_deck` (push, pull) and `hit_deck` (since the R19 fix) and `revive_deck` (since the R33 fix). | `test_icon_background_white_any_black_enemies_brown_allies` | ok | |
| R15 | "A card can NEVER target itself", only rotate (and flip) act on the card itself (p. 5). | All target loops start at index 1: `hit_deck` l.316/319, `adjust_deck` l.152, `move_deck` l.211, `revive_deck` l.476 | `test_a_card_never_targets_itself` | ok | |
| R16 | A reaction "can never be activated on the top card" (p. 7); after a reaction, do not change that card's position (p. 10). | `handybrawl.py:hit_deck` l.322-332 (positions 1..range only); `intercept`/`rotate_card` only rotate | `test_reaction_is_not_used_by_the_top_card_and_keeps_its_place` | ok | |
| R17 | Damage: rotate to a section with a lower life level, healthy -> wounded -> exhausted, 1 damage = 1 level; exhausted cards cannot be damaged. If several sections have the same level, pick any (p. 6). For cards 1-9 each card has one wounded and one exhausted section, so there is no choice. | `handybrawl.py:hit_card` l.441-446; `hit_deck` l.362 skips exhausted cards. Trial: 7D -> 7C, 6A -> 6D. | `test_damage_healthy_to_wounded_wounded_to_exhausted_exhausted_untouched` | ok | |
| R18 | Rotate: "Rotate this card, so that its bottom section becomes an active one" (p. 9); 180°, same side (reference card). | `handybrawl.py:rotate` l.57-69 (A<->B, C<->D); `rotate_card` l.269-283 | `test_rotate_turns_the_card_to_the_other_section_on_the_same_side` | ok | |
| R19 | Hero hit: "Choose any card in range X and damage it" (p. 9); the warrior hit icon is white = any card (p. 5), so also own hero cards. More evidence: the Huntress arrow example on p. 11 says a hero may damage its own HERO card ("Last card is a HERO card. You can damage it, but it's probably not the best idea"). | `handybrawl.py:hit_deck` l.360-362 allows only cards of the other type; the target item `'enemy'` is not read. Trial: 1A 2A 3A 7A gives no result (2A and 3A cannot be hit). Fixed: `hit_deck` reads the target item (warrior `'any'`); 1A 2A 3A 7A gives 2D or 3D; a hit on an own hero card may be answered by a hero block in range. | `test_hero_hit_may_target_any_card_also_an_own_hero_card`, `test_hero_hit_on_an_own_card_may_be_blocked_by_a_hero_block_in_range`, `test_monster_hit_still_takes_only_the_closest_enemy_hero` | fixed | bug. The hero hit may target any non-exhausted card in range, own hero cards included. A hit on an own hero card can be blocked by hero blocks in range (book p. 10: a block "may be used to negate damage targeted at itself"). |
| R20 | Hero hit: every non-exhausted card in range X may be chosen; range X = the X cards after the active card (p. 9). | `handybrawl.py:hit_deck` l.312-316, 356-368. Trial: 1A 6A 7A 2A gives 6D or 7D; 1A 6C 7A skips the exhausted 6C. | `test_hero_hit_choose_any_card_in_range_that_is_not_exhausted` | ok | |
| R21 | Only enemy blocks stop a hit; a hero's own block is not a reaction to its own hit (p. 10, Block). | `handybrawl.py:hit_deck` l.322-324 and 356-359: `shield_found` is set again for every card and keeps the value of the last card checked (position 1). If position 1 is a hero card with a block, the hero's hit has no result. Trial: 1A 2B 7A 8B gives nothing; 1A 2A 7A 8B gives 7D. Fixed: a hero block reacts only when a hero card is the target, a monster block only when a monster card is the target; 1A 2B 7A 8B gives 7D, 2D, 2A (2B blocks) or nothing. | `test_hero_own_block_does_not_cancel_the_hero_hit_on_a_monster` | fixed | bug. A hero's own block must not cancel the hero's hit on a monster. A block protects only the card itself or the allies that are targeted. |
| R22 | Monster hit: "Choose the closest non-exhausted card in range X and damage it"; black icon = enemy (p. 9). | `handybrawl.py:hit_deck` l.319, 360-371 (`break` after the first hit). Trial: 7A 1C 2A 3A gives 2D. | `test_monster_hit_takes_the_closest_card_that_is_not_exhausted` | ok | |
| R23 | Hit with ∞: range is the whole deck. The book does not define ∞ for hit; p. 41 calls it "infinity". | `handybrawl.py:hit_deck` l.312-313. Trial: 6D 7A 8A 1C 2A hits 2A at position 4. | `test_hit_infinity_reaches_the_whole_deck` | ok | |
| R24 | Hero block: "May activate any one (block) that is in range of the (hit) attack to negate received damage", then do the actions after the arrow (rotate) (p. 10). | `handybrawl.py:hit_deck` l.322-332 (one result per hero block in range) plus the damage result l.356-371. Trial: 7A 1A 2B 4A (hit 4) gives block by 2B, block by 4A, or 1D. | `test_hero_may_use_any_one_block_in_range_of_the_hit` | ok | |
| R25 | Monster block: "Must activate the furthest (block) that is in range of a (hit) that is targeting an ally card (including self)", then the actions after the arrow; a block without arrow only negates (p. 10). | `handybrawl.py:hit_deck` l.316 (furthest first), 322-335 (`break`), 356-359 (no damage). Trial (v2.3 data): 4A 7B 1A 6B 2A uses 6B; 1D 7A 6D 8A (6D block, no arrow) gives no change. Depends on card data C21, C22, C29, C34; with the v2.5 data (fixed) 6A, 8A and 9B have a block and 6B has none: 4A 8A 1A 9B 2A uses 9B. | `test_monster_must_use_the_furthest_block_in_range_of_the_hit` | ok | |
| R26 | Heavy (Weight): "Cards with that icon cannot be moved by enemy cards (allies may still change its position)" (p. 11). | `handybrawl.py:adjust_deck` l.160-162 (hero cannot move a heavy monster); `move_deck` l.216-223 (ally pull is allowed) | `test_heavy_card_can_not_be_moved_by_enemies_but_allies_may_move_it` | ok | |
| R27 | Heavy: a card may be moved past a heavy card; the heavy card then shifts by one place. The text of p. 11 does not say it, but the examples do: p. 7 quicken example, deck 5A 7A 8A 1C, 1C quickened 2 past heavy 7A gives 5A 1C 7A 8A; p. 8 delay example, deck 1C 8A 7A 5A, 8A delayed 2 past heavy 7A gives 1C 7A 5A 8A. | `handybrawl.py:adjust_deck` l.170-171: after a move onto the place of a heavy card the loop stops, so delay cannot pass a heavy card. Trial of the p. 8 example: delay 2 on 1C 8A 7A 5A gives only 1C 7A 8A 5A (the book's 1C 7A 5A 8A is missing). Quicken passes it: the p. 7 example gives 5A 1C 7A 8A (ok, but see R28). Push and pull by the monster move hero cards past heavy cards freely (ok). Fixed: the stop after a heavy card is removed; delay 2 on 1C 8A 7A 5A gives 1C 7A 5A 8A. | `test_delay_may_move_a_card_past_a_heavy_card_book_example`, `test_delay_near_a_heavy_card_keeps_every_distance_and_passes_it`, `test_quicken_passes_a_heavy_card_book_example`, `test_heavy_card_is_still_no_quicken_target_and_never_moves_by_itself` | fixed | bug. Delay may pass a heavy card (book p. 8 example). |
| R28 | Quicken: "Move target card up to X spaces" (p. 7), so every distance 1..X is allowed. | `handybrawl.py:adjust_deck` l.147-171: quicken tries the far place first; if that place holds a heavy card, `break` also drops the nearer places. Trial: 1A 7A 2A 3A has no "3A to place 2"; 1A 2A 7A 3A 4A has no "4A to place 3". Fixed with R27: the `break` is removed; 5B 7A 2A 3A gives 5A 7A 3A 2A and 5A 3A 7A 2A. | `test_quicken_keeps_every_distance_when_the_far_place_holds_a_heavy_card` | fixed | bug. Quicken keeps every distance 1..X. Fix in the same place as R27 (`adjust_deck` break). |
| R29 | Quicken: "towards the front of the deck (a quickened card can never be moved in front of the active one)" (p. 7). | `handybrawl.py:adjust_deck` l.147-148, 157 (`0 < j`). Trial: 1D 2A 3A 4A 5A gives all 5 moves. | `test_quicken_moves_up_to_x_places_but_never_in_front_of_the_active_card` | ok | |
| R30 | Delay: "Move target card up to X spaces towards the bottom of the deck (bottom of the deck is the furthest it can go)" (p. 7). | `handybrawl.py:adjust_deck` l.149-150, 157 (`j < len`). Trial: 1A 2A 3A 4A gives 3 moves. | `test_delay_moves_up_to_x_places_but_not_past_the_bottom` | ok | |
| R31 | Pull: "Move the furthest card in range X behind the active one. In case of pulling HERO cards, don't target exhausted enemies" (p. 8). | `handybrawl.py:move_deck` l.211-231, 238-239. Trial: 6A 1A 7A 2A 3C pulls 2A (3C is exhausted); 7C 1A 8C 2A 9C (pull ally) pulls 9C. | `test_pull_takes_the_furthest_card_in_range_and_skips_exhausted_heroes` | ok | |
| R32 | Push: "Move the closest card in range X to the bottom of the deck"; the ogre icon is black = enemy (p. 8). Exhausted cards are not excluded. | `handybrawl.py:move_deck` l.211-231, 238-239. Trial: 9A 7A 1C 2A 3A pushes 1C; 9A (push 3, push 3) pushes two heroes. | `test_push_takes_the_closest_card_in_range_and_may_take_an_exhausted_one` | ok | |
| R33 | Hero heal: "Choose any (wounded) card in the deck and rotate it to its starting position" (p. 9); the warrior heal icon is white = any card, so also monsters. | `handybrawl.py:revive_deck` l.476-481 allows only cards of the same type. Trial: 2B 3D 6D 4C offers 3D and 4C, not 6D. Fixed: `revive_deck` reads the target item (warrior `'any'`); 2B 3D 6D 4C also offers 6D -> 6A (2A 3D 6A 4C). The ogre heal (`'ally'`) is unchanged. | `test_hero_heal_may_target_a_wounded_monster_book_example`, `test_hero_heal_reaches_a_wounded_monster_at_any_distance_and_from_2d`, `test_hero_heal_does_not_heal_exhausted_or_healthy_cards`, `test_hero_heal_never_targets_the_active_card`, `test_monster_heal_never_targets_a_hero_even_if_it_is_closer` | fixed | bug. The warrior heal may target any wounded card, monsters included. |
| R34 | Monster heal: "Choose the closest (wounded) card in the deck and rotate it to its starting position"; brown icon = ally (p. 9). | `handybrawl.py:revive_deck` l.476-483 (`break`). Trial: 7B 1D 6D 8D heals 6D only. | `test_monster_heal_takes_the_closest_wounded_ally` | ok | |
| R35 | Starting position = section A (circle in the top right corner) (p. 1, p. 9). | `handybrawl.py:revive_card` l.501 | `test_heal_turns_the_card_to_section_a_the_starting_position` | ok | |

## Table C: card data (cards 1-9)

Every section of cards 1-9 in `cards.py` compared with the printed cards in `2.5_-_a4.pdf`.
Checked: life state, feature, block (shield) and what follows it, rows and their order, action, range, target colour.
"rot" = rotate (mandatory). "block -> rot" = block reaction followed by rotate.
The target colour of the warrior hit and heal is the same in every section, so it is listed once (C37, C38).

| Id | Card and section | Printed card | `cards.py` (line) | Test | Status | Decision |
|---|---|---|---|---|---|---|
| C1 | 1 A | healthy; row 1: hit 2; row 2: delay 2, rot | l.87, same | planned | ok | |
| C2 | 1 B | healthy, block -> rot; row 1: delay 1, hit 2; row 2: delay 2 | l.92, same | planned | ok | |
| C3 | 1 C | exhausted; row 1: hit 2; row 2: delay 2 | l.97, same | planned | ok | |
| C4 | 1 D | wounded; row 1: **delay 3, hit 2, hit 2, rot**; row 2: quicken 2 | l.102: wounded; row 1: **hit 4**; row 2: quicken 2; now as printed | `test_1d_row1_delay_hit_hit_rotate_and_row2_quicken`, `test_card_data_of_the_changed_sections_is_the_printed_v25_card` | fixed | bug. Update to the printed v2.5 card (the code has the older v2.3 card). |
| C5 | 2 A | healthy; row 1: hit 2, rot; row 2: delay 2 | l.109, same | planned | ok | |
| C6 | 2 B | healthy, block -> rot; row 1: heal, rot; row 2: quicken 2 | l.114, same | planned | ok | |
| C7 | 2 C | exhausted; row 1: quicken 2; row 2: delay 2 | l.119, same | planned | ok | |
| C8 | 2 D | wounded; row 1: **heal, heal, rot**; row 2: delay 3 | l.124: row 1: **heal, rot**; now as printed | `test_2d_row1_heals_two_wounded_cards_then_rotates`, `test_card_data_of_the_changed_sections_is_the_printed_v25_card` | fixed | bug. Update to the printed v2.5 card (the code has the older v2.3 card). |
| C9 | 3 A | healthy; row 1: **quicken 2, rot**; row 2: **delay 2, rot** | l.131: row 1: **delay 2, rot**; row 2: **quicken 2, rot** (order only; a hero may pick any row); now as printed | `test_3a_rows_quicken_2_and_delay_2_both_with_rotate`, `test_card_data_of_the_changed_sections_is_the_printed_v25_card` | fixed | bug. Update to the printed v2.5 card (the code has the older v2.3 card). No effect on play, but updated too. |
| C10 | 3 B | healthy; row 1: hit 4, hit 4, rot | l.136, same | planned | ok | |
| C11 | 3 C | exhausted; row 1: quicken 2; row 2: delay 2 | l.140, same | planned | ok | |
| C12 | 3 D | wounded; row 1: hit 4; row 2: delay 1 | l.145, same | planned | ok | |
| C13 | 4 A | healthy, block -> rot; row 1: hit 4; row 2: quicken 2 | l.152, same | planned | ok | |
| C14 | 4 B | healthy; row 1: hit 2; row 2: delay 1, quicken 1, rot | l.157, same | planned | ok | |
| C15 | 4 C | wounded; row 1: hit 4; row 2: **quicken 1, quicken 1** | l.162: row 2: **quicken 1**; now as printed | `test_4c_row2_quicken_1_twice`, `test_card_data_of_the_changed_sections_is_the_printed_v25_card` | fixed | bug. Update to the printed v2.5 card (the code has the older v2.3 card). |
| C16 | 4 D | exhausted; row 1: hit 2; row 2: heal | l.167, same | planned | ok | |
| C17 | 5 A | healthy, block -> rot; row 1: quicken 2, hit 2 | l.174, same | planned | ok | |
| C18 | 5 B | healthy; row 1: hit 2, rot; row 2: quicken 2, rot | l.178, same | planned | ok | |
| C19 | 5 C | wounded; row 1: delay 3, hit 2, hit 2, rot; row 2: quicken 2 | l.183, same | planned | ok | |
| C20 | 5 D | exhausted; row 1: hit 4; row 2: quicken 1 | l.188, same | planned | ok | |
| C21 | 6 A | healthy, **block -> rot**; row 1: pull 5 (enemy), hit 1 (**no rot**) | l.195: healthy, **no block**; row 1: pull 5, hit 1, **rot**; now as printed | `test_6a_has_a_block_and_its_row_has_no_rotate`, `test_card_data_of_the_changed_sections_is_the_printed_v25_card` | fixed | bug. Update to the printed v2.5 card (the code has the older v2.3 card). |
| C22 | 6 B | healthy, **no block**; row 1: hit 4, push 3 (enemy), **rot** | l.199: healthy, **block -> rot**; row 1: hit 4, push 3 (**no rot**); now as printed | `test_6b_has_no_block_and_rotates_after_hit_and_push`, `test_card_data_of_the_changed_sections_is_the_printed_v25_card` | fixed | bug. Update to the printed v2.5 card (the code has the older v2.3 card). |
| C23 | 6 C | exhausted; row 1: hit 5 | l.203, same | planned | ok | |
| C24 | 6 D | wounded, heavy, block with no arrow; row 1: hit ∞, hit ∞, rot | l.207, same (`shield=()`) | planned | ok | |
| C25 | 7 A | healthy, heavy; row 1: hit 4, rot | l.212, same | planned | ok | |
| C26 | 7 B | healthy, block -> rot; row 1: heal (ally), rot; row 2: hit 7, rot | l.217, same | planned | ok | |
| C27 | 7 C | exhausted; row 1: hit 5, pull 4 (ally, brown) | l.222, same | planned | ok | |
| C28 | 7 D | wounded; row 1: push 3 (enemy), hit 5 | l.226, same | planned | ok | |
| C29 | 8 A | healthy, **block -> rot**; row 1: hit 4, rot | l.231: healthy, **no block**; row 1: hit 4, rot; now as printed | `test_8a_has_a_block`, `test_monster_must_use_the_furthest_block_in_range_of_the_hit`, `test_card_data_of_the_changed_sections_is_the_printed_v25_card` | fixed | bug. Update to the printed v2.5 card (the code has the older v2.3 card). |
| C30 | 8 B | healthy, heavy; row 1: heal (ally), rot; row 2: hit 5, rot | l.236, same | planned | ok | |
| C31 | 8 C | exhausted; row 1: pull 6 (enemy), hit 1 | l.241, same | planned | ok | |
| C32 | 8 D | wounded; row 1: pull 4 (enemy), hit 1 | l.245, same | planned | ok | |
| C33 | 9 A | healthy; row 1: push 3, push 3, rot | l.250, same | planned | ok | |
| C34 | 9 B | healthy, block -> rot; row 1: hit 5, rot | l.255: `reaction=('shield', 'rotate')` instead of `shield=(('rotate', None, 'self'),)`. `hit_deck` looks for the key `shield`, so the block never works. Trial: 1D 6A 9B 7A, hero can hit 9B. Now as printed | `test_9b_has_a_block_and_a_hero_can_not_hit_it_directly`, `test_monster_must_use_the_furthest_block_in_range_of_the_hit`, `test_card_data_of_the_changed_sections_is_the_printed_v25_card` | fixed | bug. Update to the printed v2.5 card (the code has the older v2.3 card). Also fix the wrong key name (`reaction=` instead of `shield=`). |
| C35 | 9 C | exhausted, heavy; row 1: hit ∞ | l.259, same | planned | ok | |
| C36 | 9 D | wounded; row 1: heal, heal, heal (ally), rot; row 2: pull 5 (ally, brown) | l.263, same | planned | ok | |
| C37 | Warrior hit, all sections (cards 1-5) | white icon = any card (p. 5); help card: "Damage any non-(exhausted) card in range X" | `('hit', X, 'enemy')` everywhere; now `('hit', X, 'any')` | `test_warrior_hit_icon_is_white_any_card_and_ogre_hit_is_black_enemy` | fixed | bug. Hit target `'any'` for the warrior (with R19). |
| C38 | Warrior heal (2 B, 2 D, 4 D) | white icon = any card; help card: "Return any (wounded) card to its starting position" | `('heal', 'any', 'ally')`; now `('heal', 'any', 'any')` | `test_warrior_heal_icon_is_white_any_card_and_ogre_heal_is_brown_ally` | fixed | bug. Heal target any (with R33). |
