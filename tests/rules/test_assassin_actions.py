"""
Hand-built tests for the rules of the Assassin (cards 46-50), see docs/rules/assassin-check.md: the row ids (R1...)
are in the comments. The expected decks are worked out by hand from the rulebook 2.5 (pp. 37-38) and the printed
cards, not copied from the engine. A deck is written from the top card down, e.g. '46A47B48A'.

The card data of the Assassin is written later in Task 3. Until then these tests use small made-up cards with the
numbers 46-50, put into cards.CARDS with monkeypatch. Their sections follow the printed cards: A and B wounded, C and
D exhausted (R10), unless a test needs another shape.
"""
import pytest

import cards
import deck
import handybrawl as hb
from cardmodel import (ALLY, ANY, BOTH, ENEMY, EXHAUSTED, HEALTHY, HERO, MONSTER, WOUNDED, backstab, card, delay,
                       flip, heal, hit, maneuver, pay_dodge, pay_fire, poison, pull, push, quicken, resurrect, rotate,
                       sec, teleport, validate_card)
from helpers import outcomes


@pytest.fixture(autouse=True)
def _fresh_status_cache(monkeypatch):
    # get_status keeps the life of (number, face) in a cache; the made-up cards change from test to test
    monkeypatch.setattr(hb, '_card_status', {})


def assassin(monkeypatch, number, A=None, B=None, C=None, D=None):
    """Put a made-up Assassin card into cards.CARDS: A and B wounded, C and D exhausted, no rows by default."""
    sections = {
        'A': A or sec('A', WOUNDED),
        'B': B or sec('B', WOUNDED),
        'C': C or sec('C', EXHAUSTED),
        'D': D or sec('D', EXHAUSTED),
    }
    monkeypatch.setitem(cards.CARDS, number, card(number, 'assassin', HERO, **sections))


def dodger(monkeypatch, number):
    """A card whose face A shows the dodge reaction followed by a rotate (as 46 A, 47 A, 48 A, 50 A printed)."""
    assassin(monkeypatch, number, A=sec('A', WOUNDED, dodge=[rotate()]))


# ---------------------------------------------------------------- the cost, paid with dodge (R1, p. 37)

def test_the_cost_is_paid_by_rotating_cards_that_show_dodge(monkeypatch):
    # R1: 46 A has row 1 "F1: quicken 1 any". 47 A shows dodge, 48 A shows none. The cost 1 can be paid only by 47:
    # it turns to 47 B (the rotate after its dodge arrow). Paying and then not quickening is a result too.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(1, quicken(1, ANY))]))
    dodger(monkeypatch, 47)
    assassin(monkeypatch, 48)
    assert outcomes('46A47A48A') == ['46A47A48A', '46A47B48A', '46A48A47B']


def test_a_card_that_shows_fire_does_not_pay_a_dodge_cost_and_the_other_way_round(monkeypatch):
    # R1: the two resources are different reactions. 47 A shows fire only: the dodge cost of 46 cannot be paid.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(1, quicken(1, ANY))]))
    assassin(monkeypatch, 47, A=sec('A', WOUNDED, fire=[rotate()]))
    assassin(monkeypatch, 48)
    assert outcomes('46A47A48A') == ['46A47A48A']
    # and the other way round: 47 A shows dodge only, so the fire cost of 46 cannot be paid
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_fire(1, quicken(1, ANY))]))
    dodger(monkeypatch, 47)
    assert outcomes('46A47A48A') == ['46A47A48A']


def test_the_top_card_cannot_pay_its_own_dodge_cost(monkeypatch):
    # R1, p. 18 step 2 (the Pyromancer, the Assassin "works exactly the same way"): 46 A shows dodge itself, and is the
    # only card that does: no cost can be paid, the row cannot be played.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(1, quicken(1, ANY))], dodge=[rotate()]))
    assassin(monkeypatch, 47)
    assassin(monkeypatch, 48)
    assert outcomes('46A47A48A') == ['46A47A48A']


def test_cost_two_rotates_exactly_two_of_three_dodging_cards(monkeypatch):
    # R1: three sources 47 A, 48 A, 49 A and the cost 2: three ways to pay (p. 18 step 5). Each card turns by its own
    # dodge row. The row has no action after the cost that changes anything here (delay 1 of cards on place 1..3 is
    # possible, so the decks with the delay skipped show the three ways).
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(2, delay(1, ANY))]))
    for n in (47, 48, 49):
        dodger(monkeypatch, n)
    result = outcomes('46A47A48A49A')
    assert '46A47B48B49A' in result
    assert '46A47B48A49B' in result
    assert '46A47A48B49B' in result
    # never one card only, never all three
    assert '46A47B48A49A' not in result
    assert '46A47B48B49B' not in result


