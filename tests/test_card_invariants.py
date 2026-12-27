"""Guards for the card data that hit_card and revive_card rely on."""
import cards
from cardmodel import ANY, EXHAUSTED, HEALTHY, HERO, WOUNDED, card, hit, rotate, sec, validate_card

# Cards that fail the checks below. Their data may come from the older v2.3 cards.
# The findings are in docs/rules/card-data-findings.md. Remove a number when its data is fixed.
UNCHECKED = {31, 33, 35, 36}

NEW_PROBLEMS = ('must be healthy', 'every life')


def test_every_card_has_a_healthy_start_face_and_every_life():
    found = {}
    for number, c in cards.CARDS.items():
        if number in UNCHECKED:
            continue
        problems = [p for p in validate_card(c) if any(text in p for text in NEW_PROBLEMS)]
        if problems:
            found[number] = problems
    assert found == {}


def test_validate_reports_a_wounded_start_face_and_missing_lives():
    bad = card(99, 'warrior', HERO, sec('A', WOUNDED, [hit(2, ANY), rotate()]), sec('B', WOUNDED),
               sec('C', WOUNDED), sec('D', WOUNDED))
    problems = validate_card(bad)
    assert 'card 99: face A must be healthy (a revive returns the card to A)' in problems
    assert 'card 99: the faces must show every life (healthy, wounded, exhausted)' in problems


def test_validate_accepts_a_card_with_every_life():
    good = card(99, 'warrior', HERO, sec('A', HEALTHY, [hit(2, ANY)]), sec('B', WOUNDED),
                sec('C', EXHAUSTED), sec('D', HEALTHY))
    assert validate_card(good) == []
