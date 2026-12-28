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
from cardmodel import (ALLY, ANY, ENEMY, INF, Action, arrow, delay, heal, hit, pull, push, resurrect, rotate, swarm)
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


# ---------------------------------------------------------------- Swarm (p. 24)
# Ogre 7A: row 1 "hit 4 enemy, rotate". Spider 24A swarm row: "hit 3 enemy, pull 3 ally"; 26A: "hit inf enemy";
# 24C: "heal ally". Warrior 1A: 1A -> 1D -> 1C when hit twice; 3A -> 3D when hit once.

def test_the_swarm_group_is_the_run_of_swarm_cards_directly_behind_a_monster_on_top():
    # R6, p. 24: "If the top card of the deck is a MONSTER card AND a continuous group of one or more Spider Swarm
    # cards is positioned directly behind it". The most distant card of the group comes first.
    assert hb.swarm_group(deck.Deck('7A24A26A1A')) == [2, 1]
    assert hb.swarm_group(deck.Deck('24A25A26A1A')) == [2, 1]         # the top card may be a spider itself
    assert hb.swarm_group(deck.Deck('7A24A1A26A')) == [1]             # a card that is not a swarm card ends the group
    assert hb.swarm_group(deck.Deck('7A1A24A')) == []                 # the group must touch the top card
    assert hb.swarm_group(deck.Deck('1A24A26A')) == []                # a hero on top: no swarm


def test_swarm_example_p24_the_swarm_rows_come_first_most_distant_card_first():
    # R6, R7: deck 0:7A 1:24A 2:26A 3:1A 4:3A. Step 2: the most distant swarm card 26A hits the closest enemy: 1A -> 1D.
    # Then 24A: hit 3 enemy: 1D -> 1C (exhausted); its pull changes nothing. Then the top card 7A plays its row
    # (hit 4 enemy: the closest non-exhausted enemy is 3A -> 3D, rotate): 7A -> 7B.
    assert outcomes('7A24A26A1A3A') == sorted(['7A24A26A1A3A', '7B24A26A1C3D'])


def test_swarm_needs_the_group_to_touch_the_top_card():
    # R6: 7A 24A 1A 26A 3A: only 24A is in the group (1A ends it). 24A: hit 3 enemy: 1A -> 1D, then pull 3 ally brings
    # the ally 26A (place 2, the furthest ally in range 3) behind 24A. Then 7A: hit 4 enemy: 1D -> 1C, rotate.
    assert outcomes('7A24A1A26A3A') == sorted(['7A24A1A26A3A', '7B24A26A1C3A'])


def test_a_swarm_row_is_skipped_when_the_card_is_on_top():
    # R8, p. 24: "[swarm] row is never activated when being an actual top card". 24A on top, no group: row 1 (hit 5
    # enemy, rotate) is played, not the swarm row (hit 3 enemy, pull 3 ally, without a rotate).
    assert outcomes('24A1A3A') == sorted(['24A1A3A', '24B1D3A'])


def test_a_pull_in_a_swarm_row_cannot_pull_a_card_above_the_swarm_card():
    # R7, p. 24 example step 5: "the pulled MONSTER card cannot be pulled above the active card". 24A (place 1) is
    # the active card of its swarm row: hit 3 enemy: 1A -> 1D, pull 3 ally: the ogre 9A comes right behind 24A,
    # not behind the top card 7A. Then 7A: hit 4 enemy: 1D -> 1C, rotate.
    assert outcomes('7A24A1A9A3A') == sorted(['7A24A1A9A3A', '7B24A9A1C3A'])


def test_a_swarm_row_that_changes_nothing_does_not_stop_the_group():
    # R6: 24C (place 2, the most distant card) has "heal ally": nothing is wounded, nothing changes. 26A (place 1)
    # still plays its row (hit inf enemy: 1A -> 1D) and then 7A (hit 4: 1D -> 1C, rotate).
    assert outcomes('7A26A24C1A') == sorted(['7A26A24C1A', '7B26A24C1C'])


