# The Remaining Characters (cards 19-36) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Keep this file up to date while you run it, not at the end.** Mark each step `- [x]` right after it is done and add a short italic note `*(Done. Note: ...)*` (a ruling, a correction, a finding, the commit). When the plan is done: `git mv` it to `docs/superpowers/plans/done/` and commit (`docs: mark <plan> done and move it to done`).

**Goal:** Make the pyromancer (19-23), the spider (24-27), the werewolf (28-32, today split into "cursed" and "werewolf") and the blood demon (33-36) playable and correct against the official rules v2.5, one character at a time, and collect every mistake of the official material in `docs/rules/rulebook-errata.md`.

**Architecture:** Same method as the finished characters (`docs/rules/huntress-check.md`, `vampire-check.md`): a rules table from the book first, then failing tests derived by hand from the book, then the engine/data fix, then `characters.IMPLEMENTED`. One change in how decisions are made: see "Working mode". The shared engine seams (damage with a choice of sections, a per-section side/faction, a cost that remembers which cards paid) are separate tasks that come before the character that needs them.

**Tech Stack:** Python 3.14 in `.venv` (`.venv/Scripts/python`), pytest, Git Bash on Windows, `pdftotext`/`pdftoppm` (poppler). No new runtime dependency.

**Spec:** No spec file. This plan is the design. Sources: `gamerules/Rulebook_-_2.5_-_EN.pdf`, `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf` (help cards), `gamerules/2.5_-_a4.pdf` (printed cards: PDF pages 5/6 = cards 19-27, pages 7/8 = cards 28-36; odd page = sides A/B, even page = sides C/D; 9 card faces per page, 3x3). Decided rules: `docs/rules/warrior-ogre-check.md`, `huntress-check.md`, `vampire-check.md`, `inspire-and-factions.md`, `pending-features.md` (old notes, verify before use). Engine guide: `docs/extending-the-engine.md`. This plan replaces Tasks 11-14 of `2026-12-26-legend-study-other-characters.md`.

## Working mode (new; the user's instruction of 2026-12-28)

The user has not studied these characters. So:

1. **The code is wrong until the book says it is right.** Everything in `cards.py` and the engine for cards 19-36 is a coding mistake if it differs from the v2.5 book or the printed v2.5 card. Fix it; no question needed.
2. **Claude does the check alone**, in the format of `vampire-check.md` (Table R rules, Table C card data), with the book page and a short quote for each row. Read the printed cards at 200 dpi, crop each section and re-read at 400 dpi when an icon is small (a low-resolution read of the colour of 14 C was wrong once). Row status: `ok`, `fix` (book and card agree with each other, the code differs: decided by Claude, Decision column `claude: fix`, so that the user can reverse it), `doubt`.
3. **Ask only for a `doubt`:** the book is unclear or silent, the book and the card disagree, or two readings give different play. Ask one doubt at a time, plain words: an example deck hash, the page and the quote, what the code does, the options. The user can answer from the physical cards or the rulebook. An unanswered doubt gets a provisional ruling by Claude and an entry in `docs/rules/rulebook-errata.md`.
4. **Every mistake of the official material goes into `docs/rules/rulebook-errata.md`** (categories typo / inconsistency / unclear / missing / layout / card / version) in the same commit as the check table that found it. The check table names the errata id.
5. **A fix that changes the play of cards 1-18 is a rule change**: it is a doubt (ask first), and it needs a separate re-record commit.
6. After each character is closed, one short message to the user: the rulings Claude made alone and the doubts still open.

## Global Constraints

- Never push. Never commit `gamerules/` or `.superpowers/`. Never edit or delete `tests/20*.txt`. Explicit `git add <paths>`, never `git add -A`.
- The engine is deterministic: menu numbers follow generation order; never reintroduce `set()` ordering.
- Baselines (`tests/baseline/*.json`) and golden transcripts (`tests/golden/*`) change only in a commit of their own ("re-record"), after a fix commit, and only when a decision made the change.
- Cards 1-18 keep working: `compare.py --check` and `--replay` exit 0 after every task, unless a task says otherwise.
- Rules table language: plain, short sentences (the user is not a native English speaker). Tests are derived by hand from the book, never copied from the engine output.
- `deck.validate_hash` refuses a card of a character that is not in `characters.IMPLEMENTED` with a readable message; no action may raise `NotImplementedError` in the middle of a game.
- Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Fast gate before every commit: `.venv/Scripts/python -m pytest -q`. Also `compare.py --check`, `compare.py --replay`, and `PYTHONIOENCODING=utf-8 .venv/Scripts/python simulate.py --seed 2026 --decks 20 --policy random --verify`, all exit 0. Slow tier before closing a character: `.venv/Scripts/python -m pytest -m slow -q`.

## Findings of the first look (to be confirmed by the check tasks; not yet rulings)

