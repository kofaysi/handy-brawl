"""
Hand-built tests for the modifier reactions of the Pied Piper (cards 55-58), see docs/rules/pied-piper-check.md R9-R11
(rulebook 2.5, p. 42). The expected decks are worked out by hand from the book and the user's rulings of 2026-12-31
(R9: a modifier without a rotate is used once per card per action; R10: the top card may use its own modifier), not
copied from the engine. A deck is written from the top card down, e.g. '55A60A56A'.

The cards are small made-up ones (helpers.piper, helpers.monster) with the numbers 55-62. A modifier is written
`modifier=[rotate()], mod=1` (a reaction that rotates the card after it) or `modifier=[], mod=1` (a bare modifier, the
exhausted section C of the printed cards); the hero rows are the ones the test needs.
"""
import pytest

import deck
import handybrawl as hb
from cardmodel import (ENEMY, INF, Action, delay, hit, hypnosis, rotate, sec, validate_card)
from cardmodel import EXHAUSTED, HEALTHY
from helpers import monster, outcomes, piper


@pytest.fixture(autouse=True)
def _fresh_status_cache(monkeypatch):
    # get_status keeps the life of (number, face) in a cache; the made-up cards change from test to test
    monkeypatch.setattr(hb, '_card_status', {})


def plus(n, rotating=True):
    """The section of a hero card whose reaction is a modifier of n (rotate after it, or a bare modifier)."""
    return {'modifier': [rotate()] if rotating else [], 'mod': n}


def modifier_card(monkeypatch, number, a=1, b=None):
    """A Piper card: A shows the modifier `a` (with a rotate), B the modifier `b` (None: no modifier)."""
    piper(monkeypatch, number, A=sec('A', HEALTHY, **plus(a)),
          B=sec('B', HEALTHY, **plus(b)) if b is not None else None)


# ---------------------------------------------------------------- what a modifier does (p. 42)

def test_a_modifier_raises_the_range_of_a_hit_and_rotates_its_card(monkeypatch):
    # p. 42: "+1" raises the range of "Hit X". 55 A has the row "hit 0 enemy" (range 0 reaches nothing). 56 A shows +1
    # followed by a rotate: with it the hit has range 1 and reaches 60 (healthy A -> wounded B), and 56 turns to B.
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [hit(0, ENEMY)]))
    monster(monkeypatch, 60)
    modifier_card(monkeypatch, 56)
    assert outcomes('55A60A56A') == ['55A60A56A', '55A60B56B']


def test_a_modifier_lowers_a_range_and_not_below_zero(monkeypatch):
    # p. 42: "If you modify a value to a negative number, it defaults to zero." 60 A is a monster with the row
    # "hit 1 enemy": it hits 56 (healthy A -> wounded D). 56 A shows -2: the range 1 - 2 = 0 reaches nothing, and 56
    # turns to B. The player may also not modify: 56D, or 56A when "do nothing" is chosen.
    monster(monkeypatch, 60, A=sec('A', HEALTHY, [hit(1, ENEMY)]))
    modifier_card(monkeypatch, 56, a=-2)
    assert outcomes('60A56A') == ['60A56A', '60A56B', '60A56D']


def test_an_infinite_range_is_not_changed(monkeypatch):
    # p. 42: "Modifying an infinity is allowed but doesn't actually change the value." 60 A: "hit inf enemy". With -2 on
    # 56 A the hit still reaches 56, which has turned to B (healthy): wounded D, the same deck as without a modifier
    monster(monkeypatch, 60, A=sec('A', HEALTHY, [hit(INF, ENEMY)]))
    modifier_card(monkeypatch, 56, a=-2)
    assert outcomes('60A56A') == ['60A56A', '60A56D']


