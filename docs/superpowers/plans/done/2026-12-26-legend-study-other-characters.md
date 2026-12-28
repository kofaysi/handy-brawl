# Legend Wording, Study of the New Rules, Other Characters: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Keep this file up to date while you run it, not at the end.** Mark each step `- [x]` as soon as it is done. Right after the step, add a short note in italics, like `*(Done. Note: ...)*`. The note says what differed from the plan: an automatic decision (a ruling) and why, a correction, a finding, the commit. If the step went exactly as written, `*(Done.)*` is enough. Someone who reads the plan afterwards must understand what really happened.
>
> **When the plan is done:** move the file to `docs/superpowers/plans/done/` with `git mv` and commit it (`docs: mark <plan> done and move it to done`).
>
> **This plan has real stops.** Tasks 6, 9, 11 and 13 (the rules checks) need the user's decision, row by row. They are NOT "rulings, not stalls" items: stop and ask the user, in the style described in "Rules-check style" below. Do not guess a rule.

**Goal:** (1) Make the start legend of `play_a_game.py` use the same words as the card text. (2) Play the cards 1-9 with the new rules and write down what happens. (3) Bring the other characters (huntress, vampire, pyromancer, spider, cursed, werewolf, demon: cards 10-36) into the engine, one character at a time, after a one-by-one rules check with the user.

**Architecture:** Same method as the plan `2026-12-25-roadmap-c-a-b-d.md` (Part A): write a rules table from the v2.5 book first, let the user decide each differing row, then fix the engine with tests derived by hand from the book, then re-record the baselines in a separate commit. The one turn loop (`game.py`), the display (`display.py`) and the solver stay as they are; only the engine (`handybrawl.py`), the card data (`cards.py`) and the gate in `deck.py` grow.

**Tech Stack:** Python 3.14 in `.venv` (run as `.venv/Scripts/python` from the repo root), pytest, Git Bash on Windows. No new runtime dependency (colorama only; dev dependencies go to `requirements-dev.txt`).

**Spec:** No spec file exists. The rules are the official rulebook v2.5 in `gamerules/` (gitignored, never commit):
`Rulebook_-_2.5_-_EN.pdf`, `Reference_Cards_-_2.5_-_EN_-_A4.pdf` (the help cards), `2.5_-_a4.pdf` (the printed cards; PDF page 1 = sides A/B, page 2 = sides C/D). Use `pdftotext -layout` and `pdftoppm`. The finished tables of Part A in `docs/rules/warrior-ogre-check.md` show the format and the decisions already made (they bind: see "Decided rules"). The decisions of the user at each gate are the binding authority for the rest. Rulings made without a spec are provisional: write them into the ledger.

## Global Constraints

- Never push. Never commit `gamerules/` or `.superpowers/`. Never edit or delete `tests/20*.txt`.
- Explicit `git add <paths>`; never `git add -A`.
- The engine is deterministic: menu numbers follow the engine's generation order. Never reintroduce `set()` ordering.
- Baselines (`tests/baseline/*.json`) and golden transcripts (`tests/golden/*`) change only in a commit of their own ("re-record"), after a fix commit. Re-record only when the user's decision made the change.
- Cards 1-9 must keep working: until a task says the opposite, `compare.py --check` and `--replay` must still exit 0. A character task that changes the behaviour of cards 1-9 is a rule change: it needs a user decision and a re-record commit.
- Rules table language: plain, short sentences. The user is not a native English speaker.
- Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Fast gate before every commit: `.venv/Scripts/python -m pytest -q` (127 tests at the start of this plan). Slow tier: `.venv/Scripts/python -m pytest -m slow -q` (3 solver baselines, about 1 minute). Also `.venv/Scripts/python compare.py --check` and `--replay` exit 0, and `PYTHONIOENCODING=utf-8 .venv/Scripts/python simulate.py --seed 2026 --decks 20 --policy random --verify` exits 0.

## Decided rules (from Part A; they stay in force)

- The hero may skip any action, or do only its rotate (R4+R5). The monster's row has a mandatory rotate (R8).
- All cards exhausted = LOSS (R13). A solver win needs hero > 0.
- A hero hit may target any non-exhausted card in range, own heroes included, when the icon colour is `any` (R19). Blocks protect the side of the target (p. 10): a hero block is optional and any one in range may be used; a monster block is mandatory, uses the furthest block in range, and applies only to a monster target. A hero's block must not cancel a hero's hit on a monster (R21).
- Delay and quicken may pass heavy cards and keep every distance 1..X (R27+R28). The warrior's heal may target any wounded card (R33).
- The card data of the cards 1-9 follows the printed v2.5 cards. The code's data for the other cards may come from the older v2.3 cards: compare every card with the PDF.

