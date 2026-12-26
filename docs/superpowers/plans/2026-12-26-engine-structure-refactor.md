# Engine Structure Refactor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **This plan has one real stop:** Task 2, Step 6 (the typo `'eny'` on card 30 needs the user's decision). Ask in the "Rules-check style" of `2026-12-26-legend-study-other-characters.md`. Do not guess.

**Goal:** Make the engine and the card data easy to read and easy to extend (new actions, reactions, features, characters) without changing a single game result.

**Architecture:** (1) Remove dead code. (2) Describe the cards with small typed objects (`Action`, `Section`, `Card`) built by short constructors, checked against a table of known actions. (3) Read the cards through `Deck.side()`, `Deck.section()` and `Deck.is_ally()` instead of `cards[d.cards[i][0]][d.cards[i][1]][0]...`. (4) Replace the `switcher` of lambdas by a registry of named handlers that knows the acting card (`actor`). (5) Remove the small duplications (menu order, `recreate_game`, the "do nothing" test). It is a pure refactor: every baseline stays byte-identical.

**Tech Stack:** Python 3.14 in `.venv` (run as `.venv/Scripts/python` from the repo root), pytest, Git Bash on Windows. No new runtime dependency.

**Spec:** No spec file. The design comes from the code review of 2026-12-26 (this session). Related plans: `2026-12-26-legend-study-other-characters.md` (the characters, which this plan prepares) and `2026-12-26-auto-solver.md`.

## Global Constraints

- **No behaviour change.** `tests/baseline/*`, `tests/golden/*`, `tests/solver_reference/*` and `tests/engine_order_reference.json` are NOT re-recorded in this plan. A difference there is a bug of the refactor: fix the code, not the baseline.
- Never push. Never commit `gamerules/` or `.superpowers/`. Never edit or delete `tests/20*.txt`.
- Explicit `git add <paths>`; never `git add -A`. One commit per task (Task 3 and Task 4: one per batch, see there).
- Keep the line endings of every file you touch (`git ls-files --eol <file>`; `deck.py` is CRLF on purpose, see commit `c29af0e`).
- The engine is deterministic: never reintroduce `set()` ordering or `dict` order that depends on hashing.
- `cards.py` must not import the engine (`handybrawl.py`) or colorama: `handybrawl` imports `cards`, a cycle would break everything.
- Docs and messages: plain, short sentences (the user is not a native English speaker).
- Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- **Fast gate** (before every commit): `.venv/Scripts/python -m pytest -q`, then `.venv/Scripts/python compare.py --check` and `.venv/Scripts/python compare.py --replay` (both exit 0), then `PYTHONIOENCODING=utf-8 .venv/Scripts/python simulate.py --seed 2026 --decks 20 --policy random --verify` (exit 0).
- **Full gate** (end of every task from Task 2 on) = fast gate + `.venv/Scripts/python -m pytest -m slow -q` (about 1 minute).
- **Speed report** (end of every task, Tasks 1-6): `.venv/Scripts/python bench.py --label after-task-N --against start` (created in Task 1). It prints, for each workload, the seconds and the speed factor against the start, in words ("1.37x faster", "1.12x slower", "same (within 3 %)"). The factor is information for the user ("how much did this change the speed?"): copy the printed table into the body of the task's commit message, and say it in the hand-over message. It never fails a task by itself.
- **Speed gate** (Tasks 3, 4, 5, a guard on top of the report): no workload of `bench.py` may be more than 25 % slower than `start`. A slowdown above that is fixed or explained to the user before the commit (the user decides whether it is acceptable).
- **Behaviour check inside the report:** `bench.py` also stores a digest of each workload's result. If a digest differs from `start`, the speed numbers are void and the task has changed behaviour: that is a bug of the task.

## Review Focus

- A hash with cards of an unimplemented character (`10A6A11A7A12A8A13A9A14A`) is still refused at the start by `deck.validate_hash` with the same message, never in the middle of a game (Task 5 adds a second line of defence: `NotImplementedError`).
- `import cards` works alone (no engine, no colorama): a subprocess test (Task 2).
- The card data is never changed by playing: `repr(cards.CARDS)` is the same before and after 5 simulated games (Task 3).
- `copy.deepcopy` and `pickle` of a deck, its actions (`ReactionText`) and the new `Action`/`Section` objects still work (Task 5).
- `display.action_text` and `display.describe_card` never raise, also for an action with nested actions or an unknown name (Task 4).

## File Structure

