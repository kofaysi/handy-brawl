# Engine Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Keep this file up to date while you run it, not at the end.** Mark each step `- [x]` as soon as it is done. Right after the step, add a short note in italics, like `*(Done. Note: ...)*`. The note says what differed from the plan: an automatic decision (a ruling) and why, a correction, a finding, the commit. If the step went exactly as written, `*(Done.)*` is enough. Someone who reads the plan afterwards must understand what really happened.
>
> **When the plan is done:** move the file to `docs/superpowers/plans/done/` with `git mv` and commit it (`docs: mark <plan> done and move it to done`).

**Goal:** Remove the crashes and the design burdens that a code review of the engine found (2026-12-27), before the characters 10-36 are added, without changing one result for the cards 1-9.

**Architecture:** Small refactors, each behind its own tests, in this order: crashes first (Task 1), one gate for the webs/venom rule (Task 2), a check of the card data (Task 3), an engine that does not change its input (Task 4), one source for win/loss and for the visited decks (Task 5), structured action events (Task 6), a measured hash cache (Task 7, conditional). Every task keeps `compare.py --check`, `--replay` and the golden transcripts identical: these are refactors, not rule changes.

**Tech Stack:** Python 3.14 in `.venv` (run as `.venv/Scripts/python` from the repo root), pytest, ruff, Git Bash on Windows. No new runtime dependency.

**Spec:** No spec file. The inputs are (1) the code review of 2026-12-27 (summarised in "Findings" below), (2) the list "Out of scope" in `docs/superpowers/plans/done/2026-12-26-engine-structure-refactor.md`, (3) the deferred review minors in `.superpowers/sdd/2026-12-26-auto-solver/progress.md`. The plan `docs/superpowers/plans/2026-12-26-legend-study-other-characters.md` owns every rule decision.

## Global Constraints

- Never push. Never commit `gamerules/` or `.superpowers/`. Never edit or delete `tests/20*.txt`.
- Explicit `git add <paths>`; never `git add -A`.
- The engine is deterministic: menu numbers follow the engine's generation order. Never reintroduce `set()` ordering.
- Baselines (`tests/baseline/*.json`), golden transcripts (`tests/golden/*`) and `tests/engine_order_reference.json` must NOT change in this plan. If a task makes one of them differ, the task is wrong: stop, revert the step, write the difference in the ledger. Do not re-record.
- A rule is never guessed. Where a fix needs a rule decision, the plan says "rules pending": keep today's behaviour, mark the place `# rules pending`, and leave the decision to the characters plan (the user decides row by row there).
- Fast gate before every commit: `.venv/Scripts/python -m pytest -q` (note the count at the start; it only grows), `.venv/Scripts/python -m ruff check .`, `.venv/Scripts/python compare.py --check` and `--replay` exit 0, and `PYTHONIOENCODING=utf-8 .venv/Scripts/python simulate.py --seed 2026 --decks 20 --policy random --verify` exits 0. Slow tier at the end of the plan: `.venv/Scripts/python -m pytest -m slow -q`.
- Speed gate: before Task 1 run `.venv/Scripts/python bench.py --label hardening-start --repeat 3`; after Tasks 4, 5, 6 run `bench.py --label after-task-N --repeat 3 --against hardening-start`. The behaviour digest must be identical; a slowdown over 10% needs a note in the ledger.
- Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Plain, short sentences in docs and docstrings: the user is not a native English speaker.

## Findings this plan answers

| # | Finding | Task |
|---|---------|------|
| 1 | `inspire_deck` and `teleport_deck` crash (`Deck` has no iteration, slicing or `copy`); `claws`/`void`/`death` return `None`; `push`/`pull` with range `'inf'` raise `TypeError` | 1 |
| 2 | The webs/venom check is pasted into six functions and never fires (a set is compared with a string); the `'traps'` typo | 2 |
| 3 | The card data are assumed by `hit_card` (a face for every life) and `revive_card` (face A is the start) but never checked | 3 |
| 4 | `play_card` changes its input deck; `Deck.game()` is recursive; `Deck(x)` leaves `cards` unset for a wrong `x`; stale module text | 4 |
| 5 | Win/loss is written twice (`game.py`, `autosolve.py`); `game_turns` is a module global; the engine has a `print` | 5 |
| 6 | The action log is display text built in the engine, mixed types (`None`, `[None]`, `(None,)`, `str`, `ReactionText`) | 6 |
| 7 | `hash_str` is recomputed on every read | 7 (measure first) |

## Carried over from earlier sessions

