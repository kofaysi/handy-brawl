"""Guards for Deck.side, Deck.section, Deck.is_ally and the pending front-card rules."""
import cards
import handybrawl as hb
import simulate
from deck import Deck


def test_side_and_section():
    assert Deck('1A6A').side() == 'hero'
    assert Deck('1A6A').side(1) == 'monster'
    assert Deck('1A6A').section(1).life == 'healthy'
    assert Deck('1A6C').section(1).life == 'exhausted'


def test_is_ally():
    d = Deck('1A6A2A')
    assert d.is_ally(2)
    assert not d.is_ally(1)


def test_front_card_rules_are_pending():
    # rules pending: the characters plan flips this once the user has decided the webs rule
    assert hb._front_card_blocks(Deck('1A27A'), 'webs') is False
    assert hb._front_card_blocks(Deck('1A27A'), 'venom') is False


def test_card_data_is_not_changed_by_a_game():
    before = repr(cards.CARDS)
    simulate.run(2026, 5, 'random', 200, progress=False)
    assert repr(cards.CARDS) == before
