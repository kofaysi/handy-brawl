# Pair Analysis (hero set against monster set) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Refreshed on 2026-12-30** after the Beastmaster and the Sentient Verdancy became playable (cards 37-45): every "16 pairs" is now 25 (5 hero sets x 5 monster sets), the study file is dated 2026-12-30, and the run-order note below is rewritten. Nothing else in the design changed.
>
> **Keep this file up to date while you run it, not at the end.** Mark each step `- [x]` right after it is done and add a short italic note `*(Done. Note: ...)*`. When the plan is done: `git mv` it to `docs/superpowers/plans/done/` and commit (`docs: mark <plan> done and move it to done`).

**Goal:** A script `pairs.py` that covers **all characters**: it takes every hero set and every monster set in `characters.IMPLEMENTED` (today 5 x 5 = 25 pairs; a character added later joins the analysis with no code change), samples random start orders of each pair, searches each order with the beam search of `autosolve.py`, and writes a Markdown table: the win rate *found* (a lower bound), the turns and the hero life of the wins.

**Architecture:** One new module `pairs.py` that reuses `simulate.random_deck_hash` (seeded shuffles) and `autosolve.solve_beam` (the search); no game logic is copied. The orders of all pairs go to a process pool (16 cores here), the results are collected in a fixed order, so the same arguments give byte-identical text for any number of workers. Same shape as `study.py`: `analyse()` returns plain data, `format_table()` makes the text, `main()` is the CLI.

**Tech Stack:** Python 3.14 in `.venv` (`.venv/Scripts/python`), `concurrent.futures.ProcessPoolExecutor`, pytest, ruff. No new dependency.

**Spec:** No spec file. This plan is the design. The numbers come from the user's note of 2026-12-28 (below) and a measurement made while writing this plan.

## Why sampling (the facts this plan stands on)

- "All characters" means every implemented one, no list written by hand: a set is a hero set or a monster set by the `side` of its cards (`cards.CARDS[n].side`; the werewolf is a hero set, its moon sections are monster sections only inside the game), and every hero set is paired with every monster set. Today: 5 hero sets x 5 monster sets (warrior, huntress, pyromancer, werewolf, Beastmaster against ogre, vampire, spider, demon, Verdancy) = 25 pairs.
- A hero set (5 cards) + a monster set (4 cards) is 9 cards: 9! = 362,880 start orders per pair. This holds for the Beastmaster (cards 37-41, animal cards included) and the Verdancy (42-45) too; a hash with all cards in section A is valid for them (checked on 2026-12-30 with `deck.validate_hash`). (A later set with another size gives another count; the table has a `Cards` column and the number of orders is not assumed.)
- The exact search (`autosolve.solve`, bfs) is proven only up to 6 cards (`docs/study/2026-12-26-solver-state-space.md`). For 9 cards the beam search finds a win in about 3 s per deck. Measured now: `autosolve.py --hash 10A15A11A16A12A17A13A18A14A --method beam --beam-width 1000` finds a win in 35 turns, hero life 0.5, 91,604 decks seen, 2.65 s. Measured again on 2026-12-30 for the new sets, width 1000, depth 60, two seeded orders each: beastmaster-spider 12 and 18 turns (2.8 s, 4.6 s), warrior-verdancy 18 and 15 turns (1.2 s, 1.7 s), beastmaster-verdancy 11 and 16 turns (1.4 s, 2.8 s); all 6 found a win. (An earlier beam run of width 200, in `docs/study/2026-12-29-beastmaster-verdancy.md`, found a win in only 12 of 15 Beastmaster decks, so a miss at a smaller width is possible; this plan uses width 1000.) How long a search that finds no win takes (all 60 layers) is not measured yet: Task 3, Step 1 does it.
- Every order of every pair would take months (362,880 x 25 x 3 s = 315 days on one core). So the script samples, by default 200 orders per pair: 5,000 searches, about 4 hours on one core, about 15 minutes on 16 cores (to be measured in Task 3).
- The beam search proves nothing: a win found is real (it is a legal game), "no win found" is not "no win exists". "Never winnable" cannot be proven for 9 cards. The table says "no win found in N orders", never "unwinnable", and it says that the rate is a lower bound.
- Real decks are a full hero set against a full monster set, 9 cards (see `docs/study/2026-12-28-all-characters.md` for the first 16 sets and `docs/study/2026-12-29-beastmaster-verdancy.md` for all 25). Half sets and mixed decks are not part of this analysis.
- Order of work: the user's note of 2026-12-28 asked for this ahead of the Beastmaster work; the Beastmaster and the Verdancy were done first (plan `done/2026-12-28-beastmaster-verdancy.md`), so this plan now covers them as well. It shows whether the characters added since the warrior and the ogre (huntress, vampire, pyromancer, spider, werewolf, demon, Beastmaster, Verdancy) are winnable at all, which the naive policies of `study.py` cannot say (they win 3 of 1000 games with the Beastmaster).