@pytest.mark.parametrize('action', [Action('arrow', 1, ENEMY), Action('heal', 'any', 'ally'),
                                    Action('resurrect', 'any', 'ally'), Action('maneuver', 'any', 'ally'),
                                    Action('teleport', 'any', 'both'), Action('rotate', None, 'self'),
                                    Action('hypnosis', 'any', 'enemy'), Action('death', 'all', 'enemy')])
def test_an_action_without_a_number_cannot_be_modified(monkeypatch, action):
    # p. 42: "You can't modify actions without a number such as Heal, Resurrect or Arrow."
    monster(monkeypatch, 60)
    modifier_card(monkeypatch, 56)
    d = deck.Deck('60A56A')
    assert hb.modifier_options(d, action, 0) == [(d, action)]


def test_a_condition_cannot_be_modified(monkeypatch):
    # p. 42: "You can't modify conditions." The amount of "exhausted 1" (a condition) is never offered to a modifier
    monster(monkeypatch, 60)
    modifier_card(monkeypatch, 56)
    d = deck.Deck('60A56A')
    for name in ('exhausted', 'rage', 'pay fire', 'pay dodge', 'swarm'):
        action = Action(name, 1, None, ())
        assert hb.modifier_options(d, action, 0) == [(d, action)]


def test_each_action_of_a_row_is_modified_separately(monkeypatch):
    # p. 42: "each of them can be modified separately". 55 A: row "hit 0 enemy, delay 0 enemy" (both skipped or done).
    # 56 A shows +1 once (then it is on B, which shows none): the one modifier goes to the hit or to the delay.
    #   hit +1 (60 A -> B, 56 -> B), delay 0 has no result:        55A60B61A56B
    #   delay +1 of 60 (60 moves one place down) or of 61:        55A61A60A56B, 55A60A56B61A
    #   nothing:                                                    55A60A61A56A
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [hit(0, ENEMY), delay(0, ENEMY)]))
    monster(monkeypatch, 60)
    monster(monkeypatch, 61)
    modifier_card(monkeypatch, 56)
    assert outcomes('55A60A61A56A') == ['55A60A56B61A', '55A60A61A56A', '55A60B61A56B', '55A61A60A56B']


# ---------------------------------------------------------------- the row is chosen first (p. 42)

def test_a_modifier_cannot_change_which_row_a_monster_plays(monkeypatch):
    # p. 42: "The modifiers are applied after the enemy chooses which row to activate. This means that you can't
    # modify a row so that it wouldn't have a valid target and a different row would be chosen instead" (and so not
    # the other way round). 60 A has the row 1 "hit 1 enemy" and the row 2 "rotate". In '60A61A56A' the card at range
    # 1 is 61, a monster ally: the row 1 has no target, so the row 2 is chosen. 56 A shows +1, which would give the
    # row 1 the range 2 and the target 56: the row 1 is not taken, 56 is not hit
    monster(monkeypatch, 60, A=sec('A', HEALTHY, [hit(1, ENEMY)], [rotate()]), B=sec('B', HEALTHY))
    monster(monkeypatch, 61)
    modifier_card(monkeypatch, 56, a=1)
    assert outcomes('60A61A56A') == ['60A61A56A', '60B61A56A']


def test_a_modifier_can_take_the_range_away_from_the_row_that_was_chosen(monkeypatch):
    # p. 42, the other way round: 60 A has the row 1 "hit 1 enemy" and the row 2 "rotate"; the hit reaches 56, so the
    # row 1 is chosen. 56 A shows -1: the hit then has range 0 and no target; the row 2 is not taken instead
    monster(monkeypatch, 60, A=sec('A', HEALTHY, [hit(1, ENEMY)], [rotate()]), B=sec('B', HEALTHY))
    modifier_card(monkeypatch, 56, a=-1)
    results = outcomes('60A56A')
    assert results == ['60A56A', '60A56B', '60A56D']
    assert '60B56A' not in results


# ---------------------------------------------------------------- who may use a modifier, and how often (R9, R10)

