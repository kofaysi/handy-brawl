"""Guards for cardmodel.py: what a card is made of, and the validation of card data."""
import subprocess
import sys

import cardmodel
from cardmodel import (ACTION_SPECS, ANY, ENEMY, HEALTHY, REACTIONS, Action, hit, pay_fire, rotate, sec,
                       validate_card, card, HERO, WOUNDED, EXHAUSTED)


def a_good_card():
    face = sec('A', HEALTHY, [hit(2, ANY), rotate()])
    return card(99, 'warrior', HERO, face, sec('B', WOUNDED), sec('C', EXHAUSTED), sec('D', HEALTHY))


def card_with(action):
    return card(99, 'warrior', HERO, sec('A', HEALTHY, [action]), sec('B', WOUNDED), sec('C', EXHAUSTED),
                sec('D', HEALTHY))


def test_validate_accepts_a_good_card():
    assert validate_card(a_good_card()) == []


def test_validate_names_a_misspelled_target():
    problems = validate_card(card_with(Action('heal', 'any', 'eny')))
    assert any("'eny'" in p for p in problems)


def test_validate_rejects_nested_actions_on_a_plain_action():
    problems = validate_card(card_with(Action('hit', 2, ANY, then=(rotate(),))))
    assert any('hit' in p and 'nested' in p for p in problems)


def test_validate_rejects_an_unknown_reaction_name():
    bad = sec('A', HEALTHY, [hit(2, ENEMY)])
    bad.reactions['counter'] = (rotate(),)
    problems = validate_card(card(99, 'warrior', HERO, bad, sec('B', HEALTHY), sec('C', HEALTHY), sec('D', HEALTHY)))
    assert any("'counter'" in p for p in problems)
    assert 'counter' not in REACTIONS


def test_validate_checks_nested_actions():
    problems = validate_card(card_with(pay_fire(2, Action('nope', 1, ANY))))
    assert any("'nope'" in p for p in problems)


def test_every_action_spec_has_a_constructor():
    special = {'exhausted': 'exhausted_count', 'rage': 'rage_count', 'symbol': 'stunt'}
    for name in ACTION_SPECS:
        assert hasattr(cardmodel, special.get(name, name.replace(' ', '_'))), name


def test_cards_import_is_standalone():
    code = "import cards, sys; assert 'handybrawl' not in sys.modules and 'colorama' not in sys.modules"
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
