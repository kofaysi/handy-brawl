# Rules check: Beastmaster (cards 37-41)

Status: card data written, not playable yet (2026-12-28). Checked and decided in Task 5 of
`docs/superpowers/plans/2026-12-28-beastmaster-verdancy.md`; the animal cards were done in Task 6, the action assists
in Task 7, the reaction assists in Task 8, the card data of every Table C row in Task 9 (`cards.py`, test
`test_the_beastmaster_cards_match_the_printed_cards`); `beastmaster` is not in `characters.IMPLEMENTED` yet. Same
format as `verdancy-check.md`. The text below is the check as it was written (the Engine column says what the code
did then).

- `gamerules/Rulebook_-_2.5_-_EN.pdf`: The Beastmaster pp. 31-33 (printed page numbers; PDF pages 16-17): p. 31
  "Heroine and her furry friends", "Actions and Reactions", "Assists"; p. 32 the rest of "Assists" and the yellow box
  with the pictures of cards 41, 40 and 38; p. 33 the example (five deck pictures, the monster card 17 attacks).
  Also: Damage, Nested activations p. 6; Hit, Heal, Rotate, Double actions pp. 9-10; Reactions, Block p. 10; Pull/Push
  p. 8; Arrow, Dodge, Maneuver (Huntress) pp. 11-12; Resurrect, Teleport (Pyromancer) pp. 19-21; Claws (Werewolf) p. 28.
  The text layer has no icons: all pages were read as images (200 and 400 dpi).
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf`: the help card "Zora - Beastmaster" (front page 1 bottom right, back
  page 2 bottom left). Front: life healthy / wounded / exhausted (the hand icon), "Condition: Assists: You may fill
  [action placeholder] placeholders with [action assist] actions and [reaction placeholder] placeholders with [reaction
  assist] reactions. Remember to pay the assist cost if present.", Claws, Hit ("Damage any non-exhausted card in range
  X"). Back: Arrow, Maneuver ("Rotate any other ally card ..."), Heal ("Return any [wounded hand] card to its starting
  position"), Resurrect ("Return any [exhausted hand] card ..."), Teleport (three colours), Block ("If in range of [hit],
  you MAY intercept and negate the damage"), Dodge ("If targeted by an enemy action, you MAY intercept and negate its
  effects on this card"). It agrees with the book. It has no word about the animal cards.
- `gamerules/2.5_-_a4.pdf`: PDF page 9 = sides A/B (top row 37, 38, 39; middle row 40, 41, then 42), PDF page 10 = sides
  C/D (mirrored: top row 39, 38, 37; middle row 42, 41, 40). Read at 200 dpi, every half card again at 400 dpi, the
  teleport colours of 37 A and 40 D and the rows of 40 D and 41 D at 600 dpi.

A deck like `17C 41A 37A 38A 40A 16A` lists the cards from the top; "place" is counted from 0 (the active card). No
trial deck was run: `deck.validate_hash` refuses cards 37-41 (no data, not in `characters.IMPLEMENTED`).

Reading the cards. Colours (p. 5): **white** circle = any card, **black** = enemy, a circle in the **brown card colour of
the Beastmaster** = ally. A teleport shows two cards: black+black = enemies, brown+brown = allies, black+brown = one of
each (`both`). The brown circle with the red cross and a circular arrow is the **maneuver** (ally). The stopwatch is
**quicken**, the hourglass is **delay**, the bow is **arrow** (one arrow, no number), the star burst with a number is
**hit**, the claws with a number are the normal **claws**, the white "+" is **heal**, the hands with a heart are
**resurrect**. A brown card with a circular arrow is **rotate**, a brown card with an oval ring around it is **flip**
(p. 31 shows both icons); the red "!" (upside down "i" on B and D) means "must". The lower half (B, D) is printed upside
down: row 1 is the row next to the health icon and its icons are read from right to left.

New icons of this set (p. 31): the **action placeholder** = a white ring with a red paw; the **reaction placeholder** =
a gold ring with a red paw, followed by an arrow; the **action assist** = a red ring with a black paw, followed by an
arrow; the **reaction assist** = a red ring with a gold centre and a black paw, followed by an arrow. A **second arrow**
inside an assist row marks the **assist cost** (p. 31). The yellow strip at the top of a section marks its reaction
(on the Beastmaster cards the reaction placeholder, on the animal cards the reaction assist).

Health icons. Beastmaster cards 37-39 (hand with a bird; help card): **A and B healthy** (full brown hand), **C wounded**
(half white), **D exhausted** (white). Two hits per card, six in total: "It takes only 6 points of damage to take her
down!" (p. 31). Animal cards 40-41 (paw): all four sections show the empty (exhausted) paw, with a number: **B 0, A 1,
C 2, D 3** ("no impact on the game ... The higher the number, the more powerful assists", p. 31). The card number in a
dark circle (top right) is on side A only: side A is the starting position, as on every other card.

## Summary

| Table | ok | fix | decided | rows |
|---|---|---|---|---|
| Rules (R) | 6 | 14 | 5 | 25 |
| Card data (C) | 0 | 18 | 2 | 20 |

All the `fix` rows are `fixed` now: R1, R4 in Task 6; R8-R10, R12-R15 in Task 7; R16, R18 in Task 8; R2, R23, R24 and
C1-C20 (the data, also the decided C16 and C20) in Task 9. R25 was added in Task 9 (a provisional ruling, E42).

Errata: new E35, E36 (`engine-decided`: the book pictures of 41 A and 40 B differ from the printed cards, the printed card
wins as for E33), E37, E38, E39, E40 (`answered`: the four doubts), E41 (`engine-decided`: pay the cost, then skip the action); in Task 9 E42 (`open`, provisional: a Beastmaster hit on her
own card may be blocked with an assist, R25).

Doubts, decided by the user on 2026-12-28: D1 = R11 (40 D row 1 and 41 D row 3 have no second arrow before the rotate:
no cost; the rotate is a second, mandatory action that turns the animal card after the filled action, even when that
action is skipped), D2 = R6 (a maneuver may rotate an animal card, a resurrect may not take one), D3 = R17 (the action in
a hero reaction row cannot target the cards above the reacting card; animal cards above it may still assist), D4 = R7 (an
animal card on top may play its plain row or no row; never its assist rows). Task 6 changes because of D4: the plan's
test `test_an_animal_card_on_top_does_nothing_and_goes_to_the_bottom` becomes "plays its plain row, or no row".

## The data shape of the assists (for Tasks 6-9)

The plan's names stay, with two changes that the print forces (marked **shape**):

| Name | Where | What it is |
|---|---|---|
| `slot_action()` = `Action('slot action')` | in rows of 37-39 and in the reaction row (after the arrow) of 37-39 A and C | One action placeholder. It may become the action of one action assist (`assist action`) of an animal card. Empty = no action. |
| reaction key `slot` (**shape**) | the reaction of 37-39 A (`slot=[slot_action(), rotate()]`) and C (`slot=[slot_action()]`); B and D have no reaction | The reaction placeholder is not an action inside a reaction row: it is the **trigger** of the reaction (the gold icon before the arrow, where a block or dodge icon stands on other cards). The book: "[reaction placeholder] -> [action placeholder] [rotate] becomes [block] -> [action placeholder] [rotate]" (p. 33). So `REACTIONS` gets a kind `slot`; its row is the actions after the arrow. The plan's `slot_reaction()` action is not needed (or is only the name of that key). |
| `assist_action(cost, action)` = `Action('assist action', cost, None, (action,))` | rows of 40 and 41 | An offer: the placeholder may become `action`. Every printed offer has exactly one action. `cost` in `free` (no second arrow), `rotate`, `flip` (a second arrow, then the rotate or flip icon of the animal card). **D1:** 40 D row 1 and 41 D row 3 have cost `free` and one more, mandatory rotate of the animal card after the filled action (done whenever the assist is used, also when the filled action is skipped); the data needs a way to say it (for example a second field `then='rotate'`). |
| `assist_reaction(cost, kind)` (**shape**) | the reaction (yellow strip) of 40 A, C, D and 41 A, C, D; none on B | An offer: the reaction placeholder may become the reaction `kind`: `shield` (block) on 40, `dodge` on 41. The offer has **no actions of its own**: the actions after the arrow come from the Beastmaster card (its `slot` row). So the plan's `*then` is a reaction kind here, not actions. |
| plain rows of 40 and 41 | the last row of every animal section | Normal rows without an assist (flip, rotate, teleport ally, delay 1 enemy). They are not offers. Played only when the animal card is on top, and the player may play none (R7, D4 decided). |
| `Deck.assisted` | deck state | Card numbers of the animal cards that assisted in this turn (R14). |

Offers on the printed cards (the cost in brackets; `*` = no second arrow, D1 decided: no cost, the animal card rotates
after the filled action, mandatory):

| Section (paw) | Reaction assist | Action assists | Plain row |
|---|---|---|---|
| 40 A (1) | block (rotate) | claws 2 enemy (rotate); hit 1 any (free); quicken 1 ally (free) | flip |
| 40 B (0) | none | quicken 1 ally (free) | rotate |
| 40 C (2) | block (flip) | claws 2 enemy (flip); hit 1 any (free); quicken 1 ally (free) | rotate |
| 40 D (3) | block (rotate) | claws 3 enemy (rotate*); teleport both (rotate); hit 2 any (free) | teleport ally |
| 41 A (1) | dodge (rotate) | arrow (rotate); delay 1 enemy (free) | flip |
| 41 B (0) | none | delay 1 enemy (free) | rotate |
| 41 C (2) | dodge (flip) | arrow (flip); heal any (flip); delay 1 enemy (free) | rotate |
| 41 D (3), trap | dodge (rotate) | arrow (rotate); resurrect any (flip); teleport enemy (rotate*) | delay 1 enemy |

So an action placeholder can become: claws 2, claws 3, hit 1, hit 2, quicken 1 (ally), teleport (both), teleport
(enemy), arrow, delay 1 (enemy), heal (any), resurrect (any). A reaction placeholder can become: block or dodge. A cost
moves the animal card: rotate A<->B (paw 1<->0), C<->D (2<->3); flip A<->C (1<->2), B<->D (0<->3).

## The example of p. 33, step by step (for the test of Task 8)

Deck `17C 41A 37A 38A 40A 16A` (the book pictures: vampire 17 on top with "hit 5 / pull 5 ally" = 17 C; then 41, 37,
38, 40; vampire 16 last, on A). The animal cards are read from the printed cards (E35, E36).

| Step | Book (p. 33) | What happens | Deck after |
|---|---|---|---|
| 1 | "The monster card on top performs an action [hit 5]. It ignores the first hero card, because it's an exhausted animal card (41)." | 17 C row 1: hit 5 enemy, the closest non-exhausted enemy in range: 41 (place 1) is exhausted, so 37 (place 2) is the target. | unchanged |
| 2 | "Card 37 would receive damage, but instead the player decides to activate an assist reaction row ... on card 38." "[reaction placeholder] could be filled with either a [block] or a [dodge] ... Choosing [dodge] wouldn't help here, because [dodge] can only negate damage targeted at a card with [dodge] on it. ... Player decides to use [block]." | The player's choices here: 37 takes the damage (37 A -> C); 37's own `slot` reaction with the block of 40 or the dodge of 41 (37 is the target, both negate); 38's `slot` reaction with the block of 40 (38 at place 3 is in range 5). 38 with the dodge of 41 is not offered (38 is not the target). The book takes 38 + block of 40. | unchanged |
| 3 | "Player needs to pay the assist cost ... by rotating the animal card 40." "... the player negates the damage by using [block]." | Cost: 40 A -> 40 B. `assisted = {40}`. The damage to 37 is negated. | `17C 41A 37A 38A 40B 16A` |
| 4 | "Now the player has a chance to fill [action placeholder] with some assist action. ... it must come from an animal card which hasn't yet assisted this turn. Player can either fill it with [arrow] or [delay 2 enemy] coming from [action assist] on card 41." | 38's reaction row: `slot action`, then rotate. Offers: only 41 (40 has assisted): arrow (rotate) or delay 1 enemy (free; the book says delay 2, E35). 40 B's quicken 1 is not offered. | unchanged |
| 5 | "The player decides to fill [it] with [arrow]. Again, they must pay the assist cost by rotating the animal card ..." "... player damages an enemy card (16) with [arrow]." | Cost: 41 A -> 41 B, `assisted = {40, 41}`. Arrow from 38: the bottom 3 cards are 38, 40, 16; 38 is the acting card, 40 is exhausted: 16 is the only target. 16 A (healthy) -> 16 C (its only wounded section). | `17C 41B 37A 38A 40B 16C` |
| 6 | "Having used both [block] and [arrow], now the player needs to activate [rotate] and rotate the card 38." | 38 A -> 38 B. | `17C 41B 37A 38B 40B 16C` |
| 7 | "This concludes the enemy attack. Now the top card can be placed at the bottom of the deck." | 17 goes to the bottom; `assisted` is cleared. | `41B 37A 38B 40B 16C 17C` |

The yellow box of p. 32 gives a second test: 38 A row 1 "slot, slot, rotate" may become "arrow, hit 1" (41 and 40) but
not "arrow, delay" (both from 41).

## Table R: rules

| Id | Rule (page, quote) | Engine | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | p. 31: "This hero set introduces 2 separate character icons ... Cards with those icons share the same border color and treat each other as allies. 3 cards with [hand] icon symbolize the Beastmaster, whereas 2 cards with [paw] icon illustrate her animal companions." E1 (the "asdasdasdasd" text) is only the text layer: the page image shows the icons. | `deck.faction_of` is by side (both `hero`): allies already. `characters.CHARACTERS` is built from the card name. | Task 6 | fixed | claude: fix. One character `beastmaster` for 37-41 (the animal cards carry the same name), so the pair tools see one hero set of 5 cards. |
| R2 | p. 31: "The Beastmaster cards have a health distribution similar to cards from different sets." "It takes only 6 points of damage to take her down! In comparison, all the previous hero sets could endure 10 hits." Cards: A and B healthy, C wounded, D exhausted. | `damage_card`: healthy -> wounded -> exhausted by the section lives. | Task 9 | fixed | claude: fix (data). 37-39: A, B healthy, C wounded, D exhausted; 2 hits each, 6 in total. |
| R3 | p. 5: the hero loses when all hero cards are exhausted. p. 31: the animal cards "start the game exhausted and will never change that state". | `get_status` counts the life scores of the hero side; an exhausted section scores 0. | Task 6 | ok | The animal cards always score 0, so the hero loses exactly when 37, 38 and 39 are all on D. A fresh deck `37A38A39A40A41A` is not a loss. A stress deck whose only hero cards are 40 and 41 is lost at the start (correct by the rule). |
| R4 | p. 31: "all 4 sections of animal cards have an empty paw icon"; "The animal cards have numbers ranging between 0-3 inside their health icon. Those numbers have no impact on the game and play only an informative role." | `validate_card` refuses a card without a healthy face A. | Task 6 | fixed | claude: fix. A card with four exhausted sections is valid. The paw number is not data (at most a comment). Starting position = A (the number in the dark circle, as on all cards). |
| R5 | p. 31: "animal cards will never be a target of actions which ignore exhausted enemies, e.g. [hit] or [pull]." p. 6: "You cannot deal damage to cards that are already exhausted." p. 33: the monster hit "ignores the first hero card, because it's an exhausted animal card". | `damage_card` gives no result for an exhausted card; monster `hit_deck` takes the closest non-exhausted enemy; monster pull skips exhausted heroes (E15); `void_deck` takes non-exhausted cards. | Task 6 | ok | No damage ever: hit (hero and monster), arrow, claws, Claws I/II, fireball, ablaze, trap. Heal needs a wounded card: never. Not protected: actions that do not ignore exhausted cards may move an animal card: monster push (E15), delay, quicken, teleport. Test the p. 33 step 1 (Task 6). |
| R6 | p. 31: the animal cards "will never change that state" (exhausted). p. 12 Maneuver: "rotate any other ally card ... in such a way that its health level doesn't increase". p. 19 Resurrect: "rotate it to its starting position". The book does not say whether these may change the *section* of an animal card (the life stays exhausted, but the assists change). | `maneuver_deck` allows a rotation that keeps the life (it would rotate 40 A -> 40 B); `revive_deck` with `resurrect(ANY)` takes any exhausted card (it would turn 40 C -> 40 A). | Task 6 | decided | user, 2026-12-28 (D2 b): a maneuver may rotate an animal card (the letter of p. 12: its life does not go up, it stays exhausted); a resurrect may not take an animal card (it returns an exhausted card to life, and an animal card "will never change that state"). So `maneuver_deck` stays as it is; `revive_deck` must skip cards 40 and 41. E38. |
| R7 | p. 32: "Those conditions [the assists] can never be activated when the animal card is on top of the deck. Instead, they will be used to enhance effects triggered by the Beastmaster cards." The printed animal cards have one more row without an assist icon in every section (with a white row tab): 40 A flip, 40 B rotate, 40 C rotate, 40 D teleport ally, 41 A flip, 41 B rotate, 41 C rotate, 41 D delay 1 enemy. The book never speaks of these rows. | No code. The plan (Task 6) planned "an animal card on top does nothing and goes to the bottom". | Task 6 | decided | user, 2026-12-28 (D4 a): an animal card on top may play its plain row (40 A flip, 40 B rotate, 40 C rotate, 40 D teleport ally; 41 A flip, 41 B rotate, 41 C rotate, 41 D delay 1 enemy) or no row, then goes to the bottom; its assist rows are never played. So the player may, for example, flip 40 A to 40 C (a stronger section). The plan's Task 6 test `test_an_animal_card_on_top_does_nothing_and_goes_to_the_bottom` must change to match: the animal card on top plays its plain row, or no row. E39. |
| R8 | p. 32: "Every Beastmaster card has some special action and reaction placeholder icons ..., which can be filled with action and reaction assists from the animal cards. Respectively, an action placeholder can be filled only with action assist and a reaction placeholder only with a reaction assist." Help card: "You may fill [action placeholder] placeholders with [action assist] actions and [reaction placeholder] placeholders with [reaction assist] reactions." | No code. | Task 7, 8 | fixed | claude: fix. Shape (see "The data shape"): `slot action` is an action in rows and in reaction rows; the reaction placeholder is a reaction kind `slot` (the trigger), the row after its arrow is its row. Only an `assist action` fills a `slot action`, only an `assist reaction` fills the `slot` reaction. |
| R9 | p. 32 box: "[reaction placeholder] can become [dodge] if the card on the right becomes a target of an attack." "[action placeholder] can become one of the following actions: [arrow], [delay 2 enemy], [hit 1] or [quicken 1 ally]." | No code. | Task 7, 8, 9 | fixed | claude: fix. The offers are the table "Offers on the printed cards" above (all four sections of 40 and 41). The colour of the offered action is printed on the animal card (any / ally / enemy) and is read from the side of the Beastmaster card that acts. |
| R10 | p. 32: "Using some of the assists comes with a cost. If an assist condition contains a second arrow, before the player activates the action or reaction assist, they must first pay the cost, which is always either rotating or flipping the animal card." p. 33: "Player needs to pay the assist cost ... by rotating the animal card 40. The assist cost is indicated by the second arrow in the reaction assist row." Spec doubt 3. | `_play_flip` (vampire): A<->C, B<->D; `rotate`: A<->B, C<->D. | Task 7 | fixed | claude: fix. The cost is paid first, on the animal card (not on the Beastmaster card). Flip is the normal flip (A<->C, B<->D, `vampire-check.md` R1), not A<->B as spec doubt 3 guessed. Every animal section has both moves, and venom and webs do not stop a rotate or flip (`spider-check.md` R3): on the printed cards a cost can always be paid. Keep the "can it be paid" check generic anyway. |
| R11 | Two rows have an assist and a rotate but **no second arrow** between the action and the rotate: 40 D row 1 "[action assist] -> claws 3 enemy, rotate !" and 41 D row 3 "[action assist] -> teleport enemy, rotate !" (600 dpi). All other rotates and flips of assist rows have the second arrow. | No code. | Task 7, 9 | decided | user, 2026-12-28 (D1): not a print slip. The assist has no cost: the claws 3 (40 D) or the teleport enemy (41 D) is the filled action, a hero action of the Beastmaster card that the player may skip. The rotate is a second, mandatory action of the same assist row: it rotates the **animal card** (40 D -> 40 C, 41 D -> 41 C) whenever the assist is used, also when the filled action is skipped. The user: "the first is costly, somebody has to pay. The second is free. Paying for the claw is optional, but the card rotates anyway." Order (claude, ruled alone: the book does not fix it): the filled action first, then the animal card rotates. The animal card counts as assisted (R14). E37. |
| R12 | p. 32: "Using the assists is always optional, the same way using actions and reactions is. E.g. if a row contains 2 action/reaction placeholders, the player may fill one, both or none of them with assists." p. 3: "Performing an action as the HERO is optional." | `play_hero_row`: each action may be done or skipped. | Task 7 | fixed | claude: fix. A placeholder may stay empty (always a result). A filled placeholder is a hero action: the player may still skip it after the cost is paid (as after a fire cost, E25). E41. |
| R13 | p. 32: "If a player wants to fill 2 different placeholders coming from a single row with action/reaction assists, those assists must come from 2 different animal cards!" Box: "can turn [slot][slot] into [arrow][hit 1], but cannot into [arrow][delay 2], because both come from the same card." Also for the reaction row "[reaction slot] -> [action slot] [rotate]". | No code. | Task 7 | fixed | claude: fix. Covered by R14 (an animal card that has assisted is not offered again). |
| R14 | p. 33: "If they decide so, it must come from an animal card which hasn't yet assisted this turn." The example: 40 assists the reaction, then 41 the action, in the monster's turn (17 on top). | `Deck.paid` (fire cost) is the model. | Task 7, 8 | fixed | claude: fix. `Deck.assisted` holds card numbers; a turn is the whole activation of the top card until it goes to the bottom (also every reaction in it and an inspired card's nested activation). A rotated or flipped animal card still counts as used. With two animal cards at most two assists happen per turn. |
| R15 | p. 33: "As a result [reaction slot] -> [slot] [rotate] becomes [block] -> [slot] [rotate]" and "[block] -> [slot] [rotate] becomes [block] -> [arrow] [rotate] and player damages an enemy card (16) with [arrow]." | No code. | Task 7 | fixed | claude: fix. The filled action is an action of the Beastmaster card that holds the placeholder: hero rules (the player chooses), ranges counted from that card, "other" means that card, the arrow never takes that card. |
| R16 | p. 10 Block: "Hero - May activate any one [block] that is in range of the attack to negate received damage." p. 12 Dodge: "If an action would target a card with [dodge] icon in its active section, that reaction may be activated". p. 33: "Choosing [dodge] wouldn't help here, because [dodge] can only negate damage targeted at a card with [dodge] on it. Here the attack goes somewhere else." p. 7: "a Reaction can never be activated on the top card." | `hit_deck`, `move_deck`, `arrow_deck`, `_damage_with_block`, `_claws_damage`, `_area_damage` read `reactions.get('shield'/'dodge')`. | Task 8 | fixed | claude: fix. A `slot` reaction filled with a block works as a hero block of that card: it may negate the damage of an attack on any ally card when the Beastmaster card is in range (38 protects 37 in the example); optional (E23). Filled with a dodge: only when that card itself is the target of a hit, push or pull (E14). Then the cost is already paid, and the `slot` row is played (A: slot action, rotate; C: slot action). Never on the top card. No animal card with an offer: no reaction. |
| R17 | p. 6 Nested activations: "Whenever a card is activated, treat it as a top card ... the cards above the active one cannot be interacted with (they cannot be targeted and cannot use their reactions nor features, they are still taken into consideration when e.g. checking conditions of other cards)". The user's ruling for the Verdancy reaction (`verdancy-check.md` R14). p. 33: in the example card **41 is above** the reacting card 38 (deck `17C 41A 37A 38A ...`) and still assists. The book does not say whether the action in the hero reaction row may target cards above the reacting card. | Today a hero reaction row is only "rotate" (cards 1-36): no target, no question. | Task 8 | decided | user, 2026-12-28 (D3 a): like the Verdancy (`verdancy-check.md` R14, E30): the reacting Beastmaster card is treated as the top card for its reaction row, so the filled action cannot target the cards above it (in the example deck a delay from 38 cannot move 17); but the animal cards above it may still assist (the p. 33 example; the book calls the assists "conditions", and p. 6 says the cards above still count "when checking conditions"). E40. |
| R18 | p. 33, the whole example (see the step table above). | No code. | Task 8 | fixed | claude: fix. `test_example_p32_reaction_assist_then_action_assist_by_another_animal` follows the step table: end deck `41B 37A 38B 40B 16C 17C`. (The plan names it "p32"; the example is on p. 33.) |
| R19 | p. 32: the assist conditions "will be used to enhance effects triggered by the Beastmaster cards". | — | — | ok | The assists are the only conditions of the set: no other condition (no fire cost, no rage, no exhaustion) is printed on 37-41. Nothing else enhances a Beastmaster effect. |
| R20 | p. 31: "The Beastmaster doesn't introduce any new actions nor reactions. For the rules of the existing ones, please refer to basic actions and reactions; Dodge, Arrow and Maneuver sections of the Huntress; Teleport and Resurrect sections of the Pyromancer and Claws section of the Werewolf." | `hit_deck`, `adjust_deck` (delay, quicken), `maneuver_deck`, `arrow_deck`, `teleport_deck`, `revive_deck`, `claws_deck`, dodge and block call sites. | Task 9 | ok | Existing rulings apply: arrow = the bottom 3 cards, never the acting card (`huntress-check.md` R1); maneuver = ally only, life may not go up (R4-R6); teleport by colours, the top card may be swapped (E4); heal and resurrect white = any (E5); claws counted from the acting card (`werewolf-check.md`); hit white = any non-exhausted card in range, own cards too (`warrior-ogre-check.md` R19). No unequal sign is printed on 37-41, so the Double actions rule (p. 9) does not apply (two hits from a row and an assist are two separate actions). |
| R21 | Feature on 41 D: the trap (the brown diamond with jaws, as on the Huntress, help card "Kisah": an enemy card moved over it is damaged). | `trap` in `FEATURES` (huntress). | Task 9 | ok | The trap works while 41 is on D, like the huntress trap (the animal card itself is never damaged). |
| R22 | p. 3 and E12: a monster takes the first row that changes something; the results of the reactions count. | `play_card` counts reaction results. | Task 8 | ok | A monster hit that the player can only answer with an assisted block still counts as a change (the animal card and the Beastmaster card rotate). |
| R23 | Rows of 37-39: colours and the red "!". | No data. | Task 9 | fixed | claude: fix (Table C). Every hit on 37-39 is white (any). Quicken and delay are white (any) on 37 C, 38 A, 38 B, 38 D and black (enemy) on 39 D. Maneuver always ally. Teleport enemy on 37 A, 38 D, 39 A, 39 B, 39 D; ally on 37 A, 38 C, 39 B, 39 C. All rotates have the "!"; there is no flip on 37-39. |
| R24 | Book pictures vs printed cards: p. 32 (41 A) and p. 33 (41 A, 41 B, 40 B) and the text "Player can either fill it with [arrow] or [delay 2 enemy] coming from ... card 41". | — | Task 9 | fixed | claude: fix: the printed cards (the E19/E33 principle, user 2026-12-28). E35 (41 A: delay 2 -> delay 1, the row "delay 2 enemy, flip" -> "flip"), E36 (40 B in the p. 33 picture has an extra row "hit 1"). |
| R25 | p. 10 Block: "Hero - May activate any one [block] that is in range of the attack to negate received damage." The book does not say whether a hit of the Beastmaster on one of her own cards (a white hit, any: 37 B row 2 "hit 2 any" on 38 A) may be blocked with a reaction assist. | `hit_deck`: any hit on a hero card offers every hero block in range, also the `slot` block of a Beastmaster card (Task 8); the other hero sets could already block their own hit. | Task 9 | decided | provisional, claude, 2026-12-28: allowed, as for any hit on a hero card (the animal card pays and counts as assisted). Test `test_a_hero_hit_on_its_own_beastmaster_card_may_be_blocked_with_an_assist` (deck `37B38A40A16A` -> `37B38B40B16A`). E42 (open). |

## Table C: card data

Notation: `sA` action placeholder, `sR -> ...` the reaction placeholder and its row (reaction key `slot`), `AA(cost) ->
X` action assist, `RA(cost) -> block/dodge` reaction assist, cost `free`/`rot`/`flip`; `h2 Y` hit 2 any (white), `q2 Y`
/ `d2 E` quicken/delay any/enemy, `q1 A` quicken ally (brown), `cl2 E` claws, `arr` arrow, `man` maneuver,
`tp E/A/B` teleport enemy/ally/both, `heal Y`, `res Y`, `rot` rotate (always "!"), `flip` (always "!"). Rows are listed
from row 1, separated by `/`. `Code` is what `cards.py` has: nothing for 37-41 when the check was written, all rows since Task 9.

| Id | Section | Life, features | Reaction | Printed rows | Code | Status | Decision |
|---|---|---|---|---|---|---|---|
| C1 | 37 A | healthy | sR -> sA, rot | sA, sA, rot / tp E, sA / tp A, sA | written | fixed | claude: fix (write as printed). |
| C2 | 37 B | healthy | none | sA, sA, rot / h2 Y, sA / man, arr | written | fixed | claude: fix. |
| C3 | 37 C | wounded | sR -> sA | sA, h2 Y / q2 Y, sA / man, sA | written | fixed | claude: fix. |
| C4 | 37 D | exhausted | none | h2 Y, sA / sA, sA / man, man | written | fixed | claude: fix. |
| C5 | 38 A | healthy | sR -> sA, rot | sA, sA, rot / sA, h2 Y / d2 Y, sA | written | fixed | claude: fix (the book pictures p. 32-33 agree). |
| C6 | 38 B | healthy | none | sA, q2 Y / h2 Y, sA / man, rot | written | fixed | claude: fix. |
| C7 | 38 C | wounded | sR -> sA | sA, h1 Y / sA, sA / tp A | written | fixed | claude: fix. |
| C8 | 38 D | exhausted | none | q1 Y, d1 Y / sA, sA / tp E, sA | written | fixed | claude: fix. |
| C9 | 39 A | healthy | sR -> sA, rot | h2 Y, sA, rot / tp E, sA / sA, man | written | fixed | claude: fix. |
| C10 | 39 B | healthy | none | man, tp A, rot / tp E, sA / sA, sA | written | fixed | claude: fix. |
| C11 | 39 C | wounded | sR -> sA | sA, man / arr, sA / sA, tp A | written | fixed | claude: fix. |
| C12 | 39 D | exhausted | none | q2 E, sA, d2 E / sA, sA / tp E, sA | written | fixed | claude: fix. |
| C13 | 40 A | exhausted (paw 1) | RA(rot) -> block | AA(rot) -> cl2 E / AA(free) -> h1 Y / AA(free) -> q1 A / flip | written | fixed | claude: fix. The plain row "flip" is played only when 40 is on top (R7, D4 decided). |
| C14 | 40 B | exhausted (paw 0) | none | AA(free) -> q1 A / rot | written | fixed | claude: fix. The p. 33 picture has an extra first row "AA -> h1" (E36). |
| C15 | 40 C | exhausted (paw 2) | RA(flip) -> block | AA(flip) -> cl2 E / AA(free) -> h1 Y / AA(free) -> q1 A / rot | written | fixed | claude: fix. |
| C16 | 40 D | exhausted (paw 3) | RA(rot) -> block | AA(free) -> cl3 E, then rot of 40 / AA(rot) -> tp B / AA(free) -> h2 Y / tp A | written | fixed | user, 2026-12-28 (D1, E37): row 1 has no second arrow, so no cost; the claws 3 is the filled action (optional), then 40 rotates D -> C (mandatory, also when the claws is skipped). Teleport colours read at 600 dpi (row 2 black+brown = both, row 4 brown+brown = ally). |
| C17 | 41 A | exhausted (paw 1) | RA(rot) -> dodge | AA(rot) -> arr / AA(free) -> d1 E / flip | written | fixed | claude: fix: as printed. The book pictures (p. 32, p. 33) show "AA -> d2 E" and a last row "d2 E, flip" (E35). |
| C18 | 41 B | exhausted (paw 0) | none | AA(free) -> d1 E / rot | written | fixed | claude: fix (the p. 33 picture agrees). |
| C19 | 41 C | exhausted (paw 2) | RA(flip) -> dodge | AA(flip) -> arr / AA(flip) -> heal Y / AA(free) -> d1 E / rot | written | fixed | claude: fix. |
| C20 | 41 D | exhausted (paw 3), trap | RA(rot) -> dodge | AA(rot) -> arr / AA(flip) -> res Y / AA(free) -> tp E, then rot of 41 / d1 E | written | fixed | user, 2026-12-28 (D1, E37): row 3 has no second arrow, so no cost; the teleport enemy is the filled action (optional), then 41 rotates D -> C (mandatory, also when the teleport is skipped). 600 dpi: resurrect white (any; it may not take 40 or 41, D2), teleport black+black (enemy). |

Pictures in the book: 38 A (p. 32, p. 33) and 41 B (p. 33) agree with the printed cards; 41 A does not (E35), 40 B does
not (E36); the p. 32 picture of 40 A shows only rows 2-3 (the rest is hidden) and they agree.