def test_the_menu_shows_the_swarm_actions_before_the_actions_of_the_top_card():
    # the actions of a turn are listed in the order in which they happened: 26A hits (1A: place 3), 24A hits (place 3),
    # then 7A hits (place 4: 3A) and rotates (place 0)
    import play_a_game
    result = [d for d in hb.play_card(deck.Deck('7A24A26A1A3A')) if not d.is_pass]
    assert len(result) == 1
    assert [play_a_game.menu_action_text(a) for a in reversed(result[0].actions)] == [
        ' \u2731 3', ' \u2731 3', ' \u2731 4', ' \u27f3 0']
    assert result[0].prev.hash_str == '7A24A26A1A3A'


def test_a_card_with_only_a_swarm_row_stays_as_it_is_on_top():
    # 27B has only the swarm row (and a block): on top its swarm row is skipped, so it does nothing
    assert outcomes('27B1A3A') == ['27B1A3A']


# ---------------------------------------------------------------- the card data against the printed cards
# Spider check, Table C: (life, rows, feature, block) of every section as printed on the cards 24-27.

E = ENEMY
A = ALLY
R = rotate
S = swarm
PRINTED = {
24: dict(A=('healthy',[[S(hit(3,E),pull(3,A))],[hit(5,E),R()]],'venom',None),
         B=('healthy',[[S(hit(2,E),push(3,E))],[push(3,E),hit(2,E)]],'venom',None),
         C=('exhausted',[[S(heal(A))],[hit(INF,E)]],'webs',None),
         D=('wounded',[[S(pull(4,A),push(3,E))],[hit(3,E)],[resurrect(A)]],'venom',None)),
25: dict(A=('healthy',[[S(heal(A),R())],[push(3,E),hit(3,E)]],'venom',None),
         B=('healthy',[[S(hit(3,E),push(2,E))],[hit(5,E),R()]],'venom',None),
         C=('exhausted',[[S(push(3,E),pull(5,A))],[push(5,E),hit(2,E)]],'venom',None),
         D=('wounded',[[S(hit(5,E))],[hit(5,E)]],'webs',None)),
26: dict(A=('healthy',[[S(hit(INF,E))],[pull(4,A),hit(2,E),R()],[hit(5,E)]],'venom',None),
         B=('healthy',[[S(hit(4,E))],[push(INF,E),push(INF,E),push(INF,A),R()]],'webs',None),
         C=('exhausted',[[S(resurrect(A))],[heal(A),push(2,E)],[hit(4,E),push(4,E)]],'webs',None),
         D=('wounded',[[S(hit(3,E))],[pull(6,A),pull(6,A)]],'venom',None)),
27: dict(A=('healthy',[[S(hit(5,E))],[hit(3,E),R()],[push(3,E),push(3,E)],[resurrect(A)]],'webs',None),
         B=('healthy',[[S(hit(5,E),hit(5,E))]],'venom',[R()]),
         C=('exhausted',[[S(hit(INF,E))],[hit(5,E),pull(5,A)]],'venom',None),
         D=('wounded',[[S(hit(INF,E))],[hit(5,E),pull(5,A)]],'webs',None)),
}


def test_the_spider_cards_match_the_printed_cards():
    wrong = []
    for number, faces in PRINTED.items():
        for face, (life, rows, feature, shield) in faces.items():
            section = cards.CARDS[number].sections[face]
            if [list(row) for row in section.rows] != [list(row) for row in rows]:
                wrong.append(f'{number}{face} rows')
            if section.life != life:
                wrong.append(f'{number}{face} life')
            if set(section.features) != {feature}:
                wrong.append(f'{number}{face} feature')
            if ('shield' in section.reactions) != (shield is not None):
                wrong.append(f'{number}{face} block')
            elif shield is not None and list(section.reactions['shield']) != shield:
                wrong.append(f'{number}{face} block actions')
            if set(section.reactions) - {'shield'}:
                wrong.append(f'{number}{face} reaction')
    assert wrong == []
