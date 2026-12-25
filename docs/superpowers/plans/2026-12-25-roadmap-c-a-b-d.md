# Handy Brawl: one turn loop, rules check, card actions on screen, solver — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Work through roadmap items C, A, B and D of `2026-12-25-engine-fixes-and-roadmap.md` in that order: one shared turn loop, a rules check of the warrior and the ogre against the rulebook, the card actions shown on screen, and a solver that can be run and compared.

**Architecture:** The engine (`handybrawl.py`, `cards.py`, `deck.py`) stays deterministic. A new `game.py` owns the one turn loop; `play_a_game.py` (asks a human, prints) and `simulate.py` (asks a policy, writes JSON) become thin callers. Every step is guarded by `pytest`, `compare.py --check` and `compare.py --replay`, plus new golden transcripts of `play_a_game.py`.

**Tech Stack:** Python 3.14 in `.venv` (Windows, Git Bash), colorama, pytest.

**Spec:** There is no separate spec. Binding input: the "Roadmap" section of `docs/superpowers/plans/2026-12-25-engine-fixes-and-roadmap.md` and the user's answers of 2026-12-25 (table below).

## Decisions already made by the user (2026-12-25)

| Question | Answer |
|---|---|
| Order | C, then A, then B, then D |
| A: which characters | **Warrior and ogre only** (cards 1–9). Check what is done against the rulebook. New characters are a later plan. |
| B: what first | **Card actions on screen.** Transcript file, separate window and no-colour option are not in this plan. |
| D: solver | Included, as the last part. |

## Decision gates (the executor STOPS and asks the user)

| Gate | Where | What to ask |
|---|---|---|
| G1 | End of Task 6 | The rules table has rows marked `diff` (code or card data differs from the rulebook) or `unclear`. Ask the user, row by row: real bug, intended, or "I will check the physical game". Write the answer into the table. |
| G2 | Start of Task 8 | Show the text mock-up of the card actions. Wait for "yes" or changes. Do not write display code before. |
| G3 | Task 7, every `unclear` row | Never guess a rule. The user owns the physical game. Ask. |

Everything else is decided in this plan. A ruling the executor must still make goes into the ledger as `Ruling:`.

## Global Constraints

