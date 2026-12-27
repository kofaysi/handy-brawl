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
    assert ROTATION_ACTIONS == {'hit', 'arrow', 'maneuver', 'heal', 'resurrect', 'fireball', 'ablaze'}
    assert POSITION_ACTIONS == {'delay', 'quicken', 'teleport'}
    for name in ROTATION_ACTIONS | POSITION_ACTIONS:
        assert name in ACTION_SPECS
    assert FEATURE_STOPS == {'webs': ROTATION_ACTIONS, 'venom': POSITION_ACTIONS}
    for feature in FEATURE_STOPS:
        assert feature in FEATURES


def test_a_stopped_hero_action_gives_no_decks(monkeypatch):
    deck = Deck(HERO_ON_TOP)
    free = {name: registry.play_action(deck, action)
            for name, action in (('hit', HIT), ('heal', HEAL), ('delay', DELAY))}
    assert all(free.values())  # without webs all three have a result
    stop(monkeypatch, 'webs')
    for action in (HIT, MANEUVER, HEAL):
        assert registry.is_stopped(deck, action.name)
        assert registry.play_action(deck, action) == []
    # webs does not stop a position action, and a rotate is never stopped
    assert not registry.is_stopped(deck, 'delay')
    assert [d.hash_str for d in registry.play_action(deck, DELAY)] == [d.hash_str for d in free['delay']]
    assert registry.play_action(deck, rotate()) != []
    assert not registry.is_stopped(deck, 'rotate')


def test_venom_stops_position_actions_only(monkeypatch):
    deck = Deck(HERO_ON_TOP)
    free_hit = registry.play_action(deck, HIT)
    assert registry.play_action(deck, DELAY)
    stop(monkeypatch, 'venom')
    for action in (DELAY, QUICKEN, TELEPORT):
        assert registry.is_stopped(deck, action.name)
        assert registry.play_action(deck, action) == []
    assert not registry.is_stopped(deck, 'hit')
    assert [d.hash_str for d in registry.play_action(deck, HIT)] == [d.hash_str for d in free_hit]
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


def test_the_gate_is_inert_today():
    # rules pending: today's behaviour is kept. The old code compared the set of features with a string,
    # so no card ever stopped an action. The characters plan decides the rule (then: `feature in features`).
    deck = Deck('1A27A2A')
    assert deck.section(1).features == frozenset({'webs'})
    assert registry.feature_in_front(deck, 'webs') is False
    assert registry.feature_in_front(deck, 'venom') is False
    for name in ROTATION_ACTIONS | POSITION_ACTIONS:
        assert registry.is_stopped(deck, name) is False


def test_a_deck_with_less_than_two_cards_has_nothing_behind_the_top_card():
    # an inspire of the last card plays a one card tail: there is no card behind the top card
    assert registry.feature_in_front(Deck('1A'), 'webs') is False
    assert registry.feature_in_front(Deck('27A'), 'venom') is False
    assert registry.is_stopped(Deck('1A'), 'hit') is False
