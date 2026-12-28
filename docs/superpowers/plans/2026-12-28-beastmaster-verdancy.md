# Beastmaster and Sentient Verdancy (cards 37-45) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Keep this file up to date while you run it, not at the end.** Mark each step `- [x]` right after it is done and add a short italic note `*(Done. Note: ...)*` (a ruling, a correction, a finding, the commit). When the plan is done: `git mv` it to `docs/superpowers/plans/done/` and commit (`docs: mark <plan> done and move it to done`).

**Goal:** Make the monster set Sentient Verdancy (cards 42-45) and the hero set Beastmaster (37-39 and her animal cards 40-41) playable and correct against the official rules v2.5, the Verdancy first, and collect every mistake of the official material in `docs/rules/rulebook-errata.md`.

**Architecture:** The method of the finished characters: a rules table from the book first (`docs/rules/<set>-check.md`), then failing tests derived by hand from the book, then the engine/data fix, then `characters.IMPLEMENTED`. Two new engine seams, each its own task before the cards that need them: a hook in `damage_card` (on-damage reaction, Claws I/II) and the assists (placeholders filled from the animal cards, state `Deck.assisted`, as `Deck.paid` does for the fire cost).

**Tech Stack:** Python 3.14 in `.venv` (`.venv/Scripts/python`), pytest, ruff, Git Bash on Windows, `pdftotext`/`pdftoppm` (poppler). No new dependency.

**Spec:** `docs/superpowers/specs/2026-12-28-beastmaster-verdancy-design.md` (approved by the user, 2026-12-28; read its "Known doubts" section). Sources: `gamerules/Rulebook_-_2.5_-_EN.pdf` (Beastmaster pp. 31-32 of the book, Verdancy pp. 33-36; the text layer has no icons: read page images), `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf` (image only), `gamerules/2.5_-_a4.pdf` (printed cards: PDF page 9 = sides A/B of cards 37-45, page 10 = sides C/D, 3x3 faces; page 10 is rotated: card 39 is top left). Decided rules: `docs/rules/inspire-and-factions.md`, `rulebook-errata.md`. Engine guide: `docs/extending-the-engine.md`.

## Working mode (the user's instruction of 2026-12-28, same as the remaining-characters plan)

1. **The code is wrong until the book says it is right.** Data and engine for cards 37-45 are new: every difference to the v2.5 book or the printed card is a mistake of the code. Fix it; no question needed.
2. **Claude does the check alone**, in the format of `vampire-check.md`/`demon-check.md` (Table R rules, Table C card data), with the book page and a short quote per row. Read the printed cards at 200 dpi, crop each section and re-read at 400 dpi when an icon is small. Status per row: `ok`, `fix` (book and card agree, the code differs; Decision column `claude: fix`), `doubt`.
3. **Ask only for a `doubt`** (book unclear or silent, book and card disagree, two readings play differently): one doubt at a time, plain words, an example deck hash, page and quote, what the code does, the options. An unanswered doubt gets a provisional ruling and an errata entry.
4. **Every mistake of the official material goes into `docs/rules/rulebook-errata.md`** (next free id; categories typo / inconsistency / unclear / missing / layout / card / version) in the same commit as the check table that found it.
5. **A fix that changes the play of cards 1-36 is a rule change**: a doubt (ask first) and a separate re-record commit.
6. After each set is closed, one short message to the user: the rulings Claude made alone and the doubts still open.

## Global Constraints

