# Rules check: Sentient Verdancy (cards 42-45)

Status: playable (2026-12-28). Checked and decided in Task 1 of `docs/superpowers/plans/done/2026-12-28-beastmaster-verdancy.md`;
the engine rows were fixed in Tasks 2-3, the card data of every Table C row was written in Task 4 (`cards.py`, test
`test_the_verdancy_cards_match_the_printed_cards`) and `verdancy` is in `characters.IMPLEMENTED`. Same format as
`demon-check.md`. The text below is the check as it was written (the engine column says what the code did then).

- `gamerules/Rulebook_-_2.5_-_EN.pdf`: Sentient Verdancy pp. 34-35 (Health distribution, Actions: Claws I/II with the
  example on p. 34, Reactions: On damage reaction with the Huntress example on p. 35). The example of the Beastmaster
  on p. 33 is next to it (a hero reaction that damages a card). Also: Allies and Enemies, Targeting p. 5; Damage, Nested
  activations p. 6; Reactions p. 7 ("can never be activated on the top card") and p. 10; Push/Pull p. 8; Hit, Heal p. 9;
  Block p. 10; Weight p. 11; Resurrect p. 14; Inspire p. 15; Claws (Werewolf) p. 28. The text layer has no icons: all
  pages were read as images (PDF pages 17-18 at 110, 250, 300 and 400 dpi).
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf`, page 3: the help card "Verdancy - Sentient Flora" (life icons,
  Claws I/II, Reaction: On damage). It agrees with the book and adds two things: Claws I/II "Start counting from the
  card following the card with claws", and the reaction "You **must** activate".
- `gamerules/2.5_-_a4.pdf`: PDF page 9 = sides A/B (cards 42 middle right, 43-45 bottom row), PDF page 10 = sides C/D
  (the grid is mirrored: 42 middle left, bottom row 45, 44, 43). Read at 200 dpi, every half card again at 400 dpi,
  45 A row 3 and the colours of the small heal and hit icons at 600 dpi.

A trial deck like `13A 45D 44A 11C 43C` lists the cards from the top; "place" is counted from 0 (the active card). No
trial deck was run: `deck.validate_hash` refuses cards 42-45 until the Verdancy is in `characters.IMPLEMENTED`.

Reading the cards. Colours (p. 5): **black** circle = enemy; a circle in the **dark blue card colour of the Verdancy**
with a thin white ring = ally. A red card with an arrow that leaves the card is a **push**, a green card with an arrow
that points at the card is a **pull** (as on the ogre and the demon). The white "+" is **heal**, the two hands with a
heart are **resurrect** (p. 14), the flag is **inspire** (p. 15), the claws with "I" or "II" are the new **Claws I/II**,
claws with an Arabic number are the normal claws (p. 28). The gold ball with stars and an arrow (a yellow strip above
it marks the reaction, as on other reaction cards) is the new **on-damage reaction**; the icons after its arrow are its
row. The white weight in a diamond on every C and D section is the feature **Weight** (heavy, p. 11). Health icons
(help card): a full pink flower = healthy, a half white flower = wounded, a white flower = exhausted. The lower half
(B, D) is printed upside down: the printed row numbers 1, 2, 3 start next to the health icon, and the icons of a row
are read from right to left.

All four cards have the same pattern: **A healthy, B exhausted, C and D wounded** (p. 34: "health distribution similar
to the Werewolf"). No section has a rotate, a flip, a red "!" or a condition: a Verdancy card changes only by damage,
heal and resurrect. B has no reaction; A, C and D all have one.

The first look of the design named three unknown icons. Read at 400 dpi: the "bell/triangle" on C and D is Weight
(there is none on the A sections; the strip in the A rows is the yellow reaction strip and the white row tabs); the
"flag" on 43 C is inspire (ally colour); the "green arrow" is a pull of an ally, on 45 A (row 3) and in the reaction of
42 C, not on 45 B.

## Summary

| Table | ok | fix | decided | rows |
|---|---|---|---|---|
| Rules (R) | 11 | 5 | 3 | 19 |
| Card data (C) | 0 | 15 | 1 | 16 |

All the `fix` rows are `fixed` now: R8 in Task 3, R10-R13 in Task 2, C1-C16 in Task 4.

Errata: new E29 (`engine-decided`), E30, E31, E32, E33 (`answered`, the four doubts), E34 (`engine-decided`).

Doubts, decided by the user on 2026-12-28: R14 (can the reaction row reach the cards above the reacting card? No), R15
(what the pending damage does after the row: same card, life at that moment; block or dodge first), R16 (several cards
with the reaction damaged at once: targets fixed at the start), C1 (the book picture of card 42 A differs from the
printed card: the printed card).

## Table R: rules

| Id | Rule (page, quote) | Engine | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | p. 34 Health distribution: "Whenever a [healthy] Sentient Verdancy card would be damaged, you may choose which [wounded] section to rotate the card to (see Damage rules)." Help card: healthy / wounded / exhausted flowers. Cards: A healthy, C and D wounded, B exhausted. | `damage_card`: one result per section of the next lower life (E3: the player picks). Healthy A -> C or D, wounded C/D -> B. | Task 4 | ok | The rule is in the engine; the data comes in Task 4. |
| R2 | p. 11 Weight: "Cards with that icon cannot be moved by enemy cards (allies may still change its position)." On every C and D section. | `heavy` in `FEATURES`; the move functions skip a heavy enemy card. | Task 4 | ok | The pull of an ally in the reaction of 42 C may move a heavy Verdancy card (an ally). |
| R3 | p. 9 Hit: "MONSTER - Choose the closest non-[exhausted] card in range X and damage it." p. 5: the card colour = only allies. Hit of an ally on 42 A, 42 B, 43 B, 44 B, 45 A (always in a row of the top card). | `hit_deck` with `t='ally'`: the closest non-exhausted ally in range. | Task 4 | ok | The ally that is hit may have an on-damage reaction: R10. |
| R4 | p. 9 Heal: "MONSTER - Choose the closest [wounded] card in the deck and rotate it to its starting position." Heal in the ally colour (no range number). | `revive_deck(t='ally')`: the first wounded ally when the top card is a monster. | Task 4 | ok | For a Verdancy card on top. In a reaction row: R13. |
| R5 | p. 14 Resurrect: "Choose the closest [exhausted] card in the deck and rotate it to its starting position." Ally colour on 42 A, 42 B, 45 A, 45 C (reaction). | `revive_deck(t='ally')` as R4. | Task 4 | ok | For a Verdancy card on top. In a reaction row: R13. |
| R6 | p. 8 Pull: "Move the furthest card in range X behind the active one. In case of pulling HERO cards, don't target exhausted enemies." Push: "Move the closest card in range X to the bottom of the deck." Push enemy (black) on 42 A, 42 C, 42 D, 43 D, 45 A, 45 C, 45 D; pull ally on 42 C (reaction) and 45 A. | `move_deck` (E15: pull skips exhausted heroes, push does not). | Task 4 | ok | For a card on top. In a reaction row: R13, R14. |
| R7 | p. 28 Claws: "Damage all enemy cards in range X. ... resolve the damage starting with the most distant one." Claws with a number: 42 C (2), 43 A (2; reaction 4), 44 A (reaction 4), 45 D (reaction 3). | `claws_deck(d, r, t, actor)`: counts from the acting card, enemies of its faction. | Task 4 | ok | The `actor` argument already allows a claws in a reaction row. |
| R8 | p. 34 Claws I/II: "instead of damaging all cards in a given range, they damage all cards positioned in odd (I) or even (II) places. The positions of the cards are counted relatively to the position of the card performing the Claws action and not from the top of the deck." Example p. 34: "Counting from the **next card**, that action damages all the **enemy** cards with odd position numbers." Help card: "Start counting from the card following the card with claws." | No code (`claws` takes an int or `inf`). | Task 3 | fixed | claude: fix. New action (for example `claws_odd` / `claws_even`, or an amount `I`/`II`): place actor+1 is position 1, actor+2 is position 2 ...; Claws I hits the enemies at odd positions, Claws II at even positions, to the bottom of the deck; never the cards above the acting card (spec doubt 2 is settled by the help card and the example: the attacking hero card above 44 C is not hit). Block, invulnerability and "most distant first" as R7. E29. |
| R9 | p. 15 Inspire: "Find another closest (ally) card in the deck, this is now the inspired card." 43 C row 1, ally colour. `inspire-and-factions.md`: "other closest ally" = the first ally behind the active card; the inspired card plays with the monster rules, the cards above it do not exist. | `inspire_deck(t='ally')`: for a monster on top only the first ally (`return` after it); `_tail` hides the cards above. | Task 4 | ok | The amount kind `closest` of `inspire-and-factions.md` may replace the stand-in; it plays the same for a Verdancy card on top. |
| R10 | p. 35 On damage reaction: "Whenever a card with [the reaction] receives damage from **any source**, **before** you resolve that damage, activate the reaction row. After resolving the reaction row, don't forget to resolve the damage that activated the reaction!" Help card: "You **must** activate this reaction row". Example p. 35: hit 1 on 45 D -> heal of 43 C, claws 3 on 11 C -> then 45 D -> B. | No code: `REACTIONS` has only shield, dodge, fire. | Task 2 | fixed | claude: fix. A hook in `damage_card` (every damage goes through it: hit, arrow, claws, Claws I/II, fireball, ablaze, trap, a hit of an ally): if the card has the reaction, play its row first (mandatory, every action, E11), then the damage. A hero hit on a Verdancy card or a Verdancy hit of an ally both trigger it. |
| R11 | p. 6: "You cannot deal damage to cards that are already [exhausted]." p. 16 Invulnerability: "cannot be damaged at all". The reaction is "activated when a card bearing it **receives** damage". | No code. | Task 2 | fixed | claude: fix. No damage, no reaction: an exhausted or invulnerable card never reacts. (B, the exhausted side, has no reaction anyway.) |
| R12 | p. 7: "a Reaction can never be activated on the top card." p. 6 Nested activations: the cards above an activated card "cannot use their reactions". | No code. | Task 2 | fixed | claude: fix. The top card, an inspired card (it is the top card) and the cards above an inspired card do not react. |
| R13 | p. 7: "If an explanation starts with 'HERO' or 'MONSTER' keywords, it explains how the card should be resolved if found on HERO or MONSTER card respectively." p. 10 Reactions: the actions are activated "according to standard rules of 1st step of the turn". | `hit_deck`, `move_deck`, `revive_deck`, `inspire_deck` decide by `d.side(0)` (the top card) and `d.is_ally(i)` (ally of the top card) and ignore `actor`. In the hero's turn a reacting Verdancy card would heal or resurrect "allies" of the hero and offer the player a choice. | Task 2 | fixed | claude: fix. A reaction row is played by the rules of the reacting card: monster rules (closest, every action), ally and enemy of the reacting card's faction, ranges counted from the reacting card, also when a hero card is on top. |
| R14 | p. 6 Nested activations: "Whenever a card is activated, treat it as a top card of the deck. ... the cards above the active one cannot be interacted with". The book does not say if a reaction row is such an activation. The examples (p. 34, p. 35) never target a card above the reacting card; the help card counts Claws I/II from the card that follows. | No code. | Task 2 | decided | user, 2026-12-28: the nested activation applies (p. 6). The reacting card is treated as the top card for its row: the cards above it cannot be targeted (not hit, pushed, pulled, healed, resurrected, inspired) and cannot use their reactions or features; they still count when the conditions of other cards are checked. E30. |
| R15 | p. 35: run the row first, then "resolve the damage that activated the reaction". Silent when the row changes the reacting card (damaged by a hero reaction, as in the Beastmaster example p. 33; moved; already exhausted) and when a block or dodge negates the damage. Spec doubt 1. | No code. | Task 2 | decided | user, 2026-12-28: a block or dodge comes first; no damage, no reaction. After the row the damage hits the same card (by card number, wherever it is now), one level below its life at that moment; if it is exhausted by then, nothing. The reacting card does not react again during its own row (R12, R14). E31. |
| R16 | p. 6 Damage: "If multiple targets are dealt damage at the same time, start resolving it from the ones closest to the bottom of the deck." Silent when the targets have on-damage reactions and a reaction row moves cards before the next damage (claws, Claws I/II, ablaze, fireball). | `claws_deck` fixes the target list first, then damages from the most distant one. | Task 2 | decided | user, 2026-12-28: the targets are fixed when the action starts (by card number); from the bottom (start positions), each target plays its reaction and then takes its damage; a card that a reaction moves is still hit, a card moved into range is not. E32. |
| R17 | p. 3 and p. 11: the monster takes the first row "which, when resolved, would change the state of any other card". E12 (answered): the results of the reactions count. | `play_card` (a monster on top) takes the first row with a result. | Task 4 | ok | A Verdancy row that hits an ally is a change even if the reaction does more. No Verdancy section has a condition, a rotate or a "!" (E10 does not apply). |
| R18 | p. 5 End of the game: the hero wins when all monster cards are exhausted. For the Verdancy: all four cards on B. | `get_status` counts life scores. | Task 4 | ok | Only B is exhausted. |
| R19 | p. 5: "Allies are cards of the same set, while enemies are cards of different sets." The Verdancy is a monster set. | `deck.faction_of`: `monster` for the card side. | Task 4 | ok | A real deck is one hero set against the Verdancy; in a stress deck with another monster set the two are allies (as for the other monster sets). |

## Table C: card data

Notation: `h X A/E` hit ally/enemy, `cl X E` claws, `cl I E` / `cl II E` Claws I/II, `ps X E` push enemy, `pl X A` pull
ally, `heal A`, `res A` resurrect ally, `insp A` inspire ally, `inf` the infinity sign, `heavy` the Weight feature,
`OD -> ...` the on-damage reaction and its row. Rows are listed from row 1. `Code` is what `cards.py` has now.

| Id | Section | Life, features | Reaction | Printed rows | Code | Status | Decision |
|---|---|---|---|---|---|---|---|
| C1 | 42 A | healthy | OD -> ps inf E, ps inf E | h inf A, heal A / res A | as printed | decided, fixed | user, 2026-12-28: as printed (the E19 principle: the data follows the printed v2.5 cards). The book picture of 42 A (p. 34, card "1") shows row 1 "h2 A, ..." and row 2 "h inf A, ..." (the second icons are hidden). E33. |
| C2 | 42 B | exhausted | none | heal A / h3 A, heal A / res A | as printed | fixed | claude: fix (write as printed). |
| C3 | 42 C | wounded, heavy | OD -> ps inf E, pl inf A | heal A, cl2 E / ps3 E, h4 E | as printed | fixed | claude: fix. |
| C4 | 42 D | wounded, heavy | OD -> cl I E | ps2 E, ps3 E | as printed | fixed | claude: fix. |
| C5 | 43 A | healthy | OD -> cl4 E | cl2 E / h4 E | as printed | fixed | claude: fix (the book picture p. 35 agrees). |
| C6 | 43 B | exhausted | none | h3 E / heal A / h inf A, heal A | as printed | fixed | claude: fix. |
| C7 | 43 C | wounded, heavy | OD -> cl II E | insp A | as printed | fixed | claude: fix (the book picture p. 35 agrees). |
| C8 | 43 D | wounded, heavy | OD -> cl I E | h3 E, ps2 E | as printed | fixed | claude: fix. |
| C9 | 44 A | healthy | OD -> cl4 E | h4 E | as printed | fixed | claude: fix (the book picture p. 35 agrees). |
| C10 | 44 B | exhausted | none | h3 E / heal A / h inf A, heal A | as printed | fixed | claude: fix (the same rows as 43 B). |
| C11 | 44 C | wounded, heavy | OD -> cl I E | h3 E | as printed | fixed | claude: fix (the book picture p. 34 agrees). |
| C12 | 44 D | wounded, heavy | OD -> cl II E | h3 E | as printed | fixed | claude: fix. |
| C13 | 45 A | healthy | OD -> heal A, heal A | h2 E, ps2 E / res A / heal A, h4 A, pl5 A | as printed | fixed | claude: fix (600 dpi: row 3 is heal, hit 4 and pull 5, all three in the ally colour). |
| C14 | 45 B | exhausted | none | heal A, h3 E / h6 E | as printed | fixed | claude: fix (the book picture p. 35 agrees). |
| C15 | 45 C | wounded, heavy | OD -> res A | ps2 E, ps2 E | as printed | fixed | claude: fix. |
| C16 | 45 D | wounded, heavy | OD -> heal A, cl3 E | ps2 E, ps2 E | as printed | fixed | claude: fix (the book picture p. 35 agrees). |

Pictures in the book: 43 A, 43 C, 44 A, 44 C, 45 B and 45 D agree with the printed cards. 42 A does not (C1).
