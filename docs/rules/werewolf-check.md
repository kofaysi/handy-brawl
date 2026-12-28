# Rules check: werewolf (cards 28-32)

Status: playable. Tasks 10 (sides) and 12 (claws, heal, data, close) of
`docs/superpowers/plans/2026-12-28-remaining-characters.md` fixed every row marked `fix` (now `fixed`).

Same format as `spider-check.md`. The data of the five cards was called "cursed" (28-31) and "werewolf" (32); the printed
cards are all one set: five cards with a sun border (A, B, D = hero) and a moon border (C = monster).

- `gamerules/Rulebook_-_2.5_-_EN.pdf`: Werewolf pp. 25-28 (A Hero or a Monster? p. 25-26, Health distribution p. 26,
  Actions p. 27, Losing the game p. 27, Claws example p. 28), Damage pp. 5-6, Block p. 10, Inspire (Vampire section).
- `gamerules/2.5_-_a4.pdf`: PDF page 7 = sides A/B of cards 28-32, PDF page 8 = sides C/D (the order of the cards on
  page 8 is 30, 29, 28 / 33, 32, 31). Read at 200 dpi, the B halves and the A halves of 30 and 32 again at 400 dpi.

Reading the cards. The colour of an icon decides its target (p. 27: "keep an eye on the actions' backgrounds, because some of
them may be targeting enemies instead of allies and vice versa"): **black** = enemy, **yellow** = ally (the werewolf's own
sun cards), **white** = any. A teleport with two black cards (white ring) = two enemies, with one yellow card = one ally and
one enemy ("both"). The lower half (B, D) is upside down: the row next to the health icon is the first row, read from right
to left. Health icons: A = full sun (healthy), B = empty sun (exhausted), D = half sun (wounded, hero), C = half moon
(wounded, monster). A red "!" on a rotate icon marks a rotate that must be done.

## Summary

| Table | ok | fix | doubt | rows |
|---|---|---|---|---|
| Rules (R) | 7 | 3 | 0 | 10 |
| Card data (C) | 13 | 7 | 0 | 20 |

Errata: no new erratum. E3 (who chooses the wounded section) is answered by the same rule as before: the player.

## Table R: rules

| Id | Rule (page, quote) | Engine | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | p. 25: "Cards with active sections having a sun health icon (and a bright border) are considered to be hero cards. Cards with active sections having a moon health icon (and a dark border) are considered to be monster cards." | `Deck.side(i)` reads the face that is up (Task 10). | `test_factions.py` | ok | Section C of every card is a monster section. |
| R2 | p. 26: "the hero and monster Werewolf sections come from the same set of cards, they are considered to be enemies! What's more, Werewolf monster and any other monster set are considered to be enemies as well!" | `Deck.faction`: `werewolf-hero`, `werewolf-monster`; `is_ally` compares them (Task 10). | `test_factions.py` | ok | |
| R3 | p. 26 "Health distribution": a healthy card that becomes damaged rotates to the wounded section C (moon) or D (sun), the player chooses. A wounded card that is damaged becomes exhausted (B, the only exhausted section). | `damage_card`: one result per section of the next lower life level. | `test_damage_choice.py` | ok | E3. |
| R4 | p. 27 Hit and Heal: the background colour decides: black = enemy, yellow = ally, white = any. | `hit_deck` (ally / enemy / any); `revive_deck` knows only ally and any. | Task 12 | fixed | claude: fix. `heal(ENEMY)` (black plus on 28 A, 31 A, 31 D, 32 A, 32 D) revives a wounded or exhausted ENEMY card (the closest one for a monster top card, any one the player chooses for a hero); the engine today heals allies. The moon sections of the werewolf are enemies of the sun cards, so a black heal turns a moon card back to A. |
| R5 | p. 27 Inspire: "You may target any enemy card in the deck (due to black icon background)." The inspired card is treated as the top card with its own set (note `inspire-and-factions.md`). | `_play_inspire` with `ENEMY`: a card that is not an ally of the active card. | Task 12 | fixed | claude: fix. Test with the werewolf as top card: the enemies are the moon sections and the other monster set, never a sun card. |
| R6 | p. 27 Claws: "Damage all enemy cards in range X. ... resolve the damage starting with the most distant one." A targeted card with a block in its active section: the block must (monster card) or may (hero card) be used and prevents the damage of that card only. | no handler for `claws` (`NotImplementedError`). | Task 12 | fixed | claude: fix. `claws_deck`. |
| R7 | p. 28 example steps 5-6: a card that is already exhausted "cannot be damaged further, but it will still actively use its [block] to negate the damage, which will result in rotating the card." | none | Task 12 | ok | Same as R6: an exhausted card with a block still reacts. The engine has the block reaction in `_damage_with_block`. Test in Task 12. |
| R8 | p. 27 "Losing the game": "you lose the game if all Hero cards are exhausted. Monster sections are not considered to be Hero sections, which means you lose, when all non-exhausted Werewolf cards are currently in their Monster sections!" | `get_status`: the hero life counts the sun sections only (Task 10). | `test_factions.py` | ok | |
| R9 | p. 27 Maneuver, Teleport: "work exactly the same way as before". Maneuver is yellow (ally); teleport colours: two black cards = two enemies, one yellow = one of each. | `maneuver_deck`, `teleport_deck` with `is_ally`. | `test_vampire_actions.py`, `test_pyromancer_actions.py` | ok | Allies are the cards of the same faction as the active card. |
| R10 | p. 28 claws example: the werewolf monster is on top and the first row is claws 3: "targeting 3 cards directly behind it". The rows of a section C: the claws row first; the rotate at the end of the row is the red "!" icon (must). | monster top: the first row that changes something (p. 10). | Task 12 | ok | After the claws the section rotates (C -> D is the rotation order, the card is still the same card on the bottom of the deck). |

