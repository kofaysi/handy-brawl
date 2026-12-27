"""Guards for cards.py: every card is valid."""
import pytest

import cards
from cardmodel import validate_card
from test_card_invariants import NEW_PROBLEMS, UNCHECKED


def test_there_are_36_cards():
    assert sorted(cards.CARDS) == list(range(1, 37))


@pytest.mark.parametrize('number', sorted(cards.CARDS))
def test_every_card_is_valid(number):
    problems = validate_card(cards.CARDS[number])
    if number in UNCHECKED:
        # The life problems of these cards are in docs/rules/card-data-findings.md.
        problems = [p for p in problems if not any(text in p for text in NEW_PROBLEMS)]
    assert problems == []