- Create `bench.py` (Task 1): the stopwatch. Three fixed workloads, a result digest, and a table of speed factors between saved labels. Results go to `results/` (git ignores it); the final summary goes to `docs/study/2026-12-26-engine-refactor-speed.md`.
- Create `cardmodel.py`: the card vocabulary (constants, `Action`, `Section`, `Card`, `ACTION_SPECS`, the constructors, `validate_card`). One responsibility: what a card is made of. Imports nothing from the project.
- Create `registry.py`: `HANDLERS`, `handler()`, `play_action()`. Imports `cardmodel` only (and the `Deck` type for hints).
- Rewrite `cards.py`: data only, written with the constructors (`CARDS`).
- Modify `deck.py` (`side`, `section`, `is_ally`, `is_pass`), `handybrawl.py`, `game.py`, `display.py`, `characters.py`, `simulate.py`, `play_a_game.py`.
- Create `docs/extending-the-engine.md`, `docs/rules/pending-features.md` (the rule notes now in comments at the end of `handybrawl.py`).
- Tests: `tests/test_cardmodel.py`, `tests/test_cards_data.py`, `tests/test_deck_accessors.py`, `tests/test_registry.py`, `tests/test_extension_path.py`; edits in `tests/test_engine_speed_equivalence.py`, `tests/rules/test_warrior_ogre_actions.py`, `tests/test_characters.py`, `tests/test_display_actions.py`.

## Out of scope (belongs to the characters plan; each needs a rules decision)

`'traps'` typo and the never-firing `webs`/`venom`/`trap` checks (set compared with a string); `arrow_deck` double arrow (the inner loop uses up the `reversed` iterator); `teleport_deck` and `inspire_deck` (use `d.copy()`, `d[i]`, `d[i:]`, which `Deck` does not have); `pull`/`push` with range `'inf'` (`-'inf'` and `abs('inf')` raise `TypeError`); `resurrect` ignoring its target; `dodge_found` in `hit_deck` reflecting only the last card; the empty `condition()`, `death_deck`, `void_deck`, `claws_deck`. This plan keeps their behaviour exactly and marks the places `# rules pending`.

---

### Task 1: Dead code and stale text out of `handybrawl.py`

**Files:**
- Create: `bench.py`, `tests/test_bench.py`
- Modify: `handybrawl.py`, `deck.py`, `docs/rules/pending-features.md` (create)

**Interfaces:**
- Consumes: `autosolve.solve(hash, objective)`, `simulate.run(seed, decks, policy, max_turns, progress=False)`.
- Produces in `bench.py` (a command line tool, results in `results/`, which git ignores because the numbers belong to one PC):
  - `WORKLOADS: dict[str, Callable[[], object]]` with three entries: `simulate20` (`simulate.run(2026, 20, 'random', 200, progress=False)`), `solve5_shortest` (`autosolve.solve('1A6A2A7A3A', 'shortest')`), `solve5_safest` (the same, `'safest'`; about 6 s)
  - `best_of(repeat: int, fn) -> float`: the smallest of `repeat` wall-clock times (`time.perf_counter`)
  - `digest(result) -> str`: SHA-256 of the canonical JSON of the result (for `Solution` use `to_dict()`; for the games the list of dicts)
  - `factor_text(new: float, old: float) -> str`: `'1.37x faster'`, `'1.12x slower'`, or `'same (within 3 %)'` (the ratio `old/new`, two decimals)
  - CLI: `python bench.py --label NAME [--repeat 3] [--against LABEL] [--only WORKLOAD]` writes `results/bench-NAME.json` (seconds, digest, git commit, Python version, platform) and prints a table `workload | seconds | factor against LABEL | digest same?`; `python bench.py --table LABEL1 LABEL2 ...` prints the same data of several saved labels as a markdown table (the first label is the reference). Exit code 0 always, except an unknown label (2).
- Produces: a smaller `handybrawl.py` whose public names (used by other files) are unchanged: `play_card`, `play_action`, `get_status`, `back_shift`, `make_copy`, `make_next`, `game_turns`, `recreate_game`, `report_game_status`, `score`, `cards`, all `*_deck` functions that `play_action` calls.

