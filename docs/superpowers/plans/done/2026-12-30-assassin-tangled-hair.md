# Assassin and Tangled Hair (cards 46-54) Implementation Plan

> **For agentic workers:** Use the same task-by-task workflow as the completed character plans. **Keep this file up to date while you run it, not at the end.** Mark each step `- [x]` right after it is done and add a short italic note `*(Done. Note: ...)*` (a ruling, a correction, a finding, the commit). When the plan is done: `git mv` it to `docs/superpowers/plans/done/` and commit (`docs: mark assassin-tangled-hair plan done and move it to done`).
>
> **No separate design spec.** The check tables from Task 1 and Task 2 (`docs/rules/assassin-check.md`, `docs/rules/tangled-hair-check.md`) with their recorded decisions are the spec for this plan. Do not start Task 3 or Task 4 before the matching decisions commit exists.

**Goal:** Make the Assassin hero set (cards 46-50) and Tangled Hair monster set (cards 51-54) playable and correct against rulebook v2.5. The real pair is one full Assassin set against one full Tangled Hair set.

**Scope:** These are the next sets after cards 1-45. This plan does not include the Pied Piper, Circus Troupe, Monk, or any later set. It does not change solver strategy or make balance claims.

**Architecture:** Follow the completed character plans: check the book and printed cards first, record rules and data in check tables, ask only unresolved rule doubts, then add hand-derived failing tests and implement one mechanic/data group at a time. Reuse existing engine paths where their behavior matches the book; do not assume that a similarly named action or reaction has identical semantics.

**Tech stack:** Python 3.14 in `.venv`, pytest, ruff, `pdftotext`/`pdftoppm` (Poppler). No new dependency.

**Sources:** `gamerules/Rulebook_-_2.5_-_EN.pdf` (25 PDF pages; the text layer has no icons, so read page images):
- Assassin: printed pages 37-38 (PDF page 19). Tangled Hair: printed pages 39-40 (PDF page 20).
- Action reference sections: printed pages 45-48 (PDF pages 23-24). They hold the Skyfall definition ("introduced in The Assassin - Skyfall section") and the Pink (Assassin) and Light Brown (Tangled Hair) action references. Read them as well; they may add detail or disagree with pages 37-40.
- Verify all page numbers on the rendered images.

`gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf` (help cards), and `gamerules/2.5_-_a4.pdf` (printed cards, 16 PDF pages). Following the earlier sets (cards 37-45 are on PDF page 9 = sides A/B and page 10 = sides C/D), cards 46-54 are expected on PDF page 11 (sides A/B) and PDF page 12 (sides C/D). Page 10 holds the *previous* set, so do not read it for these cards. Confirm from the page images, and note any rotated page. These files are local and gitignored: never add them to Git. Use `docs/rules/rulebook-errata.md` for official-material errors.

## Working mode

1. Treat new card data and new behavior as unverified until checked against the v2.5 book and printed cards.
2. Read printed cards at 200 dpi; crop and re-read small or ambiguous icons at 400 dpi. Table C records every face, life level, feature, reaction, row, target, amount, and mandatory marker.
3. Table R records each rule, page and short quote, current engine behavior, a hand-built trial deck where possible, status, and decision.
4. Ask the user only for genuine doubts: unclear or missing book text, conflicting official sources, or readings that change play. Ask one at a time, with a plain-language example. Record any provisional ruling and erratum.
5. Add official-material mistakes to `docs/rules/rulebook-errata.md` in the same commit as the check table that finds them.
6. If a fix changes play for cards 1-45, stop and ask first. If approved, re-record baselines/goldens in a separate commit.

## Global constraints

