"""Guards for cards.py: every card is valid."""
import pytest

import cards
from cardmodel import validate_card


def test_there_are_36_cards():
    assert sorted(cards.CARDS) == list(range(1, 37))


@pytest.mark.parametrize('number', sorted(cards.CARDS))
def test_every_card_is_valid(number):
    assert validate_card(cards.CARDS[number]) == []