| Item | Status | What to do |
|------|--------|------------|
| Deferred review minors #6-#12 of the auto-solver review (`ReactionText` copy/pickle, `_mark_reaction` note, start deck not in `game_turns`, `get_unique_items` docstring, `deck.py` CRLF, study numbers) | **Fixed** in commit `4e2e92f` | Nothing. |
| Minor #10, second half: the `.vscode/settings.json` change in commit `db4d3ef` is unrelated to the solver work | Open, not code | Mention it in the pull request description if a PR is opened. |
| Engine-refactor "Out of scope": `'traps'` typo, webs/venom never firing | Open | Structure in Task 2; the rule decision stays in the characters plan (spider, vampire tasks). |
| Same list: `teleport_deck`, `inspire_deck`, the stubs `death_deck`/`void_deck`/`claws_deck`, `pull`/`push` with `'inf'` | Open | Task 1 (mechanical, no rule decision, except the one flagged in Task 1 Step 3). |
| Same list: double arrow (the inner loop uses up the `reversed` iterator, `[0]` on a possibly empty list), `resurrect` ignoring its target, `dodge_found` reflecting only the last card, the empty `condition()` | Open, **rules pending** | Not here. They are tracked by the characters plan (huntress and the other character tasks). Each already has a `# rules pending` mark or a note in `handybrawl.py`. |
| Auto-solver: speed-up target 2x reached 1.6x (accepted); Task 7 "scored policy" skipped by decision | Closed / own plan later | Nothing. |
| Legend/characters plan, Tasks 6, 9, 11, 13 (rules checks with the user) | Open | Not here. |
| Review items #6 (one targeting helper for all actions) and #8 (string literals vs the constants of `cardmodel.py`, duplicate `sections`/`lives`/`score` tables, `IMPLEMENTED` vs the handler registry) | Deliberately deferred | Wait until the characters 10-36 show what a targeting helper must do. Writing it now would be a guess. |

## Review Focus

- A hero card on top with a card behind it that has a feature (`webs`, `venom`, `trap`): no crash, the hero's actions still appear, exactly as today. Pinned in Task 2.
- Any registered action name called on any legal deck, top card hero or monster: a list of decks or `NotImplementedError`, never `TypeError`, `AttributeError` or `None`. Pinned in Task 1.
- A very long game (thousands of turns, `max_turns` large): no `RecursionError` from `Deck.game()`. Pinned in Task 4.
- Two games in one process, one after the other and one inside the other (the solver calls `game.order_menu` while a game is open): no shared visited-deck state. Pinned in Task 5.
- A deck made from something that is neither a hash nor a list: a readable `TypeError`, not a deck with no `cards`. Pinned in Task 4.

## File Structure

- Modify: `handybrawl.py` (Tasks 1, 2, 4, 5, 6), `registry.py` (Task 2), `cardmodel.py` (Tasks 2, 3), `deck.py` (Tasks 4, 6, 7), `game.py` (Task 5), `autosolve.py` (Task 5), `simulate.py` (Tasks 5, 6), `play_a_game.py` (Tasks 5, 6), `display.py` (Task 6).
- Create: `events.py` (Task 6), `tests/test_handlers_smoke.py`, `tests/test_feature_gate.py`, `tests/test_card_invariants.py`, `tests/test_engine_purity.py`, `tests/test_events.py`.
- Modify tests: `tests/test_game_bookkeeping.py`, `tests/test_game_module.py`, `tests/test_registry.py` where a moved name is used.
- Create (ledger): `.superpowers/sdd/2026-12-27-engine-hardening/progress.md` (gitignored; one line per task and per ruling, like the ledger of the other plans).

---

### Task 1: Actions that crash on a real deck

**Files:**
- Modify: `handybrawl.py` (`inspire_deck`, `teleport_deck`, `death_deck`, `void_deck`, `claws_deck`, `_play_push`, `_play_pull`, module text)
- Test: `tests/test_handlers_smoke.py`

**Interfaces:**
- Consumes: `registry.HANDLERS`, `registry.play_action(deck, action, actor=0)`, `cardmodel.ACTION_SPECS`, `Deck.cards`, `hb.make_next(d) -> Deck`, `Deck.add_action(list)`.
- Produces: `hb._range_of(amount: int | str, d: Deck) -> int` (`'inf'` becomes `len(d) - 1`, an int stays); `hb._tail(d: Deck, i: int) -> Deck` (a fresh `Deck` of copies of `d.cards[i:]`); every handler returns `list[Deck]` or raises `NotImplementedError`.