- Never push. Never commit `gamerules/` or `.superpowers/`. Never edit or delete `tests/20*.txt`. Explicit `git add <paths>`, never `git add -A`.
- The engine is deterministic: menu numbers follow generation order; never reintroduce `set()` ordering.
- Baselines (`tests/baseline/*.json`) and golden transcripts (`tests/golden/*`) change only in a commit of their own ("re-record"), after a fix commit, and only when a decision made the change.
- Cards 1-36 keep working: `compare.py --check` and `--replay` exit 0 after every task.
- Rules table language: plain, short sentences (the user is not a native English speaker). Tests are derived by hand from the book, never copied from the engine output.
- `deck.validate_hash` refuses a card of a character that is not in `characters.IMPLEMENTED` with a readable message; no action may raise `NotImplementedError` in the middle of a game.
- Mixed decks are stress tests only; balance and rule questions use a full hero set against a full monster set (memory: real-deck-composition). The real pair of this plan is `37A38A39A40A41A42A43A44A45A` (any order).
- Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Fast gate before every commit: `.venv/Scripts/python -m pytest -q`, `.venv/Scripts/python -m ruff check .`, `compare.py --check`, `compare.py --replay`, and `PYTHONIOENCODING=utf-8 .venv/Scripts/python simulate.py --seed 2026 --decks 20 --policy random --verify`, all exit 0. Slow tier before closing a set: `.venv/Scripts/python -m pytest -m slow -q`.

## Review Focus

1. **On-damage reaction edge cases** (Task 2): an exhausted or invulnerable card never reacts; a block that negates the damage means no reaction (provisional ruling, spec doubt 1); a reaction row that damages a card with the same reaction ends (no loop); the damage afterwards hits the same card *number* even if the row moved it; the choice of sections (E3) still gives one result per section.
2. **Assists with too few or no animal cards** (Task 7): one animal card for two placeholders fills only one; an animal card that already assisted this turn (also in an inspired nested activation) is not offered again; a cost that cannot be paid (an assist with a rotate cost needs a card that can rotate) is not offered; filling no placeholder is always a result.
3. **Animal cards in every list of targets** (Task 6): they start and stay exhausted, are never hit, healed or resurrected (a maneuver may rotate one, user D2), may sit on top of the deck (they may play their plain row or none, never an assist row, user D4; the card then goes to the bottom) and a fresh deck `37A38A39A40A41A` is not a loss.
4. **Claws I/II** (Task 3): positions are counted from the acting card; an inspired card counts from itself; own-faction cards at odd positions are skipped; a deck shorter than the position does not crash; venom still stops it.
5. **Menu size and speed** (Task 10): the real pair is played to the end by all four policies and the beam search; assist branching must not make a single menu take seconds (measure; cap only after measuring).

---

## File Structure

- Create: `docs/rules/verdancy-check.md`, `docs/rules/beastmaster-check.md`; `tests/rules/test_verdancy_actions.py`, `tests/rules/test_beastmaster_actions.py`; `docs/study/<date>-beastmaster-verdancy.md`.
- Modify: `handybrawl.py` (`damage_card`, `claws_deck`, `make_copy`, `_tail`, `inspire_deck`, the reaction call sites, handlers), `cardmodel.py` (`REACTIONS`, `ACTION_SPECS`, constructors, `validate_card`), `deck.py` (`reacting`, `assisted`), `cards.py` (cards 37-45), `characters.py` (`IMPLEMENTED`, message for a gap in the numbers), `registry.py` only if a gate is needed, `display.py`/`play_a_game.py` (menu texts, legend, intro), `game.py` or wherever the top card goes to the bottom (clears `assisted`), `README.md`, `docs/extending-the-engine.md`.
- Append to: `docs/rules/rulebook-errata.md` after every check.

## The check task (the same for each set; Tasks 1 and 5)

- [ ] Read the rulebook section of the set, the help card, and the pages its actions point to. Render the pages to images; the text layer has no icons.
- [ ] Render the printed cards (`pdftoppm -r 200`, crop, re-read at 400 dpi) and write Table C: every section A-D of every card: life, features, reactions with their icons, each row, range/number, target colour (white any, teal ally, black enemy), mandatory `!`, lower sections upside down.
- [ ] Write Table R: each rule and action with page, quote, what the code does (or "no code yet"), a trial deck hash if the engine can run it, status.
- [ ] Add the errata found and write the doubt list. Commit `docs: rules check of <set>`.
- [ ] Ask the doubts, one at a time; record each answer in the Decision column (and the errata `Answer` column if the book was the problem). Commit `docs: decisions for the rules check of <set>`.

