"""Guards for cards.py: every card is valid."""
import pytest

import cards
from cardmodel import validate_card
from test_card_invariants import NEW_PROBLEMS, UNCHECKED


def test_the_card_numbers_are_1_to_36_and_42_to_45():
    # 37-41 (the Beastmaster) are not written yet
    assert sorted(cards.CARDS) == list(range(1, 37)) + [42, 43, 44, 45]


@pytest.mark.parametrize('number', sorted(cards.CARDS))
def test_every_card_is_valid(number):
    problems = validate_card(cards.CARDS[number])
    if number in UNCHECKED:
        # The life problems of these cards are in docs/rules/card-data-findings.md.
        problems = [p for p in problems if not any(text in p for text in NEW_PROBLEMS)]
    assert problems == []


def test_a_section_may_have_a_side_of_its_own_and_an_unknown_side_is_found():
    from cardmodel import HERO, MONSTER, card, hit, sec
    plain = card(99, 'made-up', HERO,
                 sec('A', 'healthy', [hit(1, 'enemy')]), sec('B', 'exhausted', [hit(1, 'enemy')]),
                 sec('C', 'wounded', [hit(1, 'enemy')], side=MONSTER), sec('D', 'wounded', [hit(1, 'enemy')]))
    assert plain.sections['C'].side == MONSTER and plain.sections['A'].side is None
    assert plain.sections['C'].props == {}  # the side is not a property
    assert validate_card(plain) == []
    bad = card(99, 'made-up', HERO,
               sec('A', 'healthy', [hit(1, 'enemy')]), sec('B', 'exhausted', [hit(1, 'enemy')]),
               sec('C', 'wounded', [hit(1, 'enemy')], side='ghost'), sec('D', 'wounded', [hit(1, 'enemy')]))
    assert any("unknown side 'ghost'" in problem for problem in validate_card(bad))