- [x] **Step 1: Write the failing tests** in `tests/test_handlers_smoke.py`.
  - `test_every_handler_gives_decks_or_not_implemented`: for each `name` in `registry.HANDLERS`, build one `Action` from `ACTION_SPECS[name]` for every combination of one amount kind (`1` for `int`, `'inf'`, `'any'`, `'all'`, `None`) and every target in the spec, and run `play_action` on `Deck('1A6A2A7A3A')` (hero on top) and `Deck('6A1A7A2A3A')` (monster on top). Assert the result is a `list` of `Deck`, or that `NotImplementedError` was raised. Collect all failures in one list and assert it is empty, so one run shows every crash.
  - `test_stubs_are_refused_readably`: `claws`, `void`, `death` raise `NotImplementedError` with the action name in the message (`match="'claws'"` and so on).
  - `test_push_and_pull_accept_inf`: `play_action(Deck('1A6A2A'), Action('push', 'inf', 'enemy'))` and the same for `'pull'` return a list; with `'inf'` the result equals the result with the integer `len(deck) - 1`.
  - `test_teleport_swaps_two_allies`: build one hero card with `cardmodel.card(...)` whose only action is `teleport('ally')`, monkeypatch `cards.CARDS` the way `tests/rules/test_warrior_ogre_actions.py` does (read its first 60 lines for the pattern), deck of three hero cards; assert the outcomes contain the decks with each pair of ally positions swapped, and that every such outcome has a non-empty `actions`.
  - `test_inspire_runs_the_other_card_and_terminates`: a hero card whose row is `inspire(ALLY)` on top of a hero card whose row is `hit(1, ENEMY)`, a monster below; assert it returns decks (no `RecursionError`: the top card must not inspire itself) and that the result contains the deck where the monster card is wounded.
  - `test_inspire_leaves_the_cards_above_the_inspired_one_untouched`: the cards above the inspired card are in the outcome in their old order and faces.
  *(Done. Note: the monkeypatch pattern named in the plan is not in `test_warrior_ogre_actions.py`; I used `monkeypatch.setitem(cards.CARDS, ...)` with made-up cards 91 and up. The amount combinations are only the kinds the spec allows (a hit with `'all'` is not a real card). Extra tests: `_range_of`, `_tail`, the teleport text in a menu line, and a teleport that leaves the start deck alone.)*
- [x] **Step 2: Run to see them fail.** Run: `.venv/Scripts/python -m pytest tests/test_handlers_smoke.py -v`. Expected: FAIL with `TypeError: 'Deck' object is not iterable`, `AttributeError: ... 'copy'`, `None` results, and `TypeError` for `'inf'`.
  *(Done. RED: 12 of 12 failed before the code change, as expected.)*
- [x] **Step 3: Implement.**
  - `teleport_deck(d, t) -> list[Deck]`: for each allowed pair `(i, j)` (the loop and the `t` conditions stay as they are), `d_new = make_next(d)`, swap `d_new.cards[i]` and `d_new.cards[j]`, `d_new.add_action([f'{i}<->{j}'])`. Remove the dead `if i < j` (it repeats the range).
  - `inspire_deck(d, t='enemy') -> list[Deck]`: same loop, but start at index 1 (the text of the rule is "other closest ally card": the top card never inspires itself; **rules pending**, the characters plan confirms it with the user for the huntress). For each `i` build `tail = _tail(d, i)`, run `play_card(tail)`, and for each outcome build the result as `make_next(d)` with `cards = [copy of d.cards[:i]] + outcome.cards` and `actions = outcome.actions`. Skip a result equal to `d` (`deck_changed(d, d_new, 0)` is False). The monster stops after the first card `i` (as today).
  - `_range_of(amount, d)` and use it in `_play_push` and `_play_pull` (`move_deck(d, r=_range_of(a.amount, d), ...)` and `-_range_of(...)`); `move_deck` itself is unchanged.
  - `death_deck`, `void_deck`, `claws_deck`: `raise NotImplementedError(f'The action {name!r} is not implemented yet.')`. Check the registered handlers `_play_death/_play_void/_play_claws` still say `# rules pending`.
  - Check `display.py`/`play_a_game.menu_action_text` renders the text `'i<->j'` without an error (see `tests/test_display_actions.py` for the format; add one case there if the renderer would fail on it).
  *(Done. Note: two findings. (1) `_front_card_blocks` crashed with `IndexError` on a one card deck, which an inspire of the last card makes (the tail has one card). It now returns False for a deck of fewer than two cards; the rule is unchanged (`# rules pending` stays). (2) `menu_action_text` already shows `'i<->j'` without an error, so `tests/test_display_actions.py` is not changed; the case is in `test_handlers_smoke.py`. The stub functions use the literal name in the message, not `{name!r}`.)*
- [x] **Step 4: Run the tests and the full gate.** Expected: the new tests PASS; the gate of "Global Constraints" is green and `compare.py --check` is identical (no card 1-9 reaches these functions).
  *(Done. 316 tests pass; ruff, `compare.py --check`, `--replay` and the simulate verify are green; baselines identical.)*
- [x] **Step 5: Commit:** `git add handybrawl.py tests/test_handlers_smoke.py` (and `tests/test_display_actions.py` if changed), `git commit -m "fix: inspire, teleport, push/pull with inf and the stub actions no longer crash on a real deck"`.
  *(Done. Committed.)*

### Task 2: One gate for the webs and venom features

**Files:**
- Modify: `cardmodel.py`, `registry.py`, `handybrawl.py` (remove six preambles and `_front_card_blocks`), `docs/extending-the-engine.md` (section "A new feature")
- Test: `tests/test_feature_gate.py`

**Interfaces:**
- Consumes: `Deck.side(i)`, `Deck.section(i).features`, `Action.name`.
- Produces: `cardmodel.ROTATION_ACTIONS: frozenset[str]` = `hit, arrow, maneuver, heal, resurrect, fireball, ablaze` (the actions that webs stops; from the card text in the docstrings of `handybrawl.py`); `cardmodel.POSITION_ACTIONS: frozenset[str]` = `delay, quicken, teleport` (venom); `cardmodel.FEATURE_STOPS: dict[str, frozenset[str]]` = `{'webs': ROTATION_ACTIONS, 'venom': POSITION_ACTIONS}`; `registry.feature_in_front(deck, feature: str) -> bool`; `registry.is_stopped(deck, action_name: str) -> bool`. `play_action` returns `[]` when `is_stopped` is true.

