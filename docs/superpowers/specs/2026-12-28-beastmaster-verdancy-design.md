# Beastmaster and Sentient Verdancy (cards 37-45): design

Date: 2026-12-28. Status: waiting for the user's approval. Next step after approval: `superpowers:writing-plans`, one plan `docs/superpowers/plans/done/2026-12-28-beastmaster-verdancy.md`.

## Intent and why

Make cards 37-45 playable and correct against the official rules v2.5: the hero set **Beastmaster** (cards 37-41) and the monster set **Sentient Verdancy** (cards 42-45). Together they are one real deck of 9 cards (5 hero + 4 monster), like the four pairs that exist today.

The user did not say why in their own words. My reading (the user may correct it): the earlier plan ended with "cards 37+ are not in this plan on purpose", and `2026-12-28-pair-analysis.md` says the Beastmaster comes after it and "joins the analysis with no code change". So the goal is the next hero set and the next monster set in the same state as cards 1-36: the engine follows the book, every mistake of the book is in the errata file, and the pair tools (`study.py`, `simulate.py`, the planned `pairs.py`) pick the new sets up by themselves.

## Working mode (the user's instruction, "same as the remaining-characters plan")

Copied from `docs/superpowers/plans/done/2026-12-28-remaining-characters.md`, "Working mode": the code is wrong until the book says it is right; Claude does the check alone (Table R rules, Table C card data, book page and quote per row, printed cards read at 200 dpi and re-read at 400 dpi); the only questions to the user are `doubt` rows (book unclear or silent, book and card disagree, two readings play differently), one at a time in plain words; every mistake of the official material goes into `docs/rules/rulebook-errata.md` in the same commit; a fix that changes the play of cards 1-36 is a rule change (ask first, re-record in its own commit); after each character one short message with the rulings Claude made alone and the open doubts. Global constraints of that plan apply (never push, never commit `gamerules/`, deterministic order, baselines and goldens only in a "re-record" commit, explicit `git add`, the fast gate, the commit trailer).

## Goals

- Beastmaster (37-39) and her animal cards (40, 41), and the four Verdancy cards (42-45), checked, fixed and added to `characters.IMPLEMENTED`.
- The new mechanics work in menus, the solver and the simulate policies: assists, the on-damage reaction, Claws with Roman numerals.
- One golden transcript per set, a smoke test (20 seeded decks, to the end, four policies) of the new pair and of each new set against an old set, README, `docs/extending-the-engine.md`, the legend of `play_a_game.py`.

## Non-goals

- Cards 46+ (the Assassin and later sets), balance statements, a new solver or UI, the pair-analysis script (a separate plan; this one only has to leave it working).
- Mixed decks as evidence of anything: they are stress tests only (memory: real-deck-composition).

## Anti-goals (a failure even if the tests pass)

- Any change in how cards 1-36 play without a ruling (`compare.py --check` and `--replay` stay at exit 0 until a decided re-record).
- Assists that blow up the menu so far that the beam search or the random policies stop working (a deck of the real pair must still be played to the end by all four policies).
- The Beastmaster deck counted as lost at the start because the animal cards start exhausted.

## Facts of the first look (not rulings; the check tasks confirm each one on the page image)

- Rulebook pp. 31-36 (page numbers of the text layer, to be confirmed). The text layer loses every icon, and the help cards PDF has no text layer: all rows are read from images.
- **Beastmaster set = 5 cards of one border colour, two icons.** 37, 38, 39 are the Beastmaster, 40 and 41 are her animal cards; "treat each other as allies". Because the engine decides ally by side (`deck.faction_of`: both are `hero`), no new faction is needed. But `characters.CHARACTERS` is built from the card name: the five cards must be one character `beastmaster` (as the werewolf was merged), or the pair tools would see an "animal" hero set of two cards.
- **Animal cards** start exhausted and never change that: all four sections show an empty paw. So an enemy action that ignores exhausted cards skips them. The number 0-3 in the health icon is information only. They have assist rows (action assists and reaction assists, some with a second arrow = a cost of rotating or flipping the animal card).
- **Beastmaster cards** have 6 points of life in total (3 cards x 2 hits). Rows and reactions contain placeholders that an assist from an animal card may fill: an action placeholder only with an action assist, a reaction placeholder only with a reaction assist. Using assists is optional; two placeholders of one row need two different animal cards; a card that already assisted this turn cannot assist again. The assist conditions "can never be activated when the animal card is on top of the deck".
- **Verdancy** (monster, 4 cards, dark blue): "health distribution similar to the Werewolf" (the player picks the section when a card is damaged: `damage_card` already offers it); a new **on-damage reaction** (the reaction row runs first, then the damage that triggered it is still resolved); **Claws I / II** (damage all enemy cards in odd or even positions, counted from the card that acts, not from the top); inspire of the "other closest ally" kind (`docs/rules/inspire-and-factions.md`).
- Icons that need a name from the book: the bell/triangle strip on Verdancy sections C and D and in A rows, the flag on 43 C, the green arrow on 45 A/B. Some are probably known actions (heal, quicken, resurrect) in a new colour.
- No new actions or reactions in the Beastmaster set (p. 31); the Verdancy introduces Claws I/II and the on-damage reaction (p. 34-35).
- E1 of the errata file (placeholder text "asdasdasdasd" in the Beastmaster example) is answered: only the text layer, not printed.