- [ ] **Step 1: Build the stopwatch, then record the start.** Write `tests/test_bench.py` first: `test_factor_text` (`factor_text(1.0, 2.0) == '2.00x faster'`, `factor_text(2.0, 1.0) == '2.00x slower'`, `factor_text(1.0, 1.02) == 'same (within 3 %)'`); `test_digest_is_stable_and_sensitive` (equal results give equal digests, a changed field changes it); `test_bench_writes_a_result_file` (`main(['--label', 't', '--repeat', '1', '--only', 'simulate20', '--out-dir', str(tmp_path)])` writes `bench-t.json` with the keys `seconds`, `digest`, `commit`; `--out-dir` defaults to `results`). Run, expect FAIL; implement `bench.py`; run, expect PASS. Then, on the untouched engine, run the full gate and `.venv/Scripts/python bench.py --label start --repeat 3`. Close other heavy programs while measuring, and keep `--repeat 3` for every later label so that the numbers are comparable. Write the test count and the `start` table into the body of this task's commit message.
- [ ] **Step 2: Prove the code is dead.** Run `grep -rn --exclude-dir=.venv --include=*.py -E "intercept|iter_combs|check_cards_unique|get_deck_hash|rotate_card_to_section|top_number|top_face|def flip|hb\.flip" .` Expected: hits only in `handybrawl.py` and `deck.py` (definitions, docstring list, one comment), none in `tests/`, `autosolve.py`, `simulate.py`, `game.py`, `play_a_game.py`. If a hit is a real call, keep that function.
- [ ] **Step 3: Delete** the functions `intercept`, `iter_combs`, `check_cards_unique`, `get_deck_hash`, the stub `flip`, and `Deck.top_number`, `Deck.top_face`. Delete every `# @CountCalls` comment, the commented-out block in `hit_card`, and the "To optimize this function" todo in `play_card`. Replace the module docstring's function list (it names functions that no longer exist) by one paragraph: what the module does and where the actions are defined.
- [ ] **Step 4: Move the rule notes** at the end of `handybrawl.py` (pyromancer fire cost, fireball, ablaze, venomous, spider swarm, the two commented `webs` blocks) into `docs/rules/pending-features.md`, text unchanged, with one heading per feature. Delete them from the code.
- [ ] **Step 5: Run the full gate.** Expected: the test count of Step 1 plus the 3 new bench tests, all green, baselines unchanged. Then `python bench.py --label after-task-1 --repeat 3 --against start`.
- [ ] **Step 6: Commit:** `git add bench.py tests/test_bench.py handybrawl.py deck.py docs/rules/pending-features.md` and `git commit -m "refactor: remove dead code from the engine; add bench.py, a stopwatch with a behaviour digest"` (body: the `start` table and the factor table).

### Task 2: The card model, the typed card data, the validation

**Files:**
- Create: `cardmodel.py`, `tests/test_cardmodel.py`, `tests/test_cards_data.py`, `tests/fixtures/cards-v1.json` (temporary: deleted in Task 4)
- Modify: `cards.py` (rewritten)

**Interfaces:**
- Consumes: the old `cards` dict of `cards.py` (before this task).
- Produces in `cardmodel.py`:
  - constants `HERO='hero'`, `MONSTER='monster'`; lives `HEALTHY`, `WOUNDED`, `EXHAUSTED`; targets `ANY`, `ENEMY`, `ALLY`, `SELF`, `BOTH`, `ALL`, `HERO_TARGET` (the string `'hero'`); `INF='inf'`; `ANYWHERE='any'` (the range of heal, maneuver, inspire...).
  - `class Action(NamedTuple)`: `name: str`, `amount: int | str | None = None`, `target: str | None = None`, `then: tuple[Action, ...] = ()`. `then` holds the actions of a condition (`pay fire`, `count rage`, `wounded`, `swarm`). It stays a tuple, so `a[0]`, `a[1]`, `a[2]` and `name, *rest = a` keep working for plain actions.
  - `@dataclass(frozen=True) class Section`: `face: str`, `life: str`, `features: frozenset[str]`, `reactions: dict[str, tuple[Action, ...]]` (keys from `REACTIONS = ('shield', 'dodge', 'fire')`; a key with `()` means "has a block, no actions after the arrow"), `props: dict[str, object]` (card-specific values: `rage`, `type`), `rows: tuple[tuple[Action, ...], ...]`.
  - `@dataclass(frozen=True) class Card`: `number: int`, `name: str`, `side: str`, `sections: dict[str, Section]` (keys `'A'..'D'`).
  - `class ActionSpec(NamedTuple)`: `name`, `amounts: frozenset[str]` (kinds: `'none'`, `'int'`, `'inf'`, `'any'`, `'compare'` for `'>3'`), `targets: frozenset[str]`, `nested: bool`. `ACTION_SPECS: dict[str, ActionSpec]` lists exactly the vocabulary found in the current data (every action name, amount kind and target that occurs for it). `FEATURES`, `REACTIONS`, `PROPS`: the allowed names (`heavy venom webs trap`; `shield dodge fire`; `rage type`).
  - constructors, one line each, named like the action: `hit(range, target)`, `delay(n, target)`, `quicken(n, target)`, `push(n, target)`, `pull(n, target)`, `heal(target)`, `resurrect(target)`, `maneuver()`, `rotate()`, `flip()`, `arrow(n)`, `inspire(target)`, `teleport(target)`, `ablaze()`, `fireball()`, `claws(n, target)`, `void()`, `death()`, and the nested ones `pay_fire(cost, *then)`, `count_rage(threshold, *then)`, `wounded_count(threshold, *then)`, `swarm(*then)`; `sec(face, life, *rows, features=(), shield=None, dodge=None, fire=None, **props) -> Section` (a row is a list of actions); `card(number, name, side, A, B, C, D) -> Card`.
  - `validate_card(card: Card) -> list[str]`: the problems found, `[]` if the card is fine. It checks: four sections A-D; `life` and `side` known; features, reactions and props names known; every action (rows, reactions, `then`, recursively) has a known name, an allowed amount kind, an allowed target, and `then` only where `nested` is true.
  - `legacy_view(card: Card) -> dict`: the old shape (`{'header': {...}, 'A': (header_dict, row, ...), ...}`). TRANSITION ONLY: it keeps the engine and the tests running until Task 4. A self action (`rotate()`, `flip()`) is written back with amount `0` in rows, in `then` and in `fire`, and with amount `None` in `shield` and `dodge`, exactly as the old data spelled them.