## The fix and close tasks (the same for each set)

Each fix group (one action, reaction, feature or data group): failing test first from a hand-built deck (`tests/rules/helpers.py`), see it fail for the right reason, fix, pass, gates, set the Table row `fixed`, commit. The close task: the set joins `characters.IMPLEMENTED`; test `test_<set>_cards_are_playable`; smoke test of 20 seeded random decks played to the end (no crash, outcome in win/loss/stuck) against an implemented opposite set; one golden transcript (`tests/golden/record_golden.py`, new case, all other goldens unchanged); legend of `play_a_game.py` for the new icons; README; commit `feat: the <set> is playable`.

---

## Part V: Sentient Verdancy (cards 42-45, monster)

### Task 1: Check, Verdancy

Run "the check task" (book pp. 33-36). Rows that must be covered: the health of every section (A healthy, B/C/D?; the choice of sections, E3), the on-damage reaction icon and its row (pp. 35-36, the example with the Huntress: reaction first, then the damage; spec doubt 1: block against the damage, what the row may change), Claws I/II (spec doubt 2: only cards below the acting card), the strips and icons that the first look could not name (the bell/triangle strip on sections C and D and in the A rows, the flag on 43 C, the green arrow on 45 A/B), `inspire` "other closest ally" (`inspire-and-factions.md`: amount `closest`?), `heal`, `quicken`, `resurrect` colours, `push/pull` colours, the rows that start with a condition, the order of rows a monster takes (first row that changes something). Compare each row of `cards.py` (none yet: the data is new, Table C is the data to write in Task 4).