## Global Constraints

- Never push. Never commit `gamerules/`, `results/` (git-ignored), or `.superpowers/`. Never edit `tests/20*.txt`. Explicit `git add <paths>`, never `git add -A`.
- The engine is not changed by this plan. `compare.py --check` and `compare.py --replay` must still exit 0 at the end (they are a guard that nothing else moved).
- The output text has no time stamps, no host names, no timings: the same arguments give byte-identical text and JSON, for any `--workers`. (Times go to stderr only.)
- Only `random.Random` seeded by the arguments is used. No dependence on `set()` order or `PYTHONHASHSEED`.
- Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Fast gate before every commit: `.venv/Scripts/python -m pytest -q` and `.venv/Scripts/python -m ruff check .` (CI runs both). The new tests must stay fast: no search with a beam wider than 50 and no more than 4 orders in the default test tier.

## Review Focus

1. **A pair with no win found** (likely for some of the new characters): the table must say `no win found in N orders`, not `0%` alone and never `unwinnable`; no division by zero or empty `median`; the note under the table says the rate is a lower bound. Owned by Task 2.
2. **The same arguments, a different number of workers**: identical result and identical text for `workers=1` (in-process, no pool) and `workers=2`; the first N orders of a run of 2N orders are the same decks (a longer run extends a shorter one). Owned by Task 1.
3. **An order whose search raises an exception**: it is counted as `error` and the run goes on (as `simulate.run` does); the table has an `Errors` count only when one happened. Owned by Task 1.
4. **A win that needs more turns than `--max-depth`** (default 60): the beam stops at the depth and reports no win; the note under the table names the depth, so a "no win" is not read as more than it is. Owned by Task 2.
5. **Bad arguments**: an unknown or unimplemented character, a hero given as a monster, a pair listed twice, `--orders 0`, `--beam-width 0`, `--workers 0`: a readable error (exit code 2), never a traceback. Owned by Task 2.

---

## File Structure

- Create: `pairs.py` (the module and the CLI), `tests/test_pairs.py`, `docs/study/2026-12-30-pairs.md` (the result, Task 3).
- Modify: `README.md` (one paragraph under "Solving a deck by itself"), `docs/superpowers/plans/` (this file, moved to `done/` at the end).
- Not touched: `autosolve.py`, `simulate.py`, `study.py` (their functions are used as they are).

---

## Task 1: The sampling and the search (`analyse`)

**Files:**
- Create: `pairs.py`
- Test: `tests/test_pairs.py`

