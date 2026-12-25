# Mock-up: show the actions of the card that is played (Task 8, gate G2)

Status: APPROVED by the user on 2026-12-25 (variant A); see the Decision line at the end. Nothing is changed in the code.
All card data below is copied from `cards.py` (cards 1-9). Colours are stripped from the
transcripts. Rule of the game: a player chooses ONE row of the active section; a row is played
from left to right; `rotate` turns the card A<->B or C<->D and is mandatory.

## 1. Today: a real turn

Made with: `printf 'y\n1A7A9A2A4A6A8A3A5A\n3\n' | PYTHONIOENCODING=utf-8 .venv/Scripts/python play_a_game.py`
(the top card is on the RIGHT: 1A is played in turn 1, 7A in turn 2; menu lines 4-13 are cut).

```
       5A◼  3A◼  8A◼  6A◼  4A◼  2A◼  9A◼  7A◼  1A◼
{'hero': 5.0, 'monster': 4.0}
  0 :  5A◼  3A◼  8A◼  6A◼  4A◼  2A◼  9A◼  7A◼  1A◼  (None)
  1 :  5A◼  3A◼  8A◼  6A◼  4A◼  2A◼  9A◼  7D⬓  1A◼  ( ✱ 1)
  2 :  5A◼  3A◼  8A◼  6A◼  4A◼  2A◼  9D⬓  7A◼  1A◼  ( ✱ 2)
  3 :  5A◼  3A◼  8A◼  2A◼  6A◼  4A◼  9A◼  7A◼  1B◼  (5<-3   ) ( ⟳ 0)
  ...
 14 :  5A◼  3A◼  8A◼  6A◼  9A◼  4A◼  2A◼  7A◼  1B◼  (4<-2   ) ( ⟳ 0)
Choose deck variant to play: 3
The new deck to play is:
       1B◼  5A◼  3A◼  8A◼  2A◼  6A◼  4A◼  9A◼  7A◼
{'hero': 5.0, 'monster': 4.0}
  1 :  1B◼  5A◼  3A◼  8A◼  2A◼  6A◼  4B◼  9A◼  7B◼  ( ⟳ 2) ( ⟳ 0)
  2 :  1B◼  5A◼  3A◼  8A◼  2A◼  6A◼  4C⬓  9A◼  7B◼  ( ✱ 2) ( ⟳ 0)
```

Problem: the player must know the card (1A, 7A) by heart. Why is there `✱ 1`? Why `⟳ 2` and
`⟳ 0` together? (`⟳ 2` is the block of 4A, the hit target; `⟳ 0` is 7A that rotates.)

## 2. Variant A (proposal): the actions of the played card, before the menu

The played card is `menu.played.cards[0]`. One line per row. The menu stays as it is.

```
Playing 1A (warrior, healthy):               <- turn 1, the first card above
  row 1:  ✱ hit 2 any
  row 2:  <- delay 2 any    ⟳ rotate
Menu:
  0 :  ...  (None)
  1 :  ...  ( ✱ 1)
```
```
Playing 7A (ogre, healthy, heavy):           <- turn 2, the real turn above
  row 1:  ✱ hit 4 enemy    ⟳ rotate
Menu:
  1 :  ...  (block ⟳ 2) ( ⟳ 0)               <- "block" says: 4A protects itself
  2 :  ...  ( ✱ 2) ( ⟳ 0)
```
```
Playing 1B (warrior, healthy, block ⟳):      <- a hero card with a block (shield)
  row 1:  <- delay 1 any    ✱ hit 2 any
  row 2:  <- delay 2 any
```
```
Playing 1D (warrior, wounded):               <- several actions in one row
  row 1:  <- delay 3 any    ✱ hit 2 any    ✱ hit 2 any    ⟳ rotate
  row 2:  -> quicken 2 any
```
A rotate-only row: NO card 1-9 has one (rotate is always the last action of a row, or
the block reaction). A rotate-only row would be one line: `row 2:  ⟳ rotate`.
(The `3D` example in the plan is not real: 3D is `hit 4 any` / `delay 1 any`.)

## 3. Variant B (alternative): the same plus all four sections

`>` marks the active section. `rotate: A->B` says what the rotation brings. Longer (9-12 lines).

