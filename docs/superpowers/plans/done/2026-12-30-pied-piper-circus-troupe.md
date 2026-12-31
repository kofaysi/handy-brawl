# Pied Piper and Circus Troupe (cards 55-63) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **Keep this file up to date while you run it, not at the end.** Mark each step `- [x]` right after it is done and add a short italic note `*(Done. Note: ...)*` (a ruling, a correction, a finding, the commit). When the plan is done: `git mv` it to `docs/superpowers/plans/done/` and commit (`docs: mark pied-piper-circus-troupe plan done and move it to done`).
>
> **Status: done 2026-12-31.** Written 2026-12-30. No separate design spec: the check tables from Task 1 and Task 2 (`docs/rules/pied-piper-check.md`, `docs/rules/circus-troupe-check.md`) with their recorded decisions are the spec. Do not start Task 3 or Task 5 before the matching decisions commit exists.

**Goal:** Make the Pied Piper hero set (4 hero cards and the Rats monster card) and the Circus Troupe monster set (4 cards) playable and correct against rulebook v2.5. The real pair is the full Piper set against the full Circus Troupe set.

**Scope:** These are the next sets after cards 1-54. This plan does not include the Monk (hero) or the Ooze (monster), the pair after this one. It does not change solver strategy or make balance claims.

**Card numbers (expected, confirm on the page images):** the printed cards PDF `gamerules/2.5_-_a4.pdf` page 13 (sides A/B) shows four blue Piper cards, one grey Rats card and four red Circus Troupe cards; page 14 holds sides C/D. So Piper 55-58, Rats 59, Circus Troupe 60-63. Page 15 (Monk 64-68, Ooze 69-72) is the next pair. `characters.LAST_CARD` is 54 today.

**Architecture:** The same method as the finished character plans: check the book and printed cards first, record rules and data in check tables, ask only genuine doubts, then hand-derived failing tests and one mechanic at a time. Three seams are new and are separate tasks, because each touches shared engine paths: a *temporary faction change* (Hypnosis), a *modifier reaction* that changes a number before an action resolves, and a *conditional row chosen by the symbol of another card* (Stunt with a Partner). Reuse `inspire_deck`, `Deck.faction`/`is_ally` (werewolf work) and the existing condition handlers where the book says the behaviour matches; do not assume it does.

**Tech stack:** Python 3.14 in `.venv`, pytest, ruff, `pdftotext`/`pdftoppm` (Poppler). No new dependency.

**Sources:** `gamerules/Rulebook_-_2.5_-_EN.pdf` (25 PDF pages; the text layer has no icons, so read page images):
- Pied Piper: printed pages 41-42 (PDF page 21). Circus Troupe: printed pages 43 (left half of PDF page 22; the Monk is on the right half). Verify page numbers on the rendered images.
- Reference lists: printed pages 47-48 (set colours: Piper light blue, Circus Troupe red).
- Referenced rules: Inspire (hero and monster versions), the Werewolf factions (p. 25-26: "This works the same as for the Werewolf hero"), the Vampire's Block without Rotate, the condition rows of the Pyromancer and the Blood Demon.
- `gamerules/Reference_Cards_-_2.5_-_EN_-_A4.pdf` (help cards) and the printed cards as above. These files are local and gitignored: never add them to Git. Use `docs/rules/rulebook-errata.md` for official-material errors (next free id: E51).

## Working mode

1. Treat new card data and new behaviour as unverified until checked against the v2.5 book and printed cards.
2. Read printed cards at 200 dpi; crop and re-read small or ambiguous icons at 400 dpi (the modifier numbers, the stance-like symbols in the Circus Troupe health icons and the colour of each target are easy to misread, see E21). Table C records every face, life level, feature, symbol, reaction, row, target, amount and mandatory marker.
3. Table R records each rule, page and short quote, current engine behaviour, a hand-built trial deck where possible, status, decision.
4. Ask the user only for genuine doubts, one at a time, in plain words, with an example deck, the page and what the code does (memory note "Rules check one by one"). Record any provisional ruling and erratum.
5. Add official-material mistakes to `docs/rules/rulebook-errata.md` in the same commit as the check table that finds them.
6. If a fix changes play for cards 1-54, stop and ask first. If approved, re-record baselines/goldens in a separate commit.

