# Handy Brawl: input and bookkeeping fixes, then the roadmap — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the known bugs of `play_a_game.py` and of the game bookkeeping in small steps, each one proven by tests and by the recorded baseline, and leave the repo ready for the rules-verification and UI plans.

**Architecture:** The engine (`handybrawl.py`, `cards.py`, `deck.py`) is deterministic. `simulate.py` plays seeded games headless and writes JSON; `tests/baseline/` holds recorded results; `compare.py` checks the current code against them. Every change is wrapped in pytest tests plus `compare.py --check` and `--replay` before and after.

**Tech Stack:** Python 3.14 in `.venv` (Windows, Git Bash), colorama, pytest (new dev dependency, Task 0).

**Spec:** There is no separate spec. The agreed working order is in "Context" below: reproducible baseline first, then changes, each change shown as a diff the user approves. Background: `tests/baseline/README.md`, `README.md`.

## Global Constraints

- Run Python as `.venv/Scripts/python` (Git Bash) from the repo root. Set `PYTHONIOENCODING=utf-8` when printing card actions (they contain symbols such as `⟳`, `✱`).
- Check GBrain first (`recall` on the `gbrain` MCP server) before answering a turn: the user's global `CLAUDE.md` requires it.
- Never commit or push unless the user asks for it in that turn. The user asks for commits one by one. Never commit `gamerules/` (gitignored on purpose, 25 MB of someone else's PDFs).
- Do not edit or delete `tests/20*.txt` (2023 console logs, kept as history) or `tests/baseline/*.json` (only re-record them in their own commit, Task 3).
- No new runtime dependency (colorama only). Dev dependencies go to `requirements-dev.txt`.
- A change of game behaviour must be visible as a `compare.py` diff and explained in the commit message. `compare.py --replay` must always report `ALL RECORDED STATES REPRODUCED` unless the task is about the rules themselves; if it does not, stop and investigate, do not re-record.
- Menu numbers follow the generation order of the engine (since commit `d3c9e53`). Never reintroduce `set()` ordering.
- The user writes plain, non-native English: answer in short, clear sentences without jargon.

## Review Focus

1. Own-deck input: empty text, duplicate cards (`1A1A`), card `0`, cards above 9 (`10A6A…`: the README and the on-screen help call it valid but the characters are not implemented), garbage letters (`xyz`). Expected: a clear message and a new prompt, never a crash or a silent exit. (Task 1)
2. Menu input: the number equal to the menu size (an `IndexError` today), a non-number, and end of input (`EOFError` traceback today). Expected: "not in range" and ask again; a clean message and exit code 1 at end of input. (Task 1)
3. A played card that can do nothing: the engine returns the input deck object itself; today 45 of 200 baseline games then report a wrong "start deck" and length. Expected: reported start equals the real start, reported length equals the number of turns. (Task 3)
4. A game that returns to an already visited deck: the same menu is asked again; when the only option is the visited one, `play_a_game.py` asks for ever. Expected: a message and the game ends (`simulate.py` records this as outcome `stuck`). (Task 3)
5. A game that returns to the start deck: `hb.recreate_game()` walks a circular chain for ever. Expected: it stops at the first repeated deck. (Task 3)

Also covered: `import handybrawl` from a REPL or `python -c` crashes today (Task 2).

---

## Context (read this first)

**Repo map**

| File | Role |
|---|---|
| `cards.py`, `deck.py`, `handybrawl.py` | Card data, `Deck` class and hash parsing, rules engine (`play_card()` returns every outcome of the top card) |
| `play_a_game.py` | Interactive game. The turn loop is top-level code, it runs `input()` on import |
| `simulate.py` | Headless seeded games (policies `first`, `last`, `active`, `random`). **Its `play_game()` mirrors the loop of `play_a_game.py`: a change of one loop must be made in both** |
| `compare.py` | `--check` (re-run baselines, strict), `--replay` (6504 recorded states through the engine), `A.json B.json` |
| `tests/baseline/` | 4 recorded files (50 seeded decks each, seed 2026), engine commit `f1b07ee` |
| `find_shortest_by_recursion.py` | Slow brute-force solver, not touched yet |
| `gamerules/` | Official rulebook PDFs (gitignored), for the later rules check |

**Commands that must keep working** (all exit 0 when fine):
`python compare.py --check`, `python compare.py --replay`, `python simulate.py --seed 2026 --decks 20 --policy random --verify`.

**Commits so far on `main`** (none pushed): `d3c9e53` order-preserving `get_unique_items()`; `f1b07ee` `simulate.py` and setup; `f23090c` baseline; `ade563d` `compare.py`. Added by Tasks 0–3 (done 2026-12-25, still not pushed): `a694d45` pytest guards; `97b8cd0` input handling; `56439fd` `display.py`; `90993d8` bookkeeping fix; `876e404` re-recorded baseline.

**Facts verified on 2026-12-25**

- `deck.normalize_hash` does not exist yet; the logic is the nested `corrections()` in `request_deck()`. Its current outputs: `'5A9A4A8A3A7A2A6A1A'`→same; `'5A 9A 4A 8A 3A 7A 2A 6A 1A'`→`'5A9A4A8A3A7A2A6A1A'`; `'5 9 4 8 3 7 2 6 1'`→`'5A9A4A8A3A7A2A6A1A'`; `'1a6a2a7a3a8a4a9a5a'`→`'1A6A2A7A3A8A4A9A5A'`; `'10A6A11A7A12A8A13A9A14A'`→same; `'  1 6 2 '`→`'1A6A2A'`; `'xyz'`→`''`; `''`→`''`; `'1A1A'`→`'1A1A'`; `'0A'`→`'0A'`; `'9b2b6d5c'`→`'9B2B6D5C'`.
- `play_a_game.py` `request_deck()`: after a valid hash it prints "start the application over" and calls `exit()` (the "own deck" option never works); it validates the built-in `start` deck instead of `input_deck`. `request_number(maximum=len(decks_new))` accepts one number too many (default deck: the first menu lists 0–11, answering 12 gives `IndexError`). The loop variable `deck` in `for k, deck in enumerate(decks_new)` shadows the `deck` module.
- Game bookkeeping: the engine sometimes returns the input `Deck` object as an outcome. The loop then does `new.cards = hb.back_shift(new.cards)` in place, so `new is prev`, no link is stored in `hb.game_turns`, and `recreate_game()` stops early (reported start deck wrong). Re-picking a rejected option shifts the same object twice. `hb.make_copy()` shares the `actions` list with the original.
- Baseline of 200 games: 196 loss, 4 win, 0 errors, 0 stuck, 45 with a wrong reported start. This is the only quirk the baseline pins on purpose.
- Unfinished engine code, not reachable with cards 1–9 (roadmap A): `teleport_deck`, `inspire_deck` (call `d.copy()` and slice a `Deck`), `condition`, `death_deck`, `void_deck`, `claws_deck` (return `None`), `flip`.

---

### Task 0: pytest guards for the verification commands

**Files:**
- Create: `requirements-dev.txt` (`-r requirements.txt`, `pytest>=8`), `pytest.ini` (`[pytest]`, `pythonpath = .`, `testpaths = tests`), `tests/test_baseline.py`, `tests/test_simulate.py`, `tests/test_play_a_game_equivalence.py`
- Modify: `README.md` (one line: `pip install -r requirements-dev.txt` and `pytest`)

**Interfaces:**
- Consumes: `compare.replay(directory: str, only: str|None, show: int, out) -> int`, `compare.check(directory, only, show, out) -> int`, `compare.BASELINE_DIR`, `simulate.run(seed, decks, policy, max_turns, hashes=None, progress=True) -> list[dict]`, `simulate.canonical_json(obj) -> str`, `simulate.main(argv) -> int`.
- Produces: a green `pytest` that guards everything below. The equivalence test is the only automated link between `play_a_game.py` and `simulate.py`; later tasks rely on it.

- [x] **Step 1: Install and write the tests** (they describe current behaviour, so they pass at once)
  - `test_baseline.py`: `test_replay_reproduces_recorded_states` asserts `compare.replay(compare.BASELINE_DIR, None, 3, io.StringIO()) == 0`; `test_check_reproduces_games` asserts the same for `compare.check(...)`.
  - `test_simulate.py`: `test_verify_is_reproducible` asserts `simulate.main(['--seed','1','--decks','3','--policy','random','--verify']) == 0`; `test_deck_does_not_depend_on_run_size` asserts `canonical_json(run(5,3,'random',200,progress=False)) == canonical_json(run(5,8,'random',200,progress=False)[:3])`.
  - `test_play_a_game_equivalence.py::test_replayed_choices_give_the_same_game[policy]` for `active`, `random`, `first`: run `simulate.run(7, 1, policy, 200, hashes=['1A6A2A7A3A8A4A9A5A'], progress=False)[0]` as `g`; build the answers `[str(p) for t in g['log'] if not t['auto'] for p in t['picks']]`; run `play_a_game.py` as a subprocess with stdin `'n\n' + '\n'.join(answers) + '\n'` (`PYTHONIOENCODING=utf-8`, timeout 120); assert return code 0, that the last stdout line containing `length of game` matches `: (\w+) : \{.*\} start deck: (\w+) length of game: (\d+)` with groups equal to `g['final']`, `g['reported']['start']`, `g['reported']['length']`, and that the sequence of lines `{'hero': x, 'monster': y}` after the first one equals `[(t['hero'], t['monster']) for t in g['log'] if 'hero' in t]`.
- [x] **Step 2: Run** `.venv/Scripts/python -m pytest -q`. Expected: all pass.
- [x] **Step 3: Break it on purpose, then restore.** In a scratch change replace `list(dict.fromkeys(lst))` in `handybrawl.py` by `list(set(lst))`: `test_verify_is_reproducible` and `test_replay…`/`test_check…` must fail. Restore with `git checkout handybrawl.py`. *(Done. Note: `test_replay…` does not fail, because `compare.replay` sorts the outcome decks, so it ignores order. Four other tests fail: `test_check_reproduces_games`, `test_verify_is_reproducible` and the equivalence tests for `active` and `random`.)*
- [x] **Step 4: Commit** `test: add pytest guards for baseline, reproducibility and play_a_game equivalence`.

### Task 1: `play_a_game.py` input handling

**Files:**
- Modify: `deck.py`, `play_a_game.py`, `simulate.py` (replace `check_hash` by `deck.validate_hash`; on `ValueError` call `parser.error(str(e))` so the exit code is 2)
- Create: `tests/test_deck.py`, `tests/test_play_a_game_input.py`

**Interfaces:**
- Produces: `deck.normalize_hash(text: str) -> str` (same behaviour as the nested `corrections()`, see the table in Context); `deck.validate_hash(d_hash: str) -> str` returns its argument or raises `ValueError` with a readable message for: empty text, text not matching `(\d+[ABCD])+`, a card number outside 1–9 (the message says the other characters are not implemented yet), duplicate card numbers. `request_deck()` returns the `Deck` instead of calling `exit()`.

- [x] **Step 1: Write the failing tests**
  - `test_deck.py`: `test_normalize_hash[raw-expected]` parametrised with the 11 pairs from Context (passes right after Step 3's extraction); `test_validate_hash_rejects[bad]` for `''`, `'1A1A'`, `'0A'`, `'10A6A11A'`, `'1E2A'`, `'xyz'`; `test_validate_hash_accepts` for `'1A6A2A7A3A8A4A9A5A'`.
  - `test_play_a_game_input.py` (subprocess, ANSI codes stripped with `re.sub(r'\x1b\[[0-9;]*m', '', out)`): `test_own_deck_is_accepted` (stdin `'y\n5 9 4 8 3 7 2 6 1\n'`: stdout contains `Welcome to the new game`, not `start the application over`); `test_invalid_hash_is_asked_again` (stdin `'y\n1A1A\nxyz\n1 6 2 7 3 8 4 9 5\n'`: `Enter a hash` appears 3 times and `Welcome to the new game` appears); `test_end_of_input_at_menu_is_clean` (stdin `'n\n'`: return code 1, `Traceback` not in stderr); `test_menu_number_equal_to_menu_size_is_rejected` (run once with stdin `'n\n'`, take `N` = highest `^\s*(\d+) :` index of the first menu, then stdin `f'n\n{N+1}\n'`: stdout contains `not in the range`, stderr has no `IndexError`).
- [x] **Step 2: Run** `pytest tests/test_deck.py tests/test_play_a_game_input.py -q`. Expected: FAIL (functions missing; the own-deck test hits `exit()`).
- [x] **Step 3: Implement.** Move `corrections()` unchanged into `deck.normalize_hash`; write `deck.validate_hash`; in `request_deck()` normalise, validate the **input** deck (not `start`), print the error and ask again, return the deck; in `request_number()` use `maximum=len(decks_new) - 1` at the call site and catch `EOFError` (here and in `request_deck`) with a one-line message and `sys.exit(1)`. Remove the stale README/help text that calls `10A6A…` valid.
- [x] **Step 4: Run** `pytest -q`, `python compare.py --check`, `python compare.py --replay`. Expected: all green, both compare runs unchanged (this task does not touch the engine or the loop).
- [x] **Step 5: Commit** `fix: own deck input works, menu input validated, clean exit at end of input`.

### Task 2: importable engine

**Files:**
- Create: `display.py`, `tests/test_engine_import.py`
- Modify: `handybrawl.py` (remove `import inspect`, the `caller_file` block, the colorama import, `card_colours`, `card_status_symbols`, `colour_card_hash`), `play_a_game.py` (use `display.*` instead of `hb.card_status_symbols` / `hb.colour_card_hash`), module docstring of `handybrawl.py`

**Interfaces:**
- Produces: `display.card_colours: dict[str, str]`, `display.card_status_symbols: dict[str, str]`, `display.colour_card_hash(card: list) -> str` (same strings as today).

- [x] **Step 1: Write the failing tests.** `test_engine_imports_in_isolation`: `subprocess.run([sys.executable, '-I', '-c', f'import sys; sys.path.insert(0, {ROOT!r}); import handybrawl'])` returns 0 (today: `AttributeError: 'NoneType' object has no attribute '__contains__'`). `test_engine_does_not_need_colorama`: the same child prints `'colorama' in sys.modules` and the output is `False`.
- [x] **Step 2: Run** them. Expected: FAIL.
- [x] **Step 3: Move the display code** to `display.py` and update `play_a_game.py`. Only `play_a_game.py` and `simulate.py` import the engine; `simulate.py` needs no change.
- [x] **Step 4: Run** `pytest -q` (the equivalence test proves the game still prints the same), `compare.py --check`, `compare.py --replay`. Expected: green and unchanged. Start `play_a_game.py` once by hand: the deck is still coloured.
- [x] **Step 5: Commit** `refactor: move colour display out of the engine so it can be imported anywhere`.

### Task 3: correct game bookkeeping (reported start, double shift, stuck games, circles)

**Files:**
- Modify: `play_a_game.py` (loop), `simulate.py` (`play_game()` loop only; keep its own cycle-safe `recreate_game()` because it also returns the `cyclic` flag), `handybrawl.py` (`make_copy`, `recreate_game`)
- Create: `tests/test_game_bookkeeping.py`
- Re-record (second commit): `tests/baseline/*.json`, `tests/baseline/README.md` (remove the "45 of 200" sentence, update the engine commit)

**Interfaces:**
- Consumes: `simulate.play_game(start_hash, policy, rng, max_turns) -> dict` with `reported = {'start', 'length', 'cyclic'}`.
- Produces: `hb.make_copy(d)` returns a deck whose `actions` is a **new list**; `hb.recreate_game(d_hash)` returns the chain even when `game_turns` contains a circle (stops at the first repeated hash).

- [x] **Step 1: Write the failing tests.**
  - `test_reported_start_and_length_are_true`: for `simulate.run(2026, 50, 'active', 200, progress=False)` every game with `not g['reported']['cyclic']` has `reported['start'] == start` and `reported['length'] == turns` (fails for 15 of 50 today). If a game still fails after the fix, find the reason first; do not weaken the assertion.
  - `test_recreate_game_stops_on_a_circle`: child process sets `hb.game_turns = {'A': 'B', 'B': 'A'}` and calls `hb.recreate_game('A')`, `subprocess.run(..., timeout=5)` must not raise `TimeoutExpired`.
- [x] **Step 2: Run** them. Expected: FAIL (first by assertion, second by timeout).
- [x] **Step 3: Implement.** In both loops choose with `new = hb.make_copy(decks_new[option]); new.cards = hb.back_shift(new.cards)` so `decks_new` is never mutated and `new` is never `prev`. In `make_copy` use `list(d.actions)`. Make `recreate_game` cycle-safe. In `play_a_game.py` end the game with a message when the only available option is a rejected (visited) one, as `simulate.py` already does with outcome `stuck`.
- [x] **Step 4: Run** `pytest tests/test_game_bookkeeping.py tests/test_play_a_game_equivalence.py -q`. Expected: PASS (the loops still agree).
- [x] **Step 5: Run `python compare.py --replay`.** Expected: `ALL RECORDED STATES REPRODUCED` (outcome decks per state must not change). If not: stop and report.
- [x] **Step 6: Run `python compare.py --check`.** Expected: differences. Acceptable kinds: `result` (the `reported` field) and later path drift caused by states now recognised as visited (`choice`, `menu-order` after the first change). **Not acceptable:** `menu-outcomes` or `menu-actions` at turn 1 of many games. Save the summary lines for the commit message.
- [x] **Step 7: Commit the code and tests** `fix: record every turn in game_turns, copy the chosen deck instead of shifting it in place` (message: the `--check` summary, and that the baseline is outdated until the next commit).
- [x] **Step 8: Re-record** the four baselines (`python simulate.py --seed 2026 --decks 50 --policy <p> --quiet --out tests/baseline/sim-seed2026-<p>.json`), update the baseline README, run `pytest -q` (all green) and `compare.py --check` (identical).
- [x] **Step 9: Commit the baseline** `test: re-record baseline after the bookkeeping fix` (message: counts of outcomes before and after, and that no game now reports a wrong start deck).

---

## Roadmap (each item needs its own brainstorm and plan; ask the user before starting)

- **A. Check the rules against `gamerules/`.** Read the rulebook and reference cards (PDF, `pages` parameter, at most 20 pages per call). Make a table rule → code location → test. Test single actions on hand-built decks, not through whole games. Finish the unfinished actions only with a rule reference. Each rule fix is one commit with a `compare.py` summary, followed by a re-recorded baseline. Ask the user which characters come first (warrior and ogre are done).
- **B. UI and UX.** The README says the card actions are not shown, so players need the paper cards: show the actions of each section. Also: save a transcript of a game to a file, run in a separate terminal window, option for no colour. Ask the user what they want to see first (a text mock-up helps).
- **C. One turn loop.** Move the loop into a function or class used by both `play_a_game.py` and `simulate.py` (policy or prompt injected), remove the duplicate. Safe only after Tasks 0–3: the equivalence test and `compare.py` protect it.
- **D. Solver.** Make `find_shortest_by_recursion.py` take arguments and a seed, write results to a file, and record a slow-tier baseline for 2–3 short decks. Compare with the 2023 logs in `tests/` (for `1A6A2A7A3A8A4A`: 10 turns, hero life 3.5).

## Definition of done for this plan

`pytest -q` is green; `compare.py --check` and `--replay` exit 0; `play_a_game.py` accepts an own deck, rejects bad input politely and reports the true start deck; `import handybrawl` works anywhere; five or six clean commits on `main`; nothing pushed unless the user asked.
