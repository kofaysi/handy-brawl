"""
Hand-built tests for the vampire (cards 15-18). See docs/rules/vampire-check.md: the test name is in the column "Test".

The expected decks are written by hand from the printed v2.5 cards (gamerules/2.5_-_a4.pdf, PDF page 3 = sides A/B of
cards 10-18, PDF page 4 = sides C/D) and from the rulebook 2.5 (the printed page is in each comment), not copied from
the engine. A deck is written from the top card down, e.g. '15A1A2A6A'.
Sections of the vampire: A, B healthy; C, D wounded or exhausted (the life is in each section).
Warrior 1: A healthy, D wounded, C exhausted. Ogre 6: A, B healthy, D wounded.
"""
import cards
import deck
import handybrawl as hb
from cardmodel import (Action, ENEMY, ALLY, INF, HEALTHY, WOUNDED, hit, pull, push, inspire, resurrect, rotate, flip,
                       wounded_count, sec)
from helpers import outcomes


# ---------------------------------------------------------------- the flip (R1)

def test_vampire_flip_turns_the_face_a_to_c_and_b_to_d_and_back():
    # R1, p. 14: "Flip THIS card along the long edge." The user decided: the top half stays the top half,
    # so the printed face A <-> C and B <-> D. The action is played on the card `actor` (here the top card).
    for start, expected in (('15A', '15C'), ('15B', '15D'), ('15C', '15A'), ('15D', '15B')):
        decks = hb.play_action(deck.Deck(start + '1A'), Action('flip', None, 'self'), 0)
        assert [d.hash_str for d in decks] == [expected + '1A'], start


def test_vampire_flip_turns_only_the_card_that_acts():
    # R1: the actor is the card at the index `actor`; the other cards stay as they are.
    decks = hb.play_action(deck.Deck('1A15A2A'), Action('flip', None, 'self'), 1)
    assert [d.hash_str for d in decks] == ['1A15C2A']


def test_vampire_flip_ends_the_row_of_15a_after_two_hits_of_range_1():
    # R1, p. 14 and p. 9. 15A row 1: hit 1 (black), hit 1 (black), flip. Deck 15A 1A 2A 6A: the closest hero
    # in range 1 is the warrior 1A (healthy). The first hit wounds it (1D), the second one exhausts it (1C),
    # then 15A flips to 15C (wounded). The vampire may also do nothing (the start deck).
    assert outcomes('15A1A2A6A') == sorted(['15C1C2A6A', '15A1A2A6A'])


def test_vampire_flip_of_an_inspired_card_turns_the_inspired_card_not_the_inspirer():
    # R1 + p. 15 (inspire: the inspired card acts as if the cards above it did not exist). 16A row 1: inspire
    # (the closest ally), rotate. Deck 16A 15A 1A 2A: the closest ally is 15A (place 1). 15A plays its row 1 from
    # its own place: hit 1, hit 1 on 1A (place 2 of the deck: 1A -> 1D -> 1C), then flip 15A -> 15C. Then the
    # inspirer 16A rotates to 16B. Nothing else changes.
    assert '16B15C1C2A' in outcomes('16A15A1A2A')


def test_vampire_flip_of_17d_follows_the_pull_5_of_its_row():
    # R1 + p. 9 (pull: the furthest ally card in range comes to the place next to the active card).
    # 17D row 1: pull 5 (green = ally), flip. Deck 17D 1A 2A 16A: the only ally is the vampire 16A (place 3);
    # it is pulled to place 1 (17D 16A 1A 2A) and 17D flips to 17B.
    assert '17B16A1A2A' in outcomes('17D1A2A16A')


# ---------------------------------------------------------------- card data (table C: C2, C6, C9, C16)

