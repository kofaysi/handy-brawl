# Rules check: blood demon (cards 33-36)

Status: playable. Task 14 of `docs/superpowers/plans/2026-12-28-remaining-characters.md` fixed every row
marked `fix`. Same format as `werewolf-check.md`.

- `gamerules/Rulebook_-_2.5_-_EN.pdf`: Blood Demon pp. 29-30 (Health distribution, Conditions: Rage counters, Actions:
  Death, Void, Claws, the example on p. 30), Resolving a card p. 3, Damage pp. 5-6, Nested activations p. 7, Block p. 10,
  Invulnerability p. 16, Claws (Werewolf section) pp. 27-28, Pull/Push p. 8.
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf`, page 1: the help card "Dargoth - Blood Demon" (life icons, condition,
  Death, Void). It agrees with the book on every point.
- `gamerules/2.5_-_a4.pdf`: PDF page 7 = sides A/B of cards 33-36, PDF page 8 = sides C/D (the order of the cards on page 8
  is 33, 32, 31 / 36, 35, 34). Read at 300 dpi; 33 D row 3, 35 C row 2 and the life icons again at 400 dpi.

Reading the cards. Colours: **black** circle = enemy; a circle with a **thin white ring and the red card colour of the
demon** = ally (the same style as the rotate icon: it is the demon's own colour); a green card with an arrow is a **pull**,
a red card with an arrow is a **push** (checked on the ogre, `spider-check.md`). A condition is the red bubble with the blue
diamond and "N+", followed by an arrow; the actions after the arrow are played only if the condition is met. The lower
half (B, D) is printed upside down: the row next to the health icon is the first row, and its icons are read from right to
left. The lower "i" in a red circle is an upside-down "!": a rotate that must be done. A yellow ring with a shield and an
arrow is a block with a rotate after it (sections C and D). Health icons: a full blue diamond (A) = healthy, a half-filled
icon (B) = wounded, a white empty icon (C, D) = exhausted. The small dots inside the health icon are the Rage counters (0-2).
All four cards have the same pattern: **A healthy, B wounded, C and D exhausted**. The data had this wrong on seven
sections (see Table C).

## Summary

| Table | ok | fix | doubt | rows |
|---|---|---|---|---|
| Rules (R) | 8 | 5 | 0 | 13 |
| Card data (C) | 8 | 8 | 0 | 16 |

Errata: E20 is answered (the printed cards are right, the data was wrong). New: E26, E27, E28 (all `engine-decided`, no
question to the user). No doubts.

## Table R: rules

| Id | Rule (page, quote) | Engine | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | p. 29 Health distribution: "Whenever a [wounded] Blood Demon card would be damaged, you may choose which [exhausted] section to rotate the card to." Help card: A full, B half, C and D empty. | `damage_card`: one result per section of the next lower life level (Task 1). The data has the wrong lives (C2, C6, C7, C10, C14, C15). | `test_damage_choice.py` | ok | E3. The rule is in the engine; only the data is wrong. |
| R2 | p. 29 Condition: "The condition is met only if **X or more** Rage counters are present on other ally cards in the deck." Help card: "only if there is enough rage counters". | `count_rage(3, ...)` stores the string `'>3'` ("more than"). No handler for `count rage`. | Task 14 | fixed | claude: fix. `rage_count(threshold, *then)`, amount an int, met when the total is `>= threshold`. Same mistake as `wounded_count` of the vampire (`vampire-check.md` R11). |
| R3 | p. 29: "Rage counters are represented by small circles and can be found inside the health icons of active Blood Demon card sections. A health icon can have 0-2 Rage counters." p. 30: "even if there were any rage counters on the top card, they would not be counted." | `Section.props['rage']` exists; no function counts it. | Task 14 | fixed | claude: fix. `rage_total(d, actor)`: the sum of `props.get('rage', 0)` of the active sections of all *other* demon cards, whatever their life. The acting card is not counted. |
| R4 | p. 29: counters on "other ally cards **in the deck**". An inspired card (p. 7) plays as the top card, the cards above it are still in the deck. The book does not say if they count. | `exhausted_allies` counts `d.above` for the vampire (E17). | Task 14 | ok | engine-decided, E27: the cards above an inspired card count, as for Exhaustion. |
| R5 | p. 30 example, step 2-3: a row whose condition is not met is not played ("there are not enough rage counters to trigger that action row"); the next row is looked at. p. 3: the monster takes "the FIRST row ... which, when resolved, would change the state of any other card". | `exhausted_condition_deck` returns `[]` when not met: the same for rage. | Task 14 | fixed | claude: fix. `rage_condition_deck`. Condition met but the actions change nothing (no target in range): also `[]`, so the next row is taken (the monster-row rule of p. 3). |
| R6 | p. 29 Death: "When this action is activated, the player immediately loses the game. ... This action cannot be negated by any Reaction." Help card: "Don't continue with the other steps of the round." p. 30 step 2: "If there were [enough counters], player would lose the game on the spot". | `death_deck` raises `NotImplementedError`. | Task 14 | fixed | claude: fix. `Deck.dead = True` (copied by `make_copy`, part of the hash so the deck is a different result); `get_status` is a loss for a dead deck. No block, dodge or fire reaction can stop it, also in a nested activation. E28: a death row counts as "would change something" (the p. 30 example takes it). |
| R7 | p. 29 Void: "Choose the closest non-[exhausted] enemy card in the deck and exhaust it. This action cannot be negated by any Reaction." Help card: "Rotate closest non-exhausted enemy card to its exhausted side." p. 30 step 3-4: the row is played, "this action cannot be prevented by any reaction, including [block]". | `void_deck` raises `NotImplementedError`. | Task 14 | fixed | claude: fix. `void_deck`: from the cards below the acting card (the cards above an inspired card do not exist), the first card (closest) that is an enemy, not exhausted and not invulnerable (p. 16: "cannot be targeted by any enemy action"); set it to its exhausted section, one result for each exhausted section the card has (E26: the pyromancer has C and D). No block, no dodge. No target: the action does nothing. |
| R8 | p. 29 Claws: "Damage all enemy cards in range X. ... resolve the damage starting with the most distant one. For example and interactions with other icons see Claws in Werewolf section." | `claws_deck` (Task 12) takes an actor and a faction: it works for a demon on top. | Task 14 | ok | A test with a demon card on top and a hero card with a block in range (hero: may block). Ranges on the cards: 2, 3, 4, 6, infinity. |
| R9 | p. 10 Block (monster) and p. 12: a monster card with an active block **must** use it against an action that targets it. Sections C and D of every demon card have a block and a rotate that must be done ("!"). | `shield=[rotate()]` on C and D in the data; `_damage_with_block` makes a monster block mandatory. | `test_werewolf_actions.py`, `test_pyromancer_actions.py` | ok | Void and Death are not blocked (R6, R7). A claws or hit of a hero against a C/D demon card: the block is used, the card rotates (C <-> D, both exhausted). |
| R10 | p. 8 Pull, Push, Hit as for the ogre. The demon pulls and pushes ENEMY (black) or ALLY (the demon's own colour, 33 B, 33 D, 36 C). | `move_deck`, `hit_deck`. | `test_warrior_ogre_actions.py` | ok | The pull of an ally moves the furthest demon card in range behind the active card. |
| R11 | p. 3 / p. 5: rotate "180° without changing the side. This action is mandatory." A <-> B, C <-> D. On the demon: the rows of B end with a rotate (B -> A: the demon heals itself), the rows of C and D end with a rotate (C <-> D, still exhausted). | `rotate()` | `test_warrior_ogre_actions.py` | ok | This also shows the data fix of the lives (B wounded, so that B -> A is a heal). |
| R12 | p. 5 End of the game: the hero loses when all hero cards are exhausted; wins when all monster cards are exhausted. For the demon: all four cards in section C or D. | `get_status` counts life scores. | `test_factions.py` | ok | With the lives fixed (C, D exhausted on all four cards) a demon card in C or D scores 0. |
| R13 | p. 29: Rage counters appear only on the demon cards; a deck with another monster set has no effect from them. A condition of a card that is not a demon card never reads `rage`. | `rage` is a property of the section. | Task 14 | ok | `rage_total` counts only cards of the same faction as the acting card (`d.faction(i) == d.faction(actor)`, `faction_of` for the cards above an inspired card). |

## Table C: card data

Notation: `h X` hit, `cl X` claws, `pl X A/E` pull ally/enemy, `ps X A/E` push, `rot` rotate (the red "!"), `blk` block
followed by a rotate, `N+` the rage condition (X or more), `inf` the infinity sign. Rows are listed from the first row;
"rage" is the number of dots in the health icon. `Code` is what `cards.py` has now.

| Id | Section | Life, rage | Printed rows | Code | Status | Decision |
|---|---|---|---|---|---|---|
| C1 | 33 A | healthy, 0 | 3+: pl inf E, h1, h1 / 2+: pl inf E, h1 / ps3 E, ps3 E | as printed (the condition type is R2) | ok | |
| C2 | 33 B | **wounded**, 2 | 3+: pl5 A, rot / 2+: pl5 A, ps5 E / h3 E, ps3 E | life `healthy` | fixed | claude: fix (the half-filled icon, E20). |
| C3 | 33 C | exhausted, 2 | blk -> rot / 4+: void / 2+: h1, h2, h3 / h2, h2, rot | as printed | ok | |
| C4 | 33 D | exhausted, 1 | blk -> rot / 4+: death / 3+: cl4 E, rot / **pl5 A**, rot | row 3 `quicken(5, ALLY), rotate` | fixed | claude: fix (400 dpi: a green card with an arrow in the ally ring is a pull, not a stopwatch). |
| C5 | 34 A | healthy, 0 | 5+: death / 3+: void / h inf | as printed | ok | |
| C6 | 34 B | **wounded**, 1 | 4+: void, rot / **2+**: h inf / cl3 E | life `healthy`; row 2 condition `4` | fixed | claude: fix (life; the second row needs 2 counters). |
| C7 | 34 C | **exhausted**, 2 | blk -> rot / 4+: death / 3+: pl5 E, h1, h1, ps1 E / pl5 E, h1, h1 | life `wounded` | fixed | claude: fix (the empty icon). |
| C8 | 34 D | exhausted, 1 | blk -> rot / 4+: death / 2+: h inf, ps inf E, rot / h inf, rot | as printed | ok | |
| C9 | 35 A | healthy, 0 | 5+: cl inf / 2+: cl4 / cl2 | as printed | ok | |
| C10 | 35 B | **wounded**, **2** | 4+: cl6, rot / 3+: cl4, rot / h inf | life `healthy`, no rage | fixed | claude: fix (life; two dots in the icon). |
| C11 | 35 C | exhausted, **2** | blk -> rot / 4+: death / **cl3** E, rot | rage 1; claws 4 | fixed | claude: fix (400 dpi: the number next to the claws is 3; two dots). |
| C12 | 35 D | exhausted, 1 | blk -> rot / 5+: death / 3+: h inf, h inf, rot / h inf, rot | as printed | ok | |
| C13 | 36 A | healthy, 0 | 3+: void / 2+: h4, h4 / h inf | as printed | ok | |
| C14 | 36 B | **wounded**, 1 | 4+: h inf, h inf, rot / 3+: h inf, rot / h4 | life `exhausted` | fixed | claude: fix (the half-filled icon). |
| C15 | 36 C | **exhausted**, **2** | blk -> rot / 5+: death / 3+: void / pl5 A, rot | life `healthy`, rage 3 | fixed | claude: fix (the empty icon with two dots). |
| C16 | 36 D | exhausted, 1 | blk -> rot / 4+: void / 3+: pl5 E, h1, pl5 E, h1, rot / pl5 E, h1, rot | as printed | ok | |

After the fix every card has A healthy, B wounded, C and D exhausted, so the cards 33, 35 and 36 leave `UNCHECKED` in
`tests/test_card_invariants.py` and `card-data-findings.md` is closed (the plan's "no wounded section" finding was a data
error, E20).

The suspicions of the plan: `33 A row 3` is two **push** 3 on the enemy (the red card), not pulls; `33 A row 1` is a pull of
an **enemy** (black circle); the "first look" at 110 dpi misread the colours. Card 36 A has rage 0 like all four A sides.