**Interfaces:**
- Consumes: `simulate.random_deck_hash(seed, index, characters) -> str` (the seed may be any value that formats into a string); `autosolve.solve_beam(start_hash, objective, beam_width, max_depth) -> Solution` (fields `found`, `turns`, `hero`, `states`); `characters.CHARACTERS`, `characters.IMPLEMENTED`.
- Produces (Task 2 relies on these exact names):
  - `hero_sets() -> list[str]` and `monster_sets() -> list[str]`: the names in `characters.IMPLEMENTED`, split by `cards.CARDS[n].side` of their first card, each list in the order of the first card number (so `['warrior', 'huntress', 'pyromancer', 'werewolf', 'beastmaster']` and `['ogre', 'vampire', 'spider', 'demon', 'verdancy']`). They read `characters.IMPLEMENTED` at call time (no copy at import), so a test can change it.
  - `Pair = tuple[str, str]` (hero set, monster set).
  - `all_pairs() -> list[Pair]`: every hero set with every monster set, hero-major order; 25 today, the first is `('warrior', 'ogre')`, the last `('beastmaster', 'verdancy')`.
  - `order_hash(seed: int, pair: Pair, index: int) -> str`: the start deck `index` of `pair`; all cards in section A; every card of both sets once.
  - `solve_order(task: tuple[str, str, int, int]) -> dict` with `task = (start_hash, objective, beam_width, max_depth)`, top-level function (picklable). Returns `{'hash': str, 'outcome': 'win' | 'no_win' | 'error', 'turns': int | None, 'hero': float | None, 'states': int | None}` plus `'error': str` for `error`. No timing in it.
  - `analyse(pairs, orders, seed, beam_width, max_depth, objective, workers, progress) -> dict[Pair, dict]`. Per pair: `{'orders': int, 'wins': int, 'no_win': int, 'errors': int, 'turns': list[int], 'hero': list[float], 'best': dict | None}`. `turns` and `hero` are sorted ascending and hold the wins only; `best` is the result dict of the best win (the fewest turns, then the most hero life, then the lowest index) or `None`.

- [x] **Step 1: Write the failing tests** in `tests/test_pairs.py`:
  - `test_all_pairs_are_twenty_five_and_hero_major`: `len(pairs.all_pairs()) == 25`, first `('warrior', 'ogre')`, last `('beastmaster', 'verdancy')`, all elements distinct.
  - `test_the_sets_come_from_the_implemented_characters`: `hero_sets() == ['warrior', 'huntress', 'pyromancer', 'werewolf', 'beastmaster']`, `monster_sets() == ['ogre', 'vampire', 'spider', 'demon', 'verdancy']`; with `characters.IMPLEMENTED` monkeypatched to `{'warrior', 'ogre', 'huntress'}` they are `['warrior', 'huntress']` and `['ogre']` and `all_pairs()` has 2 pairs; every implemented character is in at least one pair of the real `all_pairs()`.
  - `test_every_pair_is_a_full_nine_card_deck_that_validates` (this covers the Beastmaster and the Verdancy pairs too): for each pair, `deck.validate_hash(pairs.order_hash(2026, pair, 0))` does not raise, and the hash has exactly 9 cards (`len(deck.hash2deck(h)) == 9`), all section `A`, the card numbers are exactly those of the two sets.
  - `test_orders_are_seeded_and_a_longer_run_extends_a_shorter_one`: `order_hash(7, p, 3) == order_hash(7, p, 3)`; `order_hash(7, p, 3) != order_hash(8, p, 3)`; two different pairs give different decks at the same index (compare the sets of card numbers); `[order_hash(7, p, i) for i in range(5)]` has 5 distinct hashes.
  - `test_solve_order_reports_a_win_a_miss_and_an_error`: a deck that is already won at the start, `'1A6C'`... no: `solve_order(('1A6C', 'shortest', 5, 10))` is a finished win in 0 turns (`outcome == 'win'`, `turns == 0`; the same deck `tests/test_autosolve.py` uses); a 9-card order with `beam_width=1` and `max_depth=3` returns `outcome == 'no_win'` with `turns is None`; a hash `'99A'` returns `outcome == 'error'` and a non-empty `error` text, no exception.
  - `test_analyse_counts_add_up_and_is_deterministic`: `analyse([('warrior', 'ogre')], 3, 7, 5, 5, 'shortest', 1, False)` twice are equal; `orders == 3 == wins + no_win + errors`; `len(turns) == wins == len(hero)`.
  - `test_workers_do_not_change_the_result`: the same call with `workers=1` and `workers=2` (two pairs, 2 orders, beam width 5, depth 5) are equal.
  - `test_analyse_summarises_wins_with_synthetic_results`: monkeypatch `pairs.solve_order` (workers=1 path calls it by its module name) to return, for four orders, wins in 9, 7 and 7 turns with hero 1.0, 0.5, 1.5, and one `no_win`; assert `turns == [7, 7, 9]`, `hero` sorted ascending, `best['turns'] == 7` and `best['hero'] == 1.5`, ties broken by the lowest index.