def test_the_rotation_of_a_paying_card_is_marked_as_the_dodge_reaction(monkeypatch):
    # R1: the menu shows 'dodge ⟳ 2' for the card that paid (Event.reaction 'dodge').
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(1, quicken(1, ANY))]))
    dodger(monkeypatch, 47)
    assassin(monkeypatch, 48)
    d = deck.Deck('46A47A48A')
    paid = [r for r in hb.play_card(d) if r.hash_str == '46A47B48A'][0]
    assert [(str(e), e.reaction) for e in paid.actions] == [(' \u27f3 1', 'dodge')]


# ---------------------------------------------------------------- the made-up monsters for Backstab and Poison

def monster(monkeypatch, number, A=None, B=None, C=None, D=None):
    """A made-up monster card: A healthy, B wounded, C and D exhausted, no rows, no reactions by default."""
    sections = {
        'A': A or sec('A', HEALTHY),
        'B': B or sec('B', WOUNDED),
        'C': C or sec('C', EXHAUSTED),
        'D': D or sec('D', EXHAUSTED),
    }
    monkeypatch.setitem(cards.CARDS, number, card(number, 'ogre', MONSTER, **sections))


def blocker(monkeypatch, number):
    """A monster whose healthy A and B both show a block that rotates the card (as 52 A and 52 B printed, R5):
    A healthy (block), B healthy (block), C wounded, D exhausted. A damage with no block takes A to C, a block
    gives B."""
    monster(monkeypatch, number,
            A=sec('A', HEALTHY, shield=[rotate()]), B=sec('B', HEALTHY, shield=[rotate()]),
            C=sec('C', WOUNDED), D=sec('D', EXHAUSTED))


def hero_with(monkeypatch, row):
    """46 A has one row: the cost 1 paid with dodge, then `row`. 47 A shows dodge and turns to a plain 47 B."""
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(1, *row)]))
    assassin(monkeypatch, 47, A=sec('A', WOUNDED, dodge=[rotate()]), B=sec('B', EXHAUSTED))


# ---------------------------------------------------------------- Backstab (R3-R6, p. 38)

def test_backstab_damages_the_card_in_front_of_the_card_that_paid(monkeypatch):
    # R3: 47 A pays (it turns to 47 B). The card in front of 47 (closer to the top) is 60 A: healthy -> wounded 60 B.
    hero_with(monkeypatch, [backstab()])
    monster(monkeypatch, 60)
    assert outcomes('46A60A47A') == ['46A60A47A', '46A60A47B', '46A60B47B']


def test_backstab_does_not_damage_the_active_card(monkeypatch):
    # R3: "this effect cannot damage active cards (usually the top card of the deck)". 47 is right behind the top
    # card: its front card is 46. Paying is a result, the Backstab has no target.
    hero_with(monkeypatch, [backstab()])
    assert outcomes('46A47A') == ['46A47A', '46A47B']


def test_backstab_ignores_the_block_of_the_card_it_damages(monkeypatch):
    # R5: p. 38 "This action ignores enemy [block] reaction. You deal damage without triggering it." 60 A shows a block
    # that rotates it to the healthy B. The Backstab damages it with no block: 60 A -> wounded 60 C.
    hero_with(monkeypatch, [backstab()])
    blocker(monkeypatch, 60)
    result = outcomes('46A60A47A')
    assert '46A60C47B' in result
    assert '46A60B47B' not in result          # the block is not used


def test_a_hit_on_the_same_card_is_blocked_as_a_control(monkeypatch):
    # R5, the control of the test above: a hit (any hero hit) on 60 A makes the monster use its block (p. 10).
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [hit(1, ENEMY)]))
    blocker(monkeypatch, 60)
    assert outcomes('46A60A') == ['46A60A', '46A60B']


def test_backstab_does_not_damage_an_exhausted_card(monkeypatch):
    # R3, p. 6: "You cannot deal damage to cards that are already [exhausted]": the paid 47 has nothing to damage.
    hero_with(monkeypatch, [backstab()])
    monster(monkeypatch, 60, A=sec('A', EXHAUSTED))
    assert outcomes('46A60A47A') == ['46A60A47A', '46A60A47B']