- **Webs and Venom are swapped in the engine.** v2.5 (pp. 22-23): Webs stops actions that change the *position* of other cards (delay, quicken, teleport); Venom stops those that change *side or rotation* ("blocks attacking and healing"). `cardmodel.FEATURE_STOPS` has it the other way round (errata E2). Also `registry.feature_in_front` compares a set with a string, so neither feature ever fires.
- **The Werewolf is one set of five cards (28-32).** Card 32 has the same yellow border and the same layout as 28-31 (hero sections A, B, D; monster section C), but `cards.py` calls cards 28-31 `cursed` (hero) and card 32 `werewolf` (monster). The engine reads the side from the card header (`d.side(i)`), but a werewolf card changes side with its face (book p. 25: sun health icon = hero, moon = monster). Hero and monster werewolf sections are enemies of each other, and werewolf monster sections are enemies of other monster sets (p. 26).
- **The health "distribution" differs for pyromancer, werewolf and demon** (pp. 17, 25, 29): when a card is damaged and two sections have the next lower life level, the player picks one. `handybrawl.hit_card` takes the first one with no choice (errata E3). Pyromancer: B wounded, then C or D exhausted. Werewolf: healthy to wounded C (monster) or D (hero).
- **Conditions use "more than" in the data but "X or more" in the book.** `count_rage(3, ...)` stores `'>3'`; the book (p. 29) says "X or more Rage counters on other ally cards". Same mistake the vampire had with `wounded_count` (`vampire-check.md` R11).
- **`death` and `void` are real actions** (p. 29-30: death = the player loses at once; void = exhaust the closest non-exhausted enemy; neither can be negated by any reaction). The old plan asked whether they belong to a card; they do (demon cards 33-36).
- **Card data differs from the printed cards in many places** (first look at 110 dpi, to verify): for example 33 A row 3 is two `pull 3 ally` on the card and `push 3 enemy` in `cards.py`; 33 A row 1 is `pull inf` with the ally colour. Treat every section of cards 19-36 as unchecked.
- `resurrect` ignores its target in the engine; the pyromancer's `resurrect(ANY)` is "any card in the deck" (p. 19), the vampire's is "closest exhausted ally" (errata E5).

Page numbers in this plan come from the text layer of the PDF (two printed pages per PDF page, columns mixed) and are approximate: the check tasks must confirm each page on the page image before it goes into a table.

## Review Focus

1. **A damage with two possible sections** (pyromancer, werewolf, demon): both results must reach the menu, the solver and the simulate policies must not loop or crash, and a deck of cards 1-18 must produce exactly the same decks as before. Owned by Task 1.
2. **Paying fire cost with more candidate cards than the cost**: exactly X *other* cards with an active `fire` reaction, never the top card, never fewer; the hero may refuse and use the row without a cost; paid cards rotate even if the action after the cost finds no target. Owned by Task 3.
3. **Webs/Venom while the deck changes during a row**: stopped only when the top card is a hero and the card directly behind it shows the feature; check again before *each* action (a card may lose its feature by damage or be pushed away); reactions and paying the cost are not stopped; an inspired tail with one card has no card behind. Owned by Task 7.
4. **Three factions in one deck** (werewolf hero, werewolf monster, another monster set): who is ally and enemy for hit, claws, heal, inspire, teleport; the loss rule "all non-exhausted werewolf cards are in monster sections". Owned by Tasks 10 and 11.
5. **Death and Void**: death ends the game as a loss at once, also inside a nested activation and also when a block or dodge is available; void takes the closest *non-exhausted* enemy, skips an invulnerable card, and cannot be blocked; a deck where void finds no target does nothing. Owned by Task 14.

---

## File Structure

- Create: `docs/rules/pyromancer-check.md`, `spider-check.md`, `werewolf-check.md`, `demon-check.md`; `tests/rules/test_pyromancer_actions.py`, `test_spider_actions.py`, `test_werewolf_actions.py`, `test_demon_actions.py`.
- Modify: `handybrawl.py` (actions, damage choice, swarm, conditions), `cardmodel.py` (feature table, action specs, constructors), `registry.py` (webs/venom gate), `deck.py` (`faction`, `paid`, `dead`), `cards.py` (card data, character names), `characters.py`, `display.py` and `play_a_game.py` (menu texts), `README.md`, `docs/extending-the-engine.md`.
- Append to: `docs/rules/rulebook-errata.md` after every check.

## The check task (the same for each character; Tasks 2, 6, 9, 13)

Steps, in this order:
- [ ] Read the rulebook section of the character, the help card, and the pages the character's actions point to ("see Maneuver in Huntress Section").
- [ ] Render the printed cards (`pdftoppm -r 200`, crop with the render, re-read at 400 dpi) and write Table C: every section A-D of every card: life, feature, block/dodge/fire reaction, each row, range/number, target colour (white any, teal ally, black enemy), mandatory rotate/flip; lower sections upside down.
- [ ] Write Table R: each rule and action of the character with page, quote, what the code does, a trial deck hash if the engine can run it, status.
- [ ] Add the errata found (errata file) and write the doubt list. Commit `docs: rules check of <character>` (the check table, the errata file).
- [ ] Ask the doubts, one at a time. Record each answer in the Decision column and, if the book was the problem, in the errata `Answer` column. Commit `docs: decisions for the rules check of <character>`.