def test_the_top_card_may_use_its_own_modifier(monkeypatch):
    # R10: 55 A has the row "hit 0 enemy" and shows +1 itself: the hit gets range 1 and hits 60; 55 turns to B
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [hit(0, ENEMY)], **plus(1)))
    monster(monkeypatch, 60)
    assert outcomes('55A60A') == ['55A60A', '55B60B']


def test_a_modifier_without_a_rotate_is_used_once_per_card_per_action(monkeypatch):
    # R9 (the user's answer): 56 C is a bare modifier +1. The hit 0 becomes hit 1 and not 2: 60 is exhausted (C) and
    # cannot be hit, 61 is at range 2. With one use nothing can be hit, so only "do nothing" is left
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [hit(0, ENEMY)]))
    monster(monkeypatch, 60, A=sec('A', EXHAUSTED))
    monster(monkeypatch, 61)
    piper(monkeypatch, 56, C=sec('C', EXHAUSTED, **plus(1, rotating=False)))
    assert outcomes('55A60A61A56C') == ['55A60A61A56C']
    # the control: when 60 is a healthy card the one use works, and 56 stays on C (a bare modifier does not rotate)
    assert outcomes('55A60C61A56C') == ['55A60C61A56C']
    monster(monkeypatch, 62)
    assert outcomes('55A62A56C') == ['55A62A56C', '55A62B56C']


def test_a_card_that_turns_to_a_face_with_a_modifier_may_modify_the_same_action_again(monkeypatch):
    # R9: "even by the same hero card (if it has a modifier after using the previous one)". 56 shows +1 on A and on B,
    # both followed by a rotate. 60 is exhausted (C), 61 is healthy at range 2. The hit 0 needs two uses to reach 61:
    # 56 turns A -> B -> A, or three uses: 56 ends on B. (Four or more uses add nothing: no further card to reach.)
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [hit(0, ENEMY)]))
    monster(monkeypatch, 60, A=sec('A', EXHAUSTED))
    monster(monkeypatch, 61)
    modifier_card(monkeypatch, 56, a=1, b=1)
    assert outcomes('55A60C61A56A') == ['55A60C61A56A', '55A60C61B56A', '55A60C61B56B']


# ---------------------------------------------------------------- nested activations and the data check

def test_a_modifier_works_on_the_action_of_a_hypnotized_card(monkeypatch):
    # p. 42: "any character". 55 hypnotizes 61 (exhausted C, row "hit 1 enemy"); 60 A is the enemy at range 1:
    # 55A 61C 60A 56A -> unmodified: 60 is hit (60B). 56 A shows -1: the hit gets range 0 and nothing is hit, but 56
    # turns to B. (The cards above a hypnotized card do not exist; 56 is below it, so its modifier can be used.)
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [hypnosis()]))
    monster(monkeypatch, 61, C=sec('C', EXHAUSTED, [hit(1, ENEMY)]))
    monster(monkeypatch, 60)
    modifier_card(monkeypatch, 56, a=-1)
    assert outcomes('55A61C60A56A') == ['55A61C60A56A', '55A61C60A56B', '55A61C60B56A']


def test_a_modifier_section_is_checked_by_validate_card(monkeypatch):
    # the reaction needs its number (`mod`), and `mod` needs the reaction
    good = {'A': sec('A', HEALTHY, **plus(1)), 'B': sec('B', HEALTHY, **plus(-2, rotating=False)),
            'C': sec('C', EXHAUSTED), 'D': sec('D', 'wounded')}
    from cardmodel import HERO, card
    assert validate_card(card(55, 'pied-piper', HERO, **good)) == []
    no_number = dict(good, A=sec('A', HEALTHY, modifier=[rotate()]))
    assert any('modifier' in problem for problem in validate_card(card(55, 'pied-piper', HERO, **no_number)))
    no_reaction = dict(good, A=sec('A', HEALTHY, mod=1))
    assert any('mod' in problem for problem in validate_card(card(55, 'pied-piper', HERO, **no_reaction)))
