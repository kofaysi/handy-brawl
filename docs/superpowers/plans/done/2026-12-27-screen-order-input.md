# Screen-Order Input Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **When the plan is done:** mark every finished step `- [x]` in this file, then move the file to `docs/superpowers/plans/done/` with `git mv` and commit both changes (`docs: mark <plan> done and move it to done`).

**Goal:** The user can type or paste a deck in the order that the screen shows it (top card on the right), as well as in the hash order (top card first), in `play_a_game.py`.

**Architecture:** One pure function in `deck.py` turns what the user typed into the canonical hash (top card first). It finds the screen order by an explicit mark (`<` at the start) or by the life symbols that only the screen output has (`◼ ⬓ ◻`), cleans a pasted menu line, and reverses the cards as whole tokens. `play_a_game.request_deck` calls it. The engine, the hash format, the JSON files and the batch tools are not touched.

**Tech Stack:** Python 3.14 in `.venv` (run as `.venv/Scripts/python` from the repo root), pytest, ruff, Git Bash on Windows. No new dependency.

**Spec:** No spec file. The decision is "option B" of the conversation of 2026-12-27: keep both notations, accept the screen order as input. The facts it rests on: the hash is top card first (`deck.py`); the screen shows `reversed(d.cards)` (`play_a_game.build_graphical_representation_to_deck`), so the top card is on the right and the arrows `<-` delay / `->` quicken point as the cards move; action texts use engine indices (0 is the top card) and follow the screen layout.

## Global Constraints

- Never push. Never commit `gamerules/` or `.superpowers/`. Explicit `git add <paths>`; never `git add -A`.
- The hash stays top card first everywhere inside the program: `Deck`, the JSON of `simulate.py`, `tests/baseline/*`, `report_game_status`. Only the typed input of `play_a_game.py` gains a second form.
- The batch tools (`simulate.py --hash`, `autosolve.py`, `find_shortest_by_recursion.py`) keep the one canonical form. Do not change them (reproducible runs, one notation in files).
- Every input that works today gives the same result and the same messages. `1A1A` and `xyz` must give the same error texts as before.
- Plain, short sentences in docs, prompts and docstrings: the user is not a native English speaker.
- Fast gate before each commit: `.venv/Scripts/python -m pytest -q` (note the count at the start; it only grows), `.venv/Scripts/python -m ruff check .`, `.venv/Scripts/python compare.py --check` exits 0.
- Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Order of work: run this plan before `2026-12-27-engine-hardening.md`, or after it, never in the middle. This plan re-records three golden transcripts on purpose (Task 2, Step 6); the hardening plan requires the golden files to stay unchanged, so it must start from the re-recorded ones.

## Design calls (mine, the user can change them)

- The mark is `<` as the first character (`deck.SCREEN_MARK`). The arrow reads "the top is at the other end". Changing it is one constant.
- No mark is needed when the text has a life symbol (`◼ ⬓ ◻`): these symbols exist only in the screen output, so a pasted line is never ambiguous.
- A pasted **menu** line works too (the `  1 :` prefix and the `(4<-2   ) ( ⟳ 0)` actions are cut), but a menu line shows the deck **before** the top card goes to the bottom. The line to paste for "continue from here" is the deck line after `The new deck to play is:` (and the first deck line of a game). This is explained in the instructions; the code does not hide it.
- The accepted hash is always printed in the canonical form (`The accepted hash:`), so the user sees how the screen order was read.
- Not supported: a screen line that went through a pipe and shows `?` instead of the life symbols. It needs the mark.

## Review Focus

