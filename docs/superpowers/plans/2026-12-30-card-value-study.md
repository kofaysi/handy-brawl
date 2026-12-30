# Card value study (dead and strong cards, stage 1) Plan

> **For agentic workers:** Keep this file up to date while you run it, not at the end. Mark each step `- [x]` right after it is done and add a short italic note `*(Done. Note: ...)*`. When the plan is done: `git mv` it to `docs/superpowers/plans/done/` and commit.
>
> **Status (2026-12-30): Tasks 1-5 done and committed (replay, metrics, runner, report; `tests/test_cardstudy.py` 21 tests). Task 6 (the long run) waits: the user said "not now" when asked if the machine is free. Resume at Task 6 step 1 when the user says so.** No separate design spec: the "Design" section below is the spec, agreed in conversation. It has not had a fresh-reader review. The scope was cut on the user's request to **stage 1 only** (usage from the winning lines); counterfactual tests are in "Maybe later".

**Goal:** Replace the pair table by matrices, and find out from the beam-search wins of `pairs.py` which cards and options of a card look **dead** (never chosen, or chosen with no effect) and which cards carry an unusual share of the effect. Also answer the user's guess that the warrior wins with hit actions only (delay and quicken not used).

**Why:** The user wants to spot dead or overpowered cards. The pair table (`docs/study/2026-12-30-pairs.md`) is 100% in most cells, so win rate cannot tell cards apart. The user is not the author of the cards. Findings are **discussed with the user in the conversation**, one at a time, in plain words: first checked against the rulebook and the printed cards, and only the ones the book does not clear up are asked. The plan never writes a correction, a card change or a fix plan (another session is running; the user decides later).

**Non-goals:** No engine change, no change to `autosolve.py`, `pairs.py` or any card data. No removal of cards from decks (that changes the deck cycle, and a dead card in the middle can help as a spacer, so it would not measure the card). No new solver strategy. No claim of proof: the beam finds wins, it does not prove optimal play.

**Anti-goals:** Calling a card "dead" only because it was not played (every card is played in rotation, see below). Calling a defensive option dead because the *shortest* objective does not need it.

## Design

**What is measured.** The top card is played every turn and goes to the bottom, so every card is played in rotation. "Never played" is therefore not a signal. The signals are:

1. **Option choice.** At each real choice (`Menu` with several candidates) the winning line picks one option. Per card and section (A-D): how often it is offered a choice, and which option (by its action list) is taken. An option never taken in any winning line over all pairs is a dead-option suspect.
2. **Effect per play.** The events of the chosen outcome (`Event.kind` in `events.py`: `hit`, `move_down`, `move_up`, `rotate`, `flip`, `revive`, `swap`, `void`, `death`, `stay`, `none`, ...) and the life change of the turn (`hero`/`monster` of the turn record). A card whose chosen plays almost always have no effect and no life change is a dead-card suspect.
3. **Action profile per hero.** Share of the chosen action families (hit, delay/push, quicken/pull, heal/revive, rotate/flip, other) over all winning turns of a hero set. This tests the warrior guess.

**Caveat that goes into the report.** The beam returns one of many equally short lines, and the objective is *shortest*, so damage is favoured and defence actions are expected to look unused. A second, smaller run with the `safest` objective (hero life) shows whether they appear when they matter. "Not chosen in the line found" does not mean "useless".

## Constraints