```
Playing 7A (ogre, healthy, heavy)            rotate: A->B
 >A healthy heavy
     row 1:  ✱ hit 4 enemy    ⟳ rotate
  B healthy block ⟳
     row 1:  + heal ally (any distance)    ⟳ rotate
     row 2:  ✱ hit 7 enemy    ⟳ rotate
  C exhausted
     row 1:  ✱ hit 5 enemy    << pull 4 ally
  D wounded
     row 1:  >> push 3 enemy    ✱ hit 5 enemy
```
```
Playing 1B (warrior, healthy, block ⟳)       rotate: B->A
  A healthy
     row 1:  ✱ hit 2 any
     row 2:  <- delay 2 any    ⟳ rotate
 >B healthy block ⟳
     row 1:  <- delay 1 any    ✱ hit 2 any
     row 2:  <- delay 2 any
  C exhausted
     row 1:  ✱ hit 2 any
     row 2:  <- delay 2 any
  D wounded
     row 1:  <- delay 3 any    ✱ hit 2 any    ✱ hit 2 any    ⟳ rotate
     row 2:  -> quicken 2 any
```
(`1D` as in A, but with `>` on D and `rotate: D->C`; C of card 1 has `hit 2 any` / `delay 2 any`.)

## 4. Words and symbols

Format of a line: `symbol word range target`. Target is a word (any = white, enemy = black,
ally = brown on the real card). Range `inf` = the whole deck, `any` = any distance.

| action  | word    | symbol | non-UTF-8 pipe (`?`)? | plain fallback line   |
|---------|---------|--------|-----------------------|-----------------------|
| hit     | hit     | `✱`    | yes, becomes `?`      | `hit 4 enemy`         |
| delay   | delay   | `<-`   | no (ASCII)            | `delay 2 any`         |
| quicken | quicken | `->`   | no (ASCII)            | `quicken 2 any`       |
| heal    | heal    | `+`    | no (ASCII)            | `heal ally (any distance)` |
| push    | push    | `>>`   | no (ASCII)            | `push 3 enemy`        |
| pull    | pull    | `<<`   | no (ASCII)            | `pull 4 ally`         |
| rotate  | rotate  | `⟳`    | yes, becomes `?`      | `rotate`              |
| (range) | inf     | `∞`    | yes, becomes `?`      | `inf`                 |

| feature          | proposed                                                             |
|------------------|----------------------------------------------------------------------|
| heavy            | the word `heavy` in the header line (ASCII, no symbol needed)        |
| block (shield)   | `block ⟳` in the header; fallback `block rotate`; `6D`: `block (none)` |
| block reaction   | in the menu: `(block ⟳ 2)` instead of `( ⟳ 2)`; fallback `(block rot 2)` |
| wounded/exhausted| the WORD in the header (`healthy`, `wounded`, `exhausted`); `◼ ⬓ ◻` stay in the deck line |

Notes: `✱ ⟳ ∞ ◼ ⬓ ◻ ⛨` are not in cp1250/cp1252/cp437, so with `errors='replace'` they all become
`?`. Today the deck line then shows `5A?  9A?` and the life status is lost, so the WORDS in the
header are the safe way. `+` is also the symbol of `revive` in the start text (not used by cards 1-9).

## 5. Questions for the user

(a) Variant A or B? Recommended: A (short, 3-6 lines); B only as an option for a later
    "card" command, because 12 more lines every turn is too much.
(b) Words (`hit`) or symbols (`✱`)? Recommended: BOTH, symbol first and the word after it, as in the
    mock-up (`✱ hit 4 enemy`). The word keeps a `?` pipe readable; the symbol keeps the start text
    (`card_action_symbols`) consistent. The ASCII symbols (`<-`, `->`, `+`, `>>`, `<<`) need no fallback.
(c) How to show heavy, block and wounded/exhausted? Recommended: words in the header line
    (`ogre, wounded, heavy, block ⟳`), the block reaction in the menu as `(block ⟳ 2)`, nothing else.

Decision of the user: Variant A (user, 2026-12-25). Words AND symbols together, symbol first (`✱ hit 4 enemy`), ASCII symbols `<-` delay, `->` quicken, `+` heal, `>>` push, `<<` pull (proposal accepted as default). Heavy, block and life state as WORDS in the header line; the block reaction in the menu as `(block ⟳ 2)`.