def test_backstab_does_not_damage_an_invulnerable_card(monkeypatch):
    # R5, p. 16: "cannot be damaged at all". The invulnerability is not bypassed.
    hero_with(monkeypatch, [backstab()])
    monster(monkeypatch, 60, A=sec('A', HEALTHY, features=('invulnerability',)))
    assert outcomes('46A60A47A') == ['46A60A47A', '46A60A47B']


def test_backstab_damages_an_ally_in_front_too(monkeypatch):
    # R3: the icon is white (any card). 48 A is an Assassin card (wounded) in front of 47: damage takes it to the
    # exhausted C or D, the player picks (R8).
    hero_with(monkeypatch, [backstab()])
    assassin(monkeypatch, 48)
    result = outcomes('46A48A47A')
    assert '46A48C47B' in result and '46A48D47B' in result


def test_backstab_does_not_bypass_the_on_damage_reaction(monkeypatch):
    # R5: only the block is ignored. 60 A has an on-damage row (a rotate of itself, as in the Verdancy, p. 35): the row
    # runs first (60 A -> 60 B wounded), then the damage hits it: wounded -> exhausted C or D.
    hero_with(monkeypatch, [backstab()])
    monster(monkeypatch, 60, A=sec('A', HEALTHY, damage=[rotate()]))
    result = outcomes('46A60A47A')
    assert '46A60C47B' in result and '46A60D47B' in result
    assert '46A60B47B' not in result


def test_one_backstab_uses_exactly_one_of_the_paid_cards(monkeypatch):
    # R3: cost 2, paid by 47 and 49. Exactly one of them stabs: the card in front of 47 (60) or in front of 49 (61).
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(2, backstab())]))
    for n in (47, 49):
        assassin(monkeypatch, n, A=sec('A', WOUNDED, dodge=[rotate()]), B=sec('B', EXHAUSTED))
    monster(monkeypatch, 60)
    monster(monkeypatch, 61)
    result = outcomes('46A60A47A61A49A')
    assert '46A60B47B61A49B' in result
    assert '46A60A47B61B49B' in result
    assert '46A60B47B61B49B' not in result


def test_two_backstabs_need_two_different_paid_cards_and_the_second_is_closer_to_the_top(monkeypatch):
    # R6, p. 38 and p. 9 (E24): the second target is closer to the top than the first. 49 (place 4) stabs 61 first,
    # then 47 (place 2) stabs 60. The order 47 first and 49 second is not allowed.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(2, backstab(), backstab())]))
    for n in (47, 49):
        assassin(monkeypatch, n, A=sec('A', WOUNDED, dodge=[rotate()]), B=sec('B', EXHAUSTED))
    monster(monkeypatch, 60)
    monster(monkeypatch, 61)
    result = outcomes('46A60A47A61A49A')
    assert '46A60B47B61B49B' in result                 # both stab
    assert '46A60B47B61A49B' in result                 # only the first one
    assert '46A60A47B61B49B' in result                 # only the second one
    assert '46A60A47B61A49B' in result                 # paid, none stabs


def test_the_two_backstabs_cannot_use_the_same_paid_card(monkeypatch):
    # R6: "choose two different cards". Cost 1, one paid card: the second backstab cannot stab again. The cards are
    # monsters with two healthy-to-exhausted steps, so a second damage of 60 would show as 60 C or D.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [pay_dodge(1, backstab(), backstab())]))
    assassin(monkeypatch, 47, A=sec('A', WOUNDED, dodge=[rotate()]), B=sec('B', EXHAUSTED))
    monster(monkeypatch, 60)
    result = outcomes('46A60A47A')
    assert not any(h.startswith('46A60C') or h.startswith('46A60D') for h in result)


# ---------------------------------------------------------------- Poison (R7, p. 38)

def test_poison_damages_any_wounded_card_in_the_deck(monkeypatch):
    # R7: 60 B is wounded and far from the top: it is damaged to C or D. 61 A (healthy) is not a target.
    hero_with(monkeypatch, [poison()])
    monster(monkeypatch, 60)
    monster(monkeypatch, 61)
    monster(monkeypatch, 62)
    result = outcomes('46A61A62A60B47A')
    assert '46A61A62A60C47B' in result and '46A61A62A60D47B' in result
    assert not any(h.startswith('46A61B') for h in result)


def test_poison_does_not_target_a_healthy_or_an_exhausted_card(monkeypatch):
    # R7: only wounded cards. 60 A is healthy, 61 C is exhausted: the paid card has nothing to poison.
    hero_with(monkeypatch, [poison()])
    monster(monkeypatch, 60)
    monster(monkeypatch, 61)
    assert outcomes('46A60A61C47A') == ['46A60A61C47A', '46A60A61C47B']


