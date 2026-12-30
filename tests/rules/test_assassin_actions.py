"""
Hand-built tests for the rules of the Assassin (cards 46-50), see docs/rules/assassin-check.md: the row ids (R1...)
are in the comments. The expected decks are worked out by hand from the rulebook 2.5 (pp. 37-38) and the printed
cards, not copied from the engine. A deck is written from the top card down, e.g. '46A47B48A'.

The card data of the Assassin is written later in Task 3. Until then these tests use small made-up cards with the
numbers 46-50, put into cards.CARDS with monkeypatch. Their sections follow the printed cards: A and B wounded, C and
D exhausted (R10), unless a test needs another shape.
"""
import pytest

import cards
import deck
import handybrawl as hb
from cardmodel import ANY, EXHAUSTED, HERO, WOUNDED, card, delay, pay_dodge, pay_fire, quicken, rotate, sec
from helpers import outcomes


@pytest.fixture(autouse=True)
def _fresh_status_cache(monkeypatch):
    # get_status keeps the life of (number, face) in a cache; the made-up cards change from test to test
    monkeypatch.setattr(hb, '_card_status', {})


def assassin(monkeypatch, number, A=None, B=None, C=None, D=None):
    """Put a made-up Assassin card into cards.CARDS: A and B wounded, C and D exhausted, no rows by default."""
    sections = {
        'A': A or sec('A', WOUNDED),
        'B': B or sec('B', WOUNDED),
        'C': C or sec('C', EXHAUSTED),
        'D': D or sec('D', EXHAUSTED),
    }
    monkeypatch.setitem(cards.CARDS, number, card(number, 'assassin', HERO, **sections))


def dodger(monkeypatch, number):
    """A card whose face A shows the dodge reaction followed by a rotate (as 46 A, 47 A, 48 A, 50 A printed)."""
    assassin(monkeypatch, number, A=sec('A', WOUNDED, dodge=[rotate()]))


# ---------------------------------------------------------------- the cost, paid with dodge (R1, p. 37)

def test_the_cost_is_paid_by_rotating_cards_that_show_dodge(monkeypatch):
    # R1: 46 A has row 1 "F1: quicken 1 any". 47 A shows dodge, 48 A shows none. The cost 1 can be paid only by 47:
    # it turns to 47 B (the rotate after its dodge arrow). Paying and then not quickening is a result too.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(1, quicken(1, ANY))]))
    dodger(monkeypatch, 47)
    assassin(monkeypatch, 48)
    assert outcomes('46A47A48A') == ['46A47A48A', '46A47B48A', '46A48A47B']


def test_a_card_that_shows_fire_does_not_pay_a_dodge_cost_and_the_other_way_round(monkeypatch):
    # R1: the two resources are different reactions. 47 A shows fire only: the dodge cost of 46 cannot be paid.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(1, quicken(1, ANY))]))
    assassin(monkeypatch, 47, A=sec('A', WOUNDED, fire=[rotate()]))
    assassin(monkeypatch, 48)
    assert outcomes('46A47A48A') == ['46A47A48A']
    # and the other way round: 47 A shows dodge only, so the fire cost of 46 cannot be paid
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_fire(1, quicken(1, ANY))]))
    dodger(monkeypatch, 47)
    assert outcomes('46A47A48A') == ['46A47A48A']


def test_the_top_card_cannot_pay_its_own_dodge_cost(monkeypatch):
    # R1, p. 18 step 2 (the Pyromancer, the Assassin "works exactly the same way"): 46 A shows dodge itself, and is the
    # only card that does: no cost can be paid, the row cannot be played.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(1, quicken(1, ANY))], dodge=[rotate()]))
    assassin(monkeypatch, 47)
    assassin(monkeypatch, 48)
    assert outcomes('46A47A48A') == ['46A47A48A']


def test_cost_two_rotates_exactly_two_of_three_dodging_cards(monkeypatch):
    # R1: three sources 47 A, 48 A, 49 A and the cost 2: three ways to pay (p. 18 step 5). Each card turns by its own
    # dodge row. The row has no action after the cost that changes anything here (delay 1 of cards on place 1..3 is
    # possible, so the decks with the delay skipped show the three ways).
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(2, delay(1, ANY))]))
    for n in (47, 48, 49):
        dodger(monkeypatch, n)
    result = outcomes('46A47A48A49A')
    assert '46A47B48B49A' in result
    assert '46A47B48A49B' in result
    assert '46A47A48B49B' in result
    # never one card only, never all three
    assert '46A47B48A49A' not in result
    assert '46A47B48B49B' not in result


def test_the_rotation_of_a_paying_card_is_marked_as_the_dodge_reaction(monkeypatch):
    # R1: the menu shows 'dodge ⟳ 2' for the card that paid (Event.reaction 'dodge').
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(1, quicken(1, ANY))]))
    dodger(monkeypatch, 47)
    assassin(monkeypatch, 48)
    d = deck.Deck('46A47A48A')
    paid = [r for r in hb.play_card(d) if r.hash_str == '46A47B48A'][0]
    assert [(str(e), e.reaction) for e in paid.actions] == [(' \u27f3 1', 'dodge')]
