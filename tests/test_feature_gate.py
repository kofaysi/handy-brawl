"""
Guards for the one gate in registry.play_action: a feature (webs, venom) on the card behind a hero top card
stops a group of actions. The tables are in cardmodel.py (FEATURE_STOPS), the gate is registry.is_stopped().
"""
import pytest

import registry
from cardmodel import (ACTION_SPECS, ANY, BOTH, ENEMY, FEATURES, FEATURE_STOPS, POSITION_ACTIONS,
                       ROTATION_ACTIONS, Action, delay, heal, hit, quicken, rotate)
from deck import Deck

HERO_ON_TOP = '1A27A2D'     # hero, monster with webs on 27A, wounded hero
MONSTER_ON_TOP = '27A1A2A'

HIT = hit(3, ENEMY)
MANEUVER = Action('maneuver', 'any', 'ally')
HEAL = heal(ANY)
DELAY = delay(1, ENEMY)
QUICKEN = quicken(1, ENEMY)
TELEPORT = Action('teleport', 'any', BOTH)


def stop(monkeypatch, feature):
    """Pretend that the card behind the top card has this feature."""
    monkeypatch.setattr(registry, 'feature_in_front', lambda deck, name: name == feature)


def test_feature_stop_tables():
    # rulebook 2.5 pp. 23-24 (errata E2): webs = position, venom = side or rotation
    assert ROTATION_ACTIONS == {'hit', 'arrow', 'maneuver', 'heal', 'resurrect', 'fireball', 'ablaze', 'claws'}
    assert POSITION_ACTIONS == {'delay', 'quicken', 'teleport'}
    for name in ROTATION_ACTIONS | POSITION_ACTIONS:
        assert name in ACTION_SPECS
    assert FEATURE_STOPS == {'webs': POSITION_ACTIONS, 'venom': ROTATION_ACTIONS}
    for feature in FEATURE_STOPS:
        assert feature in FEATURES


def test_webs_stops_position_actions_only():
    deck = Deck(HERO_ON_TOP)    # 27A (webs) is behind the hero 1A
    for action in (DELAY, QUICKEN, TELEPORT):
        assert registry.is_stopped(deck, action.name)
        assert registry.play_action(deck, action) == []
    # a rotation action is not stopped, and a rotate never is
    for action in (HIT, MANEUVER, HEAL):
        assert not registry.is_stopped(deck, action.name)
    assert registry.play_action(deck, HIT) != []
    assert registry.play_action(deck, rotate()) != []
    assert not registry.is_stopped(deck, 'rotate')


def test_venom_stops_rotation_actions_only():
    deck = Deck('1A24A2D')      # 24A (venom) is behind the hero 1A
    for action in (HIT, MANEUVER, HEAL):
        assert registry.is_stopped(deck, action.name)
        assert registry.play_action(deck, action) == []
    for action in (DELAY, QUICKEN, TELEPORT):
        assert not registry.is_stopped(deck, action.name)
    assert registry.play_action(deck, DELAY) != []
    assert registry.play_action(deck, rotate()) != []


@pytest.mark.parametrize('feature', ['webs', 'venom'])
def test_a_monster_on_top_is_never_stopped(monkeypatch, feature):
    deck = Deck(MONSTER_ON_TOP)
    actions = (HIT, DELAY, QUICKEN, TELEPORT, HEAL)
    before = [[d.hash_str for d in registry.play_action(deck, a)] for a in actions]
    stop(monkeypatch, feature)
    after = [[d.hash_str for d in registry.play_action(deck, a)] for a in actions]
    assert after == before
    assert not any(registry.is_stopped(deck, a.name) for a in actions)


def test_the_gate_only_looks_at_the_card_behind_the_top_card():
    deck = Deck('1A2A27A')      # the webs card is at the place 2
    for name in ROTATION_ACTIONS | POSITION_ACTIONS:
        assert registry.is_stopped(deck, name) is False


def test_a_deck_with_less_than_two_cards_has_nothing_behind_the_top_card():
    # an inspire of the last card plays a one card tail: there is no card behind the top card
    assert registry.feature_in_front(Deck('1A'), 'webs') is False
    assert registry.feature_in_front(Deck('27A'), 'venom') is False
    assert registry.is_stopped(Deck('1A'), 'hit') is False