def test_poison_ignores_the_block(monkeypatch):
    # R5, R7: 60 B shows a block that rotates it to the healthy A. Poison damages it (wounded -> exhausted C or D).
    hero_with(monkeypatch, [poison()])
    monster(monkeypatch, 60, B=sec('B', WOUNDED, shield=[rotate()]))
    result = outcomes('46A60B47A')
    assert '46A60C47B' in result and '46A60D47B' in result
    assert '46A60A47B' not in result


def test_poison_does_not_target_an_invulnerable_card(monkeypatch):
    # R5 and p. 16: "cannot be damaged at all".
    hero_with(monkeypatch, [poison()])
    monster(monkeypatch, 60, B=sec('B', WOUNDED, features=('invulnerability',)))
    assert outcomes('46A60B47A') == ['46A60B47A', '46A60B47B']


def test_poison_does_not_target_the_active_card(monkeypatch):
    # R7 (E47): the active card is wounded, but it is never a target. 47 turns to the exhausted B when it pays.
    hero_with(monkeypatch, [poison()])
    assert outcomes('46A47A') == ['46A47A', '46A47B']


def test_poison_may_target_a_wounded_ally(monkeypatch):
    # R7: white = any card. 48 A is a wounded Assassin card: poison takes it to the exhausted C or D (a bad move).
    hero_with(monkeypatch, [poison()])
    assassin(monkeypatch, 48)
    result = outcomes('46A48A47A')
    assert '46A48C47B' in result and '46A48D47B' in result


def test_poison_does_not_bypass_the_on_damage_reaction(monkeypatch):
    # R5: the on-damage row of a wounded card runs before the damage. 60 B has a row that rotates it to A (healthy);
    # the damage then takes A to the wounded C. (A damage with no reaction would give the exhausted C or D.)
    hero_with(monkeypatch, [poison()])
    monster(monkeypatch, 60, B=sec('B', WOUNDED, damage=[rotate()]),
            C=sec('C', WOUNDED))
    result = outcomes('46A60B47A')
    assert '46A60C47B' in result
    assert '46A60D47B' not in result


# ---------------------------------------------------------------- the data shape of the Assassin (R10, p. 37)

def test_a_hero_card_may_have_no_healthy_section():
    # R10: the Assassin cards show A and B wounded, C and D exhausted (help card: "wounded, exhausted").
    shape = card(46, 'assassin', HERO, A=sec('A', WOUNDED), B=sec('B', WOUNDED),
                 C=sec('C', EXHAUSTED), D=sec('D', EXHAUSTED))
    assert validate_card(shape) == []


def test_a_card_with_a_healthy_section_still_starts_healthy():
    # R10 is no loosening for the other sets: a card that has a healthy section keeps the rule "face A is healthy".
    bad = card(46, 'assassin', HERO, A=sec('A', WOUNDED), B=sec('B', HEALTHY),
               C=sec('C', EXHAUSTED), D=sec('D', EXHAUSTED))
    assert any('face A must be healthy' in problem for problem in validate_card(bad))


def test_heal_does_not_offer_a_card_that_is_on_its_starting_section(monkeypatch):
    # R10, p. 9: "rotate it to its starting position". A wounded card on A is there already: no result for it.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [heal(ANY)]))
    assassin(monkeypatch, 47)
    assert outcomes('46A47A') == ['46A47A']


def test_heal_returns_a_wounded_card_from_b_to_a(monkeypatch):
    # R10: 47 B is wounded and not on its starting position: the heal turns it to A.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [heal(ANY)]))
    assassin(monkeypatch, 47)
    assert outcomes('46A47B') == ['46A47A', '46A47B']


def test_resurrect_returns_an_exhausted_assassin_card_to_the_wounded_a(monkeypatch):
    # R10: there is no healthy section: an exhausted card comes back wounded, on A.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [resurrect(ANY)]))
    assassin(monkeypatch, 47)
    assert outcomes('46A47D') == ['46A47A', '46A47D']


# ---------------------------------------------------------------- Skyfall (R13-R19, p. 37)

def skyfaller(monkeypatch, number, row=None):
    """A made-up Assassin card whose face A shows Skyfall followed by a rotate (as 49 A printed); B has no reaction.
    `row` replaces the actions after the arrow (the default is the printed rotate)."""
    assassin(monkeypatch, number, A=sec('A', WOUNDED, skyfall=[rotate()] if row is None else row))


def delayer(monkeypatch, n=2):
    """46 A: the hero row "delay n ally" (move one of the own cards, p. 37 "Quicken/Delay")."""
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [delay(n, ALLY)]))


