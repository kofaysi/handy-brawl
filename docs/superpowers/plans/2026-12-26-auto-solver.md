# Auto-Solver (Shortest and Safest Line) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **This plan has one real stop:** Task 4 (the feasibility gate) needs the user's decision. Tasks 5 and 6 are created or finished only after the user has answered.

**Goal:** The program solves a deck by itself and can play the solution: the line with the fewest turns (`shortest`) and the line that ends with the most hero life (`safest`), each marked as proven or not proven.

**Architecture:** A new module `autosolve.py` does a breadth-first search over decks (the deck hash is the whole state), with one global "seen" set and a parent map. The engine (`handybrawl.py`) stays the only source of the rules; `game.py` plays the found line through a `choose(menu)` function. The old depth-first solver `find_shortest_by_recursion.py` is not touched until the user decides (Task 6).

**Tech Stack:** Python 3.14 in `.venv` (`.venv/Scripts/python` from the repo root), pytest, Git Bash on Windows. No new dependency.

**Spec:** No spec file. The design is the section "Design" below; it comes from the conversation of 2026-12-26 with the user. The rules are the rulebook v2.5 in `gamerules/` (gitignored, never commit).

## Design

**Why this is a puzzle for one player.** The rulebook (p. 3) forces the monster: "you must pick the FIRST row of actions ... which when resolved would change the state of any other card", and it targets the closest or furthest card. All real choices (hero row, optional actions, targets, blocks, damage section) belong to the player. So "solving a deck" is a search for one player, not a game against an opponent. There is no luck in the game, so "safe" means only: the win that ends with the most hero life.

**Two objectives**
- `shortest`: the fewest turns to a win; among the wins of that turn count, the highest hero life.
- `safest`: the highest hero life at the win, over all wins that can be reached; among those, the fewest turns.

**The "this deck has been played already" question.** Two different things share the idea:
- `game.py` (a human or a policy plays): the rule is per game. It only stops the player from walking in a circle. Because the deck hash is the whole state and the game has no randomness, going back to a deck already seen in this game never helps a win. It is a heuristic, not a book rule, and it does not change any shortest or safest result.
- The old solver (`find_shortest_by_recursion.py`): the visited set is shared by all branches, but the depth-first search reaches a deck first by an arbitrary, often long path, and then refuses the later shorter path. That is why it is not exhaustive: measured on 2026-12-26, the 6-card deck `2A6A1A7A3A8A` has a win in 10 turns, the solver baseline says 11; the 5-card deck `1A6A2A8A3A` has a win with hero life 3.0, the baseline says 1.5.
- In a breadth-first search the same "seen" set is exactly right: the first visit of a deck is by a shortest path, so a later arrival can only be longer. This plan uses it that way.

**The size of the problem (measured on 2026-12-26 with the engine as it is).**

| deck | cards | decks reached (all) | time | first win | best hero at a win |
|---|---|---|---|---|---|
| `1A6A2A7A` | 4 | 5,780 | 0.9 s | 8 turns | 2.0 |
| `1A6A2A7A3A` | 5 | 116,738 | 15 s | 7 turns | 3.0 |
| `1A6A2A8A3A` | 5 | 116,774 | 17 s | 8 turns | 3.0 |
| `2A6A1A7A3A8A` | 6 | over 528,000 after 10 turns, not finished | 42 s | 10 turns | 2.0 (so far) |

Each extra card multiplies the numbers by about 4 to 5. A 9-card deck is probably out of reach for an exhaustive search in Python (hundreds of millions of decks). So every result has a `proven` flag, the search has a cap, and Task 4 asks the user what to do with the big decks. My calls (the user can change them): the default cap is 1,000,000 decks (about 250 MB); `safest` on 7 or more cards is expected to hit the cap.

## Global Constraints