- Never push. Never commit `gamerules/` or `.superpowers/`. Never edit or delete `tests/20*.txt`. Stage explicit paths; never use `git add -A`.
- Preserve deterministic menu ordering and existing behavior for cards 1-45 unless a separately approved rule change says otherwise.
- Derive tests from the book and printed cards, not from engine output. Keep rules-table wording short and plain.
- No new action may raise `NotImplementedError` during a game. Unimplemented cards must continue to be refused with a readable message.
- Follow existing code and naming patterns. Do not generalize the engine preemptively; extract shared logic only when both the existing and new rules require the same semantics.
- Fast gate before each implementation commit: `.venv/Scripts/python -m pytest -q`, `.venv/Scripts/python -m ruff check .`, `compare.py --check`, `compare.py --replay`, and `PYTHONIOENCODING=utf-8 .venv/Scripts/python simulate.py --seed 2026 --decks 20 --policy random --verify`. All must pass.
- Before closing either set, also run `.venv/Scripts/python -m pytest -m slow -q`.
- Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Cards 46-54 do not exist in `cards.py` yet (`characters.LAST_CARD` is 45). Until a set's card data is final, rule tests use made-up test cards through `monkeypatch`, as the Verdancy tests did. Real-hash tests are added with the data task.

## File structure

- Create: `docs/rules/assassin-check.md`, `docs/rules/tangled-hair-check.md`.
- Create focused rule tests in `tests/rules/`, following existing per-character test conventions.
- Modify as required by the check tables: `cards.py`, `cardmodel.py`, `handybrawl.py`, `deck.py`, `characters.py`, `display.py`, `play_a_game.py`, `game.py`, `README.md`, and `docs/extending-the-engine.md`.
- Append errata only when the checks find an official-material issue.
- Create a short study report for the real pair under `docs/study/` after both sets are playable.

## Task 1: Check the Assassin

Read the Assassin rules (printed pages 37-38 and the Pink reference on pages 45-48), its help card, and every referenced rule. Check all printed faces of cards 46-50. Cover at least:

- The cost/payment resource and its reaction, including whether the resource reaction can also be used normally.
- Skyfall: eligible movement, optional timing, minimum movement, which card is damaged, stopping and losing remaining movement, exhausted cards, ally/enemy movement, and teleport exclusion.
- Backstab: which paid card is selected, the card it damages, active-card protection, cost, double actions, and reactions.
- Poison: wounded-card eligibility and which enemy reactions it bypasses.
- Every printed card row, target color, section/life, and mandatory action.

Do not assume the Assassin cost can be represented by `pay_fire`, or that Poison and Backstab bypass exactly the same reactions. Decide from the book and tests.