- Produces in `cards.py`: `CARDS: dict[int, Card]` (36 cards) and, for the transition, `cards = {n: legacy_view(c) for n, c in CARDS.items()}`.

- [ ] **Step 1: Record the fixture from the OLD data, before any edit.** Add `tests/fixtures/cards-v1.json` with a one-off command: `.venv/Scripts/python -c "import json, cards; ..."` writing `json.dumps(obj, sort_keys=True, indent=1)` where sets become sorted lists and tuples become lists. Put the same conversion as `jsonable(obj)` in `tests/test_cards_data.py`.
- [ ] **Step 2: Write the failing tests.**
  - `tests/test_cardmodel.py`: `test_validate_accepts_a_good_card`; `test_validate_names_a_misspelled_target` (`Action('heal', 'any', 'eny')` inside a section: a problem string contains `'eny'`); `test_validate_rejects_nested_actions_on_a_plain_action`; `test_validate_rejects_an_unknown_reaction_name`; `test_every_action_spec_has_a_constructor` (`hasattr(cardmodel, name.replace(' ', '_'))` for the plain ones; the three conditions and `swarm` by their constructor names); `test_cards_import_is_standalone` (a subprocess runs `python -c "import cards, sys; assert 'handybrawl' not in sys.modules and 'colorama' not in sys.modules"`).
  - `tests/test_cards_data.py`: `test_every_card_is_valid` (parametrized over `CARDS`: `validate_card(card) == []`); `test_conversion_equals_the_v1_fixture` (`jsonable(cards.cards)` equals the fixture, except the entries in `INTENDED_DATA_FIXES`, a dict `{(number, face): reason}` that starts empty).
- [ ] **Step 3: Run them, expect FAIL** (`ModuleNotFoundError: cardmodel`).
- [ ] **Step 4: Implement `cardmodel.py`** per the Interfaces. `ACTION_SPECS`: first write the table from a script that scans the old dict and prints every `(name, amount kind, target)` it finds (scratchpad, not committed); review the output by eye, and leave the typo `'eny'` out of it.
- [ ] **Step 5: Convert `cards.py`.** Generate the new source with a one-off script in the scratchpad (read the old dict, print `card(...)` source, lines at most 120 characters, comments `# card N` kept), replace the file, keep a short module docstring that points to `cardmodel.py` and `docs/extending-the-engine.md` (Task 7). `rotate`, `flip` become `rotate()`, `flip()`. Cards with a `type={'werewolf'}` keep it as `props`.
- [ ] **Step 6: STOP, ask the user about `'eny'`.** Card 30, side B, row 2 reads `('heal', 'any', 'eny')`. Compare with the printed card in `gamerules/2.5_-_a4.pdf` (do not commit it). Candidates: `ENEMY` (cards 31, 32 heal an enemy), `ANY`, `ALLY`. Ask one question in the rules-check style (example deck `30B 6A 2A`, page/side, what the code has now, options). Apply the answer in `cards.py`, and put `(30, 'B'): 'typo eny, decided <date>'` into `INTENDED_DATA_FIXES`.
- [ ] **Step 7: Run the new tests, expect PASS. Run the full gate.** The baselines must not move (the engine still reads `cards`, now made by `legacy_view`). Then `python bench.py --label after-task-2 --repeat 3 --against start` (expected: same speed; the engine did not change). Put the table into the commit body.
- [ ] **Step 8: Commit:** `git add cardmodel.py cards.py tests/test_cardmodel.py tests/test_cards_data.py tests/fixtures/cards-v1.json` and `git commit -m "refactor: typed card data (Action, Section, Card), a table of known actions, a validation test"`.