def test_skyfall_stops_the_delay_after_any_step_and_damages_the_card_moved_over(monkeypatch):
    # R13, p. 37: "You may activate the reaction at any point of the movement, but you have to move at least one
    # space." 46 A delays the own card 47 (Skyfall) by up to 2. Without Skyfall 47 ends 1 or 2 places lower. With
    # Skyfall it stops after 1 step (60 is the last card moved over: healthy -> wounded B) or after 2 steps (61 is
    # damaged). After the damage the card rotates (R15): 47 A -> 47 B. The deck before: 46 47 60 61.
    delayer(monkeypatch)
    skyfaller(monkeypatch, 47)
    monster(monkeypatch, 60)
    monster(monkeypatch, 61)
    assert outcomes('46A47A60A61A') == sorted([
        '46A47A60A61A',      # do nothing
        '46A60A47A61A',      # delay 1
        '46A60A61A47A',      # delay 2
        '46A60B47B61A',      # Skyfall after 1 step: 60 damaged, 47 rotated, the second step is lost (R13)
        '46A60A61B47B',      # Skyfall after 2 steps: 61 damaged
    ])


def test_skyfall_is_optional_and_never_offered_before_the_first_step(monkeypatch):
    # R13: the card must move at least one space. The result "47 rotated, nobody moved or damaged" does not exist.
    delayer(monkeypatch)
    skyfaller(monkeypatch, 47)
    monster(monkeypatch, 60)
    result = outcomes('46A47A60A')
    assert '46A47B60A' not in result        # no Skyfall without a step
    assert '46A60A47A' in result            # the plain delay is a result: Skyfall is a choice


def test_skyfall_on_an_exhausted_card_moved_over_stops_the_movement_with_no_damage(monkeypatch):
    # R17, p. 37: "You may activate the reaction on an exhausted card to stop the movement in a desired place, even
    # though you will deal no damage." 60 C is exhausted: 47 stops behind it, rotated, 60 unchanged.
    delayer(monkeypatch)
    skyfaller(monkeypatch, 47)
    monster(monkeypatch, 60)
    monster(monkeypatch, 61)
    result = outcomes('46A47A60C61A')
    assert '46A60C47B61A' in result


def test_skyfall_on_an_invulnerable_card_moved_over_stops_with_no_damage(monkeypatch):
    # R17, p. 16: "cannot be damaged at all": the stop is allowed, nothing is damaged.
    delayer(monkeypatch)
    skyfaller(monkeypatch, 47)
    monster(monkeypatch, 60, A=sec('A', HEALTHY, features=('invulnerability',)))
    monster(monkeypatch, 61)
    assert '46A60A47B61A' in outcomes('46A47A60A61A')


def test_the_block_of_the_card_moved_over_negates_the_damage_of_skyfall(monkeypatch):
    # R9, answered by the user (2026-12-30, E43): the damaged card's own block negates the damage; a monster must use
    # it. 60 A shows a block that rotates it to the healthy B: 60 B, no damage; Skyfall still stops, 47 rotates.
    delayer(monkeypatch)
    skyfaller(monkeypatch, 47)
    blocker(monkeypatch, 60)
    result = outcomes('46A47A60A')
    assert '46A60B47B' in result            # blocked: 60 rotated, 47 rotated, no damage
    assert '46A60C47B' not in result        # the damage is not done: the block is a must for a monster


def test_skyfall_may_damage_an_ally(monkeypatch):
    # R19, p. 37: "deal damage to the last card that you moved over" (the Ooze version p. 45 adds "enemy", the hero
    # version does not). 48 A is an Assassin card, wounded: it goes to the exhausted C or D, the player picks (R8).
    delayer(monkeypatch)
    skyfaller(monkeypatch, 47)
    assassin(monkeypatch, 48)
    result = outcomes('46A47A48A')
    assert '46A48C47B' in result and '46A48D47B' in result


def test_the_events_of_a_skyfall_are_the_move_the_damage_and_the_marked_rotate(monkeypatch):
    # R15: the order is the stop and the damage, then the rotate after the arrow, marked with the reaction 'skyfall'.
    # A deck lists the events of its turn newest first (as the menu line does): the rotate, the damage, the move.
    delayer(monkeypatch)
    skyfaller(monkeypatch, 47)
    monster(monkeypatch, 60)
    d = deck.Deck('46A47A60A')
    stopped = [r for r in hb.play_card(d) if r.hash_str == '46A60B47B'][0]
    assert [(str(e), e.reaction) for e in stopped.actions] == [(' \u27f3 2', 'skyfall'), (' \u2731 1', None),
                                                              ('2<-1   ', None)]