- [x] **Step 2: Run** `.venv/Scripts/python -m pytest tests/test_pairs.py -q`. Expected: FAIL, `ModuleNotFoundError: No module named 'pairs'`.
- [x] **Step 3: Implement** the names in the Interfaces block in `pairs.py`. `hero_sets`/`monster_sets` sort `characters.IMPLEMENTED` by `min(characters.CHARACTERS[name])` and split on `cards.CARDS[that number].side`. `order_hash` calls `simulate.random_deck_hash(f'{seed}:{hero}:{monster}', index, (hero, monster))`, so each pair has its own shuffles and the same index of two pairs is not the same permutation. `solve_order` calls `autosolve.solve_beam` inside `try/except Exception`. `analyse` builds the task list pair-major and index-minor, runs it with `ProcessPoolExecutor(max_workers=workers).map(solve_order, tasks, chunksize=4)` when `workers > 1` and with a plain loop calling `solve_order` when `workers == 1` (in-process: debuggable, and the tests need no pool), then groups the results in that same order. `progress=True` prints `pair k/{number of pairs} done` to stderr only.
- [x] **Step 4: Run** the same pytest command. Expected: PASS (7 tests, a few seconds).
- [x] **Step 5: Gates and commit.** `.venv/Scripts/python -m pytest -q`, `.venv/Scripts/python -m ruff check .`. `git add pairs.py tests/test_pairs.py`, `git commit -m "feat: pairs.py samples orders of a hero set and a monster set and searches each with the beam"`. *(Done. Note: `analyse` got an optional `keep=` dict for the per-order JSON and reports progress per pair, as each pair completes.)*

---

## Task 2: The table and the command line (`format_table`, `main`)

**Files:**
- Modify: `pairs.py`
- Test: `tests/test_pairs.py`

**Interfaces:**
- Consumes: everything Task 1 produces; `simulate.canonical_json(obj) -> str`.
- Produces:
  - `format_table(result: dict[Pair, dict], orders: int, beam_width: int, max_depth: int, objective: str) -> str`. Markdown. Header line: `Pairs of a hero set and a monster set. {orders} random start orders per pair; beam search, width {beam_width}, at most {max_depth} turns, objective {objective}.` Then the table with the columns (`Cards` is the card count of the two sets, 9 for every pair today) `| Hero | Monster | Cards | Orders | Wins found | Win rate (at least) | Fewest turns | Median turns | Most hero life | Best order |`, rows in `result` order. A pair with wins: the rate as a percentage with one decimal (`12.5%`), the turns and life as numbers (the median turns with one decimal), `Best order` the hash of `best` in backticks. A pair without a win: `Wins found` is `0`, `Win rate (at least)` is `no win found in {orders} orders`, the other cells `-`. An `| Errors |` column is added only when some pair has `errors > 0`. Under the table a note of three sentences: the rate is a lower bound found by the beam, not a proof; "no win found" does not mean unwinnable; games longer than {max_depth} turns are not seen. No time stamps.
  - `make_parser() -> argparse.ArgumentParser` and `main(argv=None) -> int` with the options: `--orders` (int, default 200), `--seed` (int, default 2026), `--beam-width` (default 1000), `--max-depth` (default 60), `--objective` (`autosolve.OBJECTIVES`, default `shortest`), `--workers` (default `os.cpu_count()`), `--pairs HERO,MONSTER ...` (default `all_pairs()`: every implemented hero set with every implemented monster set), `--out FILE` (Markdown), `--json FILE` (per-order results: `{'parameters': {...}, 'pairs': {'hero,monster': [solve_order results in order]}}`, written with `simulate.canonical_json`). The table is printed in any case. Exit code 0.