## The fix and close tasks (the same for each character)

A fix group is one action, reaction or feature (as in `vampire-check.md`, "Fix plan"). Each group: failing test first from a hand-built deck (`tests/rules/helpers.py`), see it fail for the right reason, fix, pass, gates, set the row `fixed`, commit. The close task: add the character to `characters.IMPLEMENTED`; test `test_<character>_cards_are_playable`; smoke test of 20 seeded random decks with an implemented opposite side to the end (no crash, outcome in win/loss/stuck); one golden transcript (`tests/golden/record_golden.py`, new case, all other goldens unchanged); the legend of `play_a_game.py` for the new icons; README; commit `feat: the <character> is playable`.

---

## Part P: Pyromancer (cards 19-23, hero)

### Task 1: Damage with a choice of sections

**Files:**
- Modify: `handybrawl.py` (`hit_card`, and its callers in `hit_deck`, `arrow_deck`, `_trap_triggers`/`_move_over_traps`), `deck.py` if a helper is needed
- Test: `tests/rules/test_damage_choice.py` (new)

**Interfaces:**
- Produces: `damage_card(d: Deck, i: int) -> list[Deck]`: one new deck for every section of card `i` that has the next lower life level (healthy to wounded, wounded to exhausted); `[]` for an exhausted card. For a card with one such section it returns exactly the deck that `hit_card` returns today. `hit_card` is removed or becomes a wrapper that is no longer used.
- Consumes: `Deck.set_face`, `cardmodel` life levels. Used later by Tasks 4, 11 and 14 (fireball, ablaze, claws).

- [x] **Step 1: Failing tests.** `test_damage_of_pyromancer_19b_offers_both_exhausted_sections`: a deck `1A 19B 6A`, hit 19B once with a warrior hit; expect two decks, 19 in section C and 19 in section D, both exhausted. `test_damage_of_a_card_with_one_next_section_gives_one_deck` (warrior 1A to 1C/1D as printed, whichever the data says). `test_cards_1_to_18_make_the_same_decks_as_before`: run the 4 baselines' hashes through `compare.py`'s check (or call `hit_deck` on 30 seeded decks of cards 1-18 and compare with the stored reference in `tests/engine_order_reference.json` if it covers hits).
- [x] **Step 2: Run, expect FAIL** (`damage_card` missing).
- [x] **Step 3: Implement `damage_card`;** change the three callers to extend the result list. Menu text: a damage with two results is shown as two menu lines that differ in the section letter (look at how `display.py` prints a face change; add the letter if two lines would read the same).
- [x] **Step 4: Run the new tests, the fast gate, `compare.py --check`, `--replay`:** unchanged baselines prove cards 1-18 did not move.
- [x] **Step 5: Commit** `feat: a damaged card may rotate to any section with the next lower life level`. *(Done. Commit cda0840; `hit_card` removed. The menu already shows the resulting deck per line, so no extra section letter was needed.)*

### Task 2: Check, pyromancer

Run "the check task". Rows that must be covered: the cost (`pay fire`, p. 17), `fire` as a reaction (p. 17: "Used to pay [fire]. Is always followed by an action", so the reaction on the card is an arrow followed by a rotate), `fireball` (p. 19: choose exactly one paying card, damage both adjacent cards, not the top card; two fireballs in a row need two different paying cards), `ablaze` (p. 20: two different paying cards, damage every card between them, own cards too), webs interaction (they are in the stopped list, so they are tested in Task 7), `teleport` (p. 21: target colours; the `t == 'both'` branch and the `any` data), `maneuver`, `resurrect` any (E5), `heal ally`, `flip` (21 C, 23 A, 23 D), `hit ... ANY` colour, the health distribution (Task 1), the "monster reaction to fireball/ablaze/claws": a monster card with a block *must* use it, a hero card *may*, and the block protects that card only (pp. 20, 28). Known doubts to settle first: E4 (may the top card be teleported). Commit as in the check task. The old notes in `docs/rules/pending-features.md` are v2.3 text: compare with the book, do not trust them.