## Rules-check style (binding; from the user's feedback)

The user did not play for three years. Ask about ONE rule row at a time, in plain words, never a batch:
1. An example deck (a hash such as `10A 6A 2A`) with what is on the top card.
2. The book page and the quote (printed page number), or the card side.
3. What the code does now.
4. The options: A = the code is wrong (fix it), B = the code is on purpose or follows an older rule (keep), C = check with the physical cards.
The user answers "A", "B" or "C" (sometimes with a reason). Record each answer in the table, column Decision. Do not ask about rows where the code and the book agree: just mark them `ok`. Use `AskUserQuestion` with one question per call, or plain text.

## Review Focus

- A deck of cards 1-9 plays the same as before: the character work must not change any game of the 4 baselines (`compare.py --check`, `--replay`).
- A deck that mixes characters (for example `10A6A11A7A12A8A13A9A14A`, the 2023-02-27 log) must not crash on any action; an action that is not implemented yet must be refused with a readable message at the start (`deck.validate_hash`), never in the middle of a game.
- A card with the feature `trap`, `webs` or `venom`: the data stores the feature as a set (`{'trap'}`) while the webs/venom checks in `hit_deck`, `maneuver_deck`, `teleport_deck` compare with a string (`== 'webs'`), so they never fire. A test must show a deck where webs/venom really blocks the action (once the user has decided the rule).
- The text of the menu stays unambiguous when two different actions print the same ` ⟳ N` (the block reaction and the huntress `maneuver`).
- The study numbers (win/loss/stuck) must be reproducible: the same seed gives the same table, byte for byte.

## File Structure

- Modify `play_a_game.py` (legend), `tests/golden/*` (re-record).
- Modify `find_shortest_by_recursion.py` (two small solver wording/edge fixes).
- Create `study.py` (policy comparison over seeds and character sets) and `docs/study/2026-12-26-cards-1-9.md` (its report).
- Create `characters.py` (which cards belong to which character and which are implemented); modify `deck.py` (`validate_hash`), `simulate.py` (`--characters`), `play_a_game.py` (message).
- Create `docs/rules/<character>-check.md` per character (same format as `warrior-ogre-check.md`) and `tests/rules/test_<character>_actions.py`.
- Modify `handybrawl.py`, `cards.py` per the decisions.

Characters of `cards.py` (card numbers; `H` = hero, `M` = monster):

| Character | Cards | Side | Actions the engine does not finish yet |
|---|---|---|---|
| huntress | 10-14 | H | `arrow`, `maneuver`, `dodge` (reaction), `trap` (feature) are coded but unchecked |
| vampire | 15-18 | M | `flip`, `inspire`, `pull`; card 18 has a block |
| pyromancer | 19-23 | H | `pay fire` (a condition, empty function `condition`), `fire` (reaction), `teleport`, `maneuver` |
| spider | 24-27 | M | `swarm`, `resurrect`, `webs`/`venom` features; card 27 has a block |
| cursed | 28-31 | H | `claws` (empty), `inspire`, `teleport`, `maneuver`; section C has `type={'werewolf'}` (the card turns into a werewolf) |
| werewolf | 32 | M | `teleport`, `inspire`, `maneuver`, `heal`, a block, `type={'werewolf'}` |
| demon | 33-36 | M | `count rage` (a condition, empty), `claws` (empty), a block |

`death` and `void` are in `play_action`'s table but no card uses them as an action name in cards 10-36: ask in Task 13 whether they belong to a card at all, or remove them.

---

### Task 1: The start legend says hit / block / heal

**Files:**
- Modify: `play_a_game.py` (the dict `card_action_symbols` in `Printer.game_started`, about lines 168-183)
- Modify: `display.py` only if a legend source of truth is wanted (see Step 3)
- Re-record: `tests/golden/*.out` (and `cases.json` if the runner needs it)
- Test: `tests/test_display_actions.py`

**Interfaces:**
- Consumes: `display.action_symbols = dict(hit='✱', rotate='⟳', delay='<-', quicken='->', heal='+', push='>>', pull='<<')` and the words of `display.action_text`.
- Produces: a legend whose keys are exactly the action words that `action_text` prints: `hit`, `block` (the reaction), `heal`, `delay`, `quicken`, `rotate`, `flip`, `dodge`, `push`, `pull`.