- [x] **Step 1: Write the failing tests:**
  - `test_table_row_for_a_pair_with_wins`: build a result by hand (`orders 8, wins 2, turns [20, 30], hero [0.5, 1.5], best {'hash': '1A6A', 'turns': 20, 'hero': 1.5}`) and assert the row text `| warrior | ogre | 9 | 8 | 2 | 25.0% | 20 | 25.0 | 1.5 | \`1A6A\` |` appears in the table.
  - `test_table_row_for_a_pair_without_a_win_never_says_unwinnable`: `orders 8, wins 0` gives the cell `no win found in 8 orders`, the `-` cells, and `'unwinnable'` does not appear in the whole text; the text contains `lower bound` and `60 turns`.
  - `test_errors_column_only_when_there_are_errors`: no `Errors` in a table without errors; `Errors` and the count when one pair has `errors: 1`.
  - `test_the_table_text_has_no_time_or_host`: the text of `format_table` is equal for two calls and contains none of `time`, `seconds`, `ms` as words (regex `\b(seconds|ms)\b`), none of the current date.
  - `test_cli_writes_markdown_and_json_and_is_byte_identical_for_two_worker_counts` (tmp_path): `main(['--orders','2','--beam-width','5','--max-depth','5','--pairs','warrior,ogre','huntress,spider','--workers','1','--out',a_md,'--json',a_json])` and the same with `--workers 2` into b files; the four files exist, `a_md` equals `b_md` and `a_json` equals `b_json` byte for byte; the Markdown has two data rows.
  - `test_the_cli_refuses_bad_arguments` (parametrised; each raises `SystemExit` with code 2 and prints a readable message, no traceback): `--pairs warrior,knight`, `--pairs ogre,warrior` (a monster set as a hero), `--pairs warrior,ogre warrior,ogre`, `--pairs warrior` (not a pair), `--orders 0`, `--beam-width 0`, `--max-depth 0`, `--workers 0`.
  - `test_the_text_is_the_same_under_another_hash_seed`: run `python pairs.py --orders 2 --beam-width 5 --max-depth 5 --pairs warrior,ogre --workers 1 --out <file>` in a sub-process with `PYTHONHASHSEED=0` and with `PYTHONHASHSEED=4242` (as `simulate.verify` does) and compare the bytes of the files.
- [x] **Step 2: Run** `.venv/Scripts/python -m pytest tests/test_pairs.py -q`. Expected: the new tests FAIL (`AttributeError: module 'pairs' has no attribute 'format_table'`), the Task 1 tests still pass.
- [x] **Step 3: Implement** `format_table`, `make_parser`, `main` and `if __name__ == '__main__': sys.exit(main())` in `pairs.py`. The median of the turns is `statistics.median` (only called when `wins > 0`). Validation in `main` goes through `parser.error(...)`: every name must be in `characters.CHARACTERS` and in `characters.IMPLEMENTED` (same messages as `study.py`), the first of a pair must be in `hero_sets()` and the second in `monster_sets()` (message names the allowed sets), no pair twice, numbers at least 1. `os.makedirs` for the directory of `--out` and `--json` as `study.py` does. Progress lines and the total time go to stderr.
- [x] **Step 4: Run** the same pytest command. Expected: PASS.
- [x] **Step 5: Gates and commit.** Both fast gates. `git add pairs.py tests/test_pairs.py`, `git commit -m "feat: pairs.py writes the Markdown table and the JSON of the pair analysis"`.

---

## Task 3: Run it, write the study, update the README

**Files:**
- Create: `docs/study/2026-12-30-pairs.md`
- Modify: `README.md`

**Interfaces:**
- Consumes: the CLI of Task 2.
- Produces: the study document (the real table of 25 pairs) and a README paragraph.