### Task 3: `Deck.side()`, `Deck.section()`, `Deck.is_ally()` in the engine

**Files:**
- Modify: `deck.py`, `handybrawl.py`, `game.py`
- Test: `tests/test_deck_accessors.py`

**Interfaces:**
- Consumes: `cards.CARDS`, `cardmodel.Section`.
- Produces on `deck.Deck`:
  - `side(self, i: int = 0) -> str` ('hero' or 'monster' of card i)
  - `section(self, i: int = 0) -> Section` (the side of card i that is face up)
  - `is_ally(self, i: int) -> bool` (card i has the side of the top card)
  - in `handybrawl.py`: `_front_card_blocks(d: Deck, feature: str) -> bool`, which returns `False` always (see Step 3), and the `game.side_of` function is removed in favour of `Deck.side()`.

- [ ] **Step 1: Write the failing tests** in `tests/test_deck_accessors.py`: `test_side_and_section` (`Deck('1A6A').side() == 'hero'`, `.side(1) == 'monster'`, `.section(1).life == 'healthy'`, `Deck('1A6C').section(1).life == 'exhausted'`); `test_is_ally` (`Deck('1A6A2A').is_ally(2)` true, `.is_ally(1)` false); `test_front_card_rules_are_pending` (`hb._front_card_blocks(Deck('1A27A'), 'webs') is False`, with the comment "rules pending: the characters plan flips this once the user has decided the webs rule"); `test_card_data_is_not_changed_by_a_game` (`repr(cards.CARDS)` equal before and after `simulate.run(2026, 5, 'random', 200, progress=False)`).
- [ ] **Step 2: Run them, expect FAIL.**
- [ ] **Step 3: Implement the three methods** with plain dict lookups (`CARDS[number].side`, `CARDS[number].sections[face]`). In `handybrawl.py` collect the six checks that today compare `.get('feature')` (a set) with a string (`venom` in `adjust_deck`, `teleport_deck`; `webs` in `hit_deck`, `revive_deck`, `maneuver_deck`, `arrow_deck`) and the `'traps'` check in `adjust_deck` behind `_front_card_blocks()` and a sibling `_trap_triggers()`; both return `False` and carry `# rules pending: never fired before this refactor either`. Behaviour stays identical.
- [ ] **Step 4: Migrate `handybrawl.py` in two batches**, mechanical, no change of logic: batch A `get_status`, `hit_card`, `hit_deck`, `revive_deck`, `maneuver_deck`, `arrow_deck`; batch B `adjust_deck`, `move_deck`, `teleport_deck`, `inspire_deck`, `play_card`. Replace `cards[d.cards[i][0]]['header']['type']` by `d.side(i)`, `cards[d.cards[i][0]][d.cards[i][1]][0].get('life')` by `d.section(i).life`, `'shield' in ...` by `'shield' in d.section(i).reactions`, `'heavy' in ...get('feature', {})` by `'heavy' in d.section(i).features`, "same side as the top card" tests by `d.is_ally(i)`. After each batch: fast gate and commit (`refactor: engine reads cards through Deck.side/section (batch A)` ... `(batch B)`). `get_status` keeps its `_card_status` cache.
- [ ] **Step 5: Migrate `game.py`** (`side_of` becomes `d.side()`; keep `side_of` as a one-line alias only if a test imports it: `grep -rn side_of`).
- [ ] **Step 6: Run the full gate, then `python bench.py --label after-task-3 --repeat 3 --against start`** (speed gate applies). Fix any slowdown (a repeated `d.section(i)` in a loop: bind it to a local), run the report again, and put both tables (before and after the fix) into the commit body: the user wants to see what each change cost.
- [ ] **Step 7: Commit** the remaining files and tests: `git add deck.py handybrawl.py game.py tests/test_deck_accessors.py` and `git commit -m "refactor: Deck.side, Deck.section and Deck.is_ally; the engine no longer indexes the card dict"`.

### Task 4: The other readers of the card dict; remove the transition shim