- Run Python as `.venv/Scripts/python` (Git Bash) from the repo root. Set `PYTHONIOENCODING=utf-8` when running `play_a_game.py` or printing card actions (symbols such as `⟳`, `✱`).
- Never push. Never commit `gamerules/` (gitignored, someone else's PDFs) or `.superpowers/`. Commit only the commits this plan names, with explicit `git add <paths>`, after the user has started the execution. Do not commit changes to the older plan file unless the user asks.
- Do not edit or delete `tests/20*.txt` (2023 console logs). `tests/baseline/*.json` change only in a "re-record" commit of their own.
- No new runtime dependency (colorama only). Dev dependencies go to `requirements-dev.txt`.
- Menu numbers follow the generation order of the engine. Never reintroduce `set()` ordering.
- Commands that must keep working: `pytest -q`, `python compare.py --check`, `python compare.py --replay`, `python simulate.py --seed 2026 --decks 20 --policy random --verify` (all exit 0). **Exception:** a task that changes the rules (Task 7) makes `--check` and `--replay` differ on purpose; its second commit re-records the baseline and both are green again.
- A change of game behaviour must be visible as a `compare.py` diff and explained in the commit message. A refactor (Tasks 3, 4) must leave `--check` **identical**.
- The user writes plain, non-native English: answer in short, clear sentences without jargon. Check GBrain first (`recall`) when it is available; if it is in status-only mode, say so and continue.

## Review Focus

1. The shared loop must not change what `play_a_game.py` prints, byte for byte (colours included), for a win, a loss, a stuck game, an own deck with bad input first. (Task 2 records it, Tasks 3–4 keep it.)
2. The shared loop must not change one byte of `simulate.py`'s output: `compare.py --check` says `IDENTICAL` for the 4 baselines. (Task 3)
3. A rule fix changes many games at once. Each fix shows its `compare.py` summary, and the re-record is a separate commit. (Task 7)
4. Printing more symbols must not crash when the output goes to a file or a pipe on Windows with a non-UTF-8 code page (`python play_a_game.py > game.txt`). (Task 9)
5. The solver on a deck with no win inside the turn limit, or with a bad hash (empty, `1A1A`, card above 9), must give a clear message, not a traceback and not an empty "winner". (Task 10)

---

## Part C — one turn loop

### Task 1: close the review items parked in the first plan

**Files:**
- Modify: `play_a_game.py`, `display.py`, `tests/test_play_a_game_input.py`, `tests/test_game_bookkeeping.py`, `tests/test_play_a_game_equivalence.py`
- Create: `tests/test_play_a_game_stuck.py`

**Interfaces:**
- Consumes: `simulate.run(seed, decks, policy, max_turns, hashes=None, progress=True)`, `hb.report_game_status(game)`, `hb.recreate_game(d_hash)`.
- Produces: nothing new. This task makes the later golden transcripts (Task 2) record the final behaviour.

- [ ] **Step 1: Write the failing tests**
  - `test_play_a_game_input.py::test_end_of_input_at_first_prompt_is_clean`: stdin `''` → return code 1, `Traceback` not in stderr, `No more input` in stdout.
  - `test_play_a_game_stuck.py::test_stuck_game_ends_with_message_and_summary`: take the deck `2A4A5A6A1A9A7A3A8A` and `g = simulate.run(2, 1, 'active', 200, hashes=[that], progress=False)[0]`. First assert `g['outcome'] == 'stuck'` (this guards the fixture; if it fails, scan `simulate.run(seed, 50, policy, 200)` over seeds 1–20 and the four policies for the first game with outcome `stuck` and use that deck and policy). Replay the picks as in the equivalence test (`'y\n<hash>\n' + picks`), assert return code 0, `Every possible deck has been played already` in stdout, and that the last line of stdout matches `start deck: \w+ length of game: \d+` (the summary).
- [ ] **Step 2: Run** `pytest tests/test_play_a_game_input.py tests/test_play_a_game_stuck.py -q`. Expected: both FAIL (traceback; no summary line).
- [ ] **Step 3: Implement.** Guard the first `input()` of `play_a_game.py` like the other two (same one-line message, `sys.exit(1)`); take the three guarded reads into one helper `read_line(prompt: str) -> str` in `play_a_game.py`. On the stuck ending print the summary with `hb.report_game_status(hb.recreate_game(prev.hash_str))` before `break`. *Ruling to ledger: the summary is a small behaviour change chosen here, it is not in the old plan.*
- [ ] **Step 4: Strengthen four tests.** Add `'Traceback' not in proc.stderr` to `test_own_deck_is_accepted` and `test_invalid_hash_is_asked_again`; add `'No more input' in stdout` to `test_end_of_input_at_menu_is_clean`; in `test_game_bookkeeping.py` assert `proc.stdout.strip() == "['B', 'A']"` in the circle test and `any(not g['reported']['cyclic'] for g in games)` in the start-and-length test; in the equivalence test assert the list of report lines is not empty with a message that shows `proc.stdout[-500:]`. Complete the docstring line of `colour_card_hash` in `display.py`.
- [ ] **Step 5: Run** `pytest -q`, `compare.py --check`, `compare.py --replay`. Expected: all green and unchanged.
- [ ] **Step 6: Commit** `fix: end of input at the first prompt, summary for a stuck game, stronger tests`.

### Task 2: golden transcripts of `play_a_game.py`

**Files:**
- Create: `tests/golden/record_golden.py`, `tests/golden/cases.json`, `tests/golden/<case>.in`, `tests/golden/<case>.out`, `tests/test_play_a_game_golden.py`

**Interfaces:**
- Produces: for each case in `cases.json` (`name`, `stdin`) the exact stdout (ANSI codes kept) that `play_a_game.py` prints today. These files are the safety net for Task 4 and for Task 9, where they are re-recorded on purpose.

- [ ] **Step 1: Write `record_golden.py`.** It reads `cases.json`, runs `play_a_game.py` as a subprocess with each stdin (`PYTHONIOENCODING=utf-8`, timeout 120) and writes `<name>.in` and `<name>.out`. Four cases, stdin built with the same pick-replay code as `tests/test_play_a_game_equivalence.py` (move that code into a shared helper `tests/golden/replay.py` and import it from both): `loss` (hash `1A6A2A7A3A8A4A9A5A`, policy `first`), `win` (the first game with outcome `win` in `tests/baseline/sim-seed2026-active.json`, its hash and picks), `stuck` (the fixture of Task 1), `bad_input` (stdin `y\n1A1A\nxyz\n1 6 2 7 3 8 4 9 5\n` plus the picks of a game from that deck, policy `active`).
- [ ] **Step 2: Write `tests/test_play_a_game_golden.py::test_transcript_is_unchanged[case]`**: run `play_a_game.py` with the stored `.in` and assert `stdout == .out` and return code 0.
- [ ] **Step 3: Record** with the code as it is now (`.venv/Scripts/python tests/golden/record_golden.py`), then run `pytest -q`. Expected: all pass. Run the recorder a second time and `git diff --stat tests/golden`: it must show no change (the output is deterministic).
- [ ] **Step 4: Commit** `test: record golden transcripts of play_a_game.py`.

### Task 3: `game.py` — the one loop; `simulate.py` uses it

**Files:**
- Create: `game.py`, `tests/test_game_module.py`
- Modify: `simulate.py` (`play_game()` only; keep `run`, `main`, `recreate_game`, the JSON layout)

**Interfaces:**
- Produces, in `game.py`:
  - `@dataclass Menu`: `decks: list[Deck]` (sorted as shown to the player, never mutated by `play`), `played: Deck` (the deck whose top card was played), `side: str` (`'hero'|'monster'`), `lowest: int` (first selectable index), `candidates: list[int]` (selectable and not yet rejected, increasing), `auto: bool` (exactly one possible outcome).
  - `class Listener` with no-op methods `started(start: Deck)`, `menu_shown(menu: Menu)`, `auto_played(menu: Menu)`, `deck_played(new: Deck, status: dict)`, `already_played(index: int)`, `stuck(menu: Menu)`, `finished(result: GameResult)`. Subclasses override what they print.
  - `@dataclass GameResult`: `outcome: str` (`win|loss|draw|max_turns|stuck`), `final: Deck`, `turns: list[dict]` (the dict layout `simulate.py` writes today: `n, before, actor, side, menu, lowest, picks, auto, after, hero, monster`).
  - `play(start: Deck, choose: Callable[[Menu], int], listener: Listener | None = None, max_turns: int | None = None) -> GameResult`. `choose` is called only when `not menu.auto` and `menu.candidates` is not empty; the loop itself ends a game with outcome `stuck` when no candidate is left or the only outcome was played already. It clears `hb.game_turns` at the start. It never mutates `menu.decks`.
- Consumes: `hb.play_card`, `hb.make_copy`, `hb.back_shift`, `hb.get_status`, `hb.game_turns`.

- [ ] **Step 1: Write the failing tests** (`tests/test_game_module.py`), each on `game.play` with small choosers on `'1A6A2A7A3A8A4A9A5A'`:
  - `test_choose_is_called_only_for_real_choices`: a chooser that counts calls and returns `menu.candidates[0]`; assert every call had `menu.auto is False` and `len(menu.candidates) >= 1`.
  - `test_menu_decks_are_never_mutated`: chooser stores `[d.hash_str for d in menu.decks]` per call; after the game the same menus still hash the same way.
  - `test_max_turns`: `max_turns=3` → `outcome == 'max_turns'` and `len(turns) == 3`.
  - `test_stuck_when_no_candidate_is_left`: use the stuck fixture of Task 1 with the `active` policy copied from `simulate.choose_option` → `outcome == 'stuck'`.
  - `test_listener_order`: a recording listener sees `started` first and `finished` last, and one `deck_played` per turn.
- [ ] **Step 2: Run** `pytest tests/test_game_module.py -q`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement `game.py`** by moving the loop of `simulate.play_game()` into `play()` (that loop is the more complete one: it records the turns and the stuck rule). Put the policy call in a `choose` closure inside `simulate.play_game()`; `simulate.play_game()` keeps its signature and builds the same result dict from `GameResult`. The module docstring says: this is the only turn loop.
- [ ] **Step 4: Run** `pytest -q`, `compare.py --check`, `compare.py --replay`. Expected: all green and `--check` says `IDENTICAL` for all four files. If not, stop and find the difference; do not re-record.
- [ ] **Step 5: Commit** `refactor: move the turn loop to game.py, simulate.py uses it`.

### Task 4: `play_a_game.py` uses `game.py`

**Files:**
- Modify: `play_a_game.py`, `simulate.py` (docstring: remove "copies the loop of play_a_game.py"), `tests/test_play_a_game_equivalence.py` (docstring only)

**Interfaces:**
- Consumes: `game.play`, `game.Menu`, `game.Listener` (Task 3), `display.*`, `deck.normalize_hash`, `deck.validate_hash`.
- Produces: `play_a_game.py` with a `main()` under `if __name__ == '__main__':`, so importing it no longer runs `input()`. Inside: `class Printer(game.Listener)` (all printing), `ask(menu: game.Menu) -> int` (uses `request_number` with `minimum=menu.lowest`, `maximum=len(menu.decks) - 1`).

- [ ] **Step 1: Run** `pytest tests/test_play_a_game_golden.py -q` before changing anything. Expected: PASS (it is the net).
- [ ] **Step 2: Write the failing test** `tests/test_play_a_game_golden.py::test_import_does_not_read_input`: `python -I -c "import sys; sys.path.insert(0, ROOT); import play_a_game"` with stdin closed returns 0 (today it blocks or fails on `input()`).
- [ ] **Step 3: Implement.** Replace the top-level loop by `game.play(start, ask, Printer())`. Keep every message text and the print order identical: the golden transcripts decide. Keep `request_deck()`, `request_number()`, `read_line()` as they are.
- [ ] **Step 4: Run** `pytest -q` (golden and equivalence tests unchanged), `compare.py --check`, `compare.py --replay`. Expected: all green; no `.out` file changed (`git status` shows only code files).
- [ ] **Step 5: Commit** `refactor: play_a_game.py uses the shared turn loop`.

---

## Part A — rules check, warrior and ogre (cards 1–9)

Actions and features used by cards 1–9 (checked in `cards.py`): `hit` (1–9), `rotate` (1–9), `delay` and `quicken` (1–5), `heal` (2, 4, 7, 8, 9), `pull` (6–9), `push` (6, 7, 9); features `heavy`, `shield`, `reaction: shield rotate`. Everything else (`arrow`, `maneuver`, `teleport`, `inspire`, `death`, `void`, `claws`, `condition`) belongs to other characters and is out of scope.

### Task 5: rules table and card data check (documentation only)

**Files:**
- Create: `docs/rules/warrior-ogre-check.md`
- Read: `gamerules/Rulebook_-_2.5_-_EN.pdf`, `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf`, `gamerules/2.5_-_a4.pdf` (Read tool, `pages` at most 20 per call)

**Interfaces:**
- Produces: a table with the columns `Rule (rulebook page)`, `Code location (file:function)`, `Test`, `Status` (`ok`, `diff`, `unclear`, `untested`), `Decision` (empty until G1). Rows needed at least for: turn order and deck order; activating the top card, rows, hero may skip actions, monster does all actions; the card moves to the bottom after it is played (`back_shift`); the rotation of a card by life state (`rotate`); `hit` (range, target, which cards are hit, wounded and exhausted); `heavy`; `shield` and the reaction that rotates; `delay`, `quicken`, `push`, `pull` (positions, limits at the ends of the deck); `heal`; win, loss and draw (`get_status`); the monster's first-card rule. A second table compares **every section of the cards 1–9** in `cards.py` with the reference cards (life state, feature, shield or reaction, rows, action, range, target).

- [ ] **Step 1: Read the rulebook** and write the first table. Every row cites a rulebook page.
- [ ] **Step 2: Read the reference cards** for the warrior and the ogre and write the second table. Mark each difference with the card, section and both values.
- [ ] **Step 3: Verify the code location of each row** by reading the engine; do not change any code in this task. A row where the code clearly does something else than the rulebook is `diff`; a rule the text leaves open is `unclear`.
- [ ] **Step 4: Commit** `docs: rules check table for warrior and ogre` (the file only).

### Task 6: tests for the rules that already match

**Files:**
- Create: `tests/rules/helpers.py`, `tests/rules/test_warrior_ogre_actions.py`

**Interfaces:**
- Produces: `helpers.outcomes(hash_str: str) -> list[str]` — the sorted `hash_str` of every deck in `hb.play_card(deck.Deck(hash_str))`; `helpers.status(hash_str: str) -> dict` — `hb.get_status` of that deck. Tests use short hand-built decks, not whole games.

- [ ] **Step 1: Write one test per table row marked `ok`** or `untested` in Task 5, each with the rulebook page in a comment and the expected deck hashes written by hand from the rule text (not copied from the engine's output). Example shape: `test_hit_range_2_hits_the_second_card` builds a three-card deck, plays the top card, asserts the expected hash is among `outcomes(...)`. Rows marked `diff` or `unclear` get no test yet.
- [ ] **Step 2: Run** `pytest tests/rules -q`. Expected: all pass. A failing test means the table said `ok` wrongly: change the row to `diff` and keep the failing test out of the commit until G1.
- [ ] **Step 3: Run** `pytest -q`, `compare.py --check`, `compare.py --replay`. Expected: unchanged.
- [ ] **Step 4: Commit** `test: hand-built tests for the warrior and ogre rules that already match`.
- [ ] **Step 5: GATE G1.** Show the user the rows with `diff` and `unclear` (card, rule, page, what the code does, what the book says). Ask for a decision per row. Write each answer into the `Decision` column and commit the table `docs: decisions on the rules differences`. **Do not start Task 7 before this.**

### Task 7: fix one confirmed rule (repeat once per row the user decided is a bug)

The number of repetitions is not known now: it is the number of rows with decision `bug`. Create one sub-task per row, in the order of the table. A row with decision `unclear` or `I will check` waits (G3).

**Files:**
- Modify: the engine function named in the row (`handybrawl.py`) or the card data (`cards.py`), `tests/rules/test_warrior_ogre_actions.py`, `tests/baseline/*.json`, `tests/baseline/README.md`, `docs/rules/warrior-ogre-check.md` (status `fixed`)

- [ ] **Step 1: Write the failing test** for the row, with the page cited and the expected hashes written by hand. Run it. Expected: FAIL for the reason in the table.
- [ ] **Step 2: Implement the smallest fix.**
- [ ] **Step 3: Run** `pytest tests/rules -q` (pass), then `compare.py --check` and `compare.py --replay`. Expected: they now **differ**; save both summaries. Acceptable: differences only in the games and states that use the fixed rule. If a fix changes menus at turn 1 of most games for a rule that a card in the start deck seldom uses, stop and re-read the rule.
- [ ] **Step 4: Commit the fix** `fix(rules): <rule>` (message: the page, the two `compare.py` summaries, and that the baseline is outdated until the next commit). `pytest -q` is expected to fail in `tests/test_baseline.py` only.
- [ ] **Step 5: Re-record** the four baselines with the commands in `tests/baseline/README.md` (`python simulate.py --seed 2026 --decks 50 --policy <p> --quiet --out tests/baseline/sim-seed2026-<p>.json`), update the engine commit and any outcome counts in that README, set the row to `fixed`. Run `pytest -q`, `compare.py --check`, `compare.py --replay`. Expected: all green and identical.
- [ ] **Step 6: Commit** `test: re-record baseline after the fix of <rule>` (message: outcome counts before and after).

---

## Part B — card actions on screen

### Task 8: text mock-up (GATE G2)

**Files:**
- Create: `docs/ui/card-actions-mockup.md`

- [ ] **Step 1: Write the mock-up** from a real turn of `play_a_game.py` (run it, copy the real menu). Show the proposal below and one alternative.

  Proposal (the actions of the card that is being played, one line per row, before the menu):
  ```
  Playing 3D (warrior, wounded):
    row 1:  ✱ hit 4 enemy
    row 2:  -> quicken 2 any
  Menu:
    0 : 5A◼  9A◼  4A◼  8A◼  3A◼  ...   (do nothing)
    1 : 5A◼  9A◼  ...                   (damage, 2)
  ```
  Alternative: the same, plus all four sections of the card (A–D) with the active one marked, so a player sees what a rotation will bring.
- [ ] **Step 2: ASK THE USER.** Which variant, which symbols or words (`hit` or `✱`), what to do with the features `heavy`, `shield` and the shield reaction. Record the answer in the file.
- [ ] **Step 3: Commit** `docs: approved mock-up for the card actions display`.

### Task 9: show the card actions

**Files:**
- Modify: `display.py`, `play_a_game.py` (`Printer`), `README.md`, the help text in `request_deck()`
- Create: `tests/test_display_actions.py`
- Re-record: `tests/golden/*.out` (second commit)

**Interfaces:**
- Produces: `display.describe_card(card: list) -> str` — the text block of the approved mock-up for one card `[number, section]` (rows, actions, features), and `display.action_text(action: tuple) -> str`, which never raises: an unknown action name falls back to `name range target`.
- Consumes: `game.Menu.played` (Task 3), `cards.cards`.

- [ ] **Step 1: Write the failing tests** (`tests/test_display_actions.py`), expected strings copied from the approved mock-up: `test_describe_card_1A` (card 1, section A: `hit 2 enemy` row and `delay 2 any` + `rotate` row); `test_describe_card_with_shield_and_heavy` (one warrior and one ogre card that have these features: pick them from `cards.py`); `test_every_action_of_cards_1_to_9_has_text` (for all 36 sections, `action_text` returns a non-empty string without `None`); `test_unknown_action_does_not_raise`.
  - Output safety: `tests/test_display_actions.py::test_output_to_cp1252_pipe_does_not_crash`: run `play_a_game.py` with stdin of a short game and `PYTHONIOENCODING=cp1252`; return code 0, no `UnicodeEncodeError` in stderr.
- [ ] **Step 2: Run** them. Expected: FAIL.
- [ ] **Step 3: Implement.** `Printer.menu_shown` prints `display.describe_card(menu.played.cards[0])` before the menu. In `main()`, call `sys.stdout.reconfigure(errors='replace')` so a non-UTF-8 pipe prints `?` instead of crashing. Remove the README sentence "The cards design and available actions on sections are not displayed" and the same sentence in `request_deck()`; describe the new output instead.
- [ ] **Step 4: Run** `pytest -q`. Expected: only the golden tests fail (the output changed on purpose); everything else passes, `compare.py --check` and `--replay` unchanged (the engine did not change).
- [ ] **Step 5: Commit** `feat: show the actions of the played card` (message: golden transcripts are re-recorded in the next commit).
- [ ] **Step 6: Re-record** the golden files (`tests/golden/record_golden.py`), read the diff of one `.out` to see only the added action lines, run `pytest -q` (green).
- [ ] **Step 7: Commit** `test: re-record golden transcripts with the card actions`.

---

## Part D — solver

### Task 10: `find_shortest_by_recursion.py` with arguments and a result file

**Files:**
- Modify: `find_shortest_by_recursion.py`
- Create: `tests/test_solver.py`, `tests/solver_reference/<hash>.json` (reference results of the old script, Step 1)

**Interfaces:**
- Produces: `solve(start_hash: str, max_turns: int = 12) -> dict` returning `{'start', 'max_turns', 'found': bool, 'turns': int | None, 'hero': float | None, 'monster': float | None, 'chain': list[str]}` (`chain` = the deck hashes of the best game from the start deck, `[]` if not found); `main(argv=None) -> int` with `--hash H` or (`--seed S` and `--deck-index I`, using `simulate.random_deck_hash`), `--max-turns N` (default 12, the old hard-coded `winner_game_length`), `--out FILE`. The result has no time stamps, so it is a pure function of its inputs; the time taken is printed only.
- Consumes: `deck.validate_hash`, `simulate.random_deck_hash`, `hb.*` as the old script does.

- [ ] **Step 1: Record the old behaviour first.** Run the unchanged script on `1A6A2A8A3A` (5 cards) and `1A6A2A7A3A8A4A` (7 cards, the 2023 log says 10 turns and hero life 3.5; `tests/2023-01-30 rec 1A6A2A7A3A8A4A.txt`), by editing `start_hash` in a scratch copy outside the repo. Save turns, hero life and chain as `tests/solver_reference/<hash>.json`. Compare turns and life with the 2023 logs; if they differ, report it, do not guess which is right.
- [ ] **Step 2: Write the failing tests** (`tests/test_solver.py`, fast ones): `test_solve_matches_the_recorded_old_result` for the 5-card deck against its reference file; `test_no_win_inside_the_limit_is_reported` (`solve('1A6A2A8A3A', max_turns=1)['found'] is False`, `chain == []`); `test_bad_hash_exits_2` (`main(['--hash','1A1A'])` raises `SystemExit` with code 2, also for `''` and `'10A6A'`); `test_out_file_is_written_and_stable` (two runs write byte-identical JSON).
- [ ] **Step 3: Run** them. Expected: FAIL.
- [ ] **Step 4: Implement.** Wrap the module-level code in `solve()` and `main()` under `if __name__ == '__main__'`; move the globals (`winner_game_length`, `winner`, `game_turns`, `start`) into `solve()` state; keep the search algorithm and its order of exploration unchanged. Validate the hash with `deck.validate_hash`; a `ValueError` becomes `parser.error` (exit 2). Print "no winning game found within N turns" when `found` is false and exit 0.
- [ ] **Step 5: Run** `pytest -q` (fast tests), `compare.py --check`, `compare.py --replay`. Expected: green, unchanged.
- [ ] **Step 6: Commit** `feat: solver takes arguments, validates the hash and writes a result file`.

### Task 11: slow-tier baseline for the solver

**Files:**
- Modify: `pytest.ini` (marker `slow`, `addopts = -m "not slow"`), `tests/baseline/README.md`, `README.md`
- Create: `tests/baseline/solver/solver-<hash>.json` (2–3 short decks), `tests/test_solver_baseline.py`

- [ ] **Step 1: Record** `python find_shortest_by_recursion.py --hash <h> --out tests/baseline/solver/solver-<h>.json` for `1A6A2A8A3A`, `1A6A2A7A3A8A4A` and one seeded deck of at most 7 cards chosen by running a few `--seed 2026 --deck-index i` short decks (note the time each takes; skip a deck over 5 minutes).
- [ ] **Step 2: Write** `tests/test_solver_baseline.py::test_solver_result_is_reproduced[file]`, marked `@pytest.mark.slow`: re-run `solve` and assert equality with the recorded file. Add the marker to `pytest.ini`.
- [ ] **Step 3: Run** `pytest -q` (the slow tests are skipped, fast and green) and `pytest -m slow -q` (all pass; note the run time in the README paragraph).
- [ ] **Step 4: Document** in `tests/baseline/README.md` and `README.md`: how to run the slow tier and how to re-record.
- [ ] **Step 5: Commit** `test: slow-tier baseline for the solver`.

---

## Not in this plan (ask the user before any of these)

- Characters beyond warrior and ogre (huntress and vampire, pyromancer and spider, cursed with werewolf and demon): `cards.py` has data for them, the engine does not finish their actions (`teleport`, `inspire`, `condition`, `death`, `void`, `claws`, `flip`). A later plan, after Part A.
- UI items other than the card actions: a transcript file, running in a separate terminal window, a no-colour option.

## Definition of done

`pytest -q` is green (fast tier); `pytest -m slow` is green; `compare.py --check` and `--replay` exit 0; `game.py` holds the only turn loop; `play_a_game.py` prints the actions of the played card and its transcripts are pinned; `docs/rules/warrior-ogre-check.md` has a decision for every row and no row is `diff`; the solver runs from the command line and has a recorded baseline; nothing pushed unless the user asked.
