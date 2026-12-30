# Rules check: Tangled Hair (cards 51-54)

Status: checked and implemented; playable (2026-12-30). Task 2 of `docs/superpowers/plans/done/2026-12-30-assassin-tangled-hair.md`.
Same format as `verdancy-check.md`. The cards are in `cards.py` (`characters.LAST_CARD` is 54).

- `gamerules/Rulebook_-_2.5_-_EN.pdf`: The Tangled Hair pp. 39-40 (Additional setup step, Mandatory action row, Wall,
  Invulnerability, Additional information). Also Allies and Enemies p. 5, Damage pp. 5-6, Targeting p. 5, Resolving a
  MONSTER card p. 3, Block p. 10, Weight p. 11, Reactions p. 7, End of the game p. 4. The text layer has no icons: pp. 39-40
  were read as an image (PDF page 20 at 110 dpi). **pp. 45-48 hold no Tangled Hair reference** (p. 45 is the Ooze, pp.
  47-48 the character list, with one sentence about the set); see `assassin-check.md`.
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf`: PDF page 3 holds the help card **"The Entangled Hair"** (E48): life
  icons, Invulnerable, Wall ("This doesn't affect [teleport] actions"), Mandatory Row ("Activate this row no matter if it
  has a valid target"), Death. Page 4 holds the brown action card (Pull, Push, Reaction: Block, Heal, Feature: Heavy,
  Additional information: "Hourglasses and numbers inside health icons have no mechanical impact").
- `gamerules/2.5_-_a4.pdf`: PDF page 11 = sides A/B (51 at the right of the second row, 52-54 on the bottom row), PDF
  page 12 = sides C/D (the sheet is mirrored: 51 at the left of the second row, 54, 53, 52 on the bottom row). Read at 200
  dpi, every card again at 300 dpi; the icons of 51 (pull, push, rotate, flip) at 500 dpi.

Reading the cards. The Tangled Hair cards are brown. **Life** (help card): a red heart = healthy, a half-red heart =
wounded, a white heart = exhausted. Card 51 shows a **white heart on all four sections** (exhausted, with 3, 2, none or
1 hourglass inside, "no mechanical impact"); cards 52-54 show A and B healthy (red heart with a number), C exhausted
(white heart, number) and D wounded (half-red heart, number). The numbers are informational (p. 40). They are
consistent: a number is minus the number of self-regeneration steps from that section to a section with no
regeneration (52: A 3, B 2, D 1, C 0 as the chain A -> B -> D -> C of the blocks below). A diamond with a person =
Invulnerability, the brick wall = Wall, the weight = Heavy (the "Weight" of p. 11). The yellow circle with the black
shield is the block (a reaction; the yellow strip marks it). The red "!" on a rotate or flip, and the upside-down "i" on B
and D, mean mandatory. The tab with a red "!" and a number (upside down "i 1" on B and D) is the **mandatory action row**.
A tab with only a number is an ordinary row. The lower half (B, D) is printed upside down: the icons of a row are read
from right to left, the row next to the heart is row 1.

Notation of Table C: `blk -> rot` the block followed by a rotate, `blk -> flip` the block followed by a flip, `rot`/`flip`
mandatory, `pl inf A` pull ally with the infinity sign, `ps inf E` push enemy, `heal A` heal ally (brown), `death`, `H` the Heavy
feature, `W` Wall, `Inv` Invulnerability. `!1` = the mandatory row 1.

## Summary

| Table | ok | fixed | decided | doubt | rows |
|---|---|---|---|---|---|
| Rules (R) | 9 | 4 | 3 | 1 | 17 |
| Card data (C) | 0 | 16 | 0 | 0 | 16 |

New errata: E48 (typo, the help card), E49 (R12), E50 (R2). One doubt is open for the user (R6, the werewolf inspiring card 51); every other point was settled by the
book, the help card, or an earlier answer.

## Table R: rules

| Id | Rule (page, quote) | Engine | Test | Status | Decision |
|---|---|---|---|---|---|
| R1 | p. 39 Wall: "**Enemy** actions cannot move anything over a card with a Wall feature." Help card: "Enemy actions cannot move cards over a card with this feature. This doesn't affect [teleport] actions." Wall is on all four sections of card 51 and on no other card. | No feature `wall`. | Task 4 | fixed | claude: fix. A new feature `wall`. "Enemy" is the faction of the **actor**: the action of a card that is not an ally of the Wall card (heroes against Tangled Hair); the Tangled Hair's own pull and push, and the end-of-turn move of the top card, are not enemy actions. Done: feature `wall` in `FEATURES`, the check in `_move_over_traps` (the actor is the top card of the deck, as for the target of delay and pull); tests in `tests/rules/test_tangled_hair_actions.py`. |
| R2 | "Move anything **over** a card": each place a moved card passes is one step over a card (`_move_over_traps`, one card per step). The book does not say whether a move that would cross the Wall stops in front of it or is not made at all. | `adjust_deck` (delay and quicken: any card, up to X places), `move_deck` (push, pull: a must to the end place) both call `_move_over_traps(d, i, steps)`, which knows no actor. | Task 4 | fixed | claude: fix. The step onto the other side of a Wall is not made: a delay or quicken (up to X) goes as far as the card before the Wall, a move that cannot make its first step gives no result. A push or pull (the whole way is a must) that would cross a Wall gives no result: only enemies of the Wall card can do it (never in a real deck). The hook is in `_move_over_traps`; the actor is the top card of the deck being played (as for the target of delay and pull), no parameter is passed. E50. Done: the blocked step is not made; tests for delay, quicken and the real 51. |
| R3 | p. 39 / help card: Teleport "swap[s] places of 2 cards instead of moving them 1 space at a time, that's why you can use Teleport to swap places of 2 cards, even if they are on the different sides of the card with a Wall feature". | `teleport_deck` swaps two cards at once. | Task 4 | ok | No change: teleport never passes through `_move_over_traps`. A test with a Wall between the two cards pins it. |
| R4 | Map of the movement paths (as `assassin-check.md` R14): delay, quicken, push, pull (stepwise, through `_move_over_traps`), teleport (swap, exempt), the end-of-turn move of the top card (`back_shift`, not an action, never stopped by a Wall). The Wall card itself: Invulnerability (R6) keeps it from being targeted by an enemy action at all. | | Task 4 | decided | The Wall hook is in `_move_over_traps` only; `back_shift` is not an action. Skyfall and Wall together: the mover stops in front of the Wall (R2); Skyfall, if it applies, is decided on the steps before. |
| R5 | p. 39 Mandatory action row: "a row that must be activated no matter if there are no actions that would change the game state (have a valid target). A mandatory action row is always the last row and follows all the other rules of activating a card, this means that it might not be activated if there is an action row above that is activated. ... denoted by an exclamation mark." Help card: "Activate this row no matter if it has a valid target." Printed: 51 B, 52 B, 52 D, 53 C, 53 D, 54 B, 54 C carry the tab `!1` (a row of rotate or flip, and on 51 B also a heal). | `_play_top_card`: a monster plays every action of the first row that changes the deck and stops; a row that changes nothing is skipped (p. 3). E10: a rotate or flip of the card itself is a change (answered). | Task 4 | ok | No new mechanism is needed for the printed cards: every mandatory row ends with a rotate or flip, so it always has a result (E10); every mandatory row is the **only** row of its section, so no row above it can be taken first. The tab is written down in the data only as the row itself. A test pins that 53 C (a rotate only, exhausted) rotates to D, that 51 B does the flip when the heal has no target, and that a row without a target is still taken as the only row. |
| R6 | p. 40 Invulnerability: "cannot be targeted by any enemy action and cannot be damaged at all (not even by area effects like ... Ablaze). Allies can still target cards with Invulnerability." Card 51, all four sections. | `Deck.can_be_targeted` / `is_invulnerable`; used by hit, arrow, push, pull, delay, quicken, teleport, claws, fireball, ablaze, void, trap, damage_card. Not used by `revive_deck` (white heal and resurrect) and not by `inspire_deck`. | Task 4 | doubt | claude: fix. A white resurrect could turn card 51 back to A (a timer reset), and an inspire of an enemy card could play 51 as an enemy action. Both must skip a card that cannot be targeted. Backstab and Poison (`assassin-check.md` R3, R7) skip it as well. Done as far as the printed decks need: `revive_deck` skips 51 (an all-exhausted card, `is_animal`), Backstab and Poison skip it (Task 3), every enemy action skips it through `can_be_targeted`. **Open, needs a user decision:** an **inspire** of 51 by a werewolf (an enemy) is not stopped, and werewolf against Tangled Hair is one of the 36 real pairs: `28B51C52A29A` offers inspiring 51 C (Death, an instant loss) and 51 A, B, D move the timer. Stopping it (`inspire_deck` skips an enemy card that cannot be targeted) is the book's rule (p. 40) but it also changes the werewolf against the invulnerable vampire card 18 A, i.e. the play of cards 1-45, which needs approval and a separate re-recording of the baselines. |
| R7 | p. 40 Additional setup step: "After you shuffle all the cards, move the card 51 to the bottom of the deck. You may also adjust the difficulty, by giving yourself less time and putting card 51 in a different place. For ultimate challenge rotate card 51 to section B and put it at the bottom of the deck - you'll have one less loop to win the game." | A deck hash accepts any order and any section. `simulate.random_deck_hash` (used by `pairs.py`, `study.py`) shuffles all cards of the chosen sets. | Task 4 | fixed | claude: fix. The random start deck of a set that has card 51 puts 51 last on section A (a real game); a hash typed by a player stays free (the difficulty variants of the book). The engine does not check the position of 51. Done: `simulate.random_deck_hash` moves 51 to the bottom after the shuffle (test in `tests/test_simulate.py`). |
| R8 | pp. 39-40 and the printed 51: the loop timer. 51 A: row 1 "pull inf ally, rotate"; 51 B: `!1` "heal ally, flip" (B -> D); 51 D: row 1 "push inf enemy, pull inf ally, rotate" (D -> C); 51 C: row 1 Death. The hourglasses A 3, B 2, D 1, C none are "just for your convenience, otherwise they have no mechanical meaning" (p. 40). | `death_deck` (the Blood Demon, p. 29): the hero loses at once. | Task 4 | ok | Nothing to model but the four sections: the timer is the sequence of rotate and flip on 51 each time it is the top card. No counter in the game state. The loss is the existing Death action (R13). The 51 turn A -> B -> D -> C: three full loops after the start on A, two after the start on B (the "ultimate challenge"), as the book says. |
| R9 | pp. 3, 5, 9-10 Block (monster): "Must activate the furthest [block] that is in range of a [hit] that is targeting an ally card (including self) to negate received damage." After the arrow: the actions of the section (all of 52-54 and 51 B, D: a rotate or a flip). | `reaction_results(..., 'shield')`, `hit_deck`, `arrow_deck`, `_damage_with_block`: a monster block is a must; `play_reaction` plays the actions after the arrow (`play_action` knows `rotate` and `flip`). `_mark_reaction` marks only `rotate` events with the reaction. | Task 4 | fixed | claude: fix (small). A block that flips works already; the flip it does is not marked as the reaction of the block in the menu text (a flip event has no `reaction`). 11 sections have a block: 51 B and D (a bare block) and A, B, D of 52-54 (`blk -> rot` or `blk -> flip`). Done: `_mark_reaction` marks a flip as well as a rotate; a test pins it. |
| R10 | p. 11 Weight: "Cards with that icon cannot be moved by enemy cards (allies may still change its position)." Heavy on 52 A, 52 D, 53 A, 53 D, 54 B. | `heavy` in `FEATURES`; `move_deck` and `adjust_deck` skip a heavy enemy. | existing | ok | No change. The heavy sections change when the card is damaged or regenerates (the feature belongs to the section). |
| R11 | p. 5 and the help card: a monster card with 4 sections: 51 has no healthy or wounded section. | `Card.is_animal` is true for a card whose four sections are all exhausted (the Beastmaster, p. 31); `validate_card` skips the "face A healthy" and "all three lives" checks for it; `revive_deck` skips an animal card. | Task 4 | decided | claude: fix. Card 51 would pass as an "animal card" only by accident. A separate way is needed to say "the whole card is exhausted and out of play" (a card that is never damaged, healed or resurrected, because it is invulnerable): the data model must allow an all-exhausted monster card that is not an animal card, without the animal-card rules of the Beastmaster (`assist`, `slot`). `is_animal` stays as it is. Decided: no code change. `is_animal` (all four sections exhausted) is true for 51 and gives exactly what is needed (no heal, no resurrect, the validation of a card with no healthy face is relaxed); the card has no assist or slot, so none of the Beastmaster rules apply to it. `is_animal` stays as it is. |
| R12 | p. 4 End of the game: "You win when all the MONSTER cards are exhausted." Card 51 has white hearts (exhausted) on all four sections and cannot be damaged. | `get_status` adds the life score of every card; `game.outcome_of`. | Task 4 | decided | claude: 51 counts as exhausted in every section, so the hero wins when 52, 53 and 54 are exhausted. If 51 counted as alive, no hero could win. E49. |
| R13 | p. 40 Death on 51 C (help card: "You immediately lose the game. Don't continue with the other steps of the round."). The icon is the skull of the Blood Demon p. 29. | `death_deck`; the action `death` with target `all`. | Task 4 | ok | No change: `death()` as the Blood Demon. |
| R14 | p. 3 and 51 A, D: the monster plays every action of its first row that has a result; pull and push as of the Ogre (pp. 8-9): "Pull: Move the furthest card in range X behind the active card", "Push: Move the closest enemy card in range X to the bottom of the deck". Both with the infinity sign; the pull is ally (brown), the push enemy (black). | `move_deck`: for a monster the first match only (`break`), enemy pulls skip an exhausted card, a heavy card may be moved by an ally. | existing | ok | 51 A pulls the furthest Tangled Hair card behind 51 (it keeps the cards together). 51 D pushes the closest hero card to the bottom, then pulls. Both are the monster's own actions (Wall does not apply, R1). |
| R15 | pp. 5-6 Damage: "find a section with a lower life level"; heroes: "You cannot deal damage to cards that are already [exhausted]." 52-54: A and B healthy, D wounded, C exhausted. | `damage_card`: A or B -> D (wounded), D -> C. | existing | ok | Damage with no block: a healthy card goes to D. With the block (a must for a monster, R9) the damage is negated and the card rotates (A -> B) or flips (B -> D), D rotates to C. No change in the engine. |
| R16 | The healing of the monster: 51 B heal ally "Return closest [wounded] ally card to its starting position" (help card). The regeneration of 52-54 is only the mandatory rows (B -> A by rotate, D -> B by flip on 52; C -> D on 53 and 54 by rotate, D -> B on 53 by flip, B -> A on 54 by rotate). | `revive_deck(t='ally')`: the first wounded ally when the top card is a monster. | existing | ok | No change. |
| R17 | p. 3 and p. 20: a monster section with no row (52 C, 53 B, 54 D, 51 A has a row) stays as it is. | `_play_top_card`: "a monster whose card has no row stays as it is". | existing | ok | No change. |

## Table C: card data (printed cards v2.5; cards 51-54 are in `cards.py`)

All cards are monsters. 51: **all four sections exhausted** (R11, R12), Inv and W on all four sections. 52-54: A, B healthy, C exhausted, D wounded.
Heavy sections: 52 A, 52 D, 53 A, 53 D, 54 B. The number in the health icon is informational and not written in the data.

| Id | Section | Life, features | Reaction | Printed rows | Code | Status | Decision |
|---|---|---|---|---|---|---|---|
| C1 | 51 A | exhausted, Inv, W | none | row 1: pl inf A, rot | done | fixed | claude: write as printed. Hourglasses: 3. |
| C2 | 51 B | exhausted, Inv, W | blk (no row after it) | `!1`: heal A, flip | done | fixed | claude: write as printed. Hourglasses: 2. |
| C3 | 51 C | exhausted, Inv, W | none | row 1: death | done | fixed | claude: write as printed. No hourglass. |
| C4 | 51 D | exhausted, Inv, W | blk (no row after it) | row 1: ps inf E, pl inf A, rot | done | fixed | claude: write as printed. Hourglasses: 1. |
| C5 | 52 A | healthy, H | blk -> rot | none | done | fixed | claude: write as printed. Number 3. |
| C6 | 52 B | healthy | blk -> flip | `!1`: rot | done | fixed | claude: write as printed. Number 2. |
| C7 | 52 C | exhausted | none | none | done | fixed | claude: write as printed. Number 0. |
| C8 | 52 D | wounded, H | blk -> rot | `!1`: flip | done | fixed | claude: write as printed. Number 1. |
| C9 | 53 A | healthy, H | blk -> rot | none | done | fixed | claude: write as printed. Number 1. |
| C10 | 53 B | healthy | blk -> flip | none | done | fixed | claude: write as printed. Number 0. |
| C11 | 53 C | exhausted | none | `!1`: rot | done | fixed | claude: write as printed. Number -2. |
| C12 | 53 D | wounded, H | blk -> rot | `!1`: flip | done | fixed | claude: write as printed. Number -1. |
| C13 | 54 A | healthy | blk -> rot | none | done | fixed | claude: write as printed. Number 2. |
| C14 | 54 B | healthy, H | blk -> flip | `!1`: rot | done | fixed | claude: write as printed. Number 1. |
| C15 | 54 C | exhausted | none | `!1`: rot | done | fixed | claude: write as printed. Number -1. |
| C16 | 54 D | wounded | blk -> rot | none | done | fixed | claude: write as printed. Number 0. |

The block rotates or flips by the chain A -> B (rotate), B -> D (flip), D -> C (rotate) on 52-54, so a card that blocks three
times is exhausted; the damage with no block takes a healthy card to D at once (R15). 51 B and D have a block with no
row after the arrow: the block is a bare negation (the engine's `shield=[]`).
