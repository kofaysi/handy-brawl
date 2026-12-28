# Rules check: spider (cards 24-27)

Status: playable (all rows fixed or ok); Task 7 (features), Task 8 (swarm) and Task 9 (card data, close) of
`docs/superpowers/plans/2026-12-28-remaining-characters.md` fix what is marked `fix`.

This file compares the engine and the card data with the official rules v2.5 for the four Spider Swarm cards.
Same format as `pyromancer-check.md`.

- `gamerules/Rulebook_-_2.5_-_EN.pdf`: Spider Swarm pp. 23-24 (Features: Web and Venom p. 23, Venom's list p. 24,
  Swarm condition p. 24), Block p. 10, Pull/Push p. 8, Heal p. 8, Resurrect p. 14, Nested activations p. 7.
  The page numbers of the plan's first look (pp. 22-23) were off by one: Web is on p. 23.
- `gamerules/2.5_-_a4.pdf`: PDF page 5 = sides A/B of cards 24-27, PDF page 6 = sides C/D (300 dpi; the swarm push
  number of 24 B at 600 dpi).
- Help card "Arach - Spider Swarm": life drop icons, the swarm condition, heal and resurrect (closest ally).

Reading the cards (see `pyromancer-check.md`): black = enemy, purple (the spider's own colour) = ally, white = any.
A **green card** with an arrow is a pull (checked on the ogre card 6 A: "pull 5 enemy" is the black circle with the
green card), a **red card** with an arrow is a push. The lower half (B, D) is printed upside down: the row next to
the health icon is the first one, and its icons are read from right to left. The first row of every section is the
swarm row (red circle with the spider, an arrow, then the actions); it has no row number on its tab.
Health drops: full = healthy, a thin sliver of liquid = wounded, empty = exhausted. A and B are healthy, C is
exhausted and D is wounded on all four cards (the code has it so; see the lives line below).
Status: `ok`, `fix` (book and card agree, the code differs: `claude: fix`), `doubt`, `fixed`.

## Summary

| Table | ok | fix | doubt | rows |
|---|---|---|---|---|
| Rules (R) | 7 | 5 | 0 | 12 |
| Card data (C) | 11 | 5 | 0 | 16 |

The counts are those of the check; every `fix` row has been fixed (Tasks 7-9, status `fixed`).

Errata: E2 is answered by this check (v2.5 words; the help card does not describe features). No new erratum.

## Table R: rules

| Id | Rule (rulebook page, short quote) | Code location | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | Webs (p. 23): "prevents an enemy card directly in front of a card with [webs] from activating actions that would change the **position** of any other card in the deck (other than the one being resolved). I.e. blocks actions such as: [quicken, delay, teleport]." Does not block the natural move of the top card to the bottom (step 2). | `cardmodel.FEATURE_STOPS` has webs = rotation actions, venom = position actions: swapped (E2). | `tests/rules/test_spider_actions.py` | fixed | claude: fix. Webs stops `delay`, `quicken`, `teleport`. |
| R2 | Venom (pp. 23-24): "... would change the **side or rotation** of any other card ... Effectively it blocks attacking and healing." The list on p. 24 has eight icons: hit, arrow, maneuver, heal, resurrect, fireball, ablaze and claws. | as R1 | same | fixed | claude: fix. Venom stops `hit`, `arrow`, `maneuver`, `heal`, `resurrect`, `fireball`, `ablaze`, `claws` (claws is the werewolf's, Task 12). |
| R3 | What is not stopped (p. 24): "does not block activating reactions such as [block] and [fire], paying the cost or activating [rotate] and [flip] (the last 2 never target other cards). The actions after the reactions may still be blocked!" | `registry.is_stopped` is called by `play_action` for the stopped names only; the cost (`pay fire`), `rotate`, `flip` are not in the sets. | Task 7 | ok | The actions after the arrow of a cost are played through `play_action`, so they are checked. |
| R4 | Which card stops (pp. 23-24): "an enemy card **directly in front** of a card with the feature": the card with the feature is the card at the place 1 (directly behind the top card); the stopped card is the top card, only when it is a HERO card. An inspired tail starts at its own top card; a tail of one card has no card behind. | `registry.feature_in_front` compares a set with a string (`features == feature`): always False, so no feature ever stops anything. | Task 7 | fixed | claude: fix. `feature in deck.section(1).features`. |
| R5 | The check is made again before every single HERO action (pp. 23-24): "a card with [feature] may be damaged and no longer have it in its active section" or "pushed away"; "Before resolving any single HERO action, always make sure that it is not currently blocked". A stopped action does not end the row: the player may choose another row or the other actions (p. 24 example). | `registry.play_action` checks `is_stopped(deck, name)` for each action on the deck it is given, so each action sees the current deck. | Task 7 | ok | Tests must prove it with a card that loses the feature in the middle of a row. |
| R6 | Swarm condition (p. 24): "If the top card of the deck is a MONSTER card AND a continuous group of one or more Spider Swarm cards is positioned directly behind it, then activate all [swarm] rows of cards in that group before you activate the top card. Start with the most distant one and continue towards the top." The top card need not be a spider (help card: "the top card ... is a ally"). | `swarm` has an action spec; no handler, no group logic in `play_card`. | Task 8 | fixed | claude: fix. `swarm_group`. |
| R7 | "When activating [swarm] treat the card it is on as if it was now the top card of the deck (see nested activations)"; so the ranges are counted from its own place and the cards above it do not exist (p. 7). The pull of a swarm row "cannot be pulled above the active card" (p. 24 example step 5). | `handybrawl._tail` and `Deck.above` exist (vampire). | Task 8 | ok | Same mechanism as the vampire's inspire. |
| R8 | "[swarm] row is never activated when being an actual top card of the deck" (p. 24); the player (monster rules p. 10) takes the first *other* row that changes something. "Each section of Spider Swarm has a swarm row" (p. 24). | `play_card` would treat the swarm row as the first row of the card. | Task 8 | fixed | claude: fix. The top card skips its own swarm row. |
| R9 | Heal and resurrect of a monster (p. 8, help card "Arach"): "Return closest [ally] card to its starting position". Both are purple (ally). | `handybrawl.revive_deck` (monster: the closest wounded/exhausted ally, stops at the first). | `test_warrior_ogre_actions.py`, `test_vampire_actions.py` | ok | Card 26 C's heal is purple (ally), not self (C table). |
| R10 | The block of card 27 B (gold icon, "block -> rotate!"): a MONSTER card must use the furthest block in range of a hit on a monster card (p. 10). | `handybrawl.hit_deck` (decided Part A, R21-R25). | `test_warrior_ogre_actions.py` | ok | Only the data of 27 B is new (C table). |
| R11 | Spider health: A and B healthy, D wounded, C exhausted on all four cards (one section per level except healthy): damage has no choice of section. | `handybrawl.damage_card` gives one deck. | `test_damage_choice.py` | ok | |
| R12 | Hit, pull and push of a monster (pp. 8-9): hit the closest non-exhausted enemy in range X; pull = the furthest card in range X behind the active card; push = the closest card in range X to the bottom. | `hit_deck`, `move_deck`. | `test_warrior_ogre_actions.py` | ok | Used by every spider row. |

## Table C: card data

Notation: `sw(...)` = the swarm row; `hX` = hit X enemy; `push X`/`pull X` with `E` enemy or `A` ally;
`inf` = the infinity sign; `rot` = rotate; `heal A`/`res A` = heal/resurrect an ally. Feature: `venom` (bottle with the
skull), `webs` (web). Rows are listed from the swarm row down.

| Id | Section | Life | Feature | Printed rows | Code | Status | Decision |
|---|---|---|---|---|---|---|---|
| C1 | 24 A | healthy | venom | sw(h3, pull 3 A) / h5 rot | same | ok | |
| C2 | 24 B | healthy | venom | sw(h2, push **3** E) / push 3 E, h2 | `push(2)` in the swarm row | fixed | claude: fix (600 dpi: the number is 3 in both rows). |
| C3 | 24 C | exhausted | webs | sw(heal A) / h inf | same | ok | |
| C4 | 24 D | wounded | venom | sw(pull 4 A, push 3 E) / h3 / res A | same | ok | |
| C5 | 25 A | healthy | venom | sw(heal A, rot) / push 3 E, h3 | same | ok | |
| C6 | 25 B | healthy | venom | sw(h3, push 2 E) / h5 rot | same | ok | |
| C7 | 25 C | exhausted | venom | sw(push 3 E, pull 5 A) / push 5 E, h2 | same | ok | |
| C8 | 25 D | wounded | webs | sw(h5) / h5 | same | ok | |
| C9 | 26 A | healthy | venom | sw(h inf) / pull 4 **A**, h2, rot / h5 | `pull(4, ENEMY)` | fixed | claude: fix (purple circle = ally). |
| C10 | 26 B | healthy | webs | sw(h4) / push inf E, push inf E, push inf A, rot | same | ok | |
| C11 | 26 C | exhausted | webs | sw(res A) / heal **A**, push 2 E / h4, push 4 E | `heal(SELF)` | fixed | claude: fix (purple circle = ally; help card: closest ally). |
| C12 | 26 D | wounded | venom | sw(h3) / pull 6 **A**, pull 6 **A** | `pull(6, ENEMY)` twice | fixed | claude: fix (purple circles). |
| C13 | 27 A | healthy | webs | sw(h5) / h3 rot / push 3 E, push 3 E / **res A** | the third row (resurrect ally) is missing | fixed | claude: fix. |
| C14 | 27 B | healthy | venom | sw(h5, h5); block -> rot | same | ok | |
| C15 | 27 C | exhausted | venom | sw(h inf) / h5, pull 5 A | same | ok | |
| C16 | 27 D | wounded | webs | sw(h inf) / h5, pull 5 A | same | ok | |

Lives: A, B healthy; C exhausted; D wounded on all four cards (the drop of every D has a thin sliver of liquid; every
C drop is empty). No card has a dodge or a fire reaction; only 27 B has a block.
