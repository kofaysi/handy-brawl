"""
Hand-built tests for the rules of the Circus Troupe (cards 60-63), see docs/rules/circus-troupe-check.md: the row ids
(R1...) are in the comments. The expected decks are worked out by hand from the rulebook 2.5 (p. 43), the help card and
the printed cards, not copied from the engine. A deck is written from the top card down, e.g. '60A61A56A'.

The card data of the Circus Troupe is written later (Task 5, group 3). Until then these tests use small made-up cards,
put into cards.CARDS with monkeypatch: a Circus Troupe card (`circus`) is a monster with a suit in every section; the
hero is a made-up Piper card (helpers.piper: A healthy, hit -> D wounded).
"""
import pytest

import cards
import handybrawl as hb
from cardmodel import (ALLY, ENEMY, EXHAUSTED, HEALTHY, MONSTER, WOUNDED, card, death, hit, hypnosis, inspire, rotate,
                       sec, stunt, validate_card)
from helpers import monster, outcomes, piper

HEARTS, DIAMONDS, CLUBS, SPADES = 'hearts', 'diamonds', 'clubs', 'spades'


@pytest.fixture(autouse=True)
def _fresh_status_cache(monkeypatch):
    # get_status keeps the life of (number, face) in a cache; the made-up cards change from test to test
    monkeypatch.setattr(hb, '_card_status', {})


def circus(monkeypatch, number, suit, A=(), B=(), C=(), D=()):
    """A made-up Circus Troupe card: A and B healthy, C wounded, D exhausted, the suit on every section; each of A-D is
    the list of the rows of that section."""
    lives = {'A': HEALTHY, 'B': HEALTHY, 'C': WOUNDED, 'D': EXHAUSTED}
    sections = {face: sec(face, lives[face], *rows, symbol=suit) for face, rows in
                (('A', A), ('B', B), ('C', C), ('D', D))}
    monkeypatch.setitem(cards.CARDS, number, card(number, 'circus-troupe', MONSTER, **sections))


# ---------------------------------------------------------------- Stunt with a Partner (R2, R3, p. 43)

def test_the_row_of_the_suit_of_the_next_closest_circus_card_is_played(monkeypatch):
    # R2: 60 (hearts) A has the rows "diamonds -> hit inf" and "clubs -> rotate". The next closest Circus Troupe card
    # decides which row is activated: 61 shows diamonds: the hit hits the hero 56 (healthy A -> wounded D). 62 shows
    # clubs: the rotate turns 60 to B.
    piper(monkeypatch, 56)
    circus(monkeypatch, 60, HEARTS, A=[[stunt(DIAMONDS, hit('inf', ENEMY))], [stunt(CLUBS, rotate())]])
    circus(monkeypatch, 61, DIAMONDS)
    circus(monkeypatch, 62, CLUBS)
    assert outcomes('60A61A56A') == ['60A61A56A', '60A61A56D']
    assert outcomes('60A62A56A') == ['60A62A56A', '60B62A56A']


def test_the_next_closest_card_is_a_circus_card_behind_the_active_card(monkeypatch):
    # R2: a hero (56) and a monster of another set (70) between the cards do not count; the first Circus Troupe card
    # behind 60 is 62 (clubs), not 61 (diamonds, further away): the row "clubs -> rotate"
    piper(monkeypatch, 56)
    monster(monkeypatch, 70)
    circus(monkeypatch, 60, HEARTS, A=[[stunt(DIAMONDS, hit('inf', ENEMY))], [stunt(CLUBS, rotate())]])
    circus(monkeypatch, 61, DIAMONDS)
    circus(monkeypatch, 62, CLUBS)
    assert outcomes('60A56A70A62A61A') == ['60A56A70A62A61A', '60B56A70A62A61A']


def test_without_a_circus_card_behind_no_row_is_activated(monkeypatch):
    # R2: "If there's no Circus Troupe card in front of the currently active one, no row is activated": 60 is the last
    # Circus card; the hero 56 stays as it is (the rows "diamonds -> hit inf" and "clubs -> rotate" are not played)
    piper(monkeypatch, 56)
    circus(monkeypatch, 60, HEARTS, A=[[stunt(DIAMONDS, hit('inf', ENEMY))], [stunt(CLUBS, rotate())]])
    assert outcomes('60A56A') == ['60A56A']


def test_the_partner_counts_in_any_section_and_any_life(monkeypatch):
    # R2: the suit is on every section: 61 exhausted (D) still shows diamonds
    piper(monkeypatch, 56)
    circus(monkeypatch, 60, HEARTS, A=[[stunt(DIAMONDS, hit('inf', ENEMY))]])
    circus(monkeypatch, 61, DIAMONDS)
    assert outcomes('60A61D56A') == ['60A61D56A', '60A61D56D']