- [x] **Step 1: Write the failing test** in `tests/test_display_actions.py`: `test_legend_uses_the_card_text_words` runs `play_a_game.Printer().game_started(...)` (or `play_a_game.main` on the `win` golden input, whichever the existing tests already do; copy their way) and asserts that the output contains `hit` and `heal` and `block`, and does NOT contain `damage`, `shield` or `revive`.
- [x] **Step 2: Run it, expect FAIL:** `.venv/Scripts/python -m pytest tests/test_display_actions.py::test_legend_uses_the_card_text_words -q`
- [x] **Step 3: Change the legend dict** to the new words. The symbols stay (`hit='✱'`, `block='⛨'`, `heal='+'`, `rotate='⟳'`, `delay='<-'`, `quicken='->'`, `flip='↩'`, `dodge='X'`, `push='>>'`, `pull='<<'`). Build it from `display.action_symbols` where the key exists there, so that the two cannot drift apart. Leave the other legend lines as they are.
- [x] **Step 4: Run the test, expect PASS. Run the fast gate:** the golden tests now FAIL on the changed legend line only. Check with `git diff --no-index` that the only change in the new output is the legend (use `tests/golden/record_golden.py --help` for the flags).
- [x] **Step 5: Commit the fix** (code + the new test, no golden files): `git add play_a_game.py display.py tests/test_display_actions.py` then `git commit -m "fix: start legend uses hit, block and heal like the card text"`.
- [x] **Step 6: Re-record the golden transcripts** with `.venv/Scripts/python tests/golden/record_golden.py --rebuild-cases` (read `tests/baseline/README.md` for the exact flow). Run the whole fast gate, `compare.py --check`, `compare.py --replay` (baselines must NOT change: this is text only).
- [x] **Step 7: Commit the re-record:** `git add tests/golden` and `git commit -m "test: re-record golden transcripts with the new legend"`.

### Task 2: Two small solver fixes

**Files:**
- Modify: `find_shortest_by_recursion.py`
- Test: `tests/test_solver.py`

**Interfaces:**
- Consumes: `solve(start_hash, max_turns)` returns `{'start','max_turns','found','turns','hero','monster','chain'}`; `main(argv)`.
- Produces: the same API; no change of the result for a deck that needs at least one turn.

- [x] **Step 1: Write the failing tests** in `tests/test_solver.py`:
  - `test_already_finished_start_deck_needs_zero_turns`: `solve('1A6C')`... use a start deck that is already a win (monster life 0, hero > 0), for example one built with the helpers of `tests/rules/helpers.py` (a hero card healthy, an ogre card exhausted: take `1A6C`, confirm with `hb.get_status`). Assert `found is True` and `turns == 0` and `len(chain) == 1`.
  - `test_no_win_message_has_correct_plural`: run `main(['--hash', <hash>, '--max-turns', '1'])` on a deck that cannot win in 0 turns, capture stdout, assert it contains `fewer than 1 turn ` and not `1 turns`; and the success line for `turns == 1` reads `1 turn`, for more `N turns`.
- [x] **Step 2: Run, expect FAIL.**
- [x] **Step 3: Fix** `solve()` (a start deck that already satisfies the win test returns turns 0 before the search) and the two messages (singular/plural helper, one private function `_turns(n) -> str`).
- [x] **Step 4: Run** the fast gate and the slow tier (`pytest -m slow -q`): the 3 solver baselines must be unchanged.
- [x] **Step 5: Commit:** `git add find_shortest_by_recursion.py tests/test_solver.py` and `git commit -m "fix: solver counts an already won deck as zero turns, singular and plural in its messages"`.

### Task 3: Study tool and the report for cards 1-9

**Files:**
- Create: `study.py`, `tests/test_study.py`, `docs/study/2026-12-26-cards-1-9.md`

**Interfaces:**
- Consumes: `simulate.run(seed, decks, policy, max_turns, hashes=None, progress=True)` (returns the list of games; read `simulate.summary(games)` for the outcome counts: win / loss / stuck, turns) and `simulate.POLICIES`.
- Produces: `study.study(seeds: list[int], decks: int, policies=simulate.POLICIES, max_turns=200) -> dict` with `{policy: {'win': n, 'loss': n, 'stuck': n, 'games': n, 'mean_turns_win': float|None}}`, and `study.format_table(result) -> str` (a Markdown table). CLI: `python study.py --seeds 2026 2027 2028 --decks 50 --out docs/study/<file>.md`. No time stamps in the output: the same arguments give byte-identical text.

- [x] **Step 1: Write the failing tests** in `tests/test_study.py`:
  - `test_study_is_deterministic`: two calls of `study.study([7], 4, ['first','active'])` give equal dicts.
  - `test_counts_add_up`: for each policy `win + loss + stuck == games`.
  - `test_format_table_has_one_row_per_policy`: the text has a header row and 4 policy rows.
  (use small numbers: the fast tier must stay fast; each test under 5 seconds.)
