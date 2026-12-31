# Rules check: the Circus Troupe (cards 60-63)

Status: checked 2026-12-31, **no doubt for the user**; cards 60-63 written in `cards.py` (Task 6), the set is registered in Task 7. Task 2 of
`docs/superpowers/plans/2026-12-30-pied-piper-circus-troupe.md`. Same format as `pied-piper-check.md`.

- `gamerules/Rulebook_-_2.5_-_EN.pdf`: The Circus Troupe p. 43 (left half of PDF page 22; the Monk is on the right half):
  Conditions (Stunt with a Partner), Actions and Reactions. Also: Monster activation p. 3 (first row that changes the
  state of a card), Block p. 10 (monster: must), Vampire pp. 13-14 (Inspire: "other closest ally"), Death p. 29, Hit,
  Claws, Pull, Push, Heal (monster actions). The text layer has no icons: icons were read from images.
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf`: PDF page 3 holds the help card "The Circus Troupe" (four hearts with the
  four suits; "Each Circus Troupe card has unique symbol that is used for the conditions explained below"; Condition:
  Stunt with a Partner: "Whenever a Circus Troupe card is activated, activate the conditional row whose symbol matches the
  symbol of next closest Circus Troupe card."; Death "You immediately lose the game. Don't continue with the other steps of
  the round."). PDF page 4 holds the red action card: Block ("If in range of [hit] targeting an ally card, intercept and
  negate the damage. If you do so, activate all icons after the arrow. If multiple BLOCKS available, use the furthest.
  Note that Block reactions on Circus Troupe cards are not followed by a Rotate action! You need to find a different way
  to deal with them."), Claws ("Damage all enemies in range X"), Pull ("Move the furthest ally card in range X behind
  the active card"), Push ("Move the closest enemy card in range X to the bottom of the deck"), Hit ("Damage closest
  non-exhausted enemy card in range X"), Inspire ("Activate other closest ally card from the middle of the deck. Treat all
  the cards above it as if they didn't exist.").
- `gamerules/2.5_-_a4.pdf`: PDF page 13 = sides A/B (60 on the second row, right; 61, 62, 63 on the third row, left to
  right), PDF page 14 = sides C/D, mirrored (60 on the second row, left; 63, 62, 61 on the third row, left to right). Read
  at 250 dpi (one crop per card); the suit symbols on the upside-down halves re-read at 500 dpi. **The numbers are
  confirmed: 60 heart, 61 diamond, 62 club, 63 spade.**

Reading the cards. The cards are red (the set colour). **Life**: the heart of the health icon: A and B red (healthy), C half
red (wounded), D white (exhausted). Inside every heart stands the **suit symbol** of the card, the same on all four
sections: 60 hearts, 61 diamonds, 62 clubs, 63 spades. Every row starts with a red circle with a suit symbol (the
condition) and an arrow; the actions follow the arrow. The suit in a condition is never the suit of the card itself: the
card has rows for the three other suits. Colours of the actions: black = enemy, red circle with a white cross = heal (ally),
green card with a white arrow in a red circle = pull (ally), black circle with a red card = push (enemy), explosion = hit,
claw marks = claws, skull and bones = Death, a flag = Inspire, the shield = block, the card with a round arrow in a red
ring with "!" = mandatory rotate. Only A has a reaction (yellow strip, the block), **with no arrow and no rotate after it**
(p. 43). The lower half (B, D) is printed upside down: the row next to the heart is row 1; the icons of a row are read
from right to left, and the suit symbols are rotated by 180 degrees. The "1" in the row tab is the row marker of a monster
row (as on the Tangled Hair and Rats cards) and has no rule.

Notation of Table C: `blk` = block with no actions after it; `S: actions` = the row of the suit S (H hearts, D diamonds, C
clubs, S spades); `hit 6` etc. is a hit with that range; `inf` is infinity; `push inf` = push infinity (enemy); `pull 5` =
pull 5 (ally); `heal` = heal (ally); `rot!` = mandatory rotate; `death`; `inspire`; `claws 3`.

## Summary

| Table | ok | fixed | decided | doubt | rows |
|---|---|---|---|---|---|
| Rules (R) | 6 | 6 | 0 | 0 | 12 |
| Card data (C) | 0 | 16 | 0 | 0 | 16 |

New errata: E54 (R2), E55 (R6).

## Table R: rules

| Id | Rule (page, quote) | Engine | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | p. 43: "Each Circus Troupe card has a special symbol located in its health icon. This symbol is the same across different sections of the same card, but different cards have different symbols." | `Section.props` holds card specific values (`rage`); `PROPS = ('rage',)`. | `tests/rules/test_circus_troupe_actions.py` | fixed | New section property `symbol` (`H`, `D`, `C`, `S` in the code; the suit in the docs), the same on every section of a card: 60 hearts, 61 diamonds, 62 clubs, 63 spades. It is information about the card, not a state: it never changes. |
| R2 | p. 43 Stunt with a Partner: "All rows of Circus Troupe cards start with a condition. ... Whenever a Circus Troupe card is activated, activate the conditional row whose symbol matches the symbol of next closest Circus Troupe card. ... If there's no Circus Troupe card in in front of the currently active one, no row is activated." The help card says only "next closest". Backstab (p. 38) uses "in front of it" for "closer to the top of the deck". | None (no condition `symbol`). | `tests/rules/test_circus_troupe_actions.py` | fixed | **"Next closest" is the closest Circus Troupe card behind the active card** (towards the bottom of the deck), whatever its section or life: the symbol is on every section. Only cards of the Circus Troupe count (a hero, the Rats or another monster set in between are skipped). If the active card was activated as the top card, the cards above it do not exist (there are none); if it was inspired, the cards above it do not exist either (p. 6). If no Circus Troupe card is behind it, **no row is activated**: the card does nothing and goes to the bottom as any top card does. The book's "in front of" cannot mean "closer to the top": the top card would never have one and the game could not be played. Errata E54 (wording, and the typo "in in"). |
| R3 | p. 43: "activate the conditional row whose symbol matches the symbol of next closest Circus Troupe card." p. 3: the monster picks the first row that would change the state of a card. | `exhausted_condition_deck` and `rage_condition_deck` return `[]` when the condition is not met, so the monster takes its next row. | `tests/rules/test_circus_troupe_actions.py` | fixed | A card has exactly one row for each other suit, so at most **one** row can match (the condition of every other row is not met). The matching row is the only candidate: it is played whether or not it changes something, and if it changes nothing the card does nothing (there is no other row to take). The result is the same as the first-row rule, so no new mechanism is needed besides the condition. |
| R4 | p. 43: "The Circus Troupe doesn't introduce any new actions nor reactions." | Existing: `hit`, `claws`, `push`, `pull`, `heal`, `death`, `inspire`, `rotate`, `shield`. | existing | ok | Every action of the printed rows is an existing action. A monster plays all the actions of its row in order; one with no target is skipped (the usual monster play). The `hit inf` of the A rows hits the closest non-exhausted enemy; `claws X` all enemies in range X, most distant first (Verdancy/Werewolf rule); `push inf` the closest enemy to the bottom; `pull 5` the furthest ally in range 5 behind the active card; `heal` the closest wounded ally (colour red = ally). |
| R5 | p. 43: "Note that some of the cards have Block reaction that is not followed by Rotate action, similarly to the Vampire card." Help card: "Block reactions on Circus Troupe cards are not followed by a Rotate action! You need to find a different way to deal with them." p. 10: a monster must use a block that is in range. | `shield=[]` (a block with no actions after the arrow) exists (Tangled Hair 51 B and D, the Vampire). | existing | ok | Block on A of all four cards, `shield=[]`: the damage is negated, nothing rotates. Used as the existing monster block (a must, the furthest block when several). No code change. |
| R6 | Card rows `death` on the B, C and D of 60 (the diamond row) and 61 (the heart row); help card: "Death. You immediately lose the game. Don't continue with the other steps of the round." p. 43 does not mention it. | `death_deck`, action `death`. | `tests/rules/test_circus_troupe_actions.py` | fixed | Written as printed. A 60 or 61 card on B, C or D whose next closest Circus Troupe card is the partner (61 for 60, 60 for 61) loses the game at once. E28 applies (Death ends the game: it counts as a change). On A the same row is `hit inf, rot!`: the mandatory rotate turns A into B, so the next activation with the same partner is Death. Errata E55. |
| R7 | The mandatory rotate in the A rows (`hit inf, rot!` on 60 A (diamond), 61 A (heart), 62 A (spade), 63 A (club)). Help card (Tangled Hair action card): "Rotate: Rotate this card 180 degrees without changing the side. This action is mandatory." | `rotate()` of a monster row. | existing | ok | A monster plays the rotate with the rest of its row: A -> B. The rotate is done even if the hit before it has no target. |
| R8 | The inspire rows on 62 B, C, D (spade) and 63 B, C, D (club). Help card: "Activate other closest ally card from the middle of the deck. Treat all the cards above it as if they didn't exist." Vampire pp. 13-14. | `inspire_deck(d, 'ally')`: the first ally behind the top card; on a monster turn it stops after the first one; the inspired card plays `play_card(_tail(d, i))`. | `tests/rules/test_circus_troupe_actions.py` | fixed | The closest other Circus Troupe card (the closest ally: a hero or the Rats is not an ally) is inspired and plays its own row, chosen by the symbol of **its** next closest Circus Troupe card (R2, counted from its own position). A chain of inspires always goes further down the deck, so it ends. The Piper's Hypnosis does not apply here (R10). |
| R9 | Health: A and B healthy, C wounded, D exhausted (the heart icon). Damage pp. 5-6: "find a section with a lower life level"; a monster card with a block uses it (R5). | `damage_card(d, i)`: A or B -> C (wounded) -> D (exhausted). | existing | ok | One wounded and one exhausted section: no choice of section. Rotate and flip: only the mandatory rotate A <-> B exists on the cards; there is no heal for the card itself, so a damaged card never goes back up (the heal on 60 and 63 heals other allies, "closest wounded ally"). |
| R10 | Interaction with the Pied Piper (Hypnosis, p. 41): "When resolving the Hypnosis, the conditional rows are always skipped". | Piper plan Task 3. | `tests/rules/test_pied_piper_actions.py` | fixed | Every row of a Circus Troupe card is conditional, so a hypnotized Circus Troupe card plays no row at all. Hypnosis of such a card changes nothing (it may still be chosen: the player's hero rows are optional and a row that changes nothing is not offered). |
| R11 | p. 43: the cards at "In the example". The deck of a real pair: the four Circus cards (60-63) and the Piper (55-58 and the Rats). | `pairs.order_hash`, `simulate.random_deck_hash`. | Task 7 | ok | The real pair is all four Circus Troupe cards against a full hero set. The Rats do not count as a Circus Troupe card (they have no suit). |
| R12 | A section with no row: none in 60-63 (every section has three rows). The row tab "1" of every row is a marker, not a rule. | | | ok | Nothing to do. |

## Table C: card data (printed cards v2.5; `cards.py` has the Circus Troupe since Task 6)

All four cards are monsters; A and B healthy, C wounded, D exhausted. Only A has a reaction (the block, `blk`). Rows are listed by
the suit of the condition. Heal is `heal` (ally); push is `push inf` (enemy); pull is `pull 5` (ally).

| Id | Section | Life | Reaction | Printed rows | Code | Status | Decision |
|---|---|---|---|---|---|---|---|
| C1 | 60 A (hearts) | healthy | blk | D: hit inf, rot! / C: hit 6, push inf / S: hit 3, heal | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C2 | 60 B | healthy | none | D: death / C: hit 6, push inf / S: hit 3, heal | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C3 | 60 C | wounded | none | D: death / C: hit 6, push inf / S: hit 4, heal | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C4 | 60 D | exhausted | none | D: death / C: hit 6, push inf / S: hit 4, heal | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C5 | 61 A (diamonds) | healthy | blk | H: hit inf, rot! / C: claws 3 / S: hit 3, pull 5 | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C6 | 61 B | healthy | none | H: death / C: claws 3 / S: hit 3, pull 5 | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C7 | 61 C | wounded | none | H: death / C: claws 4 / S: hit 4, pull 5 | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C8 | 61 D | exhausted | none | H: death / C: claws 4 / S: hit 4, pull 5 | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C9 | 62 A (clubs) | healthy | blk | H: hit 6, push inf / D: claws 3 / S: hit inf, rot! | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C10 | 62 B | healthy | none | H: hit 6, push inf / D: claws 3 / S: inspire | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C11 | 62 C | wounded | none | H: hit 6, push inf / D: claws 4 / S: inspire | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C12 | 62 D | exhausted | none | H: hit 6, push inf / D: claws 4 / S: inspire | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C13 | 63 A (spades) | healthy | blk | H: heal, hit 3 / D: hit 3, pull 5 / C: hit inf, rot! | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C14 | 63 B | healthy | none | H: heal, hit 3 / D: hit 3, pull 5 / C: inspire | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C15 | 63 C | wounded | none | H: heal, hit 3 / D: hit 3, pull 5 / C: inspire | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |
| C16 | 63 D | exhausted | none | H: heal, hit 3 / D: hit 3, pull 5 / C: inspire | `cards.py` | fixed | written as printed; `tests/rules/test_circus_troupe_actions.py` |

Reading notes. The number of a hit or of claws sits at the lower right of its icon; "inf" is the infinity sign. A
`hit 6` or `hit 3` on an upside-down half is printed as "9" or "e": the digits were re-read rotated. The numbers rise from
A/B to C/D on the hit and claws rows (3 -> 4 on 60 and 61, claws 3 -> 4 on 61 and 62); the rows of C and D are equal
on every card. The mandatory rotate (the red "!") stands only in the A row of the pair suit (60: diamonds, 61: hearts, 62:
spades, 63: clubs). The pairs are hearts-diamonds (60 and 61) and clubs-spades (62 and 63): the Death rows (60 and 61)
and the Inspire rows (62 and 63) are the pair rows of B, C and D.