**Files:**
- Modify: `display.py`, `characters.py`, `deck.py`, `play_a_game.py`, `cards.py`, `cardmodel.py`, `tests/test_engine_speed_equivalence.py`, `tests/rules/test_warrior_ogre_actions.py`, `tests/test_characters.py`, `tests/test_display_actions.py`
- Delete: `tests/fixtures/cards-v1.json`, and in `tests/test_cards_data.py` the test `test_conversion_equals_the_v1_fixture` (with `jsonable`).

**Interfaces:**
- Consumes: `cards.CARDS`, `Card`, `Section`, `Action` from Task 2.
- Produces: no module reads the old dict any more; `cards.cards` and `cardmodel.legacy_view` are gone. `display.action_text(action)` prints nested actions as `pay fire 2 -> ✱ hit 3 any` (a `then` after ` -> `, joined by `, `).

- [ ] **Step 1: Find every reader:** `grep -rn --exclude-dir=.venv --include=*.py -E "\bcards\[|hb\.cards|from cards import cards|\['header'\]" .` Expected before: hits in `display.py`, `characters.py`, `play_a_game.py`, `deck.py`, and the four test files named above.
- [ ] **Step 2: Write the failing display tests** in `tests/test_display_actions.py`: `test_action_text_shows_nested_actions` (`display.action_text(pay_fire(2, hit(3, ANY))) == 'pay fire 2 -> ✱ hit 3 any'`), `test_action_text_never_raises_for_an_unknown_action` (`Action('nope', 'x', 'y', then=(1,))` returns a str), `test_describe_card_uses_typed_cards` (the text of `describe_card([7, 'A'])` is unchanged: copy the current string from the existing test).
- [ ] **Step 3: Migrate the readers** (`CARDS[n].name`, `.sections[f].life`, `.features`, `.reactions`, `.rows`). `characters.py`: `CHARACTERS` built from `CARDS[n].name`. In the three rules/engine tests replace `hb.cards`/`cards[...]` by `cards.CARDS`.
- [ ] **Step 4: Delete the shim** (`cards = {...legacy_view...}`, `legacy_view`, the fixture and its test). Run the full gate, then `python bench.py --label after-task-4 --repeat 3 --against start` (speed gate applies; table into the commit body).
- [ ] **Step 5: Commit:** `git add display.py characters.py deck.py play_a_game.py cards.py cardmodel.py tests/fixtures tests/test_cards_data.py tests/test_engine_speed_equivalence.py tests/rules/test_warrior_ogre_actions.py tests/test_characters.py tests/test_display_actions.py` (`tests/fixtures` stages the deleted fixture) and `git commit -m "refactor: every reader uses the typed cards; remove the legacy dict shim"`.

### Task 5: Handler registry instead of the `switcher` of lambdas

**Files:**
- Create: `registry.py`, `tests/test_registry.py`
- Modify: `handybrawl.py`, `tests/rules/test_warrior_ogre_actions.py` (only if it calls `play_action` with tuples)

**Interfaces:**
- Consumes: `cardmodel.Action`, `ACTION_SPECS`.
- Produces in `registry.py`:
  - `Handler = Callable[[Deck, Action, int], list[Deck]]` (deck, action, `actor` = index of the card that acts)
  - `HANDLERS: dict[str, Handler]`
  - `handler(*names: str)` decorator, registers; a name registered twice raises `ValueError`
  - `play_action(deck, action, actor=0) -> list[Deck]`: raises `NotImplementedError(f"The action {name!r} is not implemented yet.")` for a name without a handler
  - in `handybrawl.py`: `play_reaction(d, actions, actor, kind) -> list[Deck]`: plays the actions after the arrow of a block or dodge of card `actor` one after the other (each action on every deck made so far) and marks the rotations with `_mark_reaction(kind)`. `hb.play_action` stays importable (re-exported).