- [x] **Step 2: Run, expect FAIL** (`ModuleNotFoundError: study`).
- [x] **Step 3: Implement `study.py`** on top of `simulate.run`/`simulate.summary`. Do not copy game logic. Do not write into `tests/baseline/`. Progress lines go to stderr.
- [x] **Step 4: Run the tests, expect PASS.**
- [x] **Step 5: Run the real study** (seeds 2026, 2027, 2028; 50 decks each; all four policies): `PYTHONIOENCODING=utf-8 .venv/Scripts/python study.py --seeds 2026 2027 2028 --decks 50 --out docs/study/2026-12-26-cards-1-9.md`. It takes a few minutes: run it in the background. The known reference is seed 2026, 50 decks, policy `active`: 2 wins, 47 losses, 1 stuck (from the baseline file `tests/baseline/sim-seed2026-active.json`): the new table must agree for that seed.
- [x] **Step 6: Write the short report** at the top of the same file (plain words, under 40 lines): the table; one paragraph on what changed against the old rules (the `active` policy hit its own cards: before the fixes 4 wins in 50 decks, after 2); the number of stuck games and one example hash; what the numbers mean (the policies are naive, so this is about the engine, not about the best play). Add a question list for the user if something looks wrong (for example: a policy that never wins in 150 decks).
- [x] **Step 7: Run the fast gate and commit:** `git add study.py tests/test_study.py docs/study/2026-12-26-cards-1-9.md` and `git commit -m "feat: study tool and report of the policies on cards 1-9"`.

### Task 4: Character registry and a gate that says which cards are playable

**Files:**
- Create: `characters.py`, `tests/test_characters.py`
- Modify: `deck.py` (`validate_hash`, line 62), `simulate.py` (`CARD_NUMBERS`, `random_deck_hash`, `--characters`), `play_a_game.py` (nothing but the message path, if any)
- Test: `tests/test_deck.py`, `tests/test_simulate.py`

**Interfaces:**
- Produces in `characters.py`:
  - `CHARACTERS: dict[str, tuple[int, ...]]` = `{'warrior': (1,2,3,4,5), 'ogre': (6,7,8,9), 'huntress': (10..14), 'vampire': (15..18), 'pyromancer': (19..23), 'spider': (24..27), 'cursed': (28..31), 'werewolf': (32,), 'demon': (33..36)}` (derive from `cards.cards[n]['header']['name']`, do not type the numbers twice; a test checks that the two agree).
  - `IMPLEMENTED: set[str]` = `{'warrior', 'ogre'}` at the start of this task. Each character task adds its name when (and only when) the user's rules check is done and the actions work.
  - `implemented_cards() -> list[int]` (sorted).
  - `unimplemented_reason(n: int) -> str | None` returns `None` or a sentence like `'Card 12 (huntress) is not implemented yet.'`.
- `deck.validate_hash` raises `ValueError(unimplemented_reason(n))` for the first card that is not implemented; the old message for numbers outside 1-36 stays readable (`'Card numbers must be in the range 1 to 36.'`).
- `simulate.random_deck_hash(seed, index, characters=('warrior','ogre'))`: the default gives exactly the old deck for every seed (the 4 baselines prove it).