# The four sections of Task 10.2, written by hand from the printed v2.5 cards (PDF page 3 = sides A/B, PDF page 4 =
# sides C/D, checked at 400 dpi, bottom sections read upside down). 18 D keeps the data of the current file in the
# unchanged parts: its row 1 (the exhaustion condition) is built in Task 10.4 and its feature stays (C13 is Task 10.3).
PRINTED_V25_VAMPIRE = {
    # card 15 B: healthy; row 1: pull 3 ally, pull 3 ally; row 2: hit 3, hit 3, hit 3 (black), flip (C2)
    (15, 'B'): sec('B', HEALTHY, [pull(3, ALLY), pull(3, ALLY)], [hit(3, ENEMY), hit(3, ENEMY), hit(3, ENEMY), flip()]),
    # card 16 B: healthy; row 1: inspire, inspire (two in a row = the same card), rotate (C6)
    (16, 'B'): sec('B', HEALTHY, [inspire(ALLY), inspire(ALLY), rotate()]),
    # card 17 A: healthy; row 1: pull 3 (black), hit 1 (black), push 3 (black), rotate; row 2: pull 5 (green), rotate (C9)
    (17, 'A'): sec('A', HEALTHY, [pull(3, ENEMY), hit(1, ENEMY), push(3, ENEMY), rotate()], [pull(5, ALLY), rotate()]),
    # card 18 D: wounded, heavy, block (no action after it); row 1: the condition (unchanged here), resurrect x3,
    # rotate; row 2: hit inf (black) (C16)
    (18, 'D'): sec('D', WOUNDED, [wounded_count(2, resurrect(ALLY), resurrect(ALLY), resurrect(ALLY), rotate())],
                   [hit(INF, ENEMY)], features=('heavy',), shield=[]),
}


def test_vampire_card_data_of_the_changed_sections_is_the_printed_v25_card():
    # C2, C6, C9, C16: cards.py must hold the printed v2.5 card.
    assert len(PRINTED_V25_VAMPIRE) == 4
    for (number, letter), expected in PRINTED_V25_VAMPIRE.items():
        assert cards.CARDS[number].sections[letter] == expected, f'{number}{letter}'


# ---------------------------------------------------------------- behaviour of the fixed data

def test_vampire_15b_row_2_hits_three_times_and_flips_to_15d():
    # C2 + R1, p. 9 (hit: the closest card in range X, a monster hits only enemies; hit 3 = range 3) and p. 14 (flip).
    # Deck 15B 1A 2A 3A. Row 1 (pull 3 ally, twice) has no ally to pull, so the monster plays row 2.
    # Hit 1: the closest enemy is 1A (place 1): 1A -> 1D. Hit 2: 1D -> 1C. Hit 3: 1C is exhausted, so the closest
    # card that can be hit is 2A (place 2, in range 3): 2A -> 2D. Then flip: 15B -> 15D (B <-> D). The last
    # icon was a plain rotate (15B -> 15A) before the fix. The only other outcome is "do nothing".
    assert outcomes('15B1A2A3A') == sorted(['15D1C2D3A', '15B1A2A3A'])


def test_vampire_17a_row_2_pulls_the_furthest_ally_in_range_5_and_rotates():
    # C9, p. 9 (pull: "Move the furthest card in range X behind the active one"). Deck 17A 16A 15C 18C: only monsters,
    # so row 1 (pull 3 enemy, hit 1, push 3) has no target (the rotate alone is no change). Row 2: pull 5 ally: the
    # furthest ally in range 5 is 18C (place 3): it goes behind the active card: 17A 18C 16A 15C. Then
    # 17A rotates to 17B. With the old data (hit 5 enemy) nothing could change.
    assert outcomes('17A16A15C18C') == sorted(['17B18C16A15C', '17A16A15C18C'])


def test_vampire_16b_two_inspires_in_a_row_activate_the_same_ally_twice():
    # C6, p. 15: "In case an action row has two or more consecutive inspire actions, they will target the same card."
    # Deck 16B 15C 1A 2A: the closest ally is 15C (wounded vampire). It acts as the top card, by the monster rules
    # (first row that changes something):
    #  1st activation, 15C row 1: hit 1, hit 1 on the closest enemy 1A (1A -> 1D -> 1C), then rotate: 15C -> 15D.
    #  2nd activation, the same card, now 15D (exhausted), row 1: push 3 (black): the closest enemy in range 3
    #  is 1C (place 1 from 15D): it goes to the bottom: 15D 2A 1C.
    # Then 16B rotates to 16A. One inspire (the old data) would end as 16A 15D 1C 2A.
    assert outcomes('16B15C1A2A') == sorted(['16A15D2A1C', '16B15C1A2A'])