- A typed hash in the old forms (`1 6 2`, `1a6a`, spaces, `xyz`, empty, `1A1A`): same canonical string and same errors as before. Pinned in Task 1 (`test_parse_old_forms_are_unchanged`) and by the untouched golden `bad_input` messages in Task 2.
- A pasted deck line with ANSI colour codes and the padding of one-digit numbers (` 5A◼`): read correctly. Pinned in Task 1.
- A pasted menu line with the `N :` prefix and trailing action texts: the actions are not read as cards. Pinned in Task 1 and Task 2.
- The mark together with life symbols: reversed once, not twice. Pinned in Task 1.
- A bad deck after the mark (`<`, `<xyz`, `<1A1B` with a double card): a readable message from `validate_hash` and a new prompt, no crash in the reversal. Pinned in Task 1 and Task 2.
- Two-digit numbers (`10A6A` for the later characters) are reversed as whole cards: `6A10A`, not a mirrored string. Pinned in Task 1.

## File Structure

- Modify: `deck.py` (new `SCREEN_MARK`, `LIFE_SYMBOLS`, `reverse_hash`, `parse_typed_hash`; `normalize_hash` and `validate_hash` unchanged), `play_a_game.py` (`request_deck`: call, prompt, instructions), `README.md` (section about the deck input), `tests/test_deck.py`, `tests/test_play_a_game_input.py`.
- Re-record on purpose: `tests/golden/win.out`, `tests/golden/stuck.out`, `tests/golden/bad_input.out` (the cases that answer `y`; they print the instructions). `tests/golden/*.in`, `cases.json` and `loss.out` must not change.

---

### Task 1: Read the typed deck in either order (`deck.py`)

**Files:**
- Modify: `deck.py`
- Test: `tests/test_deck.py`

**Interfaces:**
- Consumes: `deck.normalize_hash(s_hash: str) -> str`, `deck.hash2deck(d_hash) -> list[[int, str]]`, `display.card_status_symbols` (only in a test).
- Produces: `deck.SCREEN_MARK: str` (`'<'`); `deck.LIFE_SYMBOLS: str` (`'◼⬓◻'`); `deck.reverse_hash(d_hash: str) -> str` (a canonical hash in, the same cards in the opposite order out, each card kept whole; `ValueError` if the text is not made of `(\d+[ABCD])+`); `deck.parse_typed_hash(text: str) -> tuple[str, bool]` (the canonical hash, top card first, **not validated**, and `True` if the text was read as screen order).

- [x] **Step 1: Write the failing tests** in `tests/test_deck.py`.
  - `test_reverse_hash`: `'1A6A2B'` -> `'2B6A1A'`; `'10A6C'` -> `'6C10A'`; `'5A'` -> `'5A'`; `'xyz'`, `''` and `'1'` raise `ValueError`.
  - `test_parse_old_forms_are_unchanged` (parametrized over the `raw` column of `test_normalize_hash`: `'5 9 4 8 3 7 2 6 1'`, `'1a6a2a7a3a8a4a9a5a'`, `'  1 6 2 '`, `'xyz'`, `''`, `'1A1A'`, `'0A'`, `'9b2b6d5c'`, `'10A6A11A7A12A8A13A9A14A'`): `parse_typed_hash(raw) == (deck.normalize_hash(raw), False)`.
  - `test_parse_with_the_mark`: `'< 5 9 4 8 3 7 2 6 1'` -> `('1A6A2A7A3A8A4A9A5A', True)`; `'<5a9a1b'` -> `('1B9A5A', True)`; `'<10A6A'` -> `('6A10A', True)`.
  - `test_parse_a_pasted_deck_line`: `' 5A◼  9A◼  4A◼  8A◼  3A◼  7A◼  2A◼  6A◼  1A◼ '` -> `('1A6A2A7A3A8A4A9A5A', True)`; the same with ANSI codes (`'\x1b[34m 5A◼\x1b[0m \x1b[32m 9A◼\x1b[0m '`) -> `('9A5A', True)`; a line with the sections `'3D⬓  7B◼  2C◻  1A◼'` -> `('1A2C7B3D', True)`.
  - `test_parse_a_pasted_menu_line`: `'  1 : 5A◼  9A◼  4A◼  8A◼  2A◼  3A◼  7A◼  6A◼  1B◼  (4<-2   ) ( ⟳ 0)'` -> `('1B6A7A3A2A8A4A9A5A', True)` (this is option 1 of the first menu of the saved deck: the prefix and both action groups are not cards).
  - `test_the_mark_and_the_symbols_reverse_once`: `'< 5A◼ 1A◼'` -> `('1A5A', True)`.
  - `test_a_bad_screen_input_is_left_to_validate_hash`: `parse_typed_hash` does not raise for `'<'` (gives `('', True)`), `'<xyz'` (`('', True)`) and `'<1A1B'`; `validate_hash` raises `ValueError` for each of the three results (the last one with `'only once'`).
  - `test_life_symbols_match_the_display`: `set(deck.LIFE_SYMBOLS) == set(display.card_status_symbols.values())` (one source of truth is not possible without a dependency from `deck` to `display`; this test keeps the two in step).