def test_skyfall_works_when_the_monster_moves_the_card(monkeypatch):
    # R16, p. 37: "no matter if the movement was initiated by an ally (Quicken/Delay) or an enemy (Push/Pull)".
    # 60 A (monster, top) pulls the furthest enemy within range 5 behind itself: that is 47 at place 3. The pull is a
    # must to the end place, 47 passes 62 and 61. Skyfall may stop it after 1 step (62 damaged: 61 is not touched)
    # or after 2 steps (61 damaged). 47 then rotates to B.
    monster(monkeypatch, 60, A=sec('A', HEALTHY, [pull(5, ENEMY)]))
    monster(monkeypatch, 61)
    monster(monkeypatch, 62)
    skyfaller(monkeypatch, 47)
    result = outcomes('60A61A62A47A')
    assert '60A47A61A62A' in result          # the whole pull
    assert '60A61A47B62B' in result          # Skyfall after 1 step: 62 damaged
    assert '60A47B61B62A' in result          # Skyfall after 2 steps: 61 damaged


def test_a_card_moved_by_a_push_is_stopped_by_skyfall_too(monkeypatch):
    # R16: push moves the closest enemy to the bottom. 60 A pushes 47 (place 1) down over 61 and 62.
    monster(monkeypatch, 60, A=sec('A', HEALTHY, [push(5, ENEMY)]))
    monster(monkeypatch, 61)
    monster(monkeypatch, 62)
    skyfaller(monkeypatch, 47)
    result = outcomes('60A47A61A62A')
    assert '60A61A62A47A' in result          # the whole push
    assert '60A61B47B62A' in result          # Skyfall after 1 step: 61 damaged
    assert '60A61A62B47B' in result          # Skyfall after 2 steps: 62 damaged


def test_teleport_never_triggers_skyfall(monkeypatch):
    # R14, p. 37: "you can't trigger this reaction when moving cards with Teleport". 46 A swaps one ally and one
    # enemy: 47 (Skyfall) with 60, or the active 46 with 60 (E4). Nothing else: no stop, no damage, no rotate.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [teleport(BOTH)]))
    skyfaller(monkeypatch, 47)
    monster(monkeypatch, 60)
    assert outcomes('46A47A60A') == sorted(['46A47A60A', '46A60A47A', '60A47A46A'])


def test_a_card_whose_skyfall_row_is_running_does_not_trigger_skyfall_again(monkeypatch):
    # R13 (no loop): the row after the arrow of 47 delays any card by 1. It moves 47 itself over 61: that move is
    # the row of the Skyfall of 47, so it does not stop for a second Skyfall (and 61 is not damaged by it).
    delayer(monkeypatch, 1)
    skyfaller(monkeypatch, 47, row=[delay(1, ANY)])
    monster(monkeypatch, 60)
    monster(monkeypatch, 61)
    result = outcomes('46A47A60A61A')
    # Skyfall after the step: 60 damaged (60 B), then the row moves 47 over 61: 46 60 61 47
    assert '46A60B61A47A' in result
    assert not any('61B' in h for h in result)


def test_skyfall_is_resolved_before_the_trap_of_the_card_moved_over(monkeypatch):
    # R19, p. 45 (the trap example of the Ooze): "first activate the Skyfall reaction and resolve its damage. Then
    # resolve the damage from the Trap." 60 A is a monster with a trap: 47 (wounded) passes it. A plain delay: the
    # trap damages 47 (wounded -> exhausted 47 C or D). With Skyfall: 60 is damaged first (60 B), 47 rotates to B
    # (still wounded), then the trap damages 47 (47 C or D).
    delayer(monkeypatch)
    skyfaller(monkeypatch, 47)
    monster(monkeypatch, 60, A=sec('A', HEALTHY, features=('trap',)))
    assert outcomes('46A47A60A') == sorted([
        '46A47A60A',                       # do nothing
        '46A60A47C', '46A60A47D',          # a plain delay: the trap
        '46A60B47C', '46A60B47D',          # Skyfall, then the trap
    ])


