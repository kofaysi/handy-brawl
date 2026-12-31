# Rules check: the Pied Piper and the Rats (cards 55-59)

Status: checked 2026-12-30, both doubts answered 2026-12-31 (R9, R10); cards 55-59 written in `cards.py` (Task 6), the set is registered in Task 7. Task 1 of
`docs/superpowers/plans/2026-12-30-pied-piper-circus-troupe.md`. Same format as `assassin-check.md`.

- `gamerules/Rulebook_-_2.5_-_EN.pdf`: The Pied Piper pp. 41-42 (PDF page 21): Additional information, Hypnosis, Summon the
  Rats, Modifiers. Also: Inspire pp. 13-14 (Vampire section, "Inspire"), Werewolf pp. 25-26 (factions, Inspire "any
  enemy", Losing the game), Death p. 29, Mandatory row p. 39, Damage pp. 5-6, Nested activations p. 6, Arrow, Maneuver,
  Teleport (hero actions), End of the game p. 4. Page numbers are the printed ones. The text layer has no icons: the
  page was read as an image (130 dpi).
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf`: PDF page 3 holds the help card "Pied Piper" (life: healthy, wounded,
  exhausted; Reaction Modifiers; Hypnosis), PDF page 4 the blue action card (Mandatory Row, Summon the Rats, Death,
  Arrow, Maneuver, Teleport "Swap places of 2 enemy cards"). Help card wording: Modifiers "You may modify actions of
  allies or enemies. You can't modify actions without any value."; Hypnosis "Target an exhausted enemy and activate its
  card. For the reminder of that activation, this enemy treats all your allies as allies and all your enemies as
  enemies. In other words, this works exactly like Inspire action, but the targeted enemy becomes an ally for a moment."
  The hit, claws, delay, quicken icons are on the monster and Monk action cards.
- `gamerules/2.5_-_a4.pdf`: PDF page 13 = sides A/B (top row 55, 56, 57; second row 58, 59 Rats, then the first Circus
  Troupe card), PDF page 14 = sides C/D, **mirrored left to right** (top row 57, 56, 55; second row the Circus Troupe
  card, 59, 58). Read at 250 dpi (3x3 crop per card); the signs of the upside-down modifiers (B and D) re-read at 250 dpi
  crops of the icon alone; the Rats' B icon and A claws number at 500 dpi. **The numbers are confirmed: Piper 55-58, Rats
  59.**

Reading the cards. The Piper cards are light blue. **Life**: heart. A and B red (healthy), C white (exhausted), D half red
(wounded) on 55-58, as the Tangled Hair 52-54. The yellow strip at the top (A, C) or the bottom (B, D, upside down) marks
the **reaction** of the section: a yellow circle with a signed number (`mod+1`, `mod-2`), then an arrow and a mandatory
rotate (`rot`), except on C where the modifier stands alone. White circle = any card, black = enemy, blue ring = ally
(Piper card), grey with a rat = the Rats. Icons: arrow (the bow-and-arrow circle) = `arrow`; explosion with a small
number = `hit` (the number is the range: all Piper hits are `hit 0`, range 0, which modifiers raise); black circle with
music notes = `hyp` (Hypnosis, target enemy); grey circle with a rat = `summon` (Summon the Rats); hourglass = delay,
stopwatch = quicken (number inside, colour = target); blue ring with a red cross = `man` (maneuver, ally); white card with
a black-and-white card icon = `tp` (teleport, "swap 2 enemy cards"); card with a round arrow = `rot`; a red "!" on it
(the upside-down "i" on B and D) = mandatory. The lower half is printed upside down: the row next to the heart is the
reaction, then row 1, row 2, ... upwards, and the icons of a row are read from right to left. Row tabs on the Rats card:
the number is the row number, the red "!" in front of it is the **mandatory row** (help card: "Activate this row no matter
if it has a valid target").

Notation of Table C: `mod+1 -> rot` = reaction modifier +1 followed by a rotate; `mod-1` alone = no arrow (the bare
modifier of C); `h0` = hit 0 (any, white); `q2 (A)` quicken 2 ally; `d1 (A)`, `q1 (E)`; `tp (E)` teleport of 2 enemy
cards; `arrow`, `man`, `hyp`, `summon`, `rot`.

## Summary

| Table | ok | fixed | decided | doubt | rows |
|---|---|---|---|---|---|
| Rules (R) | 1 | 11 | 0 | 0 | 12 |
| Card data (C) | 0 | 20 | 0 | 0 | 20 |

New errata: E51 (R4), E52 (R9), E53 (R10), E56 (R3). R9 and R10 were the two doubts for the user; both answered 2026-12-31.

## Table R: rules

| Id | Rule (page, quote) | Engine | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | p. 41 Additional information: "The Pied Piper set consists of 4 hero cards and 1 Rats monster card. The hero and Rats treat each other as enemies. Rats and different monsters treat each other as enemies as well. This works the same as for the Werewolf hero." | `Deck.side(i)` reads the face (a card header or a section `side`); `Deck.faction(i)` knows `werewolf-hero` and `werewolf-monster` only; `pairs._sets` classifies a set by the side of its first card (55, a hero), and `order_hash` uses every card of both sets. | `tests/rules/test_pied_piper_cards.py` | fixed | The Rats are a monster-side card of their own faction `pied-piper-rats`: enemy of the hero cards, of every other monster set and (as the only card) of no ally. The Piper hero cards keep the faction `hero`. A deck is 4 Piper cards, the Rats and one monster set (5 + 4 = 9 cards, as the Werewolf). |
| R2 | p. 4 End of the game: "You win when all the MONSTER cards are exhausted"; p. 41 calls the Rats a "monster card". p. 26 Losing the game: monster sections are not considered hero sections. | `get_status` counts the monster-side life of every card by `d.side(i)`. | `tests/rules/test_pied_piper_cards.py` | fixed | **User's reading, 2026-12-30: the Rats count as a monster card.** The hero wins when all monster cards **and the Rats** are exhausted. The Rats start on A (exhausted), so the win rule holds for them until Summon the Rats or nothing else changes them. The hero loses when the four Piper cards are exhausted; the Rats never count as hero sections. |
| R3 | The Rats card 59: A exhausted (white heart), B healthy (red), C wounded, D wounded (half hearts). p. 41: "their starting section is not healthy" (A). The book has no distribution text. | `damage_card(d, i)` offers one deck for every section with the next lower life level (Pyromancer p. 17, rule E3: the player chooses). | `tests/rules/test_pied_piper_cards.py` | fixed | Damage: B -> C or D (the player chooses, E3) -> A. Nothing leads from A back up except Summon the Rats. A deck starts with the Rats on A. **The Rats cannot be healed** (the user's answer, 2026-12-31, errata E56): a heal would return a wounded Rats card to its exhausted start A; `revive_deck` skips them, tests `test_a_heal_never_reaches_the_rats`. |
| R4 | Card 59 B row 1 is the **Death** skull (same icon as 51 C and the Blood Demon p. 29); it is on the help card "Pied Piper" (blue action card: Death, "You immediately lose the game. Don't continue with the other steps of the round."). The book p. 41 never says that the Rats can kill. | `death_deck` and the action `death` exist (Demon, Tangled Hair 51 C). | `tests/rules/test_pied_piper_cards.py` | fixed | A healthy Rats card on top plays Death: the game is lost at once ("off leash"). Written as printed (C20). E28 applies (the monster takes the first row that changes the state: Death ends the game). Errata E51. |
| R5 | p. 41 Summon the Rats: "Turn the Rats card to their healthy section (note that their starting section is not healthy). This action can target only the Rats card, unlike the Hypnosis." Help card: "Rotate the Rats card to their healthy section." | None (no action `summon`). | `tests/rules/test_pied_piper_cards.py` | fixed | New action `summon` (target: the Rats card, wherever it is in the deck): sets the Rats to B. It changes the deck only if the Rats are not on B already (a hero row that changes nothing is simply not offered, hero actions are optional, p. 3). Allowed on A, C and D. It is a hero action: a stopped or invulnerable Rats card cannot be targeted if it has the feature (none has). It does not rotate the Piper card by itself. |
| R6 | p. 41 Hypnosis: "works exactly like Inspire ... This action can target only **exhausted enemies**." Inspire (pp. 13-14): "Find another closest (ally) card in the deck, this is now the inspired card. Activate it as if it was now the top card of the deck (as if cards above it didn't exist). When resolving the inspired card, calculate all the action ranges from its actual position. After you perform [inspire], do not put the inspired card to the bottom of the deck, come back to the top card and continue with the other actions. ... two or more consecutive inspire actions will target the same card." Werewolf p. 26: a black inspire may target any enemy card in the deck. | `inspire_deck(d, t)`: any card with `can_be_targeted`, `t='enemy'` = not an ally; on a monster turn it returns after the first card; the inspired card plays `play_card(_tail(d, i))`. | `tests/rules/test_pied_piper_actions.py` | fixed | Hypnosis (black icon) may target **any** exhausted enemy card in the deck (the player chooses), like the Werewolf's black inspire; the closest-card rule of the Vampire does not apply. All the other Inspire rules carry over: the target acts as the top card, ranges from its own position, the cards above it do not exist (they cannot be targeted and cannot use reactions or features), the target stays where it is, the Piper card goes on with the rest of its row, two consecutive hypnosis actions hit the same card. An invulnerable card cannot be targeted by an enemy action (the Tangled Hair 51, a card with the feature `inv`). The play of the hypnotized card is the **monster** play (the first row that would change the state of a card, p. 3), as for a Vampire-inspired card ("inspire-and-factions.md"). The Piper player does not choose the row. |
| R7 | p. 41 Hypnosis: "When hypnotized enemy activates its action row, it treats all the Pied Piper hero cards as allies and all Pied Piper's enemies as enemies." Help card: "For the reminder of that activation, this enemy treats all your allies as allies and all your enemies as enemies." | `Deck.is_ally(i)` compares `faction(i)` with `faction(0)`; the top card of the inspired tail is the hypnotized card. | `tests/rules/test_pied_piper_actions.py` | fixed | During the activation of the hypnotized card the faction of that card is the faction `hero` (the Piper's), so the Piper cards are its allies and every other card of the monster set and the Rats are its enemies (the Rats too: "Rats and different monsters treat each other as enemies"). It ends when the activation ends: after it the card is a monster of its set again. No other card changes faction, and the win/loss test (`get_status`) is not affected. |
| R8 | p. 41 Hypnosis: "When resolving the Hypnosis, the conditional rows are always skipped, so e.g. hypnotized Vampire will not resurrect anything etc." | `exhausted_condition_deck`, `rage_condition_deck` (the condition handlers). | `tests/rules/test_pied_piper_actions.py` | fixed | While hypnotized a card plays no conditional row (Vampire resurrect, Demon rage, Pyromancer-like, Circus Troupe symbol rows). The first row that is not conditional and changes something is taken; if there is none the card does nothing. A row without a condition is played as usual. |
| R9 | p. 42 Modifiers: "Before an action of any character is resolved, if it has some number related to it, you may activate any number of modifier reactions to modify that number by applying the math operations. ... If there are more actions in a row, each of them can be modified separately, even by the same hero card (if it has a modifier after using the previous one)." Printed cards: A and B of every Piper card are `mod -> rot`, **C is a bare modifier (no arrow, no rotate)**, D `mod -> rot`. | None (no reaction kind `modifier`). | `tests/rules/test_pied_piper_modifiers.py` | fixed | **Can a bare modifier (the exhausted section C of 55-58) be used again and again on the same action?** `-> rot` cards rotate after use, so the next use needs the card on its other face (A has -2, B has +1: that is the book's example). A bare modifier does not rotate, so "if it has a modifier after using the previous one" is always true: it could be used as many times as the player likes (+1 +1 +1 ...). **User's answer, 2026-12-31: once per card per action** (reading 1). A bare modifier works once on an action; the same card may modify the same action again only if it has turned to a face that shows a modifier (the A/B pair). Errata E52. |
| R10 | p. 42: "you may activate any number of modifier reactions". The reaction stands on the same card as an action row. Block says "in range of", the Pyromancer's fire cost says "other cards"; the modifier says neither. | None. | `tests/rules/test_pied_piper_modifiers.py` | fixed | **May the top (active) Piper card use its own modifier on its own action?** Example: 57 A on top, row 1 `hit 0` (card 57 A has `mod+1` in its reaction). **User's answer, 2026-12-31: yes** (reading 1). The text names no exception (any hero card with an active modifier, the top card included, except cards above an inspired tail, which do not exist). Errata E53. |
| R11 | p. 42 Modifiers, the rest of the text. | None. | `tests/rules/test_pied_piper_modifiers.py` | fixed | (a) "after the enemy chooses which row to activate": a monster picks its row by the normal rule with the **printed** numbers, then the Piper player may modify the numbers; a modifier can never change which row is taken, also not when a modified action would have no target. (b) "You can't modify actions without a number such as Heal, Resurrect or Arrow" (so also Maneuver, Teleport, Summon, Hypnosis, Death, Rotate, Flip, and the odd/even claws of the Verdancy). (c) "You can't modify conditions" (rage 3+; a cost such as F2 is a payment, not an action number). (d) "Modifying an 'infinity' is allowed but doesn't actually change the value." (e) "If you modify a value to a negative number, it defaults to zero." (f) each action of a row is modified separately. (g) a used modifier is followed by its actions after the arrow (the rotate). (h) The modifier works on actions of any character (hit range, delay/quicken power, pull/push range, claws range, `hit` of the Piper itself) and also on nested (inspired, hypnotized) activations; the help card adds "allies or enemies". |
| R12 | p. 42 Hypnosis target and the rest of the deck: the hypnotized card may have a block, a dodge, features. | `play_card(_tail(d, i))`. | Task 3 | ok | The activation of a hypnotized card is the activation of an inspired card (R6): no new rule. Its reactions (block, skyfall) work as on any other activation. |

Known cost of R9-R11 (measured 2026-12-31, `docs/study/2026-12-31-pied-piper-circus-troupe.md`): a monster action with a number
is played once for every way to use the modifier cards, including uses on an infinite number (`hit inf`: no number changes,
the Piper card only turns). The menus of a monster turn grow (up to about 650 outcomes against the Spider, seconds per turn),
and the policy `first` (the hero does nothing, every modifier used against each hit) can go on for ever. The user decided
(2026-12-31, "1a"): the engine keeps all the legal ways, as the book allows modifying an infinity (R11 d); dropping those uses
would be faster but would take options away from the player.

## Table C: card data (printed cards v2.5; `cards.py` has the Piper and the Rats since Task 6)

Piper 55-58: A, B healthy; C exhausted; D wounded (all `mod` reactions have a mandatory rotate except C). Rows: row 1 is the
first row (top row on A and C, the row next to the heart on B and D). Rats 59: A exhausted, B healthy, C wounded, D wounded.
All hero sections are optional rows (p. 3); the `rot` after hypnosis or `h0` is mandatory (the red "!").

| Id | Section | Life | Reaction | Printed rows | Code | Status | Decision |
|---|---|---|---|---|---|---|---|
| C1 | 55 A | healthy | mod-2 -> rot | 1: arrow / 2: tp (E), man | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C2 | 55 B | healthy | mod+1 -> rot | 1: hyp, rot / 2: h0, rot / 3: q2 (A) | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C3 | 55 C | exhausted | mod+1 (bare) | 1: hyp / 2: summon / 3: tp (E), man | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C4 | 55 D | wounded | mod+1 -> rot | 1: hyp / 2: arrow, tp (E) / 3: man | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C5 | 56 A | healthy | mod-2 -> rot | 1: hyp, rot / 2: summon, tp (E) / 3: man | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C6 | 56 B | healthy | mod+1 -> rot | 1: arrow, d1 (A) / 2: h0, q1 (E) / 3: man, man, rot | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C7 | 56 C | exhausted | mod-1 (bare) | 1: arrow, q1 (E) / 2: tp (E), man | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C8 | 56 D | wounded | mod-1 -> rot | 1: hyp / 2: summon / 3: tp (E) | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C9 | 57 A | healthy | mod+1 -> rot | 1: h0, q1 (E) / 2: tp (E), rot | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C10 | 57 B | healthy | mod-1 -> rot | 1: arrow, tp (E) / 2: q1 (A) | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C11 | 57 C | exhausted | mod+1 (bare) | 1: arrow, q1 (E) / 2: h0, man | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C12 | 57 D | wounded | mod+1 -> rot | 1: hyp / 2: summon / 3: h0, tp (E) | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C13 | 58 A | healthy | mod+1 -> rot | 1: hyp, q2 (E) / 2: summon, d1 (A) / 3: q1 (E), man | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C14 | 58 B | healthy | mod-1 -> rot | 1: tp (E), arrow, rot / 2: d1 (A), man | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C15 | 58 C | exhausted | mod-1 (bare) | 1: hyp / 2: summon / 3: h0, d1 (E) | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C16 | 58 D | wounded | mod-1 -> rot | 1: arrow, tp (E) / 2: q2 (E), man | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C17 | 59 A (Rats) | exhausted | none | `!1`: claws 0 | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C18 | 59 B (Rats) | healthy | none | 1: death | `cards.py` | fixed | written as printed (R4); `tests/rules/test_pied_piper_cards.py` |
| C19 | 59 C (Rats) | wounded | none | `!1`: claws 2 | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |
| C20 | 59 D (Rats) | wounded | none | `!1`: hit 2, hit 2 | `cards.py` | fixed | written as printed; `tests/rules/test_pied_piper_cards.py` |

Reading notes: the order of the icons of a row on B and D is right to left. The signs of the modifiers were re-read: A -2 on 55
and 56, +1 on 57 and 58; B +1 on 55 and 56, -1 on 57 and 58; C +1, -1, +1, -1 on 55-58; D +1, -1, +1, -1. Rows with a `rot` that
is not after an arrow (55 B rows 1-2, 56 A row 1, 56 B row 3, 57 A row 2, 58 B row 1) are plain rows, with the rotate as the last
action of the row, mandatory (the red "!"). 58 B row 1 also has teleport and arrow before it. A hit with a `0` has range 0:
without a modifier it reaches no card. The claws of the Rats on A has range 0 and the row is mandatory: an exhausted Rats
card on top plays a harmless row. The monster rows of the Rats are the only rows with tab numbers.