- [x] **Step 1: Pilot run for the budget.** `PYTHONIOENCODING=utf-8 .venv/Scripts/python pairs.py --orders 10 --workers 16 --json results/pairs-pilot.json` and note the wall time printed on stderr. Expected: 250 searches; about 1 minute on 16 cores if the search takes 3 s per order. Write the number in the study text (the time is in the study, written by hand; it is not printed by the script). If a "no win" search takes much longer than a win (it must go through all 60 layers), say so; if the estimate for 200 orders (20 x the pilot) is more than 30 minutes, lower `--orders` (keep 100 as the least) and write the reason in the study. *(Done. Note: 159 s for 250 searches on 16 workers; 200 orders would be about 53 min.)*
- [x] **Step 2: Full run.** `PYTHONIOENCODING=utf-8 .venv/Scripts/python pairs.py --orders 200 --seed 2026 --workers 16 --out docs/study/2026-12-30-pairs.md --json results/pairs-seed2026.json` as a background command. The file is then the table; add by hand above it a title, the date, the exact command, the wall time and the number of cores, and a "Reading the table" paragraph (a lower bound; no proof of unwinnable; the printed pair of each hero set is warrior-ogre, huntress-vampire, pyromancer-spider, werewolf-demon, beastmaster-verdancy and is marked in the text, the other 20 are "possible in the book" and may be unplayable, see the user's note of 2026-12-28). *(Done. Note: `--orders 100` instead of 200 because of the 30-minute limit; 1030 s on 16 cores.)*
- [x] **Step 3: Re-run proof of reproducibility.** Run a pair of the table again with the same arguments, `--pairs <hero>,<monster> --orders 200 --seed 2026`, and check that its row equals the row in the study (`diff` of the row lines). Expected: identical. *(Done. Note: beastmaster-vampire row identical.)*
- [x] **Step 4: Look at the result and write findings** (a short section at the end of the study): which pairs have no win found; whether any character added later (huntress, vampire, pyromancer, spider, werewolf, demon, Beastmaster, Verdancy) has a pair with no win at all, and whether the Beastmaster and the Verdancy rows are as winnable as the old ones (the naive policies found the Verdancy hard and the Beastmaster almost never won, see `docs/study/2026-12-29-beastmaster-verdancy.md`); the pairs with the lowest win rate. For each pair without a win, rerun 20 orders with `--beam-width 5000` into `results/` and write whether the width changed anything (sensitivity of the beam). If a character looks unwinnable, say it as "no win found" and add it as a question for the user (an engine or card data mistake is a possible reason: do not change the engine in this plan; open a plan for it). *(Done. Note: no pair without a win; width-5000 rerun of beastmaster-vampire found fewer wins (1/20 against 10/20), see the study; open question for the user.)*
- [x] **Step 5: README.** Add under "Solving a deck by itself" the paragraph: `pairs.py` samples random start orders of every hero set against every monster set (9 cards), searches each with the beam and writes the table of the win rates found; an example command; one sentence that the rate is a lower bound and that "no win found" is not a proof; a pointer to the study file. *(Done.)*
- [x] **Step 6: Final gates.** `.venv/Scripts/python -m pytest -q`, `.venv/Scripts/python -m ruff check .`, `.venv/Scripts/python compare.py --check`, `.venv/Scripts/python compare.py --replay`, all exit 0 (engine untouched). *(Done. Note: 699 passed, ruff clean, compare --check and --replay exit 0.)*
- [x] **Step 7: Close.** Mark the steps of this plan, `git add docs/study/2026-12-30-pairs.md README.md docs/superpowers/plans/2026-12-28-pair-analysis.md`, `git commit -m "docs: pair analysis of the 25 hero and monster sets"`, then `git mv` the plan to `docs/superpowers/plans/done/` and commit `docs: mark pair-analysis plan done and move it to done`.

---

## Not in this plan on purpose

- Proof that a pair is never winnable. For 9 cards it is out of reach; for a shrunk pair of 6 cards or fewer the exact `autosolve.solve` can prove it, but that is a different question (half sets are not real decks, see `docs/study/2026-12-28-all-characters.md`).
- Balance statements beyond the lower bounds of the table; a comparison of beam widths beyond the one rerun of Task 3, Step 4; the `nrpa` method; other deck compositions (half sets, mixed decks, two heroes against two monsters).

## Self-review

- Spec coverage: all characters, derived from `characters.IMPLEMENTED` and the card sides, no hand-written list (Task 1, Task 2 default `--pairs`), sampling (Task 1), beam per order (Task 1), table with win rate, turns, hero life, lower-bound wording, "no win found in N orders" (Task 2), 25 pairs and real run (Task 3), `pairs.py` named as in the user's note, run order stated at the top.
- Names are the same in all three tasks: `hero_sets`, `monster_sets`, `all_pairs`, `order_hash`, `solve_order`, `analyse`, `format_table`, `make_parser`, `main`, `Pair`.
- Proportion: one module of about 150 lines, one test file, one study document; no code bodies in the plan.