def test_skyfall_stops_a_quicken_too(monkeypatch):
    # R14, R16: quicken is a stepwise path as well. 46 A: quicken 2 ally; 47 (Skyfall) is at the bottom of
    # 46 60 61 47. Step 1 passes 61, step 2 passes 60. Skyfall after step 1: 61 damaged (A -> B), 47 rotated to B;
    # after step 2: 60 damaged.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [quicken(2, ALLY)]))
    skyfaller(monkeypatch, 47)
    monster(monkeypatch, 60)
    monster(monkeypatch, 61)
    assert outcomes('46A60A61A47A') == sorted([
        '46A60A61A47A',      # do nothing
        '46A60A47A61A',      # quicken 1
        '46A47A60A61A',      # quicken 2
        '46A60A47B61B',      # Skyfall after 1 step: 61 damaged
        '46A47B60B61A',      # Skyfall after 2 steps: 60 damaged
    ])


def test_a_wall_ends_the_move_before_skyfall_can_use_the_step_over_it(monkeypatch):
    # R20 (tangled-hair-check R4): delay 3 of 47 (Skyfall) in 46 47 61 62 60, 62 is a Wall. The step over 61 is made,
    # the step over the Wall is not: so a plain delay 1, or Skyfall after that one step (61 damaged), nothing else.
    delayer(monkeypatch, 3)
    skyfaller(monkeypatch, 47)
    monster(monkeypatch, 61)
    monster(monkeypatch, 62, A=sec('A', HEALTHY, features=('wall',)))
    monster(monkeypatch, 60)
    assert outcomes('46A47A61A62A60A') == sorted([
        '46A47A61A62A60A',    # do nothing
        '46A61A47A62A60A',    # delay 1
        '46A61B47B62A60A',    # Skyfall after 1 step
    ])


def test_the_top_card_with_skyfall_is_never_stopped_by_it(monkeypatch):
    # R18, p. 7: a reaction can never be activated on the top card, and the top card is never moved by its own row.
    # 46 A shows Skyfall and delays 47 over 60: the plain results only, no Skyfall event, 46 does not rotate.
    assassin(monkeypatch, 46, A=sec('A', WOUNDED, [delay(1, ALLY)], skyfall=[rotate()]))
    assassin(monkeypatch, 47)
    monster(monkeypatch, 60)
    assert outcomes('46A47A60A') == ['46A47A60A', '46A60A47A']


def test_the_text_of_the_assassin_actions_and_reactions():
    # the card text of the menu: backstab and poison have no range, Skyfall is shown like the other reactions
    import display
    assert display.action_text(backstab()) == 'backstab'
    assert display.action_text(poison()) == 'poison'
    assert display.action_text(pay_dodge(2, backstab())) == 'pay dodge 2 -> backstab'


# ---------------------------------------------------------------- the printed cards (assassin-check.md, C1-C20)
# Hand-read from the printed v2.5 cards (gamerules/2.5_-_a4.pdf, PDF page 11 = sides A/B, PDF page 12 = sides C/D),
# row 1 first (B and D are printed upside down, so their icons are read from right to left). Per section: (life,
# the reaction and its row, the rows). F(n, ...) is the cost n with the actions after the arrow. Delay and quicken:
# pink = ally (A), black = enemy (E). The yellow icon with the swirl is dodge, the double chevron is Skyfall; both are
# followed by a rotate. The rotate after an action row carries the red "!".

def F(n, *actions):
    return pay_dodge(n, *actions)