- [x] **Step 1: Write the failing tests** in `tests/test_feature_gate.py` (monkeypatch `cards.CARDS` for a synthetic deck with a `webs` card and a `venom` card behind a hero top card, as in `tests/rules/test_warrior_ogre_actions.py`).
  - `test_feature_stop_tables`: every name in `ROTATION_ACTIONS | POSITION_ACTIONS` is a key of `ACTION_SPECS`; `FEATURE_STOPS` keys are in `cardmodel.FEATURES`.
  - `test_a_stopped_hero_action_gives_no_decks` (monkeypatch `registry.feature_in_front` to return `True` for `'webs'`): hero on top, `hit`, `maneuver`, `heal` give `[]`; `delay` is not stopped by webs; `rotate` is never stopped.
  - `test_venom_stops_position_actions_only`: the same with `'venom'`: `delay`, `quicken`, `teleport` give `[]`, `hit` does not.
  - `test_a_monster_on_top_is_never_stopped`: the same patch, monster on top: the result is the same as with no patch.
  - `test_the_gate_is_inert_today`: with the real predicate, for the four decks of `tests/baseline` and a deck with a `webs` card behind a hero, the outcomes equal the outcomes before this task (compare to `tests/engine_order_reference.json` through the existing equivalence test; here assert `feature_in_front(deck, 'webs')` is `False` for a section whose `features == frozenset({'webs'})`, with the comment `# rules pending: today's behaviour is kept`).
  *(Done. RED: the test module failed to import (`FEATURE_STOPS` missing). Note: the tests use real cards (1, 2 and 27, which has a `webs` card on face A) and `monkeypatch.setattr(registry, 'feature_in_front', ...)`, not a synthetic `cards.CARDS`. Extra test: `feature_in_front` and `is_stopped` on a one card deck are False.)*
- [x] **Step 2: Run to see them fail** (names missing).
  *(Done. Same RED as step 1: the names were missing.)*
- [x] **Step 3: Implement.** `feature_in_front` keeps today's result: `deck.section(1).features == feature` (a frozenset is never equal to a str, so it is always `False`), marked `# rules pending: the characters plan decides the rule (then: feature in features)`. `is_stopped(deck, name)` is true when `deck.side(0) == 'hero'` and any `feature` in `FEATURE_STOPS` has `name in FEATURE_STOPS[feature]` and `feature_in_front(deck, feature)`. This is the same condition the six preambles had (the top card is a hero; the card behind has the feature), for every actor. Delete the six preambles (`adjust_deck`, `hit_deck`, `revive_deck`, `maneuver_deck`, `arrow_deck`, `teleport_deck`) and `_front_card_blocks`; delete their wrong comments ("venom" in the webs functions). Move `_trap_triggers` next to nothing else: keep it, keep the `'traps'` typo and mark it `# rules pending` (it is the old behaviour; the characters plan decides). Update the section "A new feature" of `docs/extending-the-engine.md`: a feature that stops actions is added to `FEATURE_STOPS`.
  *(Done. Notes: (1) `feature_in_front` keeps the guard of Task 1 (fewer than two cards gives False), because `_front_card_blocks` is deleted. (2) `play_action` looks up the handler first and then the gate, so a stopped `fireball` or `ablaze` still says "not implemented" as before. The gate costs one set lookup (`_STOPPABLE`) for the other actions. (3) `hit_deck` and `teleport_deck` still read `first_card_type`, so that line stays there. (4) `tests/test_deck_accessors.py` now calls `registry.feature_in_front`. (5) `_trap_triggers` keeps the `'traps'` typo, now marked `# rules pending` on the line.)*
- [x] **Step 4: Run the full gate** with `compare.py --check` and the speed gate. `play_action` is the hottest call: the gate must cost one set lookup; if the speed gate fails by more than 10%, precompute `is_stopped` only for decks whose second card has a feature (`deck.section(1).features` non-empty first).
  *(Done. 323 tests pass, ruff, `compare.py --check`, `--replay` and the simulate verify exit 0, baselines identical. Speed gate: all three workloads "same (within 3 %)", digests identical, so no precompute was needed.)*
- [x] **Step 5: Commit:** `git add cardmodel.py registry.py handybrawl.py docs/extending-the-engine.md tests/test_feature_gate.py` and `git commit -m "refactor: one gate in play_action for the webs and venom features, the six copies removed"`.
  *(Done. The commit is the one that contains this line.)*

### Task 3: Check the card data that the engine relies on

**Files:**
- Modify: `cardmodel.py` (`validate_card`), `tests/test_cards_data.py` or create `tests/test_card_invariants.py`
- Create (only if the check finds cards): `docs/rules/card-data-findings.md`