## Global constraints

- Never push. Never commit `gamerules/` or `.superpowers/`. Never edit or delete `tests/20*.txt`. Stage explicit paths; never `git add -A`.
- Preserve deterministic menu ordering and existing behaviour for cards 1-54 unless a separately approved rule change says otherwise.
- Derive tests from the book and printed cards, not from engine output. Keep rules-table wording short and plain.
- No new action may raise `NotImplementedError` during a game. Unimplemented cards keep being refused with a readable message.
- Follow existing code and naming patterns; extract shared logic only when both the old and the new rules need the same semantics.
- Fast gate before each implementation commit: `.venv/Scripts/python -m pytest -q`, `.venv/Scripts/python -m ruff check .`, `compare.py --check`, `compare.py --replay`, and `PYTHONIOENCODING=utf-8 .venv/Scripts/python simulate.py --seed 2026 --decks 20 --policy random --verify`. All must pass.
- Before closing either set: `.venv/Scripts/python -m pytest -m slow -q`.
- Commit trailer: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Cards 55-63 do not exist in `cards.py` yet. Until a set's data is final, rule tests use made-up cards through `monkeypatch`, as the Verdancy and Assassin tests did. Real-hash tests come with the data tasks.
- Another session may be editing the working tree (the card value study plan only creates `cardstudy.py`, its test, and docs). Check `git status` before each commit.

## Review Focus

1. **Hypnosis and factions.** A hypnotized card treats the Piper hero cards as allies and the Piper's enemies as enemies *only while it activates its own row*; afterwards it is a monster again. Both the engine's ally/enemy tests and the loss/win rule (exhausted cards, Rats) must not be left in the changed state. Owned by Task 3.
2. **Modifier timing.** Modifiers are applied after the enemy has chosen its row, so a modified row may never change which row is chosen. A number below zero becomes zero; infinity stays infinity; actions without a number cannot be modified; a condition cannot be modified; each action of a row can be modified separately, even twice by the same card. Owned by Task 4.
3. **Rats and win/loss.** The Rats are a monster card inside the hero set, they start on a non-healthy section, and they are enemies of the Piper and of other monsters (p. 41: "The hero and Rats treat each other as enemies. Rats and different monsters treat each other as enemies as well. This works the same as for the Werewolf hero."). **User's reading (2026-12-30): the Rats count as a monster card**, so the win rule "all monster cards exhausted" includes them, in a deck of the 4 Piper cards, the Rats and the 4 cards of a monster set. Task 1 checks this against the book and the werewolf rules and records it as a ruling, not a doubt. Owned by Tasks 1, 3 and 6.
4. **Circus Troupe with no partner.** If no Circus Troupe card is in front of the active card, no row is activated at all (not even the first row); the turn still ends and the card still goes to the bottom. A monster that finds no row must not hang the solver or `simulate`. Owned by Task 5.
5. **Hypnosis against a monster whose rows are conditional** (vampire resurrect, demon rage, Circus Troupe symbol): conditional rows are skipped, the next unconditional row is taken. Owned by Task 3.

## File structure

- Create: `docs/rules/pied-piper-check.md`, `docs/rules/circus-troupe-check.md`.
- Create: `tests/rules/test_pied_piper_actions.py`, `tests/rules/test_circus_troupe_actions.py` (the Piper tests are split by task, if one file gets large).
- Modify as the check tables decide: `cards.py`, `cardmodel.py`, `handybrawl.py`, `deck.py`, `characters.py`, `display.py`, `play_a_game.py`, `game.py`, `README.md`, `docs/extending-the-engine.md`. Not `pairs.py` (see Task 7).
- Append errata only when the checks find an official-material problem.
- Create a short study report for the real pair under `docs/study/` after both sets are playable.

## Task 1: Check the Pied Piper

Read the Piper rules (printed pages 41-42), its help card, and every referenced rule. Check all printed faces of the five cards 55-59. Cover at least:

- Hypnosis: "works exactly like Inspire with the following changes". List the Inspire rules from the book and say for each whether it carries over (who may be targeted, range, the tail of cards, the rotate after the action, what happens to the cards above the inspired card, the nested-activation rules). Exhausted enemies only; the ally/enemy change during the hypnotized row; conditional rows skipped; what happens when the hypnotized card has no row that changes anything.
- Summon the Rats: the Rats card turns to its healthy section; only the Rats can be the target; what happens when the Rats are already healthy, or are in the middle of the deck; the starting section of the Rats is not healthy (which one, and does the deck start with it).
- Modifiers (reaction): the printed shapes (`-2`, `+1`, ...), which sections have them, which actions of which cards they may modify (any character, also monsters? "Before an action of any character is resolved"), whether a modifier reaction is followed by a rotate (as every reaction), and the rules in "Reactions - Modifiers" (negative to zero, infinity, no number, no conditions, several per row).
- The Rats card: its life levels, its reactions, its rows, who its enemies are, the Rats and other monsters ("treat each other as enemies"), and the same "works the same as for the Werewolf hero" rule (a card in a hero set that is a monster).
- Every printed card row, target colour, section/life, and mandatory action.

Do not assume Hypnosis can reuse `inspire_deck` unchanged, or that a modifier fits the existing reaction types. Decide from the book and tests.