## Approaches considered

**1. Assists.**
- A. *Expand at play time (chosen).* A placeholder is an ordinary action in the card data (`assist_action`, `assist_reaction`). Its handler lists the animal sections that fit, pays the cost (the same idea as `pay_fire_deck`), plays the assist, and records the used animal card in the deck state (like `Deck.paid`, copied by `make_copy`, cleared at the end of the turn). Trade-off: a new state field and a handler that must respect "different cards" and "once per turn", but cards stay plain data and menus show each assist as one choice.
- B. Flatten the rows in the card data (every combination written as its own row). Simple handlers, but the data explodes, and "different animal cards" and "once per turn" cannot be written in a flat row.
- C. Let the player trigger assists as separate moves. Contradicts the book (an assist fills a placeholder inside a row or reaction).

**2. The on-damage reaction.**
- A. *A hook in `damage_card` (chosen).* Every damage already goes through it (hit, arrow, claws, fireball, ablaze, trap): play the reaction row first, then the damage. It must stay correct with the choice of sections and with blocks that negate the damage before (block comes first or not: a `doubt` for the check if the book is silent).
- B. Change each caller. Risk of a missed caller, more code.

**3. Order of work.** *Verdancy first (chosen):* damage hook and Claws I/II need no assists, and the Beastmaster's example uses a similar reaction. Then the Beastmaster with the assist mechanism. One plan, two parts, a close task each, as before. The alternative (Beastmaster first) delays the smaller, safer part for the harder one.

## Decisions as the user gave them

- Plan these cards (37-45) in the working mode of the remaining-characters plan; brainstorm first, then write the plan.
- "Go ahead" to my proposal of the order (Verdancy, then Beastmaster) and the shape (the plan ends like the earlier one: all playable, study, documents). The how (the three approaches above) was left to me; those are my calls.

## What is left to the builder

Table R and C contents, the exact names of the new actions and spec lines, hash examples, test decks, the size limit of the assist menu if the real pair is too slow (measure first), the text of the menu lines and the legend, the golden case decks. Whether the study (`study.py`) is run for the new pair at the end: yes, 2 seeds x 25 decks like the earlier report, written as `docs/study/<date>-beastmaster-verdancy.md`.

## Known doubts for the check tasks (found by the reader of this design; provisional calls by Claude)

Each is settled in the check task from the book and the printed cards; only if they stay unclear does one go to the user as a `doubt`, with an entry in the errata file.

1. **On-damage reaction, what the pending damage hits afterwards.** The book (p. 35) says: run the reaction row, then "resolve the damage that activated the reaction". It is silent when the row moves, rotates or heals the damaged card, or when a block negates the damage. Provisional: the damage still hits the same *card* (by card number, as `Deck.paid` does), and its section is chosen after the row, from the card's section at that time; a block that negates the damage comes first, so no damage means no reaction (the reaction is "when a card receives damage"). Shape of the hook in `damage_card` depends on this: write the check row first.
2. **Claws I/II, direction of the count.** The one example counts from "the next card" downward. Provisional: only cards *below* the acting card are counted (the acting card is position 0 and never hit, cards above an inspired card do not exist), as the numeric `claws_deck` already counts. Odd = positions 1, 3, 5, even = 2, 4, 6.
3. **Cost "flip" on an animal card.** Provisional: a flip is the normal flip action (A<->B, C<->D, book p. 14), done to the animal card; "has already assisted this turn" is remembered by *card number*, so a rotated or flipped card still counts as used. The printed animal cards decide which sections carry which assists; read them first.

## Interplay with other plans

- `2026-12-28-pair-analysis.md` (staged, not yet done) runs before this plan. It finds sets by `characters.IMPLEMENTED` and the card side, so after this plan the Beastmaster and the Verdancy join with no code change, provided the five Beastmaster cards are one character.
- Open errata rows E12, E24 and E23 stay as they are; new errata get the next free ids.