- [x] Steps of "the check task". *(Done. Commit 72fe845; docs/rules/pyromancer-check.md; errata E23-E25 (first numbered E8-E10 by mistake, renumbered in Task 13). Doubts R6/R12/R17 got provisional rulings (user not asked yet: asked in the closing message of the pyromancer). Finding: the plan's 'hero may use the row without a cost' means 'take a row without a cost'; the print has 14 data fixes (heal/resurrect colour white=any, 19 D flip, 21 B delay/quicken 2, 22 A cost 1, 22 C hit inf).*)*

### Task 3: Fire cost and the fire reaction

**Files:**
- Modify: `handybrawl.py` (`pay_fire_deck`, handler `pay fire`, `play_reaction` for kind `fire`), `deck.py` (`Deck.paid`), `cardmodel.py` (spec of `pay fire`: amount `int`; check that it already is), `display.py`, `play_a_game.py` (menu text)
- Test: `tests/rules/test_pyromancer_actions.py`

**Interfaces:**
- Produces: `fire_sources(d: Deck, actor: int) -> list[int]`: indices of the cards other than `actor` that are allies of the actor and show a `fire` reaction (the cards above an inspired tail do not exist). `pay_fire_deck(d: Deck, a: Action, actor: int) -> list[Deck]`: one deck for every choice of exactly `a.amount` sources (`itertools.combinations`, order of the indices), each source rotated by its own `fire` reaction (`play_reaction(..., kind='fire')`), then the `a.then` actions played one after the other as in `exhausted_condition_deck`; `[]` if there are fewer sources than the cost (the hero then takes another row). `Deck.paid: tuple[int, ...]`: the card *numbers* (not positions: a delay in the same row moves them) of the cards that paid, copied by `make_copy`, cleared when the row ends.
- Consumes: Task 1 not needed. Event kind `fire` in `events.py` for the menu (text: `pay fire 2 (cards 3, 5) -> ...`, ASCII-safe as the other texts).

- [x] **Step 1: Failing tests** (by hand from p. 17): `test_cost_needs_exactly_x_other_fire_cards`; `test_the_top_card_cannot_pay_its_own_cost`; `test_two_ways_to_pay_give_two_decks_when_three_cards_have_fire`; `test_the_hero_can_use_the_row_without_a_cost_when_the_cost_cannot_be_paid`; `test_paid_cards_are_rotated_even_if_the_action_has_no_target`; `test_paid_cards_are_remembered_by_number_after_a_delay_in_the_same_row`; `test_cards_1_to_18_are_unchanged` (same as Task 1).
- [x] **Step 2: Run, expect FAIL. Step 3: Implement** as in Interfaces; the hero may always skip the row (actions are optional for the hero, decided R4/R5). **Step 4: Run, fast gate, compare. Step 5: Commit** `feat: pyromancer fire cost and the fire reaction`. *(Done. Commit d0cbca6. The menu shows the paying card as 'fire ⟳ N' (the event reaction), no new event kind was needed. play_hero_row got an actor argument and treats flip as mandatory like rotate (the print has a red ! on the pyromancer flips).)*

### Task 4: Fireball and Ablaze

**Files:** `handybrawl.py` (`fireball_deck`, `ablaze_deck`, handlers), `cardmodel.py` (specs exist: `ablaze` ALL, `fireball` ANY), tests in `tests/rules/test_pyromancer_actions.py`.

**Interfaces:**
- Produces: `fireball_deck(d, a, actor) -> list[Deck]`: for each paid card (from `Deck.paid`, found by card number) that has at least one neighbour: damage the cards at its position -1 and +1 (the card with the higher index first; "start from the ones closest to the bottom", p. 6), never the top card (index 0), never an invulnerable card (`d.is_invulnerable`); a monster card with an active block must use it, a hero card with a block may use it, the block protects that card only. Two fireballs in a row use two *different* paid cards. `ablaze_deck(d, a, actor)`: every pair of different paid cards (order does not matter) and damage every card strictly between them, own cards included, same block and invulnerability rules. All damage goes through `damage_card` (Task 1).
- Consumes: `Deck.paid` (Task 3), `damage_card` (Task 1).

- [x] **Step 1: Failing tests** by hand from the examples of pp. 19-20 (rebuild both examples as decks): `test_fireball_example_p19`, `test_fireball_never_damages_the_top_card`, `test_two_fireballs_need_two_different_paid_cards`, `test_ablaze_example_p20_damages_all_cards_between`, `test_ablaze_damages_own_cards`, `test_ablaze_and_fireball_skip_invulnerable_cards` (card 18 A), `test_a_monster_block_is_mandatory_against_fireball_for_that_card_only`.
- [x] **Steps 2-5** as before. Commit `feat: pyromancer fireball and ablaze`. *(Done. Commit cdf45f7. The examples of pp. 19-20 are pictures of decks: the tests rebuild their structure with the ogre/vampire/warrior fillers. test_registry used 'fireball' as the unimplemented example: it now uses a made-up action name.)*

### Task 5: Teleport, resurrect with a target, and the pyromancer card data

**Files:** `handybrawl.py` (`teleport_deck`, `revive_deck`), `cards.py` (cards 19-23 as the check table decided), tests.

**Interfaces:** `teleport_deck(d, t)` follows the three printed colour kinds of p. 21 (two allies, two enemies, one of each; the todo comment about `t == 'both'` goes away); `revive_deck(d, a, t)` for `resurrect` uses the target: `ANY` takes any exhausted card and gives one deck per choice, `ALLY` takes the closest exhausted ally (E5).

- [x] Steps: failing tests for each `fix` row of the Table C and R that remains after Tasks 3-4, fix, gates, commit `fix: pyromancer card data and teleport/resurrect targets` (one commit per group). *(Done. Commit a726785. test_the_pyromancer_cards_match_the_printed_cards holds the printed table (hand-read from the card images); 3 older teleport tests (made-up cards, vampire 18A) swapped the top card and were updated to the E4 ruling.)*

### Task 6: Close the pyromancer

- [x] The close task of "the fix and close tasks". Smoke: `--characters pyromancer,ogre` and `pyromancer,vampire`. Update the legend with `pay fire`, `fireball`, `ablaze`, `teleport`. Commit `feat: the pyromancer is playable`. *(Done. Commit 4fb5723. Slow tier 4 passed. New golden case 'pyromancer' (418 KB, hash 1A19A6A20A10A21A7A22A15A23A); the other goldens are byte-identical.)*

---

## Part S: Spider (cards 24-27, monster)

### Task 7: Check and fix, webs and venom

**Files:** `cardmodel.py` (`FEATURE_STOPS`), `registry.py` (`feature_in_front`, `is_stopped`), `docs/rules/spider-check.md`, `tests/rules/test_spider_actions.py`.

- [x] **Step 1:** the check task for the spider (Table R: webs, venom, swarm, resurrect ally, heal self, push/pull, the block of 27 B, the health of every section, E2). Doubt list first: E2 is settled by the help card of the spider; if the help card agrees with p. 22, it is a `fix`.
- [x] **Step 2: Failing tests** by hand from pp. 22-23: `test_webs_stops_delay_quicken_and_teleport_of_a_hero_on_top`; `test_venom_stops_hit_arrow_maneuver_heal_resurrect_fireball_ablaze_of_a_hero_on_top`; `test_neither_feature_stops_a_monster_on_top`; `test_the_feature_must_be_on_the_card_directly_behind_the_top_card`; `test_reactions_and_paying_the_cost_are_not_stopped`; `test_a_stopped_action_does_not_end_the_row` (the player may still choose another action of the row, p. 23 example); `test_the_feature_is_checked_before_each_action` (the feature card is damaged to a section without the feature, or pushed away, in the middle of a row); `test_features_of_cards_1_to_18_still_work` (`heavy`, `trap`, `invulnerability`).
- [x] **Step 3: Implement:** swap `FEATURE_STOPS` per E2 (webs: `{delay, quicken, teleport}`, venom: the rotation set), change `feature_in_front` to `feature in deck.section(1).features`; delete the stale comment. Run the tests, gates. Commit `fix: webs and venom stop the actions of the book, and they fire` (the check table in its own commit before). *(Done. Check commit bbca216, fix commit af5c22d. Venom also stops claws (the 8th icon of the list on p. 24). Webs is on p. 23, not pp. 22-23 as the plan said. Four older tests that pinned the inactive gate ('rules pending') were rewritten.)*

### Task 8: Swarm

**Files:** `handybrawl.py` (`swarm_group`, `play_swarm_rows`, `play_card`), `cardmodel.py` (specs exist), tests.

**Interfaces:**
- Produces: `swarm_group(d: Deck) -> list[int]`: if the top card is a monster and the cards directly behind it (indices 1, 2, ...) are an unbroken run of cards whose active section has a `swarm` row, the indices of that run, most distant first; else `[]`. `play_card` plays, for each index of the group, the `swarm` row of that card as if it were the top card (as `inspire_deck` plays a `_tail`; ranges from its own position, the cards above it do not exist) *before* the top card's own row. A `swarm` row is never played as the row of an actual top card ("ignore the swarm row", p. 23 example step 7); the top card takes the first other row that changes something.
- Consumes: `_tail` and `Deck.above` (vampire work).

- [x] **Step 1: Failing tests** by hand from the p. 23-24 example: `test_swarm_example_two_cards_behind_the_top_card_both_rows_are_played_most_distant_first`; `test_swarm_needs_the_group_to_touch_the_top_card` (a gap breaks the group); `test_a_swarm_row_is_skipped_when_the_card_is_on_top`; `test_swarm_with_a_hero_on_top_does_nothing` (condition is for a monster top card); `test_a_pull_in_a_swarm_row_cannot_pull_a_card_above_the_swarm_card`; `test_a_swarm_row_that_changes_nothing_does_not_stop_the_group`.
- [x] **Steps 2-5.** Commit `feat: the spider swarm condition`. *(Done. Commit 229f786. play_card became a wrapper: no group = the old code unchanged (renamed _play_top_card), so compare.py is identical. A swarm handler returns [] (the swarm row of a top card is never played).)*

### Task 9: Spider card data, close

- [x] Fix groups from the check table (cards 24-27 data; `heal(SELF)` target of 26 C in `revive_deck`; the block of 27 B with the decided monster-block rules). Close task. Smoke: `--characters warrior,spider` and `huntress,spider`. Commit `feat: the spider is playable`. *(Done. Card data fixed (C2, C9, C11, C12, C13), spider in IMPLEMENTED, legend, smoke 20 decks x warrior/huntress/pyromancer + spider, golden spider, pytest 496 passed, slow 4 passed, gates 0. Commit c57c2ef.)*

---

## Part W: Werewolf (cards 28-32; today "cursed" and "werewolf")

### Task 10: Side and faction of a card follow its face

**Files:**
- Modify: `cards.py` (the `cursed` and `werewolf` headers become one character `werewolf`, cards 28-32; the `type={'werewolf'}` property becomes the section's side), `cardmodel.py` (section `side` field, default from the card header), `deck.py` (`side`, `faction`, `is_ally`), `characters.py`, `game.py`/`handybrawl.py` (`get_status`)
- Test: `tests/test_characters.py`, `tests/rules/test_werewolf_actions.py`, `tests/rules/test_factions.py` (new)

**Interfaces:**
- Produces: `Deck.side(i) -> 'hero' | 'monster'` reads the face-up *section* (a werewolf card is `hero` in A, B, D and `monster` in C; sun/moon health icon, p. 25). `Deck.faction(i) -> str`: the character name for every card, except werewolf cards: `'werewolf-hero'` or `'werewolf-monster'`. `Deck.is_ally(i) -> bool`: `faction(i) == faction(top)`. For cards 1-27 `is_ally` returns what it returns today. Loss rule in `get_status` (p. 28): all hero-side cards exhausted counts only hero sections; a deck whose only non-exhausted werewolf cards are in monster sections is a loss.
- Consumes: the decided note `docs/rules/inspire-and-factions.md` (it binds; if the printed cards contradict it, change the note first and ask).

- [x] **Step 1: Failing tests:** `test_characters_agree_with_card_data` updated (`werewolf` = 28..32, no `cursed`); `test_a_werewolf_card_in_section_c_is_a_monster_and_in_section_d_a_hero`; `test_werewolf_hero_and_werewolf_monster_are_enemies` (p. 26) and `test_werewolf_monster_and_another_monster_set_are_enemies`; `test_the_game_is_lost_when_all_non_exhausted_werewolf_cards_are_monsters` (p. 28); `test_all_decks_of_characters_1_to_27_have_the_same_is_ally` (loop over the deck hashes of the four baselines and 200 seeded decks).
- [x] **Step 2: Run, expect FAIL. Step 3: Implement** with the smallest change: `Section.side` is `None` by default and `Deck.side` falls back to the card header; update the roughly 30 reads of `['header']['type']`/`.side` in `handybrawl.py` to use `d.side(i)`/`d.is_ally(i)` (grep first, list them in the commit message). **Step 4: Gates; baselines unchanged. Step 5: Commit** `refactor: a card's side and faction follow its face (werewolf cards change side)`. *(Done. Section.side, Deck.side/faction/same_faction/is_ally, werewolf = one character, pytest 511 passed, gates 0, baselines and goldens unchanged. Commit fd82f93.)*

### Task 11: Check, werewolf

Run "the check task". Covers: the sun/moon sections and borders (p. 25), the two wounded sections (Task 1 helps), the colours of hit/heal/inspire/maneuver/teleport (p. 27: "a black background targets enemies, brown/white allies": every row of cards 28-32 changes meaning with the colour, compare each icon on the card), `claws` (p. 27: damage all enemy cards in range X, the most distant first; a monster block must be used, a hero block may), `inspire` (any enemy card: the player picks, `inspire-and-factions.md`), the transformation, the loss rule, E3. Known doubts: the data of cards 28-32 has `hit(INF, ALLY)` on 28 A, 29 A, 30 A, 32 A and `heal(ENEMY)` on 31 A, 32 A: compare with the colour on the card (the printed hit on 29 A looks black at low resolution, i.e. enemy), and the lives of card 31 (the findings file says it has no exhausted section). Ask only what the cards and the book cannot settle.

- [x] Steps of "the check task". *(Done. docs/rules/werewolf-check.md: R1-R10, C1-C20, 3 rule fixes (heal enemy, inspire enemy, claws) and 7 data fixes, no doubts, no new erratum.)*

### Task 12: Claws, werewolf data, close

**Files:** `handybrawl.py` (`claws_deck`), `cardmodel.py`, `cards.py`, tests.

**Interfaces:** `claws_deck(d, r, t, actor) -> list[Deck]`: all enemy cards (by `faction`) in range `r` of `actor` (`INF` = the whole deck below `actor`), damaged from the most distant to the closest through `damage_card`; every damaged card with an active block reacts (monster: must, hero: may, that card only); an exhausted card with a block still uses the block (p. 28 step 6, it rotates) and takes no damage. Used again by the demon (Task 14).

- [x] **Step 1: Failing tests** by hand from the example on pp. 27-28: `test_claws_example_p28_most_distant_first_and_the_exhausted_block_card_still_rotates`; `test_claws_hits_werewolf_monster_cards_when_the_hero_werewolf_is_on_top`; `test_claws_ignores_the_own_faction`; `test_claws_range_is_counted_from_the_acting_card`.
- [x] **Steps 2-5.** Then the fix groups of the check table (data of 28-32, `heal(SELF)` handled in `revive_deck`, `inspire` colours), then the close task (smoke: `werewolf,ogre`, `werewolf,vampire`, `werewolf,spider`). The intro text and hash examples of `play_a_game.py` stay for Task 15. Commit `feat: the werewolf is playable`. *(Done. claws_deck, heal enemy, data of 28-32, werewolf in IMPLEMENTED, legend, golden werewolf, smoke 20 decks x werewolf + ogre/vampire/spider x 4 policies, pytest 530 passed, slow 4 passed, gates 0. Commit e7c1aa9.)*

---

## Part D: Blood Demon (cards 33-36, monster)

### Task 13: Check, demon

Run "the check task". Covers: the condition `rage` ("X or more rage counters on *other* ally cards", p. 29; the counters are small circles inside the health icon of the active section, 0-2; cards above an inspired tail count; the top card's own counters do not), `death`, `void`, `claws` (Task 12), the block with `!` (mandatory) on sides C and D, pull ally/enemy colours (see Findings), the health distribution, `quicken 5 ally` on 33 D, `rage=` values of every section (cards 36 A has `rage=0`, others 1-2; compare each). Cards 33, 35 and 36 have no wounded section in the data (`card-data-findings.md`): compare with the print.

- [x] Steps of "the check task". *(Done. Commit 356a905; docs/rules/demon-check.md: R1-R13, C1-C16, 5 rule fixes and 8 data fixes, no doubts; errata E20 answered, E26-E28 new. Finding: all four cards are A healthy, B wounded, C and D exhausted (the data had 7 wrong lives); other data fixes: 33 D row 3 is a pull, 34 B row 2 needs 2, 35 C claws 3, rage dots of 35 B, 35 C, 36 C. The pyromancer errata E8-E10 clashed with older ids: renumbered E23-E25.)*

### Task 14: Rage, Death, Void, close

**Files:** `handybrawl.py`, `deck.py`, `cardmodel.py`, `cards.py`, `game.py`/`get_status`, tests `tests/rules/test_demon_actions.py`.

**Interfaces:**
- `cardmodel.rage_count(threshold: int, *then) -> Action` (name `rage`, amount an int meaning "this many or more"; replaces `count_rage` with its `'>N'` string; the card data and `ACTION_SPECS` change in the same commit).
- `rage_total(d: Deck, actor: int) -> int`: the sum of `section.props['rage']` of the *other* demon cards, including `d.above`.
- `rage_condition_deck(d, a, actor) -> list[Deck]`: like `exhausted_condition_deck`; `[]` if `rage_total < a.amount`, so the monster takes its next row (p. 29 step 2-3).
- `death_deck(d, a, actor) -> list[Deck]`: one deck with `Deck.dead = True` (copied by `make_copy`); `get_status` returns a loss for it. No reaction can prevent it.
- `void_deck(d, a, actor) -> list[Deck]`: exhaust the closest *non-exhausted* enemy card (set the face of its exhausted section, with the choice of sections of Task 1) and skip an invulnerable one; no block, no dodge may stop it.

- [x] **Step 1: Failing tests** from pp. 29-30: `test_rage_condition_example_p30_four_counters_not_enough_for_five_enough_for_three`; `test_the_top_cards_own_rage_is_not_counted`; `test_rage_of_cards_above_an_inspired_tail_counts`; `test_rage_condition_met_but_nothing_changes_takes_the_next_row`; `test_death_is_a_loss_at_once_also_with_a_block_in_range`; `test_void_exhausts_the_closest_non_exhausted_enemy_and_skips_exhausted_ones`; `test_void_cannot_be_blocked_or_dodged`; `test_void_skips_an_invulnerable_card`; `test_death_in_a_nested_activation_ends_the_game`. *(Done. tests/rules/test_demon_actions.py (31 tests); the list of the plan was kept, plus the printed-card table, void on two exhausted sections (E26) and claws of a demon. The p. 30 example needs 4 counters and shows a not met 5+ and a met 3+.)*
- [x] **Steps 2-5.** Then the fix groups of the demon check table (data of 33-36, block sides), the close task (smoke: `warrior,demon`, `huntress,demon`, `pyromancer,demon`; the solver and `simulate` treat `dead` as a loss). Commit `feat: the blood demon is playable`. *(Done. Commits a43d8ec (card data, rage_count), 7ad6629 (rage, death, void) and the close commit. A dead deck has a '!' at the end of its hash, so it never collides with the living deck; game.py, autosolve.after_turn, inspire and swarm carry it. Golden case 'demon' (hash 1A33A6A34A10A35A19A36A28A, random seed 11, a game lost by Death after a void); the other goldens are byte-identical. Smoke: 20 decks x warrior/huntress/pyromancer/vampire/werewolf + demon x 4 policies, no error; slow tier 4 passed. Tests that used the demon as the example of a refused card now use card 37 or a monkeypatch.)*

---

## Part Z: Everything together

### Task 15: All characters playable, the study, the documents

- [x] **Step 1:** `deck.validate_hash` accepts 1-36; the only message left is the range message. Update the intro text, hash examples and the legend of `play_a_game.py` (one deliberate golden re-record in its own commit `test: re-record golden transcripts with the new intro text`). Update `README.md` and `docs/extending-the-engine.md` (the section "A condition": all four conditions have handlers now). *(Done. Commits d0a2401 (intro text names the 36 cards and the characters, one more hash example) and 7d879b3 (golden re-record: only the intro lines changed in the 9 .out files). validate_hash needed no change: the demon in IMPLEMENTED made 1-36 valid, card 37 gets the range message. README and the engine guide (all four conditions have a handler) were updated in the demon commit.)*
- [x] **Step 2:** `study.study(..., characters=(...))` and the report `docs/study/<date>-all-characters.md` as Task 14 of the old plan describes (determinism test first); character sets: each hero set against each monster set that is implemented. *(Done. Commit 9dcb7c2. study.study(characters=...) and `--characters` (one table per set; the default text of the cards 1-9 study is unchanged, test pinned); report docs/study/2026-12-28-all-characters.md: 4 hero sets x 4 monster sets, 2 seeds x 25 decks x 4 policies = 3200 games, no error outcome.)*
- [x] **Step 3:** a mixed deck of every character (`19A24A28A33A...`) plays to the end under the four policies without an exception (test, 20 seeded decks of all 36 cards). *(Done. Ruling: a deck of all 36 cards cannot be played to the end (single menus of the first turns take about 10 s and offer thousands of outcomes), so the test plays 16-card decks (2 cards of every character, seeded) to the end under the four policies (fast tier 3 decks, slow tier 20 decks, 66 s) and the full 36-card deck for its first 3 turns (slow tier). Cost if wrong: a crash deep in a long 36-card game would not be found; the 16-card games run 30-50 turns.)*
- [x] **Step 4:** read `docs/rules/rulebook-errata.md` once; every row has a status; write the number of open rows in the message to the user. In the old plan, mark Tasks 11-14 as moved to this plan, then `git mv` both plans to `done/`. *(Done. 28 rows, 3 open: E1 (placeholder text in the Beastmaster example, out of scope), E4 (may the top card be teleported: provisional ruling no) and E12 (does a hit that only makes a hero card block count as a change: both readings pick the same row so far). E22 was closed. Doubts for the user that still have only a provisional ruling in the engine: E4, E24 (order of the paying cards of a double fireball) and E23 (may a hero card block the pyromancer's own ablaze/fireball). The old plan (already in done/) says Tasks 11-14 were replaced by this one.)*

---

## Self-review notes

- Coverage: pyromancer (1-6), spider (7-9), werewolf merged from cursed + werewolf (10-12), demon (13-14), finish (15); errata file exists from the start; "Working mode" implements the instruction to decide alone and ask only for doubts.
- Open at the start (first things the check tasks settle): E2 (webs vs venom, help card of the spider), E4 (teleport of the top card), the colours on cards 28-32, the exhausted section of card 31, who chooses the section when a monster card is damaged (E3, ruled: the player chooses).
- Order: Part P first as the old plan said; Part S may go first if the user prefers (Tasks 7-9 do not depend on Part P, except that Venom stops `fireball`/`ablaze`, which only needs the action names).
- Interfaces shared across tasks: `damage_card` (1 -> 4, 12, 14), `Deck.paid` (3 -> 4), `Deck.faction`/`is_ally` (10 -> 12, 14), `claws_deck` (12 -> 14), `_tail`/`Deck.above` (vampire -> 8, 14).
- Not in this plan on purpose: cards 37+ (Beastmaster, Verdancy and the later sets), the older open items listed in the self-review of the old plan.

## Final review (2026-12-28, tasks 13-15, fresh reviewer, no defects)

Fixed: stale `card-data-findings.md`, E20 text, `demon-check.md` R13 helper name, a stale comment in `inspire_deck`.
Deferred minors: (1) a hero row keeps playing its later actions after a nested Death (for example the mandatory rotate after
a werewolf inspire that killed the game): the game is a loss either way, only the final deck text differs. (2) `study.py
--characters ,` (an empty set) is not refused.