DG, SF = 'dodge', 'skyfall'
PRINTED = {
    46: dict(A=('wounded', DG, [[F(3, backstab(), backstab(), rotate())], [F(1, quicken(2, ALLY))], [maneuver()]]),
             B=('wounded', None, [[F(2, backstab())], [F(1, poison())], [delay(2, ALLY)]]),
             C=('exhausted', SF, [[F(2, poison())], [F(2, delay(1, ALLY), maneuver())], [quicken(1, ALLY)]]),
             D=('exhausted', DG, [[F(3, flip())], [F(2, backstab())], [maneuver(), maneuver()]])),
    47: dict(A=('wounded', DG, [[F(2, backstab())], [F(1, poison())], [delay(1, ALLY)]]),
             B=('wounded', SF, [[F(2, poison(), poison())], [F(2, backstab())], [delay(1, ALLY)]]),
             C=('exhausted', DG, [[F(4, resurrect(ANY), rotate())], [F(3, backstab(), backstab())],
                                  [delay(1, ALLY), delay(1, ENEMY)]]),
             D=('exhausted', None, [[F(2, backstab())], [F(1, poison())], [maneuver(), delay(1, ALLY)]])),
    48: dict(A=('wounded', DG, [[F(2, backstab())], [F(2, poison())], [delay(1, ENEMY), maneuver()]]),
             B=('wounded', None, [[F(3, backstab())], [F(1, poison())], [delay(1, ALLY), delay(1, ENEMY)]]),
             C=('exhausted', DG, [[F(3, teleport(BOTH))], [F(2, poison())], [quicken(1, ENEMY), delay(1, ENEMY)]]),
             D=('exhausted', SF, [[F(4, resurrect(ANY))], [F(2, backstab(), rotate())],
                                  [maneuver(), delay(1, ENEMY)]])),
    49: dict(A=('wounded', SF, [[F(2, backstab())], [F(1, quicken(2, ALLY), delay(2, ENEMY))],
                                [maneuver(), maneuver()]]),
             B=('wounded', DG, [[F(3, delay(2, ALLY), maneuver(), quicken(2, ALLY))], [F(1, poison(), rotate())],
                                [delay(1, ENEMY), maneuver()]]),
             C=('exhausted', None, [[F(2, poison(), rotate())], [F(1, delay(2, ENEMY))], [maneuver()]]),
             D=('exhausted', DG, [[F(4, resurrect(ANY), rotate())], [F(1, backstab(), rotate())],
                                  [delay(1, ALLY)]])),
    50: dict(A=('wounded', DG, [[F(2, backstab())], [F(2, poison())], [delay(1, ENEMY), maneuver()]]),
             B=('wounded', None, [[F(3, poison(), poison())], [F(2, backstab(), rotate())],
                                  [quicken(1, ENEMY), delay(1, ALLY), rotate()]]),
             C=('exhausted', SF, [[F(3, flip())], [F(1, quicken(2, ALLY))], [maneuver()]]),
             D=('exhausted', DG, [[F(2, backstab())], [F(2, poison())], [maneuver()]])),
}


def test_the_assassin_cards_match_the_printed_cards():
    import cards as real_cards
    wrong = []
    for number, faces in PRINTED.items():
        c = real_cards.CARDS[number]
        if (c.name, c.side) != ('assassin', 'hero'):
            wrong.append(f'{number} name/side')
        assert validate_card(c) == [], number
        for face, (life, reaction, rows) in faces.items():
            section = real_cards.CARDS[number].sections[face]
            if [list(row) for row in section.rows] != [list(row) for row in rows]:
                wrong.append(f'{number}{face} rows')
            if section.life != life:
                wrong.append(f'{number}{face} life')
            if section.features or section.props or section.side is not None:
                wrong.append(f'{number}{face} feature/property/side')
            expected = {} if reaction is None else {reaction: (rotate(),)}
            if section.reactions != expected:
                wrong.append(f'{number}{face} reaction')
    assert wrong == []


# ---------------------------------------------------------------- the real cards in play (worked out by hand)

def test_a_backstab_of_the_real_46_b_ignores_the_block_of_the_ogre():
    # 46 B row 1: F2, backstab. 47 A and 48 A show dodge (the cost 2 turns both to B). 6 A (ogre) is in front of 47,
    # 7 A in front of 48. The backstab of 47 damages 6 A with no block: healthy -> wounded 6 D (cards 6: B is
    # healthy, so the block of 6 A would give 6 B); the backstab of 48 damages 7 A -> 7 D.
    result = outcomes('46B6A47A7A48A')
    assert '46B6D47B7A48B' in result
    assert '46B6A47B7D48B' in result
    assert '46B6B47B7A48B' not in result      # the block is not used


def test_the_real_47_b_stops_its_delay_with_skyfall_and_the_block_of_the_ogre_negates_the_damage():
    # 46 B row 3: delay 2 ally (no cost). 47 B shows Skyfall followed by a rotate. 47 passes 6 A (a block that rotates
    # it to 6 B: the damage is negated, the monster must use it) and then 7 A (no block: healthy -> wounded 7 D).
    # 47 B turns to 47 A after each Skyfall stop.
    result = outcomes('46B47B6A7A')
    assert sorted(result) == sorted([
        '46B47B6A7A',      # do nothing
        '46B6A47B7A',      # delay 1
        '46B6A7A47B',      # delay 2
        '46B6B47A7A',      # Skyfall after 1 step: 6 A blocks and turns to 6 B, 47 turns to A
        '46B6A7D47A',      # Skyfall after 2 steps: 7 A is damaged, 47 turns to A
    ])


def test_the_real_assassin_cards_have_a_text_and_a_colour():
    import display
    text = display.describe_card([49, 'A'])
    assert 'skyfall \u27f3' in text and 'row 1:  pay dodge 2 -> backstab' in text
    assert 'dodge \u27f3' in display.describe_card([46, 'A'])
    assert display.colour_card_hash([46, 'A']).startswith(display.Fore.MAGENTA)   # no KeyError: the card has a colour
