"""
Hand-built tests for the vampire (cards 15-18). See docs/rules/vampire-check.md: the test name is in the column "Test".

The expected decks are written by hand from the printed v2.5 cards (gamerules/2.5_-_a4.pdf, PDF page 3 = sides A/B of
cards 10-18, PDF page 4 = sides C/D) and from the rulebook 2.5 (the printed page is in each comment), not copied from
the engine. A deck is written from the top card down, e.g. '15A1A2A6A'.
Sections of the vampire: A, B healthy; C, D wounded or exhausted (the life is in each section).
Warrior 1: A healthy, D wounded, C exhausted. Ogre 6: A, B healthy, D wounded.
"""
import deck
import handybrawl as hb
from cardmodel import Action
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