- **Another session is running and edits the engine** (`cardmodel.py`, `handybrawl.py`, and tests under `tests/rules/` are modified in the working tree). This plan only **creates** `cardstudy.py`, `tests/test_cardstudy.py` and files under `docs/study/` and `results/`. It edits no existing file (a README line only if the user asks). Check `git status` before each commit and stage explicit paths. Never `git add -A`. Never push.
- **No heavy run without the user's OK**, and not while the other session is running a search or the slow tests. Use at most 8 workers unless the user says otherwise.
- Do not edit or delete `tests/20*.txt`. Never commit `gamerules/` or `.superpowers/`.
- Python 3.14 in `.venv`: `.venv/Scripts/python -m pytest -q`, `.venv/Scripts/python -m ruff check .`. Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Reuse, do not copy, game logic: `pairs.order_hash`, `autosolve.solve_beam`, `autosolve.chooser`, `game.play`. The same seed (2026) and beam (width 1000, 60 turns, shortest) give the same start orders and wins as the pairs table; that is the built-in cross-check (Task 4).
- The pairs are `pairs.all_pairs()`: **36 pairs now** (the study doc has 25, from before the Assassin and Tangled Hair). The 25-pair table stays as it is; the new report covers all 36 and says so.
- Unit tests derive expected values from hand-built records, not from engine output.

## File structure

- Create: `cardstudy.py` (replay, metrics, runner, report), `tests/test_cardstudy.py`.
- Create: `docs/study/2026-12-30-card-value.md` (the report), `results/cardstudy-seed2026.json` (the per-order records with the winning chains; check first whether `results/` is tracked or ignored and follow the rule used for `pairs-seed2026.json`).

## Task 1: Look at one replay by hand (read only)

- [x] **Step 1:** Take one win from `results/pairs-seed2026.json` (for example `warrior,ogre`, first order). Re-solve it with `autosolve.solve_beam(hash, 'shortest', 1000, 60)` (about 0.6 s) and replay `solution.chain` with `game.play(Deck(hash), autosolve.chooser(solution))`. Check `len(result.turns) == solution.turns`. *(Done. Note: order 0 of warrior,ogre is `6A8A4A5A2A9A3A1A7A`, a win in 18 turns, hero life 2.0; the replay gives 18 turns, outcome win.)*
- [x] **Step 2:** Print per turn: `n`, `actor`, `side`, `auto`, the chosen `menu[pick]` actions (`a.plain` and `Event.kind`), `hero`, `monster`. Find out how `delay`, `quicken`, `heal` and `hit` of the printed card show up as event kinds (for example whether a delay is a `move_down` of an enemy card). Write the mapping "printed action -> event kinds" into this plan as a short table. *(Done. Findings below.)*
- [x] **Step 3:** Decide the action families of the report from that mapping. If an action cannot be told from the events alone, use the printed section data of the card played (`cards.CARDS[n]`) and say which source each family uses. *(Done. Events only; no printed data needed.)*

**Findings of Task 1 (read from a real replay of order 0 of warrior,ogre):**

- A menu entry is a whole outcome deck, not a printed row. `handybrawl._play_top_card` does not keep the row, the hero may skip any action of a row, and the outcomes are merged. A hero menu has 19 to 32 entries, many differing only in which card is targeted (`6<-5`, `5<-4`, ...). So "option by its action list" is far too fine to count. **Option key = the event signature**: the sorted kinds with counts, for example `hit+move_up` or `hit*2+rotate`, with the card positions dropped.
- The card positions of an event cannot be safely read as a side (a monster hit showed up on a card of the monster side). The families below use **event kinds only** (source: `Event.kind` and `Event.reaction`), plus the life change of the turn for the effect.
- The hero's menu always starts with a `none` entry ("do nothing"); a `stay` outcome means no action could be played.

| printed action | event kinds (source: events) | family |
|---|---|---|
| hit N | `hit` (one event per point of damage) | hit |
| delay N | `move_down` | delay |
| quicken N | `move_up` | quicken |
| push / pull (monster cards) | `move_down` / `move_up` (same kinds, not told apart from delay/quicken) | delay / quicken |
| heal, resurrect | `revive` | heal |
| rotate (self) | `rotate`, `reaction` None | rotate |
| flip | `flip` | rotate/flip |
| block, dodge, fire, skyfall, assist, damage reactions | `rotate` or `flip` with `reaction` set | reaction |
| maneuver, teleport | `swap` | swap |
| do nothing / no action possible | `none` / `stay` | none |
| void, death | `void`, `death` | other |