- [x] **Step 2: Run to see them fail.** Run: `.venv/Scripts/python -m pytest tests/test_deck.py -v`. Expected: FAIL (`AttributeError: module 'deck' has no attribute 'reverse_hash'` and so on); the old tests still pass.
- [x] **Step 3: Implement** the four names in `deck.py`, after `normalize_hash`. `parse_typed_hash` does, in this order: (1) remove ANSI colour codes (`\x1b\[[0-9;]*m`); (2) strip the text; the text is in screen order if it starts with `SCREEN_MARK` or contains any `LIFE_SYMBOLS` character; (3) in screen order only: remove the mark, remove a leading menu number (`^\s*\d+\s*:`), cut the text at the first `(`, remove the life symbols; (4) `normalize_hash` of the result; (5) in screen order only, and only if the result is a canonical hash (`(\d+[ABCD])+` fully matches), `reverse_hash` it. A text that is not canonical is returned as it is, so `validate_hash` gives the message. Docstrings in plain short sentences, with the two forms as an example.
- [x] **Step 4: Run the tests and the fast gate.** Expected: the new tests PASS, `test_normalize_hash` and `test_validate_hash_*` unchanged and PASS.
- [x] **Step 5: Commit:** `git add deck.py tests/test_deck.py` and `git commit -m "feat: parse a typed deck in hash order or in the screen order (mark < or pasted screen line)"`.

### Task 2: Use it in `play_a_game.py`, tell the user, re-record the golden prompts

**Files:**
- Modify: `play_a_game.py` (`request_deck`), `README.md`
- Re-record: `tests/golden/win.out`, `tests/golden/stuck.out`, `tests/golden/bad_input.out`
- Test: `tests/test_play_a_game_input.py`

**Interfaces:**
- Consumes: `deck.parse_typed_hash(text) -> tuple[str, bool]`, `deck.validate_hash(h) -> str`, `deck.SCREEN_MARK`.
- Produces: `request_deck()` accepts both forms; for the screen order it prints one extra line before `The accepted hash:`, and the accepted hash it prints is always the canonical one.

- [x] **Step 1: Write the failing tests** in `tests/test_play_a_game_input.py` (they use the existing `run_game`; ANSI is already removed from `out`).
  - `test_screen_order_with_the_mark_is_accepted`: `run_game('y\n< 5 9 4 8 3 7 2 6 1\n')` shows `'The accepted hash:  1A6A2A7A3A8A4A9A5A'` and `'screen'` in the extra line, one `'Enter a hash'`, `'Welcome to the new game'`, no `Traceback`. The first deck line of this game (the line before the first line that starts with `{'hero'`) equals the one of `run_game('y\n1 6 2 7 3 8 4 9 5\n')`.
  - `test_a_pasted_deck_line_gives_the_same_game` (round trip): from `run_game('n\n')` take the deck line before the first `{'hero'` line, feed it as `'y\n' + line + '\n'`; assert the first deck line of the new game equals it and there was one `'Enter a hash'`.
  - `test_a_pasted_menu_line_is_accepted`: feed the literal line of `test_parse_a_pasted_menu_line` (written by hand in the test, not read from a run); assert `'The accepted hash:  1B6A7A3A2A8A4A9A5A'` in `out`.
  - `test_bad_screen_input_is_asked_again`: `run_game('y\n<\n< 1 1\n1 6 2\n')`: three `'Enter a hash'`, the text `'Each card number can be used only once.'` and `'Welcome to the new game'` in `out`, no `Traceback`.