- [x] **Step 1: Write the failing tests:**
  - `test_characters_agree_with_card_data`: for every n in `cards.cards` the name in `CHARACTERS` is the header name; every card belongs to exactly one character.
  - `test_validate_hash_refuses_unimplemented_card`: `deck.validate_hash('10A6A')` raises `ValueError` and the message contains `huntress`.
  - `test_validate_hash_keeps_old_range_message`: `validate_hash('37A')` message contains `1 to 36`.
  - `test_random_deck_hash_default_is_unchanged`: `simulate.random_deck_hash(2026, 0)` equals the value of the current code (copy it from the baseline manifest file `tests/baseline/sim-seed2026-first.json`, first game's start hash).
  - `test_random_deck_hash_with_characters`: with `characters=('huntress','ogre')` all card numbers are from 6-14 and the length is 9 (5 + 4).
- [x] **Step 2: Run, expect FAIL.**
- [x] **Step 3: Implement.** `simulate.py`: keep the module constant name `CARD_NUMBERS` working for old imports (it is used by tests) and add the parameter. `--characters` takes a comma list, default `warrior,ogre`; refuse a character not in `IMPLEMENTED` with `parser.error`.
- [x] **Step 4: Run the fast gate, `compare.py --check`, `--replay`, the `--verify` command:** all must be green and unchanged.
- [x] **Step 5: Commit:** `git add characters.py deck.py simulate.py tests/test_characters.py tests/test_deck.py tests/test_simulate.py` and `git commit -m "feat: character registry, the deck gate names the cards that are not implemented"`.

### Task 5: The menu label of a block reaction does not clash with the huntress maneuver

**Files:**
- Modify: `handybrawl.py` or `display.py` and `play_a_game.py` (`menu_action_text`, about line 148-155)
- Test: `tests/test_play_a_game_input.py` or `tests/test_display_actions.py`

**Interfaces:**
- Consumes: the action list of a deck, `deck.actions[...]` entries like `('rotate', i, 'self')`, and `play_a_game.menu_action_text`. Today a block's reaction and the huntress's `maneuver` both end up as the text ` ⟳ N` with N >= 1, and the label `(block ⟳ N)` is guessed from the text with `re.fullmatch(r' ⟳ ([1-9]\d*)', text)`.
- Produces: the engine marks the reaction explicitly: `block_results` in `hit_deck` (and the dodge branch) record the action as `('block', i, 'self')`-style or carry a marker such as `('rotate', i, 'self', 'reaction')`; choose ONE form, keep `play_action` accepting it, and make `display.action_text` print `block ⟳ N` / `dodge ⟳ N` for it. The label code in `play_a_game.py` then reads the marker, not the text.

- [x] **Step 1: Write the failing test:** a hand-built deck in which a hero maneuver (huntress card 10 top, an ally card at place 2) and a block reaction can both occur: assert the maneuver's menu text is `⟳ rotate ally ...`/`maneuver ...` (whatever `display.action_text` gives for `maneuver`) and the block's is `(block ⟳ N)`. For cards 1-9 only the block case exists: assert the 4 golden transcripts do not change (they must be byte-identical: this task is a refactor for cards 1-9).
- [x] **Step 2: Run, expect FAIL.** **Step 3: Implement.** **Step 4: Fast gate, `compare.py --check/--replay` green and baselines/golden unchanged** (if a baseline changes, the marker leaked into the compared data: fix the marker, never re-record here).
- [x] **Step 5: Commit:** `git commit -m "refactor: the engine marks block reactions, the menu label no longer guesses from text"` (explicit `git add` of the changed files).

---

## Per-character procedure (Tasks 6-13)

Each character (or pair) gets three kinds of task, in this order, and each of the three is a separate commit group:

- **Check task** (gate): create `docs/rules/<character>-check.md` in the format of `warrior-ogre-check.md`: table R (rules and actions used by these cards, with book page and quote, what the code does, Status) and table C (card data: every side A-D of every card of the character against the printed card in `2.5_-_a4.pdf`: life, feature, block/dodge/shield, each row of actions, range, target, mandatory rotate). Mark `ok` / `diff` / `unclear`. Then ask the user about every `diff`/`unclear` row, one by one (see "Rules-check style"), and write the Decision. Commit only the table: `docs: rules check of <character>`. Also read the help card (`Reference_Cards_..pdf`) of the character.
- **Fix tasks** (one per group of related decisions, like Part A: group by action or reaction): for each row decided `bug`: write the failing test FIRST from the book (a short hand-built deck, the expected outcomes written down by hand from the book, not copied from the engine output; see `tests/rules/test_warrior_ogre_actions.py` and `tests/rules/helpers.py` for the style), run it to see it fail for the right reason, fix `handybrawl.py` / `cards.py`, run it, set the table row to `fixed`, commit the fix. If a fix changes a game of cards 1-9, the baseline differs on purpose: commit the fix, then run `compare.py --check`/`--replay`, look at the differences (they must be explained by the fix), and re-record in a separate commit (`test: re-record baseline after <fix>`; read `tests/baseline/README.md` for how).
- **Close task**: add the character name to `characters.IMPLEMENTED`; write a smoke test that plays 20 seeded random decks of the new character plus an already implemented opposite side to the end (no crash, outcomes in {win, loss, stuck}); run all gates; update the README (the list of characters and the menu text); commit.

A "brute-force reference" test is worth its cost for any action with many cases (delay, quicken, teleport, arrow): write a slow, obvious reference from the book text in the test file and compare it with the engine on a few thousand random decks, as Part A did for R19/R21/R27/R28/R33. Keep each such test under 10 seconds, or mark it `slow`.

A card that needs a design decision (condition cost, transformation) is a question for the user, not something to guess: write the question into the check table as `unclear` and ask.

---

### Task 6: Check task, huntress (cards 10-14) against v2.5

Hero. Pairs with the ogre (cards 6-9), so it can be played straight away: the 2023-02-27 log `tests/2023-02027 rec 10A6A11A7A12A8A13A9A14A.txt` is a game with these cards; read it as a hint, it is not an authority.

- [x] **Step 1: Write `docs/rules/huntress-check.md`.** Rows to cover at least: `arrow` (rule: choose X targets; how the code picks `e=-3`; `iter_combs`), `maneuver` (never raises the life of the ally; the code skips the last card with `range(1, len(d.cards) - 1)`: check whether that is right), `dodge` (reaction: "don't target"), the `trap` feature (`adjust_deck`/`move_deck` use `trap_exists`), `delay`/`quicken` with target `enemy` (the monster moves) and `any`, `heal ... 'ally'` (does the huntress heal herself? other heroes?), `hit 1 enemy`, the printed life level of each side, the mandatory rotate. Known issue to include: in `hit_deck` the dodge branch keeps the old "last card checked wins" behaviour (`dodge_found` is overwritten on every pass of the loop, so only the last card in range decides whether the hero's own hit damages anything; the code also uses it on a hero's turn only). Ask the user what the book says about dodge in range (p. numbers from the rulebook) and what the rule should be.
  *(Done. Note: table written with 22 R rows and 20 C rows; the card data differs in three kinds only (K1 hit colour white = any on 7 sides, K2 heal colour white on 3 sides, K3 delay target `HERO_TARGET` matches no card on 8 sides: the delay never happens). Engine findings by trial: double arrow uses up its iterator and only hits the last card; maneuver skips the last card; trap never fires (`'traps'` typo, wrong ally test); dodge is played for a card that is not the target and the closest dodge card stops all hero hits. The questions follow one at a time: R1, R3, R5, R8, R9, R13, R12, K1, K2, K3.)*
- [x] **Step 2: Gate G-H1:** ask the user the row decisions, one at a time. Record them. Do not continue before every `diff`/`unclear` row has a Decision.
  *(Done. Note: all rows answered one at a time. Bug: R1, R3, R5, R8, R9, R13 (decides R14-R17), K1, K2, K3. Intended: R12. Correction by the user: the hit of 14 C is white, not black (misread at low resolution, rechecked at 400 dpi); K1 has 8 sides. The fix groups are in the check table, section Fix plan.)*
- [x] **Step 3: Commit** `git add docs/rules/huntress-check.md` and `git commit -m "docs: rules check of the huntress"`.
  *(Done. Note: the plan file is committed in the same commit as the table (its step notes).)*

### Task 7: Fix tasks, huntress (one task per decided group)

**Files:** `handybrawl.py`, `cards.py`, `tests/rules/test_huntress_actions.py`, the check table.

Create one task per group of `bug` decisions of Task 6 and run each as described in "Per-character procedure". The groups that are expected from what is known now (the Decision column decides what is really done):

- dodge (replace the "last card wins" loop with the rule of the book; the test deck has two dodge cards in range and one without);
- arrow and maneuver;
- trap feature;
- card data of cards 10-14 that differ from the printed v2.5 cards (as in C4/C8 of Part A);
- the `feature` set vs. string issue for `webs`/`venom` is NOT here: it is Task 11 (spider). Do not touch it for the huntress.

- [x] For each group: Steps 1-5 of the fix procedure (failing hand-derived test, see it fail, fix, see it pass, gates, commit; re-record commit if cards 1-9 changed).
  *(Done. Note: five groups, each a separate commit with a task review: 7.1 card data K1-K3 (7535b49), 7.2 dodge R8+R9 (a49f22b), 7.3 arrow R1+R3 (b7451e2), 7.4 maneuver R5 (b82f067), 7.5 trap R13-R17 (4684f23, helper `_move_over_traps` shared by delay/quicken and push/pull). No baseline changed, so no re-record commit. Rulings (provisional): no dodge result on a hero's own hit (R12 kept); a hero target of the arrow gets both the damage and its optional block; a moved hero card with a block on a trap gets both results; a monster that pulls its own ally over a trap does not stop at a heavy face (allies may move heavy cards, p. 11): ask at the vampire check, Task 9. Doc commit 6ed1f8f marks the table.)*

### Task 8: Close the huntress

- [x] **Step 1:** add `'huntress'` to `characters.IMPLEMENTED`; test `test_huntress_cards_are_playable` (`deck.validate_hash('10A6A11A7A12A8A13A9A14A')` returns the hash) and the smoke test (20 seeded decks, `--characters huntress,ogre`, no exceptions).
  *(Done. Note: the tests that used a huntress card as the 'not implemented' example now use the vampire (15A).)*
- [x] **Step 2:** run `play_a_game.py` by hand with the hash above; one `Menu` for each action word must print readable text (`display.action_text` for `arrow`, `maneuver`, `dodge`; extend it and `tests/test_display_actions.py` if a word has no symbol: this belongs to this task, not a later one). Add a golden transcript for one huntress game (`tests/golden/record_golden.py`: read how cases are added) in the same commit as its input file.
  *(Done. Note: the arrow's block rotation now prints `block ⟳ N` (arrow_deck marks kind='block'); `arrow` and `maneuver` stay words without symbols, a short huntress legend is printed only for games with a huntress card; golden case `huntress` added (a loss, mixed deck, policy active, seed 7); the four old goldens are unchanged.)*
- [x] **Step 3:** all gates, README update, commit: `feat: the huntress is playable`.
  *(Done. Note: commit 8e169f7. Ruling: the intro text of play_a_game.py ('warrior and ogre, 1 to 9') and its hash examples stay until all characters are playable (end of Task 13), then one deliberate golden re-record.)*

### Task 9: Check task, vampire (cards 15-18) against v2.5

Monster. Pairs with the warrior (cards 1-5) and the huntress. Actions: `hit`, `push`, `pull`, `flip`, `inspire`, a block on card 18, `rotate`.

- [x] **Step 1:** write `docs/rules/vampire-check.md`. Rows: `flip` (what flips: the card's own side? `flip` in `handybrawl.py` line 73 and its uses: check against the rule text), `inspire` (rule: activate another ally card from the middle of the deck; "treat all the cards above it as if they didn't exist"; `inspire_deck` has a `t='enemy'` default and `is_monster_turn` early return: check `'any'` vs `'enemy'` in the card data), `push`/`pull` (distance, heavy cards, blocked by the end of the deck), the block of card 18 with the rules decided in Part A (mandatory, furthest in range, monster side), and every card side against the printed card.
  *(Done. Note: 13 R rows and 16 C rows; the printed cards were read at 200 and 400 dpi. Findings: card 18 A has the feature Invulnerability (the code has heavy), the condition on 18 is Exhaustion (code: `wounded_count` with `>2`, no handler), the flip has no handler, four data rows differ (15 B, 16 B, 17 A, 18 D). Commit f5d1af7.)*
- [x] **Step 2: Gate G-V1:** one row at a time with the user. **Step 3:** commit the table: `docs: rules check of the vampire`.
  *(Done (Step 3, the commit, too). Note: eight questions, all answered A (bug): R1 (flip A<->C, B<->D), R10, R11, R13 (the ogre trap + monster pull case left over from the huntress work: the pulled card also stops when the damage made it heavy), C2, C6, C9, C16. Fix groups are in the table, section Fix plan.)*

### Task 10: Fix tasks, vampire; then close the vampire

Same procedure as Tasks 7 and 8: one fix task per decided group, then a close task (`characters.IMPLEMENTED` gets `'vampire'`; smoke test with `--characters warrior,vampire` and `huntress,vampire`; golden transcript with a monster-side game; README).

- [x] **Steps:** fix groups: flip (3bf665b), card data (60c331c), Invulnerability (fb97b30), Exhaustion condition (77a5659), monster pull stops at a trap-made heavy card (4fc736a, with a huntress golden re-record 303a1b5 because the user's R13 decision changed that game), close (9f4c819 `feat: the vampire is playable`). *(Done. Note: the vampire golden does not show a resurrect or a met Exhaustion condition; the rules tests cover them. Parked Minors are in the ledger.)*

> **Tasks 11-14 below are replaced by `2026-12-28-remaining-characters.md`** (decided 2026-12-28: Claude checks alone and asks only about doubts; the cursed and the werewolf are one character; mistakes of the official material go to `docs/rules/rulebook-errata.md`). Do not run them from here.

### Task 11: Check task, pyromancer and spider (cards 19-27)

Two characters because they are a hero/monster pair (the 2023 logs have no game of them). Do them in this order: spider first for the monster side only if the user wants it (ask: "which of the two first?"), otherwise pyromancer first.

- Pyromancer rows: the condition `pay fire` (rotate X cards with the reaction `fire` to activate the actions after the arrow; the function `condition()` is an empty stub: ask what the book says, design the cost choice as a menu step), `fire` as a card reaction (`dodge`-like), `teleport` (the code uses `t == 'both'` in one branch and `any` in the data: see the todo comment in `teleport_deck`), `maneuver`, `heal`. The book text for `fireball` and `set ablaze` is in the comment block at the end of `handybrawl.py`: it is only notes (not code): check it against the book.
- Spider rows: `swarm`, `resurrect` (`revive_deck(d, a)` with no target), `push`/`pull`, `heal`, the block of card 27, and the features `webs` and `venom`. KNOWN BUG to cover with a test once the rule is decided: `cards.py` stores `feature={'venom'}` (a set) while `hit_deck`, `maneuver_deck`, `teleport_deck` compare `.get('feature') == 'webs'` / `== 'venom'` (a string), so webs and venom never fire. Decide with the user which form is right (the sets match the `heavy`/`trap` features), fix the data or the checks, and note that the card sides with `feature` for cards 1-9 (`heavy`) must keep working: `adjust_deck` reads `heavy`.
- [ ] **Steps:** table for each character (`docs/rules/pyromancer-check.md`, `docs/rules/spider-check.md`), the gate row by row, commit each table separately. *(Not run here. Replaced by `2026-12-28-remaining-characters.md`.)*

### Task 12: Fix and close tasks, pyromancer and spider

Same procedure. The `condition` and `swarm` work is a design step: write a short design note into the check table (what the menu shows, how `Deck.actions` records the payment) and get the user's OK on it before coding. Close each character separately (`IMPLEMENTED`, smoke test, golden transcript, README).

### Task 13: Check, fix and close the cursed, the werewolf and the demon (cards 28-36)

These three are the hardest; do them last, one character at a time (cursed, then werewolf, then demon), each with the three task kinds.

- Cursed rows: `claws` (empty `claws_deck(d, r, t)`; ask what it does), `inspire`, `teleport`, `maneuver`, `heal ... 'self'` (the `'self'` target is not handled by `revive_deck`: check), `pull`/`push`, and the transformation: section C of cards 28-31 has `type={'werewolf'}` and the werewolf card 32 has the same: the card changes side (hero to monster) when it is turned to side C. The engine reads the side from `cards[n]['header']['type']` everywhere (about 30 places in `handybrawl.py`); a card whose side changes with its section needs one helper `card_side(d, i) -> 'hero' | 'monster'` used by all of them. This is a design decision: ask the user first how the book says the transformation works and who is "ally" afterwards. KNOWN ISSUES to settle with the user, both caused by the Part A rules: card 30 side A has `('hit','inf','ally')`, which now hits allies and can hit the user's own heroes (check the colour on the printed card); card 30 side D has `('heal','any','any')`, which reaches monsters (check the printed colour: the old data was v2.3).
- Werewolf (one card): all of the above for a monster; the same transformation.
- Demon rows: `count rage` (a condition that counts rage; an empty `condition()`), `claws`, the block, `quicken`/`push`/`pull`.
- [ ] **Steps:** for each character: check table + gate, fix tasks, close task. `deck.validate_hash` allows a character only after its close task. At the end all of `1..36` are valid and the gate message is only the range message. *(Not run here. Replaced by `2026-12-28-remaining-characters.md`.)*

### Task 14: Study again with the whole card set

**Files:** `docs/study/<date>-all-characters.md` (new), `study.py` (a `--characters` option, if not there yet)

- [ ] **Step 1:** extend `study.study` with `characters=('warrior','ogre')`; test `test_study_with_characters_is_deterministic`. *(Not run here. Replaced by `2026-12-28-remaining-characters.md`.)*
- [ ] **Step 2:** run the study for the character sets that are implemented (for example `warrior,ogre`, `huntress,ogre`, `warrior,vampire`, `huntress,vampire`, and the sets that follow); write the report in plain words, with one list of surprises. Commit: `docs: study with the new characters`. *(Not run here. Replaced by `2026-12-28-remaining-characters.md`.)*
- [ ] **Step 3:** run the slow tier and the solver on one deck of each new character pair (`find_shortest_by_recursion.py --hash ... --max-turns 10`); if the solver quirk shows (the search is not exhaustive: `--max-turns 9` may find nothing while `8` is true best), add the result to the report, do not change the solver here. *(Not run here. Replaced by `2026-12-28-remaining-characters.md`.)*

---

## Self-review notes (for the controller)

- Coverage: legend (Task 1), solver edge cases from the open list (Task 2), study (Tasks 3 and 14), characters (Tasks 4-13). The older open items "exhausted cards still play their rows", the cryptic `(block ?)` header and a missing `--strict-markers` are NOT in this plan on purpose (older, not decided rows). Ask the user whether they want them added.
- Interfaces used in later tasks: `characters.IMPLEMENTED` (Task 4) is used in Tasks 8, 10, 12, 13; `study.study` (Task 3) in Task 14; the block marker (Task 5) in Tasks 8-13 for the menu label.
- Tasks 7, 10, 12, 13 are generated from user decisions at the gates, so their exact fix list cannot be known now. That is deliberate: the controller creates the fix tasks right after each gate and records them in the ledger.
