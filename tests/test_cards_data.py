"""Guards for cards.py: every card is valid, and the typed data says what the old dict said."""
import json
import os

import pytest

import cards
from cardmodel import validate_card

HERE = os.path.dirname(os.path.abspath(__file__))

# Deliberate corrections of the card data: {(card number, face): reason}. Starts empty.
INTENDED_DATA_FIXES = {
    (30, 'B'): "typo 'eny' on heal, decided 2026-12-26: a hero heal is 'any' (rulebook 2.5, Heal)",
}


def jsonable(obj):
    """Dicts get string keys, sets become sorted lists, tuples become lists."""
    if isinstance(obj, dict):
        return {str(k): jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (set, frozenset)):
        return sorted(jsonable(x) for x in obj)
    if isinstance(obj, (tuple, list)):
        return [jsonable(x) for x in obj]
    return obj


def test_there_are_36_cards():
    assert sorted(cards.CARDS) == list(range(1, 37))


@pytest.mark.parametrize('number', sorted(cards.CARDS))
def test_every_card_is_valid(number):
    assert validate_card(cards.CARDS[number]) == []


def test_conversion_equals_the_v1_fixture():
    with open(os.path.join(HERE, 'fixtures', 'cards-v1.json'), encoding='utf-8') as f:
        old = json.load(f)
    new = jsonable(cards.cards)
    assert sorted(new) == sorted(old)
    for number in old:
        for face in ('header', 'A', 'B', 'C', 'D'):
            if (int(number), face) in INTENDED_DATA_FIXES:
                continue
            assert new[number][face] == old[number][face], (number, face)