The action profile of a hero set (the warrior guess) counts these families over the **hero turns** of the winning lines.

## Task 2: The replay function

- [x] **Step 1 (test first):** In `tests/test_cardstudy.py`, a test for `replay(start_hash, chain)` on a small hand-made game (two turns, built like the existing `autosolve` tests). It returns one record per turn with `n`, `actor` (card number and section), `side`, `real_choice` (more than one candidate), `picked`, `options` (the action list of every option), `events` (kinds of the chosen option), `hero`, `monster`. See it fail. *(Done. Note: failed with ModuleNotFoundError, then passed. Record keys also hold `card`, `section`, `hero_delta`, `monster_delta`; an option is a list of event codes such as `hit`, `move_up`, `rotate:block`.)*
- [x] **Step 2:** Implement `replay` in `cardstudy.py` with `game.play` and `autosolve.chooser`; no game logic is copied. The test passes. Also test that the replayed final status equals `Solution.hero`/`monster`. *(Done.)*
- [x] **Step 3:** Commit (`feat: cardstudy replay of a winning line`). *(Done.)*

## Task 3: The metrics

- [x] **Step 1 (test first):** Hand-built turn records (no engine) and hand-written expected counts for:
  - `option_table(records)`: per `(card number, section)`: plays, real choices, and for each distinct option (by its action list) how often it was picked and offered.
  - `effect_table(records)`: per card: plays, plays with no event and no life change, monster life lost on its plays, hero life lost on its plays (hero life lost on a monster card's turn is the damage of that card).
  - `action_profile(records_by_hero)`: share of chosen action families per hero set.
  - `dead_option_suspects` / `dead_card_suspects` / `effect_share`, with the thresholds as named constants at the top of the file. Proposal, for the user to correct: an option offered at least 20 times and picked 0 times in all wins is a dead-option suspect; a card with at least 90% of plays without effect is a dead-card suspect; a card is "carrying" when its share of the monster life lost is at least twice the average share of its set.
- [x] **Step 2:** Implement; tests pass; ruff clean. *(Done. Note: 9 new tests failed first. Rulings: the dead-option suspect works on action families (`family_table`), not raw signatures, see Task 1 findings; `family_of`/`signature` are the helpers; `action_profile` counts the share of hero turns that have each family and adds `hit_only` and `timing`. A play has "no effect" when the option taken is do-nothing/stay and no life changed; a lone rotation counts as an effect.)*
- [x] **Step 3:** Commit (`feat: cardstudy usage metrics`).

## Task 4: The runner

- [x] **Step 1 (test first):** The runner on two tiny pairs with `--orders 2` gives the same JSON with 1 worker and with 2 workers (the property `pairs.py` has), and each record keeps its chain. The turns of an order equal `pairs.solve_order` for the same hash (the cross-check). *(Done. Note: 3 tests failed first, then 16/16 passed in 19 s.)*
- [x] **Step 2:** Implement `python cardstudy.py --orders 100 --seed 2026 --workers 8 --out docs/study/2026-12-30-card-value.md --json results/cardstudy-seed2026.json [--pairs hero,monster ...] [--objective shortest|safest]`. Per order: `solve_beam`; if found, `replay`; keep the records. The search is the expensive part: about 0.6 s of wall time per search on 16 cores, so 100 orders of 36 pairs is about 25 minutes there and about twice that on 8 workers. *(Done. Note: `--out` (the report) is added in Task 5, not here. Ruling: `analyse` and `study_order` live in `cardstudy.py` and reuse `pairs.MAX_STATES`, `pairs.MAX_WORKERS` and the private `pairs._parse_pairs`; `pairs.py` is untouched. The JSON is about 11 KB per order, so about 40 MB for the full run; `results/` is gitignored.)*
- [x] **Step 3:** Cross-check on a small real run: `--pairs warrior,ogre --orders 10` gives the same `turns` per order as the same 10 orders in `results/pairs-seed2026.json`. If a number differs, stop and find out why before anything else. *(Done. Note: 10 of 10 orders of warrior,ogre agree with `results/pairs-seed2026.json` on hash, outcome, turns and hero life; 9 s on 2 workers.)*
- [x] **Step 4:** Commit (`feat: cardstudy runner`). *(Done.)*

## Task 5: The report

- [x] **Step 1:** `format_report` writes, from the JSON only (no search): (a) three matrices (hero rows, monster columns): win rate, median turns, median hero life at the end, with the pairs printed in the book marked, plus row and column means; (b) the action profile per hero set; (c) the per-card table (hero and monster cards) with plays, effect rate, options picked and the suspect flags; (d) the caveat text from the Design section; (e) the thresholds used. Test the formatting on a tiny hand-made result. *(Done. Note: `format_report(data)` plus `python cardstudy.py --from-json FILE --out REPORT.md` write the report from a stored JSON without a search; the run's wall time is stored in the JSON under `run` and printed when present. The five book pairs are marked `*`; whether the Assassin is printed with the Tangled Hair has not been checked, so that pair is not marked. The suspect lists are headed "open, to discuss". 6 tests failed first, then 21/21 passed. Looked at a real 10-order warrior,ogre report: the warrior uses a delay or quicken in 56.7% of its turns, which already speaks against the guess, but 10 orders prove nothing.)*
- [x] **Step 2:** Commit (`feat: cardstudy report`). *(Done.)*

## Task 6: The run (needs the user's OK)

- [ ] **Step 1:** Ask the user when the machine is free. Then run the command of Task 4 with 100 orders, `--objective shortest`. Record the wall time in the report.
- [ ] **Step 2:** Run the same with `--objective safest` and `--orders 30` (smaller; only the check on defence actions).
- [ ] **Step 3:** Read the per-card table and write the findings into the report with numbers: the dead-option and dead-card suspects, the cards that carry an unusual share, and the answer to the warrior question. For each suspect look at the printed text of the card in the rulebook and the printed cards (`gamerules/`, local, never committed) and say why it may be a legitimate defensive or timing choice. If the book explains it, note that and drop the suspect. Bring the rest to the user in the chat, one suspect at a time with a plain example (see the memory note "Rules check one by one"). Write no correction and no plan for a card change.
- [ ] **Step 4:** Commit the report and the JSON (`docs: card value study`).

## Task 7: Close

- [ ] **Step 1:** Discuss the remaining suspects with the user in the chat (Task 6 step 3). The report lists them as "open, to discuss" and records only what the user decided, never a proposed fix. Also ask whether to change a threshold and whether one of the "Maybe later" tests is worth it.
- [ ] **Step 2:** `pytest -q` and `ruff check .` pass. `git mv` this plan to `docs/superpowers/plans/done/` and commit (`docs: mark card-value-study plan done and move it to done`).

## Maybe later (not part of this plan; only if the suspects justify it)

Removing a card from the deck was rejected: it shortens the cycle and drops a spacer card. The ideas that keep all nine cards in place:

- **Blank the card in place:** same position, life and sections, empty actions (patch the card data inside the study process only; check first that the engine accepts empty sections).
- **Blank one action family across a hero set** (for example all delays and quickens of the warrior) and re-search.
- **Change an amount by one** (`hit(2)` to `hit(1)`/`hit(3)`) on a suspect card.
- **Regret on the winning line:** at each real choice, search from each alternative option and compare the best win length (a sample of about 20 orders per pair; the most expensive).
- **Start-position regression** of turns on the start position of each card, from the stored orders (no new searches; confounded).

## Open points for the user

1. The suspect thresholds in Task 3 are my proposal.
2. Whether the Assassin and Tangled Hair pairs are included (my proposal: yes, all 36 pairs). If their cards are not final, rerun those pairs later.
3. Time: about 25 minutes (16 cores) for the main run plus a few minutes for the `safest` run. None of it runs until the user says the machine is free.