- [x] Steps of "the check task". Commits `docs: rules check of the verdancy` and `docs: decisions for the rules check of the verdancy`. *(Done. Commits 85f5ade and d2ea0ea. Note: Verdancy is book pp. 34-35. Claws I/II direction settled by help card + E29 (not a doubt). Doubts answered by the user: R14 reacting card = top card (cards above untouchable); R15 block/dodge first, waiting damage hits same card number one level below its life now, no second reaction; R16 targets fixed at the start; C1 printed card wins. Ruling made alone: R13, a reaction row on the hero's turn is played by monster rules.)*

### Task 2: The on-damage reaction

**Files:**
- Modify: `cardmodel.py` (`REACTIONS` gets `'damage'`; `sec(..., damage=[...])` then works), `deck.py` (`Deck.reacting: tuple[int, ...]`), `handybrawl.py` (`damage_card`, `make_copy`), `display.py` (menu text), `docs/extending-the-engine.md`
- Test: `tests/rules/test_verdancy_actions.py` (new)

**Interfaces:**
- Produces: `damage_card(d: Deck, i: int) -> list[Deck]` keeps its signature. If the section of card `i` has a `damage` reaction (and card `i` number is not in `d.reacting`), the reaction row is played first (`play_reaction(d, row, actor=i, kind='damage')`, card `i` in `d.reacting` while it runs), then the damage is resolved on the card with the same *number* at its place after the row (`[]` if that card has become exhausted or is gone), through the existing section choice. Cards without the reaction behave exactly as today. `Deck.reacting` is copied by `make_copy`, cleared in the result decks, not part of the hash or `==`.
- Consumes: the rulings of Task 1 (block before reaction; what the pending damage hits).

- [x] **Step 1: Failing tests** by hand from the example of p. 36 (rebuild its structure with the huntress/warrior and Verdancy cards, using made-up test cards from `monkeypatch` where card data is not final): `test_the_reaction_row_is_played_before_the_damage`; `test_the_damage_is_still_resolved_after_the_row`; `test_the_damage_hits_the_same_card_after_the_row_moved_it`; `test_a_card_that_the_row_exhausts_takes_no_damage`; `test_a_reaction_row_that_damages_its_own_card_does_not_loop`; `test_a_block_that_negates_the_damage_runs_no_reaction` (per Task 1 ruling); `test_exhausted_and_invulnerable_cards_do_not_react`; `test_two_wounded_sections_still_give_two_results_after_the_row`; `test_cards_1_to_36_make_the_same_decks_as_before` (`compare.py --check` plus 30 seeded decks against `tests/engine_order_reference.json` as in `test_damage_choice.py`). *(Done. Note: the example is p. 35 (`13A 45D 44A 11C 43C`); made-up cards 42-45 via monkeypatch; extra tests for R12, R13, R14, R16 and the menu text.)*
- [x] **Step 2: Run, expect FAIL** (`'damage'` is not a reaction). *(Done. Note: 10 failed, 6 passed (guards that already hold).)*
- [x] **Step 3: Implement** as in Interfaces; one line of menu text for an event with `reaction='damage'` in the style of `fire` (`display.py`). *(Done. Note: the row is played on `_tail(d, i)` (nested activation, R13/R14) by `play_reaction(..., skip_empty=True)`; every row event is marked `damage`; menu text in `display.describe_card`. Block/dodge first needed no call-site change: a block is its own result and never calls `damage_card`; `_claws_damage` asks the monster block before the damage. Exhausted by the row: the deck after the row is the result.)*
- [x] **Step 4: Run the new tests, the fast gate.** Baselines and goldens unchanged. *(Done. Note: 596 passed; ruff, check, replay, simulate --verify exit 0; baselines and goldens unchanged.)*
- [x] **Step 5: Commit** `feat: the on-damage reaction`. *(Done.)*

### Task 3: Claws I and II

**Files:** `cardmodel.py` (`ACTION_SPECS['claws']` amounts gain `parity`; `amount_kind` returns `'parity'` for `'odd'` and `'even'`; constructors `claws_odd()` and `claws_even()` = `Action('claws', 'odd'|'even', ENEMY)`), `handybrawl.py` (`claws_deck`), tests in `tests/rules/test_verdancy_actions.py`.

**Interfaces:** `claws_deck(d, r, t, actor)` accepts `r` in `('odd', 'even')`: the targets are the enemy cards `k` with `(k - actor) % 2 == 1` (odd) or `== 0` and `k > actor` (even), counted from the acting card, never above it, the whole deck below; the rest as numeric claws (most distant first, `_claws_damage`, blocks, invulnerable skipped).

- [x] **Step 1: Failing tests** from the p. 34 example: `test_claws_i_damages_only_enemy_cards_at_odd_places_from_the_acting_card` (the example: 3 places, only card "3" is damaged because "1" is an ally); `test_claws_ii_damages_even_places`; `test_claws_odd_counts_from_an_inspired_card_not_from_the_top`; `test_claws_odd_skips_own_faction_and_invulnerable_cards`; `test_claws_odd_on_a_two_card_deck_does_nothing_and_does_not_crash`; `test_venom_stops_claws_i`. *(Done. Note: the seven tests are in the Claws I and II section of `tests/rules/test_verdancy_actions.py`, plus a card-data test and a menu-text test; the formula of the brief agrees with R8/E29.)*
- [x] **Steps 2-5:** run (FAIL), implement, run, fast gate, commit `feat: claws with Roman numerals (odd and even places)`. *(Done. Note: amounts `'odd'`/`'even'` are the constants `ODD`/`EVEN`; `display.action_text` writes `claws I (odd places) enemy` / `claws II (even places) enemy`. The legends (`play_a_game.py`) get a Verdancy line with the cards in a later task.)*

### Task 4: Verdancy data, close

- [x] Write cards 42-45 into `cards.py` from Table C (character name `verdancy`, side monster), with a test `test_the_verdancy_cards_match_the_printed_cards` that holds the printed table hand-read from the images. The numbers 37-41 are not in `CARDS` yet: `characters.unimplemented_reason(n)` says "Card {n} is not implemented yet." for a number below `LAST_CARD` that has no data (update the tests that used card 37 as the refused card: `tests/test_characters.py`, `tests/test_deck.py`, `tests/test_simulate.py`, and the range message of `validate_hash`). Remaining fix groups from the check table (actions the Verdancy uses with new colours, `inspire` of the closest ally). Close task: `verdancy` in `IMPLEMENTED`; smoke `--characters warrior,verdancy`, `huntress,verdancy`, `pyromancer,verdancy`, `werewolf,verdancy` (20 decks x 4 policies); golden case `verdancy`; legend (`damage` reaction, claws I/II); README; slow tier. Commit `feat: the verdancy is playable`; then the one short message to the user. *(Done. Commits `feat: verdancy card data` (cafa483) and `feat: the verdancy is playable`. Note: no Table R row of Task 4 needed code (all `ok`: hit/heal/resurrect/pull/inspire of an ally already worked for a monster; the `closest` amount of inspire stays a stand-in that plays the same, R9). One engine gap found by the golden: `display.card_colours` had no colour for the Verdancy (KeyError in the deck line), fixed with a test. The R rows fixed in Tasks 2-3 are marked `fixed` now. The intro text of `play_a_game.py` still says 1-36 (Task 10, one golden re-record); validate_hash itself was not changed, the range message names 45 because LAST_CARD is 45. Smoke 4 hero sets x 4 policies x 20 decks: no crash; stuck only under `active` (5 decks).)*

---

## Part B: Beastmaster (cards 37-41, hero)

### Task 5: Check, Beastmaster

Run "the check task" (book pp. 31-32). Rows that must be covered: one character `beastmaster` for cards 37-41 (the 3 + 2 icons, same border, allies; E1 is only the text layer); the animal cards (start and stay exhausted, four paw sections, the 0-3 number has no effect, never a target of actions that ignore exhausted cards); 6 life of the Beastmaster and the loss rule; the placeholders in rows and in reactions (what exactly each icon can become: read every assist of cards 40 and 41 on all four sections); the assist cost (arrow + rotate or flip of the animal card; spec doubt 3: what a flip does, `assisted` by card number); "two placeholders of one row need two different animal cards" and "an animal card that already assisted this turn" (turn = the whole activation of the top card, p. 32 example: reaction assist by 40, then action assist by 41); "assist conditions never activate when the animal card is on top"; optional use; the p. 32 example step by step as a test deck; the conditions that enhance Beastmaster effects; dodge/arrow/maneuver/teleport/resurrect/claws rules the set points to (Huntress, Pyromancer, Werewolf sections); every row of 37-39 (colours, `!`).

- [x] Steps of "the check task". Commits `docs: rules check of the beastmaster` and `docs: decisions for the rules check of the beastmaster`. The table fixes the data shape of the assists; the names below are the plan's choice and change in one place if the print forces another shape (note it). *(Done. Commits 69683a4 and e1168f2. Note: the example is on book p. 33, not p. 32. Shape changes forced by the print, see "The data shape of the assists" in `docs/rules/beastmaster-check.md`: the reaction placeholder is a reaction KIND `slot` in `REACTIONS` (not an action); `assist_reaction(cost, kind)` carries `shield`/`dodge`; flip is A<->C, B<->D; 40 D row 1 and 41 D row 3 need a mandatory rotate of the animal card after the filled action (a `then` rotate), also when the filled action is skipped. Answers of the user: D1 as above; D2 maneuver may change an animal card, resurrect may not (`revive_deck` skips 40 and 41); D3 an action of a hero reaction row cannot reach cards above the reacting card, animal cards above may still assist; D4 an animal card on top may play its plain row (or no row), its assist rows are never played, so the Task 6 test below changed. Rulings made alone: the printed card wins over the book picture (E35, E36), cost may be paid and the filled action then skipped (E41), the filled action is the Beastmaster's own action, the assist block protects any ally in range and the assist dodge only the card itself, at most two assists per turn, order = filled action first, then the animal rotates.)*