## Table C: card data

Notation: `h X` hit, `qk X` quicken, `dl X` delay, `A`/`E`/`any` target (yellow / black / white), `inf` the infinity
sign, `rot` rotate, `man` maneuver, `insp` inspire, `tp` teleport, `cl X` claws X, `blk` block. Rows are listed from the
first row.

| Id | Section | Life | Printed rows | Code | Status | Decision |
|---|---|---|---|---|---|---|
| C1 | 28 A | healthy | dl1 A, heal **E** / man, insp E, man / h inf A, qk1 E | `heal(SELF)` | fixed | claude: fix (black plus = enemy). |
| C2 | 28 B | exhausted | insp E, heal **any** / tp E | `heal(SELF)` | fixed | claude: fix (white plus = any). |
| C3 | 28 C | wounded (moon) | cl3 E, rot / blk -> rot | as printed | ok | |
| C4 | 28 D | wounded (sun) | dl2 A, rot / qk2 E / man | as printed | ok | |
| C5 | 29 A | healthy | h inf A, qk1 E / dl1 any, qk1 any, man / insp E, qk2 any | as printed | ok | |
| C6 | 29 B | exhausted | man, qk2 E, insp E / heal **any** | `heal(SELF)` | fixed | claude: fix (white plus = any). |
| C7 | 29 C | wounded (moon) | cl3 E, rot / pull inf E, h1 E, h1 E, h1 E / blk -> rot | as printed | ok | |
| C8 | 29 D | wounded (sun) | insp E, man, rot / dl2 A, qk2 E | as printed | ok | |
| C9 | 30 A | healthy | qk2 **E**, qk2 **E**, insp E / dl1 A, h inf A | `quicken(2, ANY)` twice | fixed | claude: fix (400 dpi: the two stopwatches are black). |
| C10 | 30 B | exhausted | man, qk2 E, insp E / heal any, insp E | as printed | ok | |
| C11 | 30 C | wounded (moon) | h2 E, h2 E, rot / cl4 E / blk -> rot | as printed | ok | |
| C12 | 30 D | wounded (sun) | man, heal any, rot / dl1 A, qk1 E / tp both | as printed | ok | |
| C13 | 31 A | healthy | heal E, man / qk2 E, dl2 A, insp E / h inf **A**, qk1 E | `hit(INF, ENEMY)` | fixed | claude: fix (yellow hit). |
| C14 | 31 B | **exhausted** | tp E, insp E / tp both, man | life `healthy` | fixed | claude: fix (empty sun on the card). The only section of 31 with the exhausted life; the check of the card data found the missing life before. |
| C15 | 31 C | wounded (moon) | h2 E, h2 E, push2 E, rot / h inf E, h inf E / blk -> rot | as printed | ok | |
| C16 | 31 D | wounded (sun) | heal E, rot / tp both, man / h inf **A**, dl1 E | `hit(INF, ENEMY)` | fixed | claude: fix (yellow hit, third row). |
| C17 | 32 A | healthy | tp E, insp E / man, heal E, rot / h inf A, dl1 E | as printed | ok | |
| C18 | 32 B | exhausted | h inf A, insp E, man / qk1 any, dl1 any | as printed | ok | |
| C19 | 32 C | wounded (moon) | pull6 E, h3 E, h3 E, h3 E, rot / h inf E / blk -> rot | as printed | ok | |
| C20 | 32 D | wounded (sun) | insp E, insp E, dl1 any / tp E, man / heal E, rot | as printed | ok | |

The suspicions of the plan: `hit(INF, ALLY)` on 28 A, 29 A, 30 A, 32 A is correct (a yellow hit; the werewolf hurts his own
sun cards to change into the monster); the `heal(ENEMY)` on 31 A and 32 A is correct (a black plus); card 31 has an exhausted
section (B) on the print. The data of the header (card 32 was `MONSTER`) was wrong: all five cards have a sun border.
