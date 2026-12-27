"""The extension points of docs/extending-the-engine.md really work: each test extends the engine in one place."""
import cardmodel
import handybrawl as hb
import registry
from cardmodel import (ACTION_SPECS, ANY, EXHAUSTED, HEALTHY, HERO, WOUNDED, Action, ActionSpec, card, hit, pay_fire,
                       rotate, sec, validate_card)
from deck import Deck


def card_of(face_a):
    return card(99, 'warrior', HERO, face_a, sec('B', WOUNDED), sec('C', EXHAUSTED), sec('D', HEALTHY))


def test_a_new_action_needs_a_spec_and_a_handler(monkeypatch):
    shout = Action('shout', 1, ANY)
    problems = validate_card(card_of(sec('A', HEALTHY, [shout])))
    assert any("'shout'" in p for p in problems)

    monkeypatch.setitem(ACTION_SPECS, 'shout', ActionSpec('shout', frozenset({'int'}), frozenset({ANY}), False))
    assert validate_card(card_of(sec('A', HEALTHY, [shout]))) == []

    deck = Deck('1A6A')
    answer = [Deck('1B6A')]
    monkeypatch.setitem(registry.HANDLERS, 'shout', lambda d, a, actor: answer)
    assert hb.play_action(deck, shout) is answer


def test_a_new_reaction_name_is_one_line(monkeypatch):
    before = validate_card(card_of(sec('A', HEALTHY, counter=[rotate()])))
    assert before, 'an unknown reaction must not validate'
    monkeypatch.setattr(cardmodel, 'REACTIONS', cardmodel.REACTIONS + ('counter',))
    assert validate_card(card_of(sec('A', HEALTHY, counter=[rotate()]))) == []


def test_a_new_section_property_is_one_line(monkeypatch):
    assert validate_card(card_of(sec('A', HEALTHY, mana=2)))
    monkeypatch.setattr(cardmodel, 'PROPS', cardmodel.PROPS + ('mana',))
    assert validate_card(card_of(sec('A', HEALTHY, mana=2))) == []


def test_a_new_feature_name_is_one_line(monkeypatch):
    assert validate_card(card_of(sec('A', HEALTHY, features=('flying',))))
    monkeypatch.setattr(cardmodel, 'FEATURES', cardmodel.FEATURES + ('flying',))
    assert validate_card(card_of(sec('A', HEALTHY, features=('flying',)))) == []


def test_a_condition_is_data():
    action = pay_fire(2, hit(3, ANY), rotate())
    assert validate_card(card_of(sec('A', HEALTHY, [action]))) == []
    assert len(action.then) == 2