### Task 6: Animal cards and the character

**Files:** `cardmodel.py` (`validate_card`), `characters.py`, tests (the real data of cards 37-41 is written in Task 9; until then the tests of this task build small test cards with `cardmodel.card`/`sec` and `monkeypatch` them into `cards.CARDS`) `tests/test_characters.py`, `tests/rules/test_beastmaster_actions.py` (new).

**Interfaces:** `validate_card` accepts a card whose four sections are all `EXHAUSTED` (an animal card: face A need not be healthy, not every life must appear); every other rule of the card check stays. `characters.CHARACTERS['beastmaster'] == (37, 38, 39, 40, 41)` (the animal cards carry the name `beastmaster`). The engine already treats both icons as allies (`deck.faction_of` is by side); no faction change.

- [x] **Step 1: Failing tests:** `test_an_animal_card_with_four_exhausted_sections_is_a_valid_card`; `test_a_normal_card_without_a_healthy_face_a_is_still_refused`; `test_an_animal_card_is_never_damaged` (`damage_card` is `[]`); `test_heal_resurrect_and_teleport_do_not_change_an_animal_card_but_maneuver_may` (user D2: maneuver may rotate an animal card, resurrect/`revive_deck` may not); `test_a_deck_with_the_animal_cards_is_not_a_loss_at_the_start` (hero score positive when the three Beastmaster cards are healthy; loss when they are exhausted, whatever the animals show); `test_an_animal_card_on_top_may_play_its_plain_row_or_none_and_never_an_assist_row` (user D4; replaces the "does nothing" test; the card goes to the bottom after its turn); `test_monster_hit_skips_animal_cards` (p. 33 step: "it ignores the first hero card because it's an exhausted animal card"). *(Done. Note: 9 tests in `tests/rules/test_beastmaster_actions.py`; 6 already passed before any code because the engine already did the right thing (characterisation tests). The "never an assist row" half of the animal-on-top test waits for Task 7. `Card.is_animal` added in `cardmodel.py`; `characters.build_characters(cards)` so `CHARACTERS['beastmaster']` is tested with made-up cards until Task 9.)*
- [x] **Steps 2-5:** run (FAIL), implement, run, fast gate, commit `feat: animal cards are valid cards and never a target`. *(Done. Commit 62f2f6f. Note: `revive_deck` skips animal cards (resurrect and heal); a maneuver may rotate one; teleport is left alone (swap only). Task 9 must update `test_the_registry_lists_the_known_characters_in_card_order` and the `unimplemented_reason` tests.)*