- [ ] **Step 1: Write the failing tests** in `tests/test_registry.py`: `test_unknown_action_is_refused_readably` (`pytest.raises(NotImplementedError, match="'fireball'")` for `hb.play_action(Deck('1A6A'), Action('fireball', None, ANY))`); `test_every_action_of_an_implemented_character_has_a_handler` (all names in rows, reactions and `then` of `characters.implemented_cards()` are in `HANDLERS`); `test_handler_names_are_known_specs` (`set(HANDLERS) <= set(ACTION_SPECS)`); `test_duplicate_handler_name_is_refused`; `test_rotate_acts_on_the_actor` (`hb.play_action(Deck('1A6A2A'), rotate(), actor=2)` gives one deck with hash `1A6A2B`; with the default actor `1B6A2A`); `test_deepcopy_and_pickle_of_decks_and_cards` (an outcome deck of `hb.play_card(Deck('1A6A2A'))`, its `ReactionText` kind, and `cards.CARDS[1]` survive `copy.deepcopy` and `pickle`).
- [ ] **Step 2: Run them, expect FAIL.**
- [ ] **Step 3: Implement `registry.py`**, then in `handybrawl.py` replace `play_action`'s dict by one small named adapter per action, each decorated `@handler('hit')` and so on, in one section "the action table" (no lambdas). The adapters pass exactly what the lambdas passed (`pull` passes `-a.amount`, `resurrect` ignores its target: unchanged, see "Out of scope"). `rotate` rotates `actor`; `flip` and the conditions have no handler yet.
- [ ] **Step 4: Replace the six copies** of `play_action(d, (reactions[0][0], i, reactions[0][2]))` (in `move_deck`, `hit_deck` twice, `arrow_deck` twice) and their `if reactions[0][2] == 'self'` by `play_reaction(d, reactions, actor=i, kind=...)`. The result for one-action reactions (every card today) is identical.
- [ ] **Step 5: Run the full gate, then `python bench.py --label after-task-5 --repeat 3 --against start`** (speed gate applies). `compare.py --check` must stay identical, including the menu texts. Task 5 touches the hottest function (`play_action`): expect the registry lookup to be about as fast as the old dict; creating the dict of lambdas on every call is gone, so a speed-up is possible. Report the factor either way.
- [ ] **Step 6: Commit:** `git add registry.py handybrawl.py tests/test_registry.py` and `git commit -m "refactor: action handlers in a registry with an actor, readable error for an unimplemented action"`.

### Task 6: One source for the small rules of the menu

**Files:**
- Modify: `handybrawl.py`, `game.py`, `deck.py`, `simulate.py`, `autosolve.py` (only if it imports a moved name)
- Test: `tests/test_game_module.py`, `tests/test_game_bookkeeping.py`

**Interfaces:**
- Produces: `hb.menu_key(d: Deck) -> tuple` (public name of `_menu_key`); `Deck.is_pass -> bool` (the deck of "do nothing": `actions[0] is None`); `hb.walk_chain(turns: dict, last: str) -> tuple[list[str], bool]` (chain from the first to the last hash, and whether a circle was cut); `hb.recreate_game(d_hash)` returns `walk_chain(game_turns, d_hash)[0]`.

- [ ] **Step 1: Write the failing tests:** `test_order_menu_uses_the_engine_key` (a list of outcomes of `1A6A2A7A3A` ordered by `game.order_menu` equals the list ordered by `sorted(..., key=hb.menu_key, reverse=True)` with the "do nothing" deck moved to the front); `test_is_pass_marks_only_do_nothing` (exactly one outcome of `hb.play_card(Deck('1A6A2A'))` has `is_pass`); `test_walk_chain_cuts_a_circle` (`hb.walk_chain({'A': 'B', 'B': 'A'}, 'A') == (['B', 'A'], True)`; a plain chain gives `(..., False)`).
- [ ] **Step 2: Run them, expect FAIL.**
- [ ] **Step 3: Implement.** `game.order_menu` sorts by `hb.menu_key` (the hash tie-break is already the order `play_card` made, so the menu does not change), then moves the `is_pass` deck first. `game.py:87` and `simulate.py:80` use `is_pass`. `simulate.recreate_game` is removed and `simulate.play_game` calls `hb.walk_chain` (its docstring about "never returns" is stale: `hb.recreate_game` has had the circle guard since the review fixes). The JSON of the baseline keeps `null` for the do-nothing action: do not change `add_action([None])`.
- [ ] **Step 4: Run the full gate, then `python bench.py --label after-task-6 --repeat 3 --against start`.** `compare.py --check` identical.
- [ ] **Step 5: Commit:** `git add handybrawl.py game.py deck.py simulate.py tests` and `git commit -m "refactor: one menu key, Deck.is_pass, one walk of the game chain"`.

### Task 7: Extension guide and the proof that extension works

**Files:**
- Create: `docs/extending-the-engine.md`, `tests/test_extension_path.py`
- Modify: `README.md` (a link, and two typos: "Oth the other hand" and the double space in "The  application"; the sentence about implemented cards stays)

**Interfaces:**
- Consumes: `cardmodel.ACTION_SPECS`, `REACTIONS`, `PROPS`, `registry.HANDLERS`, `sec`, `validate_card`.
- Produces: the written checklist for a new action, reaction, feature, section property and character.