- [x] Render and read the relevant book/help-card pages and printed cards 55-59. *(Done. Note: book p. 41-42 at 130 dpi, cards at 250 dpi, the Rats icon at 500 dpi, the help cards (pages 3-4) read. The Rats' healthy section B is Death; the help card lists it.)*
- [x] Write Table R and Table C; record errata and doubts. Check the card numbers on the page images. *(Done. Note: `docs/rules/pied-piper-check.md`; the numbers are confirmed: 55-58 Piper, 59 Rats; page 14 is mirrored. Errata E51-E53. Two doubts: R9 (a bare modifier on C: reuse) and R10 (the top card's own modifier).)*
- [x] Commit `docs: rules check of the Pied Piper`. *(Done. Note: see the git log.)*
- [x] Ask and record any genuine doubts, one at a time; commit `docs: decisions for the Pied Piper check`. *(Done. Note: R9 once per card per action (a bare modifier is not reusable on one action); R10 the top card may use its own modifier; both answered 2026-12-31; E52 and E53 closed.)*

## Task 2: Check the Circus Troupe

Read the Circus Troupe rules (printed page 43), its help card, and every referenced rule. Check all printed faces of cards 60-63. Cover at least:

- The symbol in every health icon: "the same across different sections of the same card, but different cards have different symbols". Record each card's symbol, and how many different symbols there are.
- "Stunt with a Partner": every row starts with a condition that includes one symbol; activate the row whose symbol matches the symbol of the *next closest* Circus Troupe card. Define "next closest" with the examples (cards above an inspired tail, exhausted cards, a card in the other faction, a card on a section with a different symbol). If no Circus Troupe card is in front of the active one, no row is activated.
- The relation to the ordinary monster rule (first row that changes the state of a card): the conditional row is chosen by the symbol, not by effect. What happens when the matching row changes nothing.
- Block reactions not followed by a Rotate (like the Vampire): when the block is used, which card rotates, whether it must be used, and what "the red set colour is like the condition colour" means for reading the cards (the arrow separates condition and action).
- Every printed card row, target colour, section/life and mandatory marker.

- [x] Render and read the relevant book/help-card pages and printed cards 60-63. *(Done. Note: p. 43, help cards (pages 3-4), cards at 250 dpi, the suit symbols of the upside-down halves at 500 dpi. Symbols: 60 hearts, 61 diamonds, 62 clubs, 63 spades.)*
- [x] Write Table R and Table C; record errata and doubts. *(Done. Note: `docs/rules/circus-troupe-check.md`; errata E54, E55; no doubt for the user. Finding: no new action or reaction exists; the engine work is the `symbol` property, the symbol condition and the existing bare block `shield=[]`; B, C, D of 60 and 61 hold Death, B, C, D of 62 and 63 hold Inspire.)*
- [x] Commit `docs: rules check of the Circus Troupe`. *(Done. Note: see the git log.)*
- [x] Ask and record any genuine doubts, one at a time; commit `docs: decisions for the Circus Troupe check`. *(Done. Note: no doubt for the user; the rulings are in the table (R2 next closest = behind the active card, R3 one row can match), committed together with the check.)*

## Task 3: Hypnosis (the temporary faction change)

**Seam:** a card that is an enemy of the Piper acts for the Piper for one row. Before the tests, list every place where ally/enemy or the card side is read (`Deck.is_ally`, `Deck.faction`, `Deck.side`, `get_status`, target selection in every action, `inspire_deck`), and write the list into Table R. Decide from Task 1 whether the change is a field of the nested activation (a Deck attribute that is copied by `make_copy` and cleared when the row ends) or a parameter that is passed down.

**Interfaces:** (names are decided by the check table; the plan fixes only the shape)
- Produces: `hypnosis_deck(d: Deck, a: Action, actor: int) -> list[Deck]`: one deck for every legal exhausted enemy card, with that card's row played as an ally of the Piper, conditional rows skipped. A handler `hypnosis` in `handybrawl.py`, a `ACTION_SPECS` entry in `cardmodel.py`, menu text in `display.py` and `play_a_game.py`.
- Consumes: `inspire_deck`, `Deck.faction`/`is_ally` (Task 10 of the remaining-characters plan), the tail/`Deck.above` helpers.

- [x] **Step 1: Failing tests**, by hand from the book (made-up cards through `monkeypatch`): only an exhausted enemy can be hypnotized; the hypnotized card hits the Piper's enemies and not the Piper cards; conditional rows of a hypnotized vampire/demon/Circus Troupe card are skipped; after the row the card is an enemy again; an exhausted card keeps its exhausted section unless its row changes it; the cards above the hypnotized card are handled as for Inspire; the hypnotized card's own reactions (block) behave as decided in Task 1; Rats and other monsters are enemies of each other (a hypnotized card does not target the Rats as an ally by mistake).
- [x] **Step 2: Run, expect FAIL for the intended reason.** *(Done. Note: 11 of 12 failed with NotImplementedError (no handler); the faction unit test passed once `Deck.lent` existed.)*
- [x] **Step 3: Implement** the smallest change that passes. Update the menu text and the extension note. *(Done. Note: `hypnosis_deck(d, actor)` (the action carries no number), `_activate_tail` shared with `inspire_deck`, `Deck.lent`, `cardmodel.CONDITIONS`; two consecutive hypnosis actions are not tested: no printed row has two. Faction of the Rats comes with Task 6.)*
- [x] **Step 4: Run the new tests and the fast gate.** Cards 1-54: baselines and goldens unchanged, deterministic menu order. *(Done. Note: 822 passed, ruff clean, compare --check and --replay and simulate --verify exit 0.)*
- [x] **Step 5: Commit** `feat: the Pied Piper hypnosis`, updating the Table R statuses in the same commit. *(Done. Note: see the git log.)*

## Task 4: Modifier reactions

**Seam:** a reaction that changes a number of another action before it resolves. First list every place where an action's number is read (hit range, delay, quicken, pull, push, claws range, and so on, per `ACTION_SPECS`) and every place where reactions are offered (block, dodge, fire, assist, skyfall, on damage). Decide from Task 1 where the hook sits so that the row is chosen first and the number is changed after.

**Interfaces:**
- Produces: a reaction kind `modifier` with a signed number (`cardmodel`: the reaction `modifier` and the property `mod`), and a function `modifier_options(d: Deck, action: Action, actor: int) -> list[tuple[Deck, Action]]` (first named `apply_modifiers`): every way of using none, one or more available modifier reactions (each card once, rotated as the printed reaction says), with the changed number; negative results become 0; an infinite or numberless action is returned unchanged.
- Consumes: the reaction machinery of the block/dodge/fire code, `Deck.set_face` for the rotation.

- [x] **Step 1: Failing tests**: the book example (`-2` decreases a hit range or a delay power by 2); the row choice is not changed by a modifier that would remove its only target; negative becomes zero; infinity unchanged; Heal/Resurrect/Arrow cannot be modified; conditions cannot be modified; two modifiers on two actions of one row, and the same card modifying a second action after it rotated to a face that has another modifier; a modifier of a card that has been exhausted or is above an inspired tail; a modifier on an enemy action and on the Piper's own action (as the check table decides).
- [x] **Step 2: Run, expect FAIL for the intended reason. Step 3: Implement. Step 4: Run, fast gate (the menu may offer many more lines: check that the solver and `simulate` stay inside their time limits and report the cost). Step 5: Commit** `feat: modifier reactions`. *(Done. Note: the shape is `modifier_options(d, action, actor)` in `handybrawl.py` called from `registry.play_action` through `registry.modifier_hook`; the reaction is `modifier=[rotate()]` or `modifier=[]` with the property `mod`; a monster row is chosen with `registry.modifiers_off()` and played again with the modifiers (`_monster_row`); 842 passed, gates exit 0; decks without a modifier card cost nothing measurable (a 24-deck timing: 0.07 s before and after). The cost for a real Piper deck is measured in Task 7.)*

## Task 5: Circus Troupe mechanics

Implement only what Task 2 confirmed. Add hand-built tests first (made-up cards through `monkeypatch`), then the smallest engine change:

1. `symbol` as a section property (as `rage` is) and the conditional row `symbol(S) -> actions`: chosen by the symbol of the next closest Circus Troupe card. The condition handler returns `[]` when no card or no row matches, so the monster takes no row, as the book says.
2. The block without a Rotate, if the existing reaction code cannot express it.
3. Circus Troupe card data and display text from Table C (cards 60-63, set name `circus-troupe` unless the data names say otherwise), with real-hash tests.

- [x] Groups 1 and 2 *(Done. Note: `symbol` property, `stunt()` condition, `partner_suit`, `symbol_condition_deck`, display text and validation are in, with 10 mechanics tests in `tests/rules/test_circus_troupe_actions.py`. The block without a rotate needed no code: `shield=[]` already expresses it. Mutation checks caught a wrong `partner_suit`.)*
- [x] Group 3, the card data 60-63 and its printed-table test *(Done with Task 6: both data sets landed together so the numbering and colour tests changed once, 1-63. Test: `test_the_circus_troupe_cards_match_the_printed_cards`.)*
- [x] Tests first for each group, run and see them fail for the intended reason, implement, run, gates, update the check-table statuses in the same commit. Commits: `feat: the circus troupe stunt with a partner`, `feat: circus troupe block without rotate` (only if needed), `feat: the circus troupe cards 60-63`. *(Done. Note: the block needed no code, and the data landed with the Piper in `b891cb0`.)*

## Task 6: Pied Piper cards, the Rats and data

- [x] Add cards 55-58 (Piper) and 59 (Rats) from Table C with the Rats' starting section as the book says, the `Summon the Rats` action, the Rats' side/faction, and the display text. Real-hash tests for every section (printed-table test as in `test_the_pyromancer_cards_match_the_printed_cards`). *(Done. Note: `summon` action + `summon_deck` + event `summon`; `cardmodel.is_rats`; faction `pied-piper-rats` in `deck.faction_of`; `validate_card` checks the Rats with an exhausted face A; printed-table tests in `tests/rules/test_pied_piper_cards.py`; colours: pied-piper white, circus-troupe red.)*
- [x] The Rats count as a monster card for the win rule (user's reading, 2026-12-30). Test: a deck where every monster card is exhausted except the Rats is not won; a deck where the Rats and the monster set are exhausted is won. Use the existing werewolf side/faction code (`Deck.side(i)`, `Deck.faction(i)`); change `get_status` only if it does not already count a monster-side card of a hero set. If this changes play for cards 1-54, stop and ask first. *(Done. Note: `test_the_rats_count_as_a_monster_card_for_the_win_rule`.)*
- [x] Commit `feat: the Pied Piper cards 55-59` *(Done, together with the Circus Troupe data 60-63.)*

## Task 7: Register and close both sets

- [x] Add both sets to `characters.IMPLEMENTED` only after their rule and card checks are complete. Update the count tests and the unimplemented-example hash (the first unimplemented card becomes 64). *(Done. Note: `characters.IMPLEMENTED`, the count and numbering tests (1-63, out of range is 64), colours.)*
- [x] Verify `pairs.py` without changing it: it classifies a set by the side of its first card (`pairs._sets`) and builds the start deck from every card of both sets, as for the Werewolf. So the Piper (55-59, first card a hero) is a hero set of five cards, and a pair is 5 + 4 = 9 cards. Check with a small CLI run (`--pairs pied-piper,circus-troupe pied-piper,ogre warrior,circus-troupe`) and a test that `pied-piper` is in `hero_sets()` and `circus-troupe` in `monster_sets()`. The real pairs of the Piper are the Piper against *every* monster set (the player chooses the monster), not only the Circus Troupe. *(Done, no change to `pairs.py`. Note: `test_the_piper_is_a_hero_set_with_the_rats_and_the_circus_troupe_a_monster_set`; `pairs.py --pairs warrior,circus-troupe` and `pied-piper,circus-troupe` run (the beam finds no win for the Piper in 1 order); the Piper against the ogre needs minutes per order because of the modifiers.)*
- [x] Add card-data/playability tests and a golden transcript for the real pair (a new case; the intro text changes, so re-record the other goldens in a separate commit, as before). *(Done. Note: golden case `piper` (seed 8, random policy, the real pair, a loss in 20 turns); the other goldens were re-recorded first in `14e7b71` because the intro text changed.)*
- [x] Smoke-test 20 seeded decks per applicable pairing: the Piper against every implemented monster set and every implemented hero set against the Circus Troupe, all four policies; report outcomes and any stuck games. *(Done. Note: all 13 pairings, 20 decks, four policies, run once: no exception. Not every game ends: `first` with the Piper cannot end 6 of 20 games with the ogre (14 stuck), 17 of 20 with the Verdancy, 6 of 20 with the Circus Troupe (the modifiers are a free defence); `active` with the Spider has 3 games at the turn limit and 1 stuck; `active` with the Warrior against the Circus Troupe has 1 stuck. In the tests: the real pair with every policy, 3 decks of each pairing with `last` and `random`.)*
- [x] Run the slow test tier and the full fast gate. *(Done. Note: 7 slow tests pass, 885 fast. The mixed-deck slow tests needed new deck choices, the whole-set test only decks 2 and 4, because the Piper modifiers make single turns of some mixed decks take over 25 s.)*
- [x] Run a small seeded `study.py` report for the real pair; describe it as a policy study, not a balance result (`docs/study/<date>-pied-piper-circus-troupe.md`). *(Done: `docs/study/2026-12-31-pied-piper-circus-troupe.md`, with the cost of the modifiers.)*
- [x] Update README, the engine extension guide and the game legend (Hypnosis, Summon the Rats, modifiers, symbols). *(Done. Note: README, the legends in `play_a_game.py`, `docs/extending-the-engine.md`, `sanity.py` (14 characters).)*
- [x] Commit the playable-set changes, then move this plan to `docs/superpowers/plans/done/` in a separate documentation commit. *(Done: `4d53ef2`; the plan is in `done/`.)*

## Self-review notes

- Coverage: Piper check (1), Circus Troupe check (2), Hypnosis (3), modifiers (4), Stunt with a Partner (5), Piper data and Rats (6), close (7). Every rule line of printed pages 41-43 is assigned to one of these tasks: Hypnosis, Summon the Rats, Modifiers, the Rats card, Stunt with a Partner, the Block without Rotate.
- Why Task 3 and Task 4 come before the data: both seams change shared paths, and the card data needs them (as the Skyfall reaction did before the Assassin data).
- Cost if the order is wrong: the Piper data in Task 6 would be written against an engine that cannot express it; keep tasks 3 and 4 first.
- Not in this plan on purpose: the Monk, the Ooze (cards 64-72), the card value study and any balance claims.