**Interfaces:**
- Consumes: `cards.CARDS`, `cardmodel.validate_card(card) -> list[str]`.
- Produces: two new problems in `validate_card`: `"card N: face A must be healthy (a revive returns the card to A)"` and `"card N: the faces must show every life (healthy, wounded, exhausted)"`.

- [x] **Step 1: Write the failing test** `test_every_card_has_a_healthy_start_face_and_every_life` in `tests/test_card_invariants.py`: for every card in `cards.CARDS`, `validate_card(card)` has no problem that contains `'must be healthy'` or `'every life'`. Add a second test with a hand-made card whose face A is wounded: `validate_card` reports both new texts for suitable bad cards. *(Done. Note: the file is `tests/test_card_invariants.py`; a third test checks that a card with every life passes.)*
- [x] **Step 2: Run it.** The hand-made-card test fails (no check yet). Run the first test after Step 3; if it reports real cards, go to Step 4. *(Done. Note: RED was the hand-made-card test; the real-card test passed before the check existed.)*
- [x] **Step 3: Implement** the two checks in `validate_card`. *(Done. Note: the full suite then showed 10 failures, see Step 4.)*
- [x] **Step 4: If a real card fails:** do NOT change the card data (the data of the cards 10-36 may come from the older v2.3 cards; the user checks them against the book in the characters plan). Write each failing card and the problem text into `docs/rules/card-data-findings.md` (plain sentences), put the card numbers in an explicit `UNCHECKED = {...}` set in the test with a comment that points to that file, and continue. A failure in a card 1-9 is a stop: report it, it would change the baselines. *(Done. Note: cards 31, 33, 35, 36 lack the wounded or exhausted life; findings in `docs/rules/card-data-findings.md`, `UNCHECKED = {31, 33, 35, 36}`. No card 1-9 fails. Also changed: `test_every_card_is_valid` in `tests/test_cards_data.py` ignores the two new problems for the `UNCHECKED` cards, and the hand-made cards in `tests/test_cardmodel.py` and `tests/test_extension_path.py` now have a wounded face B and an exhausted face C.)*
- [x] **Step 5: Run the full gate and commit:** `git add cardmodel.py tests/test_card_invariants.py` (+ the findings file) and `git commit -m "test: the card data must have a healthy start face and every life (hit_card and revive_card rely on it)"`. *(Done. Note: the commit also holds the three edited test files.)*

### Task 4: An engine that does not change its input, and a deck that fails early

**Files:**
- Modify: `handybrawl.py` (`play_card`, module text), `deck.py` (`Deck.__init__`, `Deck.game`)
- Test: `tests/test_engine_purity.py`

**Interfaces:**
- Consumes: `hb.make_next(d) -> Deck`, `Deck.prev`, `Deck.actions`.
- Produces: `hb.play_card(d)` never changes `d.cards`, `d.actions` or `d.prev`; `Deck.game() -> list[Deck]` unchanged result, iterative; `Deck(x)` raises `TypeError(f'A deck is made from a hash (str) or a list of cards, not {type(x).__name__}')` for any other `x` (`None` stays allowed, it makes an empty deck).

- [x] **Step 1: Write the failing tests** in `tests/test_engine_purity.py`.
  *(Done. Note: the 24 permutations of 1, 2, 6, 7 already pass today, so the test could not fail first. Added a second test with decks that do fail today: 6A, 1B, 2C, 6A7A8A, 6C7A8A, 6A7A9A. RED: 4 of the 6 new tests failed.)*
  - `test_play_card_does_not_change_its_input`: for every permutation of the cards `[1, 2, 6, 7]` (24 decks, each `A` face), snapshot `(copy.deepcopy(d.cards), list(d.actions), d.prev)`, call `hb.play_card(d)`, assert the snapshot is unchanged. Expected today: FAIL for the decks where no row changes anything (`play_card` adds `(None,)` to the input deck).
  - `test_deck_game_is_iterative`: a chain of 5,000 decks linked by `prev`; `chain_end.game()` returns 4,999 decks (no `RecursionError`), the first element is `chain_end.prev`; a 3-deck chain gives the same list as before (build the expected list by hand).
  - `test_a_wrong_deck_parameter_is_refused`: `Deck(5)` and `Deck(('1A',))` raise `TypeError` with the words "hash" and "list".
- [x] **Step 2: Run to see them fail.**
  *(Done.)*
- [x] **Step 3: Implement.**
  *(Done. Note: `make_next(d)` is wrong here. It drops `d.actions`, and the golden transcripts and `compare.py --check` differed (the old code showed the actions of the previous turn, for example `5->4`, where the copy showed `(None,)`). Used `make_copy(d)` instead: same cards, actions and prev, so every result is identical. `Deck(None)` now also sets `cards = []`.)*
  - In `play_card`, the two places that call `d.add_action([(None,)])` on a deck that may be the input itself (`decks_new_j` equal to `decks == [d]`, and `decks_new_i = [d]`): replace the input by `make_next(d)` first, add the action to the copy. The cards of the copy equal those of `d`, so the menu texts and hashes stay identical; the outcome is a new object, not `d`. If `compare.py --check` or the golden transcripts differ, stop (see Global Constraints).
  - `Deck.game()`: a loop over `prev` that builds the same list in the same order (`[prev, prev.prev, ...]`); keep the method name and the result type.
  - `Deck.__init__`: the `TypeError` above.
  - Fix the stale module text of `handybrawl.py` ("a list with lists from top to bottom" -> the deck is a `deck.Deck` whose `cards` is a list of `[number, face]` pairs).