- Never push. Never commit `gamerules/` or `.superpowers/`. Never edit or delete `tests/20*.txt`.
- Explicit `git add <paths>`; never `git add -A`.
- The engine is deterministic: never reintroduce `set()` ordering. Results must not depend on `PYTHONHASHSEED`.
- Baselines (`tests/baseline/*.json`) and golden transcripts (`tests/golden/*`) change only in a commit of their own ("re-record"), and only when the user decided it. A speed task must leave them byte-identical.
- Cards 1-9 only until the character plan says otherwise: `deck.validate_hash` is the gate (the solver calls it).
- Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Fast gate before every commit: `.venv/Scripts/python -m pytest -q` (127 tests at the start; this plan adds tests). Also `.venv/Scripts/python compare.py --check` and `--replay` exit 0, and `PYTHONIOENCODING=utf-8 .venv/Scripts/python simulate.py --seed 2026 --decks 20 --policy random --verify` exits 0. Slow tier: `.venv/Scripts/python -m pytest -m slow -q` (the old solver's 3 baselines, about 1 minute; must stay green until Task 6 says otherwise).
- User-facing text: plain, short sentences (the user is not a native English speaker).

## Review Focus

- A start deck that is already won or lost: the answer is 0 turns (a win) or "no win" (a loss), without playing a card.
- A deck with no reachable win: `found=False`, and `proven=True` only when the search really ran out of decks; when the cap stopped it, the text must say "not proven", never "no win exists".
- The cap or `max_depth` stops a search in the middle of a layer: no crash, no wrong claim of optimality (`proven=False`).
- Determinism: the same arguments give the same result, also with another `PYTHONHASHSEED`.
- A solution must replay: playing the chain through `game.play` ends with the predicted outcome, hero life and number of turns (the solver and the game loop agree, including turns that are played automatically).

---

## File Structure

- Create `autosolve.py` (search, `Solution`, `chooser`, CLI), `tests/test_autosolve.py`.
- Create `docs/study/2026-12-26-solver-state-space.md` (Task 4 numbers, Task 6 comparison with the old solver).
- Modify `handybrawl.py`, `deck.py` (Task 3 only, no change of behaviour), `README.md` (Task 6).
- Not touched: `find_shortest_by_recursion.py`, `tests/baseline/solver/*` (until Task 6).

---

### Task 1: The exact search, `shortest` and `safest`

**Files:**
- Create: `autosolve.py`, `tests/test_autosolve.py`

**Interfaces:**
- Consumes: `deck.Deck(hash)`, `deck.validate_hash(h) -> str` (raises `ValueError`), `handybrawl.play_card(d) -> list[Deck]`, `handybrawl.make_copy(d)`, `handybrawl.back_shift(cards)`, `handybrawl.get_status(d) -> {'hero': float, 'monster': float}`.
- Produces in `autosolve.py`:
  - `OBJECTIVES = ('shortest', 'safest')`, `DEFAULT_MAX_STATES = 1_000_000`.
  - `@dataclass(frozen=True) class Solution`: `start: str`, `objective: str`, `found: bool`, `proven: bool`, `turns: int | None`, `hero: float | None`, `monster: float | None`, `chain: tuple[str, ...]` (deck hashes from the start deck to the final deck, `()` if not found), `states: int` (distinct decks seen), `depth: int` (turns of the last layer that was expanded); `to_dict() -> dict` (JSON-ready, `chain` as a list).
  - `after_turn(d: Deck) -> Deck`: a copy of `d` with the top card sent to the bottom (`back_shift`), as `game.play` does after a choice.
  - `successors(d: Deck) -> list[Deck]`: `[after_turn(o) for o in hb.play_card(d)]`, in the engine's order.
  - `outcome(status: dict) -> str | None`: `'win'` if `monster == 0 and hero > 0`, `'loss'` if `hero == 0` or `monster == 0` otherwise, else `None` (the rule of `game.py`, book p. 5: all exhausted is a loss).
  - `solve(start_hash: str, objective: str = 'shortest', max_states: int = DEFAULT_MAX_STATES, max_depth: int | None = None) -> Solution`.
- Meaning of `proven`: the answer is the exact optimum of the objective (inside `max_depth`, when one is given). `shortest`: the layer of the first win has been expanded completely. `safest`: every layer has been expanded until no new deck was found. With `found=False`, `proven=True` means "no win exists (inside the bound)".

- [ ] **Step 1: Write the failing tests** in `tests/test_autosolve.py`:
  - `test_tiny_deck_matches_a_plain_search`: for `1A6A` and `1A2A6A`, `solve(h, 'shortest')` equals the result of `brute(h, limit)`, a test-local depth-first search WITHOUT any visited set that tries every path up to `limit` turns (use `limit=6` and `limit=3`, the measured first-win depths) and returns `(min_turns, max_hero_at_min_turns)`. Assert `turns == 6, hero == 0.5` for `1A6A` and `turns == 3, hero == 1.5` for `1A2A6A` (both measured by a plain search with the current engine on 2026-12-26; the test's own brute force must agree with them. The best hero life over ALL depths of `1A2A6A` is 2.0, which is what `safest` finds, not `shortest`).
  - `test_safest_matches_a_plain_search_inside_a_depth_bound`: `solve('1A6A2A', 'safest', max_depth=7)` equals `brute('1A6A2A', 7)` taken as `(max_hero, min_turns_at_max_hero)`; `proven is True`.
  - `test_known_numbers_of_the_5_card_deck`: `solve('1A6A2A8A3A', 'shortest')` has `turns == 8`; `solve('1A6A2A8A3A', 'safest').hero == 3.0` (about 17 s: mark `@pytest.mark.slow`).
  - `test_already_won_deck_needs_zero_turns`: take a won deck from `tests/rules/helpers.py` (a healthy hero card and an exhausted monster card, e.g. `1A6C`, check with `hb.get_status`); `turns == 0`, `chain == (hash,)`, `found and proven`.
  - `test_deck_without_a_win_is_proven_unwinnable_when_exhausted`: a deck whose search ends with no win (find one among the 3-4 card decks of cards 1-9 with `found=False`; if none exists, build a lost start deck: hero cards exhausted) gives `found=False, proven=True`.
  - `test_cap_stops_without_a_false_proof`: `solve('1A6A2A7A3A', 'safest', max_states=500)` gives `proven is False` and `states <= 500 + one layer's slack` (assert `states >= 500`); `solve(..., 'shortest', max_depth=2)` gives `found is False and proven is True` (nothing can win in 2 turns: this is a statement inside the bound).
  - `test_result_does_not_depend_on_hash_seed`: run `python -c` in two subprocesses with `PYTHONHASHSEED=1` and `=2`, printing `solve('1A6A2A', 'safest').to_dict()` as `json.dumps(..., sort_keys=True)`; the two outputs are equal.
  - `test_invalid_hash_is_refused`: `solve('10A6A')` raises `ValueError`; `solve('1A1A')` raises `ValueError`.
  - `test_objectives_are_checked`: `solve('1A6A', 'fastest')` raises `ValueError`.
- [ ] **Step 2: Run, expect FAIL** (`ModuleNotFoundError: autosolve`): `.venv/Scripts/python -m pytest tests/test_autosolve.py -q`
- [ ] **Step 3: Implement** `autosolve.py` per the interfaces. Algorithm: layered breadth-first search; `seen: dict[str, str | None]` maps a deck hash to its parent hash (the first visit wins, never overwritten); a deck whose `outcome` is not `None` is recorded but not expanded; keep `(hash, hero)` of the wins in discovery order. `shortest`: stop after the layer in which the first win was found; the answer is the win with the highest hero in that layer, the first discovered on a tie. `safest`: expand until a layer is empty; the answer is the win with the highest hero, the smallest depth, the first discovered on a tie. The cap `max_states` is checked before a deck is added: when it is reached, finish nothing more, `proven=False` unless `shortest` already completed its layer. The chain follows the parent map from the answer back to the start. Do not use `hb.game_turns` or `hb.recreate_game` (global state); the start deck is checked with `outcome` first.
- [ ] **Step 4: Run the tests, expect PASS.** Then the fast gate and `-m slow` (the old solver baselines must not change: nothing of the old solver was touched).
- [ ] **Step 5: Commit:** `git add autosolve.py tests/test_autosolve.py` and `git commit -m "feat: exact breadth-first solver with shortest and safest objectives"`.

### Task 2: Play the solution; command line

**Files:**
- Modify: `autosolve.py` (add `chooser`, `main`), `tests/test_autosolve.py`

**Interfaces:**
- Consumes: `Solution` and `after_turn` (Task 1); `game.play(start, choose, listener=None, max_turns=None) -> GameResult` (`outcome`, `final`, `turns`); `game.Menu` (`decks`, `played`, `candidates`); `play_a_game.Printer`.
- Produces:
  - `chooser(solution: Solution) -> Callable[[game.Menu], int]`: returns the first index in `menu.candidates` whose `after_turn(menu.decks[i]).hash_str` equals the next hash of `solution.chain` after `menu.played.hash_str`. It raises `LookupError` with a readable text if no candidate matches (never silently picks another).
  - `main(argv=None) -> int`: `python autosolve.py --hash H | --seed S --deck-index I`, `--objective {shortest,safest}` (default `shortest`), `--max-states N`, `--max-depth N`, `--play` (play the line through `play_a_game.Printer`, so the transcript looks like a human game), `--out FILE` (JSON of `Solution.to_dict()` through `simulate.canonical_json`; no time stamps). Exit code 0 when a win is found, 1 when not. The text says plainly: `found a win in N turns, hero life X (proven)` / `(not proven: stopped at N decks)` / `no win exists (proven)` / `no win found (not proven: stopped at N decks)`. The time taken is printed only.

- [ ] **Step 1: Write the failing tests:**
  - `test_playing_the_solution_reaches_the_predicted_result`: for `1A6A2A` (`shortest`) and `1A6A2A7A` (`safest`, `max_depth=9`): `game.play(deck.Deck(h), autosolve.chooser(sol))` gives `outcome == 'win'`, `len(result.turns) == sol.turns` and `hb.get_status(result.final)['hero'] == sol.hero`. This also covers the turns that `game.play` plays automatically.
  - `test_chooser_refuses_a_menu_off_the_line`: build a `Solution` for `1A6A2A`, then call the chooser with the menu of another deck: `LookupError`.
  - `test_cli_prints_proven_and_writes_a_result_file`: `main(['--hash','1A6A2A','--objective','safest','--out',tmp])` exits 0, stdout contains `proven`, the file parses and has `found: true`; running it twice gives byte-identical files.
  - `test_cli_exit_code_is_1_without_a_win` and `test_cli_refuses_bad_arguments` (`--hash` together with `--seed` is a `SystemExit(2)`; `--max-states 0` too).
- [ ] **Step 2: Run, expect FAIL.** **Step 3: Implement** (reuse the argument pattern of `find_shortest_by_recursion.make_parser`/`main`; do not import that module). **Step 4: Run tests and the fast gate; run `python autosolve.py --hash 1A6A2A --play` by hand and read the transcript.**
- [ ] **Step 5: Commit:** `git add autosolve.py tests/test_autosolve.py` and `git commit -m "feat: autosolve plays its solution and has a command line"`.

### Task 3: A faster engine with the same results

**Files:**
- Modify: `handybrawl.py` (`get_status`, `make_copy`, the sort in `play_card`), `deck.py` (only if a copy helper is needed)
- Test: `tests/test_engine_speed_equivalence.py`

**Interfaces:**
- Consumes: the profile of 2026-12-26 on `1A6A2A8A3A` (old solver): `play_card` 65 % of the time, `get_status` called 167,000 times (0.5 s of 2.4 s), `hash_str` recomputed 457,000 times, `make_copy` goes through the hash string (`Deck(d.hash_str)`).
- Produces: the same functions with the same results. No change of any outcome list or order.

- [ ] **Step 1: Write the equivalence tests** (they pass before and after): `test_get_status_equals_the_plain_definition` (a copy of the current loop inside the test; 300 seeded random decks from `simulate.random_deck_hash`, also decks with sections B-D by playing a few random turns); `test_make_copy_is_independent` (change a card of the copy: the original and the hash of the original stay the same; `actions` is a new list; `prev` is kept); `test_play_card_order_is_unchanged` (for 50 seeded decks, the list of `(hash_str, actions)` of `play_card` equals the list recorded in a new file `tests/engine_order_reference.json`, recorded NOW with the unchanged engine by a small helper function in the test file `record_reference()`; commit the reference together with the test).
- [ ] **Step 2: Benchmark before the change:** `.venv/Scripts/python autosolve.py --hash 1A6A2A7A3A --objective safest` and write the time down (about 15 s at the time of the plan).
- [ ] **Step 3: Optimise, measuring each step with `cProfile`:** (a) `get_status` with a table built once at import (`(card number, face) -> (side, score)`); (b) `make_copy` copies the card structure directly (read what `deck.hash2deck` builds, copy exactly that); (c) the sort in `play_card` computes each key once (decorate, sort, undecorate; the key stays `(hero, -monster, hash_str)` with `reverse=True`, so the order is identical). Do nothing else: no new data structure, no Cython.
- [ ] **Step 4: Gates, all unchanged:** the three new tests, the fast gate, `compare.py --check`, `compare.py --replay`, the `--verify` command, golden tests, `pytest -m slow -q`. If any baseline or golden file would change, the change is not a pure speed-up: undo it.
- [ ] **Step 5: Benchmark after** and write both numbers into the commit message. The target is at least 2 times faster (a target, not a test: no test asserts a time). **Commit:** `git add handybrawl.py deck.py tests/test_engine_speed_equivalence.py tests/engine_order_reference.json` and `git commit -m "perf: faster get_status, make_copy and menu sort, identical results"`.

### Task 4: Gate: how far can the exact search go?

**Files:**
- Create: `docs/study/2026-12-26-solver-state-space.md`

**Interfaces:**
- Consumes: `autosolve.solve` with `max_states` and `Solution.states`, `.depth`, `.proven`, `.turns`.
- Produces: a table of measured numbers and the user's decision.

- [ ] **Step 1: Measure** (run in the background, plain output into the document, no time stamps in the text except the seconds of each run): `shortest` and `safest` on `1A6A2A7A3A` (5 cards), `2A6A1A7A3A8A` (6), `1A6A2A7A3A8A4A` (7), and the 9-card decks of `simulate.py --seed 2026 --deck-index 0..2`, each with `--max-states 3000000` (note the memory use; stop a run that goes above 2 GB). Record: decks seen, depth reached, proven or not, turns and hero life found, seconds.
- [ ] **Step 2: Write the short report** (under 40 lines, plain words): the table, one paragraph "what can be proven", the growth per card.
- [ ] **Step 3: STOP. Ask the user** (one question, with a recommendation): what to do for the decks that the exact search cannot finish.
  - A: keep it exact, accept `proven=False` for big decks (cheapest; the answer is "best found so far").
  - B: add a smarter exact search for `shortest` (best-first with a lower bound of the turns still needed: the monster's remaining life divided by the most life a hero card can take away in one turn; Task 5).
  - C: B plus a beam search that gives a good line fast with `proven=False` (Task 5).
  The recommendation depends on the numbers; write it into the report.
- [ ] **Step 4: Commit the report:** `git add docs/study/2026-12-26-solver-state-space.md` and `git commit -m "docs: measured size of the solver's search"`.

### Task 5: Big decks (created after the gate; sketch only)

Only if the user chose B or C. The controller writes the steps after the answer, in the same format, with these fixed points:
- `solve(..., method='bfs')` stays the default; `method='astar'` (exact for `shortest`, needs `bound(d: Deck) -> int`, a lower bound that is never too high: a test proves `bound(d) <= true remaining turns` on every deck of the 5-card search) and `method='beam'` (`beam_width: int`, `proven` always `False`).
- Every new method is compared with `bfs` on the 4-, 5- and 6-card decks: `astar` must give the same `turns` and `hero` as `bfs`; `beam` must give a win with `turns >= bfs.turns`.
- Memory stays capped by `max_states`.

### Task 6: The old solver, the README

**Files:**
- Modify: `docs/study/2026-12-26-solver-state-space.md` (one more table), `README.md`
- Possibly modify: `find_shortest_by_recursion.py`, `tests/baseline/solver/*` (only after the user's answer)

**Interfaces:**
- Consumes: `tests/baseline/solver/solver-<hash>.json` (`turns`, `hero`) for `1A6A2A8A3A`, `2A6A1A7A3A8A`, `1A6A2A7A3A8A4A`.

- [ ] **Step 1: Compare** the three recorded results of the old solver with `autosolve` (`shortest` and `safest`; the 7-card `safest` may be capped: say so). Add the table to the study document: the recorded value, the new value, and whether the old value is not the optimum (known: 2A6A1A7A3A8A, 11 against 10 turns; 1A6A2A8A3A, hero 1.5 against 3.0).
- [ ] **Step 2: STOP. Ask the user:** A = keep `find_shortest_by_recursion.py` and its baselines as they are, mark it "legacy, not exhaustive" in its docstring and in the README; B = make it call `autosolve.solve` and re-record the three solver baselines in a separate commit (`test: re-record solver baselines with the exact solver`; the changes must be exactly the differences of the table). Recommendation: B, because a baseline that pins a wrong optimum is misleading. If B: the old solver's open fixes (zero turns for a won deck, singular and plural in its messages, plan `2026-12-26-legend-study-other-characters.md` Task 2) are done by the new module already: remove that Task 2 from that plan.
- [ ] **Step 3: README:** a short section "Solving a deck by itself" (`autosolve.py` examples for `shortest`, `safest`, `--play`, what `proven` means, the cap). Run all gates.
- [ ] **Step 4: Commit:** `git add README.md docs/study/2026-12-26-solver-state-space.md` (plus the files of the chosen option) and `git commit -m "docs: autosolve in the README, comparison with the old solver"`.

---

## Self-review notes (for the controller)

- Coverage: shortest and safest (Task 1), play by itself (Task 2), speed of the shared engine (Task 3), the limit of exactness and the decision on big decks (Task 4, 5), the old solver (Task 6), the "already played" question (Design).
- Not in this plan on purpose: hints in the human menu (one solve per menu is too slow for 9 cards), menu ranking and mnemonic input (the UX plan, still to be written), characters 10-36 (the character plan; the solver uses the engine, so it works for a character as soon as `deck.validate_hash` allows its cards).
- The numbers in "The size of the problem" come from a throw-away probe on 2026-12-26 (not committed); Task 1's tests and Task 4 re-measure them with real code. If a test value (`turns == 6`, `hero == 0.5` for `1A6A`) differs, the test of the brute force decides, and the difference is reported to the user, not edited away.
- Task 5 is a sketch because its content depends on the user's answer at Task 4.