- [ ] **Step 1: Write the tests** (all use `monkeypatch`, nothing stays registered): `test_a_new_action_needs_a_spec_and_a_handler` (add `ActionSpec('shout', frozenset({'int'}), frozenset({ANY}), False)` to `ACTION_SPECS` and a handler returning `[d]` to `HANDLERS`; a section with `Action('shout', 1, ANY)` validates with `[]`; `hb.play_action(Deck('1A6A'), Action('shout', 1, ANY))` returns the handler's decks; without the spec `validate_card` names `'shout'`); `test_a_new_reaction_name_is_one_line` (add `'counter'` to `REACTIONS`; `sec('A', HEALTHY, counter=[rotate()])` validates; before the change it does not); `test_a_new_section_property_is_one_line` (add `'mana'` to `PROPS`; `sec('A', HEALTHY, mana=2)` validates); `test_a_condition_is_data` (`pay_fire(2, hit(3, ANY), rotate())` validates and has two nested actions).
- [ ] **Step 2: Run them.** They should PASS at once if Tasks 2 and 5 are right; a failure shows an extension point that is not really one: fix the model, not the test.
- [ ] **Step 3: Write `docs/extending-the-engine.md`** (plain words, under 80 lines): the five checklists (action: spec + constructor + handler + test; reaction: name in `REACTIONS` + the code that offers it; feature: name in `FEATURES`; property: name in `PROPS`; character: cards in `cards.py`, rules table in `docs/rules/<name>-check.md`, name into `characters.IMPLEMENTED` only after the rules check) with the exact file for each step, and a worked example of a nested condition (`pay fire`).
- [ ] **Step 4: Write the speed summary for the user.** Run `python bench.py --table start after-task-1 after-task-2 after-task-3 after-task-4 after-task-5 after-task-6` and save the markdown table, with two sentences of plain words (which task changed the speed, by what factor, and the machine and Python version from the result files), as `docs/study/2026-12-26-engine-refactor-speed.md`. Repeat `--label final` once on the finished branch and add it as the last column. Say the total factor in the hand-over message (start against final), also when it is a slowdown.
- [ ] **Step 5: Run the full gate. Commit:** `git add docs/extending-the-engine.md tests/test_extension_path.py README.md docs/study/2026-12-26-engine-refactor-speed.md` and `git commit -m "docs: how to extend the engine, with tests that prove the extension points"`.

### Task 8 (optional, ask the user first): checks that run by themselves

**Files:** Create `pyproject.toml` (ruff settings only), `.github/workflows/test.yml`.

- [ ] **Step 1: Ask the user** whether they want a linter and a GitHub Actions run. If not, skip the task.
- [ ] **Step 2:** `ruff check` with `select = ["E", "F", "B"]` and `line-length = 120`; run it, fix only real findings (unused imports, undefined names), no style rewrite. Add `ruff` to `requirements-dev.txt`.
- [ ] **Step 3:** the workflow runs `pytest -q` and `python compare.py --check` and `--replay` on `ubuntu-latest` and `windows-latest`, Python from `.python-version`. Do not push; the user does.
- [ ] **Step 4: Commit:** `git add pyproject.toml .github/workflows/test.yml requirements-dev.txt` and `git commit -m "chore: ruff and a test workflow"`.

### Task 9 (created after the gate; sketch only): game history out of `Deck`

`Deck.prev` and the recursive `Deck.game()` make `play_card` quadratic in the game length (the squash step calls `game()` for every outcome) and keep the whole history alive; `autosolve.after_turn` already cuts `prev` for that reason. After Task 7, measure `play_card` on a 150-turn game. Only if it matters: keep the chain in `game.play` (a list of the played decks) and let `play_card` take the chain of the current turn as an argument. The squashed `actions` lists are in every baseline menu, so this needs `compare.py --check` identical; write the real task then.

---

## Self-review notes (for the controller)

- Spec coverage: dead code (Task 1), card structure and extendability (Tasks 2, 7), side/section accessors (Task 3), the other readers (Task 4), `switcher` (Task 5), menu duplication and `recreate_game` (Task 6), tooling (Task 8), history out of `Deck` (Task 9, sketch). The bugs that need a rules decision are listed under "Out of scope".
- Type names used across tasks: `Action(name, amount, target, then)`, `Section(face, life, features, reactions, props, rows)`, `Card(number, name, side, sections)`, `ActionSpec`, `HANDLERS`, `handler`, `play_action(deck, action, actor=0)`, `play_reaction(d, actions, actor, kind)`, `Deck.side/section/is_ally/is_pass`, `hb.menu_key`, `hb.walk_chain`.
- The one deliberate data change is the `'eny'` fix (Task 2, Step 6); it touches card 30, which no deck can use yet, so no baseline moves.