- [x] Render and read the relevant book/help-card pages and printed cards. *(Done. Note: pp. 45-48 hold no Assassin/Tangled Hair reference, only the Ooze's monster Skyfall and the character list; printed cards read at 300 dpi.)*
- [x] Write Table R and Table C; record errata and doubts. *(Done. Note: `docs/rules/assassin-check.md` / `tangled-hair-check.md`; errata E43-E50.)*
- [x] Commit `docs: rules check of the assassin`. *(Done. Note: commit 267ff1a.)*
- [x] Ask and record any genuine doubts; commit `docs: decisions for the assassin check`. *(Done. Note: one doubt, R9 (Skyfall vs block): the user decided the block negates the damage, 2026-12-30.)*

## Task 2: Check Tangled Hair

Read the Tangled Hair rules (printed pages 39-40 and the Light Brown reference on pages 45-48), its help card, and every referenced rule. Check all printed faces of cards 51-54. Cover at least:

- Wall: which enemy movements it stops, what “over” means, and the stated Teleport exception.
- The mandatory action row: when it is selected, its relation to the ordinary monster-row rule, and what happens when its actions have no target.
- Invulnerability and any card-specific health or regeneration behavior.
- Card 51 setup, its required starting position/section, the hourglass information, and the actual loss/time condition. Do not treat an icon as a timer rule without checking the book text and examples.
- Every printed card row, target color, section/life, and mandatory marker.

- [x] Render and read the relevant book/help-card pages and printed cards. *(Done. Note: pp. 45-48 hold no Assassin/Tangled Hair reference, only the Ooze's monster Skyfall and the character list; printed cards read at 300 dpi.)*
- [x] Write Table R and Table C; record errata and doubts. *(Done. Note: `docs/rules/assassin-check.md` / `tangled-hair-check.md`; errata E43-E50.)*
- [x] Commit `docs: rules check of Tangled Hair`. *(Done. Note: commit ca527c1.)*
- [x] Ask and record any genuine doubts; commit `docs: decisions for the Tangled Hair check`. *(Done. Note: no doubt for the user; the rulings are in the table (R2 partial moves, R12 card 51 counts as exhausted), errata E48-E50; committed together with the Assassin decision.)*

## Task 3: Assassin mechanics

Implement only mechanics confirmed by Task 1. Add hand-built tests first (made-up test cards through `monkeypatch`, see Global constraints), then make the smallest engine changes. Group commits by coherent mechanic:

1. Cost payment and resource reactions, if the existing fire-cost path does not already express the checked rules.
2. Poison and Backstab damage semantics, including reaction bypass, target eligibility, cost-card selection, and double-action ordering.
3. Assassin card data and display text from Table C, with real-hash tests for the cards.

Skyfall is its own task (Task 3b), because it is a new kind of reaction that interrupts movement and may touch every movement path.

Each group must have a test that fails for the intended reason before implementation. Update Table R statuses in the same commit as the corresponding fix. Do not change behavior for cards 1-45 without approval.

*(Done. Note: group 1 commit 520c07c (`pay dodge`, one shared `_pay_deck`), group 2 commit 56d94e0 (Backstab, Poison, and the hero without a healthy section), group 3 commit 2169678 (cards 46-50). Venom/Webs do not stop Backstab and Poison, R21.)*

## Task 3b: Skyfall (the on-move reaction)

**Seam:** a reaction that interrupts stepwise movement of a card. Treat it like the on-damage reaction of the Verdancy plan: first list every code path that moves a card (delay, quicken, maneuver, and any other that changes a card's position, plus teleport, which must be excluded), then decide from Task 1 where the hook sits.

- [x] **Step 1: Map the movement paths.** List each function in `handybrawl.py` that moves cards and say whether the movement is stepwise. Write the list into Table R. A path that is not stepwise (Teleport) never triggers Skyfall. *(Done. Note: the map is Table R R14 of `assassin-check.md`: everything goes through `_move_over_traps`; teleport and the end-of-turn move are not stepwise.)*
- [x] **Step 2: Failing tests** by hand from the book examples (pages 37-38 and 45-48). Cover at least: the card must move at least one space before Skyfall can stop it; every legal stopping point; optional activation (taking it and declining it give two results); damage lands on the card the book names; the moved card loses its remaining movement; exhausted cards; movement started by an ally and by an enemy; Teleport never triggers it; no loop when Skyfall's own row moves cards. *(Done. Note: in `tests/rules/test_assassin_actions.py` (hand-derived, made-up cards through monkeypatch); the user ruled on R9 (block negates Skyfall damage).)*
- [x] **Step 3: Run, expect FAIL for the intended reason.** *(Done. Note: 9 of 11 failed on the missing behaviour; the teleport and no-step tests pass already by design (they pin an absence).)*
- [x] **Step 4: Implement** the smallest hook that passes; add the menu text in `display.py` and the extension note in `docs/extending-the-engine.md`. *(Done. Note: `_skyfall_stops` hooked into `_move_over_traps`; menu text in `display.py` and `play_a_game.py` (legend); the note in `docs/extending-the-engine.md`.)*
- [x] **Step 5: Run the new tests and the fast gate.** Baselines and goldens for cards 1-45 stay unchanged, and the menu order stays deterministic. *(Done. Note: 756 passed; baselines and goldens unchanged.)*
- [x] **Step 6: Commit** `feat: the skyfall reaction`, updating the Table R statuses in the same commit. *(Done. Note: commit 9871148 (`feat: the skyfall reaction`); it ran before the Assassin data (3.3) because the data uses the reaction.)*

## Task 4: Tangled Hair mechanics and data

Implement only mechanics confirmed by Task 2. Add hand-built tests first (made-up test cards through `monkeypatch` until the data is final):

1. Wall movement restrictions and Teleport exception, in every applicable movement path.
2. Mandatory monster-row selection, including no-target/no-change cases and precedence over ordinary rows.
3. Card 51 setup and any verified time/loss behavior. If the official rules leave a consequential case unclear, stop for a user ruling rather than infer behavior.
4. Tangled Hair card data and display text from Table C.

Keep related changes surgical, update the check table, and preserve behavior for cards 1-45 unless separately approved.

- [x] Task 4 steps 1-4 done, with tests first. *(Done. Note: Wall in `_move_over_traps` (feature `wall`, actor = top card; teleport and end-of-turn move exempt); mandatory-row tests (no new mechanism, E10); `simulate.random_deck_hash` puts 51 last; death on 51 C, 51 counts as exhausted (E49); data for 51-54 with the card name `tangled-hair`; the flip of a block is marked as the block; tests in `tests/rules/test_tangled_hair_actions.py`; `docs/rules/tangled-hair-check.md` statuses updated. `inspire` of 51 by a werewolf left unchanged (it would change play of cards 1-45).)*

## Task 5: Register and close both sets

- [x] Add both sets to `characters.IMPLEMENTED` only after their rule and card checks are complete. *(Done. Note: `assassin` and `tangled-hair`; the count tests and the unimplemented-example hash 46A6A (now 55A6A) were updated.)*
- [x] Add focused card-data/playability tests and a golden transcript for the Assassin–Tangled Hair pair. *(Done. Note: card-data tests in `tests/rules/test_assassin_actions.py` and `test_tangled_hair_actions.py`; golden case `assassin` (the real pair, seed 10 random); the intro text of `play_a_game.py` (cards 1 to 54) changed, so the 11 other goldens were re-recorded in a separate commit (only the intro lines differ).)*
- [x] Smoke-test 20 seeded decks per applicable pairing: Assassin against every implemented monster set, and every implemented hero set against Tangled Hair. Run all four existing policies; report outcomes and any stuck games. *(Done. Note: `tests/test_simulate.py` (6 Assassin pairings + 5 hero sets against Tangled Hair, 4 policies, 20 decks each): 0 stuck, 0 errors; almost all games lost (wins: assassin/ogre 3, /vampire 1, /spider 1, /tangled-hair 1, beastmaster/tangled-hair 1, all with `active`).)*
- [x] Run the slow test tier and the full fast gate. *(Done. Note: slow tier 7 passed (the whole-card-set test now uses decks 2, 3, 4: the shuffle of 54 cards changed which decks explode); the fast gate was green (see the ledger).)*
- [x] Run a small seeded `study.py` report for the real Assassin–Tangled Hair pair; describe it as a policy study, not a balance result. *(Done. Note: `docs/study/2026-12-30-assassin-tangled-hair.md`, seeds 2026-2028, 25 decks, a policy study.)*
- [x] Update README, the engine extension guide, and the game legend for new mechanics and setup. Do not change `pairs.py`: it discovers implemented sets automatically; verify it recognizes the new sets with a small CLI run. *(Done. Note: README, the legend `TANGLED_HAIR_LEGEND` and the intro; `pairs.py` unchanged and verified with a small CLI run (`--pairs assassin,tangled-hair warrior,tangled-hair assassin,ogre`; `tangled-hair,ogre` is refused as not a hero set).)*
- [x] Commit the playable-set changes, then move this plan to `docs/superpowers/plans/done/` in a separate documentation commit. *(Done. Note: commit "feat: the Assassin and the Tangled Hair are playable"; the plan was moved in the next commit.)*

## Review focus

- Task 3b: every movement path is listed in Table R and each is either covered by a test or marked as not stepwise.
- Skyfall interrupts only legal stepwise movement; it must not trigger during Teleport. A moved card must move at least one space before the reaction can stop it.
- Damage that bypasses a reaction must not accidentally bypass unrelated targeting, invulnerability, or game-state rules unless the book explicitly says so.
- The mandatory row must be chosen by the printed rule, not by whether its actions happen to produce a result in the current deck.
- Card 51’s setup and any loss timer must be modeled only to the extent required by the rules; keep informational counters out of game state.
- Existing cards 1-45, baselines, and goldens remain unchanged absent an approved ruling.