- [x] **Step 4: Run the full gate and the speed gate.**
  *(Done. 332 passed, ruff clean, check, replay and simulate verify exit 0, bench digests identical, no slowdown.)*
- [x] **Step 5: Commit:** `git add handybrawl.py deck.py tests/test_engine_purity.py` and `git commit -m "fix: play_card leaves its input deck alone, Deck.game is iterative, Deck refuses a wrong parameter"`.
  *(Done.)*

### Task 5: One source for win/loss and for the visited decks

**Files:**
- Modify: `game.py`, `autosolve.py`, `handybrawl.py` (remove `game_turns`, `recreate_game`, `report_game_status`), `play_a_game.py`, `simulate.py`, `tests/test_game_bookkeeping.py`, `tests/test_solver.py` (comment), `tests/test_game_module.py`
- Test: `tests/test_game_module.py`

**Interfaces:**
- Consumes: `hb.walk_chain(turns: dict, last: str) -> tuple[list[str], bool]` (stays in `handybrawl.py`).
- Produces: `game.outcome_of(status: dict) -> str | None` (`'win'` when `monster == 0 and hero > 0`; `'loss'` when `hero == 0` or `monster == 0` otherwise; `None` while the game goes on: book p. 5, all cards exhausted is a loss); `GameResult.visited: dict[str, str]` (result hash -> origin hash, the old `game_turns`); `Menu.visited: dict[str, str]` (the same dict object, so a listener can report a chain in the middle of a game); `play_a_game.report_game_status(visited, last)` (the `print` moves out of the engine).