### Task 7: Assists in rows (action assists)

**Files:** `cardmodel.py` (`ACTION_SPECS`, constructors), `deck.py` (`Deck.assisted`), `handybrawl.py` (`make_copy`, `_tail`, `inspire_deck`, `play_hero_row`, new handlers, the place where the top card goes to the bottom), tests in `tests/rules/test_beastmaster_actions.py`.

**Interfaces:**
- `cardmodel`: placeholders `slot_action()` = `Action('slot action')` and `slot_reaction()` = `Action('slot reaction')` (written in rows and in reaction rows of Beastmaster sections); offers on animal sections as rows starting with `assist_action(cost, *then)` / `assist_reaction(cost, *then)` = `Action('assist action'|'assist reaction', cost, None, then)` with `cost` in `'free'`, `'rotate'`, `'flip'`. All four are `nested` specs (no target); `amount_kind` returns `'cost'` for those three words. An `assist` row is never played as the row of a top card (as the swarm row: `_play_top_card` filters it).
- `Deck.assisted: tuple[int, ...]`: card numbers of the animal cards that have assisted in this turn; copied by `make_copy`; shared with an inspired tail and copied back by `inspire_deck` (as `dead`); cleared where the top card goes to the bottom; not part of the hash or `==`.
- `assist_offers(d: Deck, actor: int, kind: str) -> list[tuple[int, Action]]`: for every other ally card `j` (cards above an inspired tail do not exist) whose number is not in `d.assisted`, every `assist <kind>` row of its active section whose cost can be paid. `slot_action_deck(d, a, actor) -> list[Deck]`: one deck per offer: the cost paid by the animal card (`rotate_card`/`flip_card`, event marked `assist`), its number added to `assisted`, then the offered actions played with `play_hero_row(..., actor)`; `[]` if there is no offer (the slot stays empty; `play_hero_row` makes a slot optional, so filling none is a result).

