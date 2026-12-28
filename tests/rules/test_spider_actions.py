"""
Hand-built tests for the rules of the spider (cards 24-27), see docs/rules/spider-check.md (R1, R2...).
The expected decks are written by hand from the rulebook 2.5 and the printed cards, not copied from the engine.
A deck is written from the top card down, e.g. '1A24A6D'.

Cards used: 24 A has venom, 24 C has webs, 25 D has webs (wounded; a hit turns it to 25 C with venom),
27 A has webs. Warrior 1A (hit 2; delay 2, rotate), 3A, ogre 7 and 6 (D wounded: 7D -> 7C when hit; 6D has a block).
"""
import cards
import deck
import handybrawl as hb
import registry
from cardmodel import ALLY, ANY, ENEMY, Action, arrow, delay, hit, rotate
from helpers import outcomes

# ---------------------------------------------------------------- Webs and Venom (pp. 23-24)

POSITION = {'delay': Action('delay', 1, ANY), 'quicken': Action('quicken', 1, ANY),
            'teleport': Action('teleport', 'any', ALLY)}
ROTATION = {'hit': Action('hit', 2, ANY), 'arrow': arrow(1), 'maneuver': Action('maneuver', 'any', ALLY),
            'heal': Action('heal', 'any', ANY), 'resurrect': Action('resurrect', 'any', ANY),
            'fireball': Action('fireball', None, ANY), 'ablaze': Action('ablaze', None, 'all')}


def play(hash_str, action, paid=()):
    d = deck.Deck(hash_str)
    d.paid = paid
    return registry.play_action(d, action)


def test_webs_stops_delay_quicken_and_teleport_of_a_hero_on_top():
    # R1, p. 23: webs "prevents an enemy card directly in front of a card with [webs] from activating actions that
    # would change the position of any other card". 24C (webs) is directly behind the hero 1A; 3A and 2A are
    # other cards. The same actions give results when the card behind the top card has no feature (7A).
    for name, action in POSITION.items():
        assert play('1A24C3A2A', action) == [], name
        assert play('1A9A3A2A', action) != [], name      # no feature behind the top card


def test_webs_does_not_stop_a_rotation_action():
    # R1: a hit is not a change of position (venom's job). 1A hits 7D (wounded) next to the webs card 24C.
    assert hashes(play('1A24C7D', Action('hit', 2, ANY))) == ['1A24C7C']


def hashes(decks):
    return sorted(d.hash_str for d in decks)


def test_venom_stops_hit_arrow_maneuver_heal_resurrect_fireball_and_ablaze_of_a_hero_on_top():
    # R2, pp. 23-24: venom "would change the side or rotation of any other card ... blocks attacking and healing".
    # 24A (venom) is directly behind 1A. Targets exist: the wounded 3D and 7D, the exhausted 9C.
    # The paid cards 22A and 23A are at the places 2 and 4 (fireball, ablaze need them).
    for name, action in ROTATION.items():
        if name in ('fireball', 'ablaze'):
            blocked = play('1A24A22A7D23A', action, paid=(22, 23))
            free = play('1A9A22A7D23A', action, paid=(22, 23))
        else:
            blocked = play('1A24A3D7D9C', action)
            free = play('1A9A3D7D9C', action)
        assert blocked == [], name
        assert free != [], name


def test_venom_does_not_stop_a_position_action_and_webs_does_not_stop_a_rotation_action():
    assert play('1A24A3A7D', Action('delay', 1, ANY)) != []
    assert play('1A24C3A7D', Action('hit', 2, ANY)) != []


def test_neither_feature_stops_a_monster_on_top():
    # R1, R2: only HERO actions are stopped. The ogre 7A hits the closest hero while 24A / 24C is behind it
    # (24A and 24C are allies of the ogre here).
    assert play('7A24A3A', Action('hit', 2, ENEMY)) != []
    assert play('7A24C3A', Action('hit', 2, ENEMY)) != []
    assert play('7A24C3A', Action('delay', 1, ANY)) != []


def test_the_feature_must_be_on_the_card_directly_behind_the_top_card():
    # R4, p. 23: "directly in front of a card with [feature]". 24A is at the place 2, not behind the top card.
    assert play('1A9A24A7D', Action('hit', 3, ANY)) != []
    assert play('1A24A9A7D', Action('hit', 3, ANY)) == []


def test_a_tail_of_one_card_has_no_card_behind_it():
    assert registry.feature_in_front(deck.Deck('1A'), 'venom') is False
    assert registry.is_stopped(deck.Deck('1A'), 'hit') is False


def test_reactions_and_paying_the_cost_are_not_stopped():
    # R3, p. 24: the feature "does not block activating reactions ..., paying the cost or activating [rotate] and
    # [flip]". "The actions after the reactions may still be blocked!"
    d = deck.Deck('1A24A3A')
    assert registry.is_stopped(d, 'rotate') is False and registry.is_stopped(d, 'flip') is False
    assert registry.is_stopped(d, 'pay fire') is False
    # 20A row 1 is "pay fire 1 -> hit 3 any": the cost can be paid (21B turns to 21A), the hit is blocked by 24A
    paid = registry.play_action(deck.Deck('20A24A21B3A'), Action('pay fire', 1, None, (Action('hit', 3, ANY),)))
    assert hashes(paid) == ['20A24A21A3A']


def test_a_stopped_action_does_not_end_the_row():
    # R5, p. 24 example: "Player may only choose [another] row". 1A row 1 is "hit 2 any", row 2 is "delay 2 any,
    # rotate". 24C (webs) stops the delay, the rotate is mandatory and still done, the hit still works.
    assert outcomes('1A24C7D') == sorted(['1A24C7D', '1A24C7C', '1B24C7D'])


def test_the_feature_is_checked_before_each_action_of_the_row():
    # R5, p. 24: "a card with [feature] may be damaged and no longer have it". 25D (wounded) has webs. A made-up hero
    # row "hit 1 enemy, delay 1 any": the hit turns 25D into 25C (exhausted, venom), so the delay is not stopped
    # any more and moves 25C behind 7D. Without the hit the delay is stopped.
    from cardmodel import HERO, WOUNDED, HEALTHY, EXHAUSTED, card, sec
    cards.CARDS[91] = card(91, 'warrior', HERO,
                           sec('A', HEALTHY, [hit(1, ENEMY), delay(1, ANY)]), sec('B', HEALTHY),
                           sec('C', EXHAUSTED), sec('D', WOUNDED))
    try:
        d = deck.Deck('91A25D7D')
        assert registry.is_stopped(d, 'delay') is True
        result = hb.play_hero_row(d, d.section().rows[0])
        assert '91A7D25C' in hashes(result)          # hit first, then the delay that is no longer stopped
        assert '91A7D25D' not in hashes(result)      # a delay alone is stopped
    finally:
        del cards.CARDS[91]


def test_features_of_cards_1_to_23_are_not_webs_or_venom():
    # the older cards have no webs or venom, so the gate cannot change their play (compare.py proves it as well)
    for number in range(1, 24):
        for section in cards.CARDS[number].sections.values():
            assert not {'webs', 'venom'} & set(section.features), number