- [x] **Step 2: Run to see them fail.** Run: `.venv/Scripts/python -m pytest tests/test_play_a_game_input.py -v`. Expected: the four new tests FAIL (the mark is dropped and the cards are read in the wrong order or refused); the old tests PASS.
- [x] **Step 3: Implement `request_deck()`.** Replace `deck.normalize_hash(input_hash)` by `deck.parse_typed_hash(input_hash)`. Keep the `validate_hash` loop and its error printing as it is. If the flag is `True`, print one line `The deck was read in the screen order (the top card is on the right).` before `The accepted hash: `. Rewrite two texts in plain short sentences, with exactly this content, and remove the old lines that call the order "reversed":
  - the instructions: (a) the hash is written from the top card to the bottom card; (b) the screen shows the deck the other way, top card on the right; (c) to type a deck as the screen shows it, start the line with `<` and write the top card last; (d) a deck line copied from the screen (the line with the symbols `◼ ⬓ ◻`) can be pasted as it is, no mark needed; (e) paste the line after "The new deck to play is:" to continue from that point; a menu line shows the deck before the top card goes to the bottom; (f) keep the examples of valid hashes and one example of `<`.
  - the prompt: `Enter a hash for the deck to play (top card first, or start with < for the order of the screen): `.
- [x] **Step 4: Run the new tests.** Expected: PASS. Then run `tests/test_play_a_game_golden.py` and `tests/test_play_a_game_equivalence.py`: the cases `win`, `stuck`, `bad_input` now FAIL because the instruction and prompt text changed (expected, Step 6); `loss` must still PASS.
- [x] **Step 5: Update `README.md`.** Replace the lines "Cards from top to bottom are displayed from right to left." and the hash paragraph with a short section "Entering a deck": the hash is top card first; the screen is the other way; the mark `<`; pasting a deck line or a menu line; the caveat of Step 3 (e). Keep the existing valid-hash examples. Update the docstring of `play_a_game.py` only if it says something that is now false (line 5 stays true).
- [x] **Step 6: Re-record the three golden outputs on purpose.** Run: `.venv/Scripts/python tests/golden/record_golden.py` (without `--rebuild-cases`). Check with `git status --short tests/golden` and `git diff tests/golden`: only `win.out`, `stuck.out` and `bad_input.out` changed; `loss.out`, every `.in` and `cases.json` did not; the changed lines are only the instruction block and the prompt line (the error texts for `1A1A` and `xyz` and everything from `Welcome to the new game` on are identical). If anything else differs, stop and find the cause before going on.
- [x] **Step 7: Run the full fast gate** plus `.venv/Scripts/python compare.py --replay` (exit 0; the engine is untouched).
- [x] **Step 8: Commit:** `git add play_a_game.py README.md tests/test_play_a_game_input.py tests/golden/win.out tests/golden/stuck.out tests/golden/bad_input.out` and `git commit -m "feat: play_a_game accepts the deck in the screen order (mark < or a pasted screen line); golden prompts re-recorded"`.

---

## Self-Review

- **Coverage:** option B of the conversation (accept the screen order as input, paste support) is Task 1 (parsing) and Task 2 (use, texts, docs, golden). The decision to keep the hash and the batch tools unchanged is in Global Constraints.
- **Names across tasks:** `SCREEN_MARK`, `LIFE_SYMBOLS`, `reverse_hash`, `parse_typed_hash` are defined in Task 1 and used by name in Task 2. `validate_hash` and `normalize_hash` are unchanged.
- **Risk:** the only changed existing artefacts are the three golden outputs; Task 2 Step 6 states what the diff may contain. The old input forms are pinned in Task 1 by the `normalize_hash` cases.
- **Known limit:** a menu line is the state before the top card moves to the bottom (documented, not hidden). A screen line piped through `?` replacement needs the mark.