- [x] **Step 1: Failing tests** by hand from pp. 31-32 (rebuild the example decks): `test_a_slot_can_be_filled_by_an_action_assist_and_the_animal_pays_its_cost`; `test_a_free_assist_does_not_rotate_the_animal_card`; `test_two_slots_of_one_row_need_two_different_animal_cards`; `test_one_animal_card_cannot_assist_twice_in_a_turn`; `test_filling_no_slot_is_always_a_result`; `test_an_assist_row_is_never_played_as_the_row_of_a_top_card`; `test_a_flip_cost_flips_the_animal_card_and_it_still_counts_as_used` (spec doubt 3, as ruled in Task 5); `test_assisted_survives_an_inspire_and_is_cleared_when_the_card_goes_to_the_bottom`; `test_cards_1_to_36_are_unchanged`. *(Done. Note: 22 tests in `tests/rules/test_beastmaster_actions.py` (the nine named plus extras), RED in two steps, mutation-checked.)*
- [x] **Steps 2-5:** run (FAIL), implement, run, fast gate, commit `feat: action assists of the beastmaster`. *(Done. Commit 50277f1. Note: shape per the check file: `assist_action(cost, action, then=None)` (`then='rotate'` = the D1 rotate of the animal card after the filled action), no `slot_reaction()` (Task 8: reaction kind `slot`); helpers `assist_offers`, `slot_action_deck`, `_pay_assist`, `_unique_with_assists`; `assisted` cleared in `game.play` after `back_shift`. Parked for Task 8: dedup by hash only in a tail (use `_unique_with_assists` in `_play_top_card`/`play_card` when `d.above`), `_damage_row_decks` must copy `assisted` back, animal cards above a reacting card may assist, `end_turn` helper idea.)*

### Task 8: Reaction assists

**Files:** `handybrawl.py` (the call sites `hit_deck` blocks and dodges, `arrow_deck`, `_damage_with_block`, `_claws_damage`, `_area_damage`, the huntress/other reaction reads at lines using `reactions.get('shield'|'dodge')`), tests.

**Interfaces:** `reaction_results(d: Deck, i: int, kind: str) -> list[Deck]`: the decks that card `i` can offer as its reaction `kind` (`'shield'`, `'dodge'`, `'fire'`): its own printed reaction through `play_reaction`, plus, for a Beastmaster section with a `slot reaction`, one deck per `assist_offers(d, i, 'reaction')` that provides that `kind`, with the cost paid and the section's own rotate after (p. 32 steps 3-5: "rotate the card 38"). `[]` if the card has none.