def test_a_matching_row_that_changes_nothing_is_not_replaced_by_another_row(monkeypatch):
    # R3: one row matches. 60 A has "diamonds -> hit inf" and "clubs -> rotate"; with no hero there is no target, so
    # the card does nothing: the rotate of the clubs row is not played because 61 shows diamonds
    circus(monkeypatch, 60, HEARTS, A=[[stunt(DIAMONDS, hit('inf', ENEMY))], [stunt(CLUBS, rotate())]])
    circus(monkeypatch, 61, DIAMONDS)
    assert outcomes('60A61A') == ['60A61A']


def test_all_the_actions_of_the_matching_row_are_played_with_the_mandatory_rotate(monkeypatch):
    # R4, R7: the A row "diamonds -> hit inf, rotate": the hero is hit and the card turns A -> B (the rotate is played
    # with the row)
    piper(monkeypatch, 56)
    circus(monkeypatch, 60, HEARTS, A=[[stunt(DIAMONDS, hit('inf', ENEMY), rotate())]])
    circus(monkeypatch, 61, DIAMONDS)
    assert outcomes('60A61A56A') == ['60A61A56A', '60B61A56D']


def test_death_on_the_matching_row_ends_the_game(monkeypatch):
    # R6: 60 B "diamonds -> death": the game is lost at once (the dead deck has the mark '!')
    piper(monkeypatch, 56)
    circus(monkeypatch, 60, HEARTS, B=[[stunt(DIAMONDS, death())]])
    circus(monkeypatch, 61, DIAMONDS)
    assert outcomes('60B61A56A') == ['60B61A56A', '60B61A56A!']


def test_an_inspire_row_activates_the_partner_which_chooses_by_its_own_next_closest_card(monkeypatch):
    # R8: 62 (clubs) B has "spades -> inspire (the closest ally)". 63 (spades) is next to it: it is inspired and plays
    # its own row, chosen by ITS next closest Circus card, counted from its own place (the cards above it do not
    # exist): 61 shows diamonds: "diamonds -> hit inf" hits the hero 56 (A -> D)
    piper(monkeypatch, 56)
    circus(monkeypatch, 62, CLUBS, B=[[stunt(SPADES, inspire(ALLY))]])
    circus(monkeypatch, 63, SPADES, A=[[stunt(DIAMONDS, hit('inf', ENEMY))], [stunt(CLUBS, rotate())]])
    circus(monkeypatch, 61, DIAMONDS)
    assert outcomes('62B63A61A56A') == ['62B63A61A56A', '62B63A61A56D']


# ---------------------------------------------------------------- the data (R1)

def test_the_suit_of_a_card_and_of_a_condition_are_checked_by_validate_card(monkeypatch):
    # R1: the suit is a property of every section; the condition has a suit as its amount
    circus(monkeypatch, 60, HEARTS, A=[[stunt(DIAMONDS, hit('inf', ENEMY))]])
    assert validate_card(cards.CARDS[60]) == []
    bad_suit = card(60, 'circus-troupe', MONSTER, A=sec('A', HEALTHY, [stunt('stars', rotate())], symbol=HEARTS),
                    B=sec('B', HEALTHY, symbol=HEARTS), C=sec('C', WOUNDED, symbol=HEARTS),
                    D=sec('D', EXHAUSTED, symbol=HEARTS))
    assert any('stars' in problem for problem in validate_card(bad_suit))
    unknown_symbol = card(60, 'circus-troupe', MONSTER, A=sec('A', HEALTHY, symbol='stars'),
                          B=sec('B', HEALTHY), C=sec('C', WOUNDED), D=sec('D', EXHAUSTED))
    assert any('symbol' in problem for problem in validate_card(unknown_symbol))


def test_a_hypnotized_circus_card_plays_no_row(monkeypatch):
    # R10: every row of the Circus Troupe is conditional, so a card hypnotized by the Piper (p. 41) plays none: 60 D is
    # exhausted and has the row "diamonds -> hit inf" with 61 (diamonds) behind it. As the top card it hits the hero 56;
    # hypnotized by 55 it does nothing
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [hypnosis()]))
    piper(monkeypatch, 56)
    circus(monkeypatch, 60, HEARTS, D=[[stunt(DIAMONDS, hit('inf', ENEMY))]])
    circus(monkeypatch, 61, DIAMONDS)
    assert outcomes('60D61A56A') == ['60D61A56A', '60D61A56D']
    assert outcomes('55A60D61A56A') == ['55A60D61A56A']
