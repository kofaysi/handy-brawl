# Card value study (dead and overpowered cards) Plan

> **For agentic workers:** Keep this file up to date while you run it, not at the end. Mark each step `- [x]` right after it is done and add a short italic note `*(Done. Note: ...)*`. When the plan is done: `git mv` it to `docs/superpowers/plans/done/` and commit.
>
> **Status: plan only.** Written 2026-12-30 while another session was running (the assassin/Tangled Hair work). Nothing here has been built or run. No separate design spec: the "Design" section below is the spec, agreed in conversation (approach C). It has not had a fresh-reader review.

**Goal:** Find cards (and single options of a card) that look **dead** (never worth choosing, or choosing them changes nothing) or **overpowered** (the game gets much slower or unwinnable without them), for every hero set and every monster set, from the beam-search wins of `pairs.py`.

**Why:** The user wants to spot dead or overpowered cards. The pair table (`docs/study/2026-12-30-pairs.md`) has 100% win rate in most cells, so win rate cannot tell cards apart. The user also guessed that the warrior wins only with hit actions (delay and quicken not used); this plan can test that guess.

**Non-goals:** No engine change, no change to `autosolve.py`, `pairs.py` or any card data. No rule or balance changes (the report only *names suspects*; fixing a card is the user's decision). No new solver strategy. No claim of proof: the beam finds wins, it does not prove optimal play.

**Anti-goals:** A report that calls a card "dead" only because it was not played (every card is played in rotation, see below). A report that reads a different-length deck as a clean "card removed" effect without saying so.

## Design

**What is measured.** The top card is played every turn and goes to the bottom, so every card is played in rotation. "Never played" is therefore not a signal. The signals are:

1. **Option choice.** At each real choice (`Menu` with several candidates) the winning line picks one option. Per card (and per section A-D): how often it is offered a choice, and which option (by its action list) is taken. An option that is **never** taken in any winning line over all pairs is a dead-option suspect.
2. **Effect per play.** The events of the chosen outcome (`Event.kind`: `hit`, `move_down`, `move_up`, `rotate`, `flip`, `revive`, `swap`, `void`, `death`, `stay`, `none`, ...; `events.py`) and the life change of the turn (`monster`/`hero` from the turn record). A card whose chosen plays almost always have effect `none`/`stay` and no life change is a dead suspect.
3. **Action profile per hero.** Share of the chosen events by kind over all winning turns of a hero set (this tests "the warrior wins with hits only").
4. **Removal test (stage 2, suspects only).** Search the same start orders with one card left out of the hash (a hash with fewer cards is valid: `deck.validate_hash` only checks the format, the card numbers and the duplicates). Paired comparison per order: wins lost, turns added, hero life lost. A card whose removal changes nothing is dead; a card whose removal loses wins or adds many turns is overpowered (or just essential: the report says "load-bearing" for that, and leaves "overpowered" to the user).

**Caveat that goes into every report.** The beam returns one of many equally short lines, and the objective is *shortest*, so damage is favoured. Defence actions are expected to look unused. The `safest` objective (hero life) is a second, smaller run to check whether they appear there. Removing a card also shortens the deck cycle, so the effect is "this card's actions plus one card less in the cycle"; the calibration run (Task 7) is how the report says how big a normal effect is.

**Approaches considered** (the user picked C): A usage counts only (cheap, weakest evidence); B removal test of every card (best evidence, about 25-30 cards x 6 monster sets of extra searches); **C usage first, removal test only for the suspects, plus a calibration on one pair** (chosen).

## Constraints

- **Another session is running and edits the engine** (`cardmodel.py`, `handybrawl.py`, tests under `tests/rules/` were modified in the working tree). This plan only **creates** `cardstudy.py`, `tests/test_cardstudy.py` and files under `docs/study/` and `results/`. It does not edit any existing file, except the README line in Task 8 if the user wants it. Check `git status` before each commit and stage explicit paths. Never `git add -A`. Never push.
- **No heavy run without the user's OK**, and not while the other session is running a search or the slow tests. The runs below name their cost; run them with at most 8 workers unless the user says otherwise.
- Do not edit or delete `tests/20*.txt`. Never commit `gamerules/` or `.superpowers/`.
- Python 3.14 in `.venv`: `.venv/Scripts/python -m pytest -q`, `.venv/Scripts/python -m ruff check .`. Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Reuse, do not copy, game logic: `pairs.order_hash`, `autosolve.solve_beam`, `autosolve.chooser`, `game.play`. The same seed (2026) and the same beam (width 1000, 60 turns, shortest) give the same start orders and wins as the pairs table. That is the built-in cross-check (Task 4).
- The set of pairs is `pairs.all_pairs()`: **36 pairs now** (the study doc has 25, from before the Assassin and Tangled Hair). The 25-pair table stays as it is; the new study reports on all 36 and says so.
- Unit tests derive expected values from hand-built records, not from the engine output.

## File structure

- Create: `cardstudy.py` (replay, metrics, runner, report), `tests/test_cardstudy.py`.
- Create: `docs/study/2026-12-30-card-value.md` (the report, written by the script and then annotated), `results/cardstudy-seed2026.json` (the per-order records, including the winning chains; check first whether `results/` is tracked or ignored and follow the same rule as `pairs-seed2026.json`).

## Task 1: Look at one replay by hand (read only)

- [ ] **Step 1:** Take one win from `results/pairs-seed2026.json` (for example `warrior,ogre`, first order). Re-solve it with `autosolve.solve_beam(hash, 'shortest', 1000, 60)` (about 0.6 s) and replay `solution.chain` with `game.play(Deck(hash), autosolve.chooser(solution))`. Check `len(result.turns) == solution.turns`.
- [ ] **Step 2:** Print per turn: `n`, `actor`, `side`, `auto`, the chosen `menu[pick]` actions (`a.plain` and the `Event.kind`), `hero`, `monster`. Find out how `delay`/`quicken`/`heal`/`hit` of the printed card show up as event kinds (for example whether a delay is a `move_down` of an enemy card). Write the mapping "printed action -> event kinds" into this plan as a short table.
- [ ] **Step 3:** Decide the **action families** used by the report (for example hit, delay/push, quicken/pull, heal/revive, rotate/flip, other) from that mapping. If an action cannot be told from the events alone, use the printed section data of the card played instead (`cards.CARDS[n]`) and say which of the two sources each family uses.

## Task 2: The replay function

- [ ] **Step 1 (test first):** In `tests/test_cardstudy.py` a test for `replay(start_hash, chain)` on a small hand-made game (a deck where the chain is two turns long, built like the existing tests of `autosolve`): it returns one record per turn with `n`, `actor` (card number and section), `side`, `real_choice` (more than one candidate), `picked` (menu index), `options` (the action list of every option), `events` (kinds of the chosen option), `hero`, `monster`. Run it, see it fail.
- [ ] **Step 2:** Implement `replay` in `cardstudy.py` with `game.play` and `autosolve.chooser`. No game logic is copied. Test passes. Also test: the replayed final status equals `Solution.hero`/`monster`.
- [ ] **Step 3:** Commit (`feat: cardstudy replay of a winning line`).

## Task 3: The metrics

- [ ] **Step 1 (test first):** Hand-built turn records (no engine) and the expected counts written by hand, for:
  - `option_table(records)`: per `(card number, section)`: plays, real choices, and for each distinct option (by its action list) how often it was picked and offered.
  - `effect_table(records)`: per card: plays, plays with no event/no life change, total monster life lost on its plays, total hero life lost on its plays (hero life lost on a monster card's turn is the damage that card did).
  - `action_profile(records_by_hero)`: share of chosen event families per hero set.
  - `dead_suspects` / `strong_suspects` with the thresholds as named constants at the top of the file (proposal: an option offered at least 20 times and picked 0 times in all wins -> dead-option suspect; a card with at least 90% of plays without effect -> dead-card suspect). The thresholds are a **proposal for the user to correct**; the report prints them.
- [ ] **Step 2:** Implement; tests pass. Ruff clean.
- [ ] **Step 3:** Commit (`feat: cardstudy usage metrics`).

## Task 4: The runner for stage 1

- [ ] **Step 1 (test first):** A test that the runner on two tiny pairs with `--orders 2` gives the same JSON with 1 worker and with 2 workers (the same property `pairs.py` has), and that each record keeps the chain. A test that the turns of an order equal `pairs.solve_order` for the same hash (the cross-check).
- [ ] **Step 2:** Implement `python cardstudy.py --orders 100 --seed 2026 --workers 8 --out docs/study/2026-12-30-card-value.md --json results/cardstudy-seed2026.json [--pairs hero,monster ...] [--objective shortest|safest] [--drop CARD]`. Per order: `solve_beam`, if found `replay`, keep the records. The search is the expensive part (about 0.6 s of wall time per search on 16 cores, so 100 orders of 36 pairs is about 25 minutes there, about twice that on 8 workers).
- [ ] **Step 3:** Cross-check on a small real run: `--pairs warrior,ogre --orders 10` gives the same `turns` per order as the same 10 orders in `results/pairs-seed2026.json`. If a number differs, stop and find out why before anything else.
- [ ] **Step 4:** Commit (`feat: cardstudy runner`).

## Task 5: The report

- [ ] **Step 1:** `format_report` writes, from the JSON only (no search): (a) the three 6x6 matrices (hero rows, monster columns): win rate, median turns, median hero life at the end, with the pairs printed in the book marked; row and column means; (b) the action profile per hero set; (c) the per-card table (hero and monster cards) with plays, effect rate, options picked and the suspect flags; (d) the caveat text from the Design section; (e) the thresholds used. Test the formatting on a tiny hand-made result.
- [ ] **Step 2:** Commit (`feat: cardstudy report`).

## Task 6: Stage 1 run (needs the user's OK)

- [ ] **Step 1:** Ask the user when the machine is free. Then run the command of Task 4 with 100 orders, `--objective shortest`. Record the wall time in the report.
- [ ] **Step 2:** Run the same with `--objective safest` and `--orders 30` (smaller; it is only the check on defence actions).
- [ ] **Step 3:** Read the per-card table and write the **suspect list** (dead options, dead cards, cards with an unusual share of the effect) and the answer to the warrior question ("wins with hits only?") into the report's findings, with the numbers. Do not call a card dead on option counts alone: look at the card's printed text and say why the option may be a legitimate defensive choice.
- [ ] **Step 4:** Commit the report and the JSON (`docs: card value study, stage 1`).

## Task 7: Removal test (stage 2)

- [ ] **Step 1 (test first):** `--drop N` removes card N from every start hash (the same orders as the full set, with the card deleted from the string); a test that the dropped hash is the full hash without that card, in the same order, and that the paired comparison function gives hand-computed numbers on made-up result lists (wins lost, median turns added, sign counts per order).
- [ ] **Step 2:** Check by hand on one order that the engine plays a deck with 8 cards (the hero set with one card missing, or the monster set with one missing) without an error and that the win is a legal game. **If the engine assumes full sets anywhere (an error, or a different rule on a short deck), stop and ask the user. Do not change the engine.**
- [ ] **Step 3 (calibration):** On one pair (proposal: the one with the fewest cells at 100% that still has many wins, to be chosen from the table, for example `pyromancer,spider`) drop **every** card one by one, 50 orders each. The spread of these effects is what a "normal" card removal looks like; a suspect is judged against it (for example more than 2 standard deviations from the mean added turns).
- [ ] **Step 4:** For each suspect of Task 6: drop it and search all 6 monster sets (or all 6 hero sets for a monster card), 50 orders each, same seed. Cost: about 10 suspects x 6 sets x 50 orders = 3,000 searches, about 20 minutes on 16 cores. Ask the user before the run.
- [ ] **Step 5:** Report table: suspect, pair, wins before and after, median turns before and after, orders lost, and the calibration range. Classify as dead (inside the calibration spread, no wins lost), load-bearing (outside it), or unclear. Commit (`docs: card value study, removal test`).

## Task 8: Close

- [ ] **Step 1:** Findings section in the report: the suspect list with the evidence, the cards that look healthy, and the questions for the user (cards to look at in the book, thresholds to change, whether to run a wider removal test over all cards). No balance change is made here.
- [ ] **Step 2:** If the user wants it, one line in the README about `cardstudy.py`.
- [ ] **Step 3:** `pytest -q` and `ruff check .` pass. `git mv` this plan to `docs/superpowers/plans/done/` and commit (`docs: mark card-value-study plan done and move it to done`).

## Open points for the user

1. The suspect thresholds in Task 3 are my proposal.
2. The calibration pair in Task 7 is my pick, to be confirmed from the table.
3. Whether the Assassin and Tangled Hair pairs are included in stage 1 (my proposal: yes, all 36 pairs). If the other session's cards are not final, rerun them later.
4. Time: stage 1 about 25 min (16 cores), removal test about 20 min, calibration about 5 min. None of it runs until the user says the machine is free.