- [x] **Step 1: A refactor with no change of play first:** replace the repeated `reactions = d.section(i).reactions.get(kind) ... play_reaction(...)` pattern at every call site by `reaction_results`; run the fast gate: baselines, goldens, `compare.py` identical. Commit `refactor: one function offers the reactions of a card`. *(Done. Commit 6e9998a. Note: one display-only change: a block without an arrow gives the deck itself, unmarked (the old code mutated the shared deck's events).)*
- [x] **Step 2: Failing tests** from the p. 32 example (all five steps as one test deck, `test_example_p32_reaction_assist_then_action_assist_by_another_animal`): `test_a_block_assist_negates_the_damage_and_the_animal_pays`; `test_a_reaction_assist_cannot_come_from_the_same_animal_as_an_earlier_assist_of_the_turn`; `test_the_assist_block_does_not_protect_another_card` (a block only negates damage to a card with a block, p. 32); `test_no_animal_card_no_reaction`; `test_monster_block_rules_are_unchanged`. *(Done. Note: the example is on p. 33; test `test_example_p33_reaction_assist_then_action_assist_by_another_animal`, end deck `41B37A38B40B16C17C`; 33 tests in `tests/rules/test_beastmaster_actions.py`.)*
- [x] **Steps 3-5:** run (FAIL), implement, fast gate, commit `feat: reaction assists of the beastmaster`. *(Done. Commit c9dce42. Note: shape per the check file: reaction kind `slot` in `REACTIONS`, `assist=[assist_reaction(cost, 'shield'|'dodge')]` on the animal sections (exact calls in the task-8 report); Task 7 fixes 1-3 included; `get_unique_items` keeps `assisted` apart, `_unique_cards` is the hash-only dedup of menus. Open for Task 9: a hero hit on its own Beastmaster card also offers the slot block (book silent): provisional ruling "allowed", errata entry, test. The p33 test's step-4 assertion tests nothing (fix in Task 9).)*

### Task 9: Beastmaster data, close

- [ ] Write cards 37-41 into `cards.py` from Table C, test `test_the_beastmaster_cards_match_the_printed_cards`; remaining fix groups (the data of 37-39 colours and `!`, the actions the Beastmaster uses with new colours). Close task: `beastmaster` in `IMPLEMENTED`; smoke `beastmaster,ogre`, `beastmaster,vampire`, `beastmaster,spider`, `beastmaster,demon`, `beastmaster,verdancy` and the other hero sets against `verdancy` (20 decks x 4 policies); golden case `beastmaster` (hash of the real pair); legend (placeholders, assists, `assist` events); README; slow tier. Commit `feat: the beastmaster is playable`; then the one short message to the user.

---

## Part Z: Everything together

### Task 10: The pair, the study, the documents

- [ ] **Step 1:** `deck.validate_hash` accepts 1-45; the range message names 45. Update the intro text and hash examples of `play_a_game.py` (one deliberate golden re-record in its own commit `test: re-record golden transcripts with the new intro text`). Update `README.md` and `docs/extending-the-engine.md` (assists, the `damage` reaction, claws parity).
- [ ] **Step 2:** the real pair `37A38A39A40A41A42A43A44A45A` and 20 seeded orders of it play to the end under the four policies, and `autosolve.py --method beam --beam-width 200` runs on one order without error (test, fast tier 3 orders, slow tier 20). Measure the longest single menu; if a menu takes more than 2 s, cap the branching in `assist_offers` and write the cap and why in the plan notes.
- [ ] **Step 3:** `study.py --characters` for the 5 hero sets x 5 monster sets that include the new sets (or the report of the new pair only if the full run is too slow), 2 seeds x 25 decks x 4 policies, written to `docs/study/<date>-beastmaster-verdancy.md`; determinism test first as in the earlier study. If `pairs.py` exists, update its test that counts 16 pairs to 25 (it reads `IMPLEMENTED`).
- [ ] **Step 4:** read `docs/rules/rulebook-errata.md` once; every row has a status; write the number of open rows and the doubts that still have only a provisional ruling in the message to the user. `git mv` this plan to `docs/superpowers/plans/done/` (the spec stays where it is). Commit `docs: mark beastmaster-verdancy plan done and move it to done`.

---

## Self-review notes

- Spec coverage: both sets (Tasks 1-4, 5-9); assists, on-damage reaction, claws parity (7-8, 2, 3); merge into one character `beastmaster` and animal cards (6); the three doubts of the spec (2, 3, 7 and 8 name them; answered in Tasks 1 and 5); pair tools without a code change (10); errata and working mode (check tasks); anti-goals: cards 1-36 unchanged (every task's gate), menu size (Task 10 step 2), a fresh Beastmaster deck is not a loss (Task 6).
- Names used in several tasks: `damage_card`, `Deck.reacting`, `Deck.assisted`, `slot action`/`slot reaction`, `assist action`/`assist reaction`, `assist_offers`, `reaction_results`, `claws_odd`/`claws_even`.
- Interfaces shared across tasks: `damage_card` hook (2 -> 8, 3), `Deck.assisted` (7 -> 8), `assist_offers` (7 -> 8), `_tail`/`inspire_deck` copy of state (7).
- Not in this plan on purpose: cards 46+ (the Assassin and later sets), balance statements, the pair-analysis script (its own plan, `2026-12-28-pair-analysis.md`).
- Open at the start (the check tasks settle them): the three doubts of the spec; the exact data shape of the assists (the names above are the plan's choice).