- [x] **Step 1: Write the failing tests** in `tests/test_game_module.py`.
  - `test_outcome_of`: `{'hero': 2.0, 'monster': 0.0}` -> `'win'`; `{'hero': 0.0, 'monster': 0.0}` -> `'loss'`; `{'hero': 0.0, 'monster': 1.5}` -> `'loss'`; `{'hero': 1.0, 'monster': 1.0}` -> `None`.
  - `test_autosolve_uses_the_game_rule`: `autosolve.outcome is game.outcome_of` (or the name `autosolve.outcome` no longer exists and `autosolve` imports `game.outcome_of`; pick one and test it).
  - `test_two_games_do_not_share_visited_decks`: play two different start decks one after the other with a first-choice policy; assert `r1.visited` and `r2.visited` are different dict objects and `r1.visited` did not grow during game 2. Add a case that calls `game.order_menu` and `autosolve.solve` in the middle of a `play()` (inside `choose`) and asserts the open game's `visited` is unchanged.
  - `test_hb_has_no_module_level_game_state`: `not hasattr(hb, 'game_turns')`.
  *(Done. Note: `test_autosolve_uses_the_game_rule` uses the second form: `autosolve.outcome` no longer exists (`not hasattr`) and `autosolve.game is game`; the solver calls `game.outcome_of`. Extra tests: the menu and the result share one dict, and a game inside a game (a menu build, `autosolve.solve` and a second `play`) leaves the open game's `visited` alone.)*
- [x] **Step 2: Run to see them fail.**
  *(Done. 6 failed, 8 passed.)*
- [x] **Step 3: Implement.** `play()` keeps a local `visited` dict (same logic as `hb.game_turns`, including the quirk that the start deck is not recorded: `autosolve.py` module text depends on it, keep that text true). Put it in `Menu` and `GameResult`. `simulate.py` reads `result.visited` instead of `hb.game_turns`. `play_a_game.py` (the two `hb.report_game_status(hb.recreate_game(...))` calls) uses `hb.walk_chain(menu.visited, ...)[0]` and its own `report_game_status`. Rewrite `tests/test_game_bookkeeping.py::test_recreate_game_stops_on_a_circle` to the `walk_chain` form (the circle case is already in `test_walk_chain_cuts_a_circle`; keep the subprocess test only if it still tests something) and fix the comment in `tests/test_solver.py:54`.
  *(Done. Note: `test_recreate_game_stops_on_a_circle` was replaced by `test_report_game_status_stops_on_a_circle` (it calls `play_a_game.report_game_status` with a circle); the subprocess test tested only the removed `hb.recreate_game`, so it is gone. `Menu.visited` has a default so `game.Menu(...)` with five arguments still works.)*
- [x] **Step 4: Run the full gate**, including `tests/golden` (`play_a_game.py` output must be byte-identical) and `compare.py --replay`.
  *(Done. 338 passed, ruff clean, golden transcripts, check, replay and simulate verify identical, bench digests identical, no slowdown: simulate20 1.06x faster, solve5 same within 3 %.)*
- [x] **Step 5: Commit:** `git add game.py autosolve.py handybrawl.py play_a_game.py simulate.py tests/` and `git commit -m "refactor: one rule for win and loss, the visited decks belong to the game, no print in the engine"`.
  *(Done.)*

### Task 6: Structured action events

**Files:**
- Create: `events.py`
- Modify: `handybrawl.py` (every `add_action` call, `ReactionText`, `_mark_reaction`, `play_card` squash), `deck.py` (`is_pass`), `game.py` (`turn['menu']` copy), `display.py`, `play_a_game.py` (`menu_action_text`, `build_actions_to_deck`), `simulate.py`, `compare.py` (only if it reads action text)
- Test: `tests/test_events.py`

**Interfaces:**
- Produces in `events.py`: `@dataclass(frozen=True) class Event` with fields `kind: str` (one of `'move_up'`, `'move_down'`, `'rotate'`, `'hit'`, `'revive'`, `'swap'`, `'none'`), `card: int | None = None`, `to: int | None = None`, `reaction: str | None = None` (`'block'`, `'dodge'` or `None`; this replaces `ReactionText.kind`); `Event.text -> str` is **exactly** the string the engine builds today (`'3<-1   '`, `'   1->3'`, `' ⟳ 2'`, `' ✱ 2'`, `' + 2'`); `str(event) == event.text`. `Deck.actions` is a `list[Event]`; the "do nothing" outcome has `actions == [Event('none')]` and `Deck.is_pass` tests `kind == 'none'`.

- [x] **Step 1: List every reader and writer** of `.actions`: `grep -n "\.actions\|add_action\|ReactionText\|is_pass" *.py tests/*.py tests/*/*.py`. Write the list into the ledger. This task changes the representation behind a fixed text; the list is the checklist.
  *(Done. The list is in the task 6 report; the readers outside the plan's list were `tests/test_display_actions.py`, `tests/test_registry.py`, `tests/test_engine_speed_equivalence.py` and `docs/extending-the-engine.md`. `display.py`, `simulate.py` and `compare.py` never read the actions of a deck.)*
- [x] **Step 2: Write the failing tests** in `tests/test_events.py`: `test_text_equals_the_old_strings` (one assertion per kind, with the exact strings above, a block `' ⟳ 2'` with `reaction='block'`); `test_event_is_hashable_and_copy_safe` (`copy.deepcopy`, `pickle` round trip equal); `test_every_outcome_of_the_baseline_decks_has_event_actions` (for the four decks of `tests/baseline`, `hb.play_card` outcomes have only `Event` items in `actions`); `test_menu_labels_are_unchanged` (`play_a_game.menu_action_text` gives the same label as before for a block, a dodge and the huntress maneuver rotation; take the expected labels from `tests/test_display_actions.py`).
  *(Done. RED: `ModuleNotFoundError: events`. Two tests were added: `test_the_plain_value_is_what_the_old_json_had` and `test_pass_is_the_event_none`. Note: the old log had two different "nothing" values, `None` (the pass option, `is_pass` is true) and `(None,)` (no action could be played, `is_pass` is false). One kind `'none'` cannot keep both, so the extra kind `'stay'` (text `'(None,)'`) was added. `'move_down'` is the move to a higher index (`'3<-1   '`), `'move_up'` the move to a lower index (`'   1->3'`).)*
- [x] **Step 3: Implement `events.py`**, then change the writers one function at a time in `handybrawl.py` (`move_card`, `rotate_card`, `hit_card`, `revive_card`, `teleport_deck`, the pass actions in `play_card`), running `.venv/Scripts/python -m pytest -q` after each. `_mark_reaction` sets `reaction=` with `dataclasses.replace`. Delete `ReactionText`.
  *(Done. The writers were changed one at a time with pytest after each; `play_card` squash needed no change (it only copies the events). `_mark_reaction` uses `dataclasses.replace`; `ReactionText` is deleted. The old tests that used `ReactionText` or the text strings now use `Event`.)*
- [x] **Step 4: Change the readers** (`display.py`, `play_a_game.py`, `game.py`, `simulate.py`): they print `str(event)` or `event.text`; the JSON written by `simulate.py` and read by `compare.py` must stay byte-identical, so serialise with `str(...)`. `compare.py --check` and `--replay` are the proof.
  *(Done. Note: only `play_a_game.menu_action_text` and `game.py` needed a change. The JSON is NOT made with `str(...)`: `str(None)` would write `"None"` instead of `null` and change the baselines. `Event.plain` gives the old value (`None`, `(None,)` or the text); `game.py` and the digest of `tests/test_engine_speed_equivalence.py` use it, so `tests/engine_order_reference.json` is unchanged.)*
- [x] **Step 5: Run the full gate, the speed gate and the slow tier.** `tests/golden/*` and `tests/baseline/*` must be unchanged (`git status` shows no change there).
  *(Done. 344 passed, slow tier 4 passed, ruff clean, check, replay and simulate verify exit 0, baselines, golden and the order reference unchanged. Bench against hardening-start: simulate20 1.04x slower, solve5_shortest 1.05x, solve5_safest 1.06x, digests identical; under the 10 % limit.)*
- [x] **Step 6: Commit:** `git add events.py handybrawl.py deck.py game.py display.py play_a_game.py simulate.py tests/test_events.py` (and `compare.py` if changed) and `git commit -m "refactor: the engine records structured events, the text is made by Event.text"`.
  *(Done.)*

### Task 7 (conditional): Cache the deck hash

**Do this task only if the measurement in Step 1 says so.**

**Files:**
- Modify: `deck.py`, `handybrawl.py` and `game.py` (the writers of `cards`)
- Test: `tests/test_engine_purity.py`

**Interfaces:**
- Produces: `Deck.set_face(i: int, face: str) -> None` and `Deck.set_cards(cards: list) -> None` as the only ways to change `cards` after the deck is published; `Deck.hash_str` is cached and cleared by them.

- [x] **Step 1: Measure.** `.venv/Scripts/python -m cProfile -s cumtime simulate.py --seed 2026 --decks 20 --policy random` (use `PYTHONIOENCODING=utf-8`). If `Deck.hash_str` (with `<listcomp>`) is under 10% of the run, write "skipped: hash_str is x%" in the ledger and stop here: a cache that needs every writer to call a method is not worth it for a small gain.
  *(Done. Note: measured by the controller: `Deck.hash_str` is 13% of the `simulate.py` run and 21% of all three bench workloads, over the 10% limit.)*
- [x] **Step 2: Write the failing test** `test_hash_str_follows_a_change`: read `d.hash_str`, call `d.set_face(1, 'B')`, assert the new hash; same for `set_cards`; and `test_no_direct_card_writes_left`: a test that greps the source files for `\.cards\[[^\]]*\]\[1\]\s*=`, `\.cards\s*=` and `\.cards\[[^\]]*:[^\]]*\]\s*=` outside `deck.py` and fails if it finds one (the writers are `hit_card`, `revive_card`, `rotate_card`, `move_card`, `teleport_deck`, `game.play`).
  *(Done. Note: the tests are in `tests/test_engine_purity.py`. The check for direct writes uses `ast`, not three regexes: it also finds tuple swaps (`a.cards[i], a.cards[j] = ...`), `del`, `+=`, `for` targets, list methods like `.cards.append(...)` and any `x[i][1] = ...`. It cannot see a write through an alias (`cards = d.cards` and then `cards.append(...)`) or `setattr`. RED: 4 tests failed before the code. A new test also checks that a move-up deck shares no card with its input.)*
- [x] **Step 3: Implement** the two methods and the cache, replace every direct write.
  *(Done. Note: `deck.py` caches `_hash` and has `set_face` and `set_cards`. Writers changed: `rotate_card`, `hit_card`, `revive_card`, `move_card` (both ways), `teleport_deck`, `inspire_deck`, `game.play`, and three test sites in two files. `move_card` going up now moves the cards of the new deck, not of the input, so the two decks share no card list (same values).)*
- [x] **Step 4: Run the full gate and the speed gate** (`bench.py --against hardening-start`): the digest identical, the time lower. If it is not lower, revert the task and write the numbers into the ledger.
  *(Done. Note: 350 passed, slow tier 4 passed, ruff clean, check, replay and simulate verify exit 0. Bench: simulate20 0.08 s (1.32x faster than hardening-start), solve5_shortest 0.56 s (1.12x faster), solve5_safest 4.47 s (1.12x faster); after-task-6 was 1.04x to 1.06x slower. Digests identical.)*
- [x] **Step 5: Commit:** `git add deck.py handybrawl.py game.py tests/test_engine_purity.py` and `git commit -m "perf: cache the deck hash, cards change only through Deck.set_face and Deck.set_cards"`.
  *(Done. Note: committed.)*
  *(Final review fix wave: inspire event numbers shifted to full-deck positions; move_up docstring example corrected.)*

---

## Self-Review

- **Findings coverage:** the seven findings of the table map to Tasks 1-7; the carried-over items are all either fixed (`4e2e92f`), assigned to a task, or assigned to the characters plan with the reason.
- **Rules:** the only new rule-like choice is the top card not inspiring itself (Task 1, flagged `rules pending`). The webs/venom rule keeps today's behaviour (Task 2).
- **Names across tasks:** `Event`, `Event.text`, `Deck.set_face`, `Deck.set_cards`, `game.outcome_of`, `GameResult.visited`, `Menu.visited`, `registry.is_stopped`, `registry.feature_in_front`, `cardmodel.FEATURE_STOPS`, `hb._range_of`, `hb._tail` are each defined in one task and used by name in later ones.
- **Order:** Task 6 uses `Menu`/`GameResult` from Task 5 and `make_next` copies from Task 4; Task 7 needs the writers listed in Task 6's reader list.
- **Known risk:** Task 4 makes `play_card` return a new object where it returned the input; the golden transcripts and `compare.py` are the proof that nothing visible changes.
