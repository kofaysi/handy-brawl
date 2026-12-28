"""
Hand-built tests for the rules of the werewolf (cards 28-32), see docs/rules/werewolf-check.md (R4-R10, C1-C20).
The expected decks are written by hand from the rulebook 2.5 pp. 25-28 and the printed cards,
not copied from the engine.
A deck is written from the top card down. Rotate turns A<->B and C<->D.

Cards used: the werewolf 28-32 (A, B, D = hero sections, C = monster section with a block), the ogre 7 (7A healthy,
no block; 7B healthy with a block -> rotate; 7D wounded), the warrior 1 (1B has a block, 1D is wounded) and two
made-up cards whose exhausted section C has a block (the example on p. 28).
"""
import pytest

import cards
import deck
import registry
from cardmodel import (ALLY, ANY, BOTH, ENEMY, EXHAUSTED, HEALTHY, HERO, INF, MONSTER, WOUNDED, card, claws, heal,
                       hit, inspire, maneuver, pull, push, quicken, delay, rotate, sec, teleport)


def hashes(decks):
    return sorted(d.hash_str for d in decks)


def play(hash_str, action, actor=0):
    return registry.play_action(deck.Deck(hash_str), action, actor)


@pytest.fixture
def blockers(monkeypatch):
    """91: a hero, 92: a monster; both have a block in their EXHAUSTED section C (the exhausted card of p. 28)."""
    for number, side in ((91, HERO), (92, MONSTER)):
        monkeypatch.setitem(cards.CARDS, number, card(
            number, 'made-up', side,
            sec('A', HEALTHY), sec('B', HEALTHY), sec('C', EXHAUSTED, shield=[rotate()]), sec('D', WOUNDED)))


# ---------------------------------------------------------------- Claws (p. 27, example p. 28)

def test_claws_example_p28_most_distant_first_and_the_exhausted_block_card_still_rotates(blockers):
    # p. 28: a werewolf monster on top, claws 3: the most distant target (the ogre 7A, a monster = enemy) is damaged
    # to 7D; the next one is a hero werewolf card (an enemy too): the player chooses its wounded section, 28C or 28D;
    # the closest one is exhausted: it cannot be damaged, but its block (a monster block: a must) turns the card.
    result = play('29C92C28A7A', claws(3, ENEMY))
    assert hashes(result) == ['29C92D28C7D', '29C92D28D7D']


def test_the_block_of_an_exhausted_hero_card_is_optional(blockers):
    # p. 27: the block "must (in case of MONSTER card) or may (in case of HERO card)" be used. An exhausted hero card
    # that does not block stays as it is, which is no new deck.
    assert hashes(play('29C91C', claws(1, ENEMY))) == ['29C91D']


def test_claws_on_a_hero_card_with_a_block_gives_both_results():
    # 1B is a healthy warrior with a block (rotate): the player blocks (1A) or lets it be damaged (1D, wounded).
    assert hashes(play('29C1B', claws(1, ENEMY))) == ['29C1A', '29C1D']


def test_claws_on_a_monster_card_with_a_block_must_use_the_block():
    assert hashes(play('28A7B', claws(1, ENEMY))) == ['28A7A']


def test_the_block_of_one_card_does_not_protect_another_target():
    # p. 27 "(The card with [block] does not prevent damage dealt to other cards targeted by [claws].)"
    # 7B (place 1) must block (7A); 7A (place 2) is damaged all the same (7D).
    assert hashes(play('28A7B7A', claws(2, ENEMY))) == ['28A7A7D']


def test_claws_hits_werewolf_monster_cards_when_the_hero_werewolf_is_on_top():
    # R2: 29C is a monster section = an enemy of the sun card 28A. Its block is a must (monster): 29C -> 29D.
    # 7A is damaged (7D). 30D is a sun card, an ally: not touched.
    assert hashes(play('28A29C7A30D', claws(3, ENEMY))) == ['28A29D7D30D']


def test_claws_ignores_the_own_faction():
    # 29D and 30A are sun cards like the top card 28A: no enemy, no result.
    assert play('28A29D30A', claws(3, ENEMY)) == []


def test_claws_range_is_counted_from_the_acting_card():
    # range 1 from the top card: only the place 1
    assert hashes(play('28A7A7A', claws(1, ENEMY))) == ['28A7D7A']
    # an inspired werewolf at the place 1: the card above it is not a target, the place 2 is the first one
    assert hashes(play('1A28A7A7A', claws(1, ENEMY), actor=1)) == ['1A28A7D7A']


def test_claws_infinite_range_reaches_the_whole_deck_behind_the_acting_card():
    assert hashes(play('28A7A7A7A', claws(INF, ENEMY))) == ['28A7D7D7D']


def test_claws_does_not_damage_an_exhausted_card_without_a_block():
    assert play('28A7C', claws(2, ENEMY)) == []


def test_claws_does_not_target_an_invulnerable_enemy():
    # the Invulnerability of 18B... 15 A has it? use the data: any enemy with the feature is skipped
    carrier = next((n, f) for n, c in cards.CARDS.items() if c.side == 'monster' and n < 33
                   for f, s in c.sections.items() if 'invulnerability' in s.features and s.life != 'exhausted')
    d = deck.Deck([[28, 'A'], [carrier[0], carrier[1]]])
    assert registry.play_action(d, claws(1, ENEMY)) == []


# ---------------------------------------------------------------- Heal, inspire, teleport colours (p. 27)

def test_a_black_heal_heals_an_enemy_card():
    # 28A heals an enemy: the moon card 29C (wounded, an enemy of a sun card) goes back to its starting section 29A.
    assert hashes(play('28A29C', heal(ENEMY))) == ['28A29A']


def test_a_black_heal_does_not_heal_an_ally():
    # 30D is a wounded sun card, an ally of 28A: a black heal leaves it.
    assert play('28A30D', heal(ENEMY)) == []


def test_a_white_heal_heals_a_card_of_either_side():
    assert hashes(play('28A30D29C', heal(ANY))) == ['28A30A29C', '28A30D29A']


def test_a_yellow_heal_heals_an_ally():
    assert hashes(play('28A30D29C', heal(ALLY))) == ['28A30A29C']


def test_a_black_inspire_may_target_any_enemy_card(monkeypatch):
    # p. 27: "You may target any enemy card in the deck (due to black icon background)". 92 is a made-up monster whose
    # only row is a rotate; 30D (a sun card, an ally of 28A) has rows of its own but is never inspired.
    monkeypatch.setitem(cards.CARDS, 92, card(
        92, 'made-up', MONSTER, sec('A', HEALTHY, [rotate()]), sec('B', HEALTHY), sec('C', EXHAUSTED),
        sec('D', WOUNDED)))
    assert hashes(play('28A30D92A', inspire(ENEMY))) == ['28A30D92B']
    # the inspired enemy may be any card behind the top card, here the closest one
    assert '28A92B30D' in hashes(play('28A92A30D', inspire(ENEMY)))


# ---------------------------------------------------------------- the printed cards (werewolf-check.md, C1-C20)

E, A, W = ENEMY, ALLY, ANY
R = rotate
PRINTED = {
    28: dict(A=('healthy', [[delay(1, A), heal(E)], [maneuver(), inspire(E), maneuver()],
                            [hit(INF, A), quicken(1, E)]], None),
             B=('exhausted', [[inspire(E), heal(W)], [teleport(E)]], None),
             C=('wounded', [[claws(3, E), R()]], [R()]),
             D=('wounded', [[delay(2, A), R()], [quicken(2, E)], [maneuver()]], None)),
    29: dict(A=('healthy', [[hit(INF, A), quicken(1, E)], [delay(1, W), quicken(1, W), maneuver()],
                            [inspire(E), quicken(2, W)]], None),
             B=('exhausted', [[maneuver(), quicken(2, E), inspire(E)], [heal(W)]], None),
             C=('wounded', [[claws(3, E), R()], [pull(INF, E), hit(1, E), hit(1, E), hit(1, E)]], [R()]),
             D=('wounded', [[inspire(E), maneuver(), R()], [delay(2, A), quicken(2, E)]], None)),
    30: dict(A=('healthy', [[quicken(2, E), quicken(2, E), inspire(E)], [delay(1, A), hit(INF, A)]], None),
             B=('exhausted', [[maneuver(), quicken(2, E), inspire(E)], [heal(W), inspire(E)]], None),
             C=('wounded', [[hit(2, E), hit(2, E), R()], [claws(4, E)]], [R()]),
             D=('wounded', [[maneuver(), heal(W), R()], [delay(1, A), quicken(1, E)], [teleport(BOTH)]], None)),
    31: dict(A=('healthy', [[heal(E), maneuver()], [quicken(2, E), delay(2, A), inspire(E)],
                            [hit(INF, A), quicken(1, E)]], None),
             B=('exhausted', [[teleport(E), inspire(E)], [teleport(BOTH), maneuver()]], None),
             C=('wounded', [[hit(2, E), hit(2, E), push(2, E), R()], [hit(INF, E), hit(INF, E)]], [R()]),
             D=('wounded', [[heal(E), R()], [teleport(BOTH), maneuver()], [hit(INF, A), delay(1, E)]], None)),
    32: dict(A=('healthy', [[teleport(E), inspire(E)], [maneuver(), heal(E), R()], [hit(INF, A), delay(1, E)]], None),
             B=('exhausted', [[hit(INF, A), inspire(E), maneuver()], [quicken(1, W), delay(1, W)]], None),
             C=('wounded', [[pull(6, E), hit(3, E), hit(3, E), hit(3, E), R()], [hit(INF, E)]], [R()]),
             D=('wounded', [[inspire(E), inspire(E), delay(1, W)], [teleport(E), maneuver()], [heal(E), R()]], None)),
}


def test_the_werewolf_cards_match_the_printed_cards():
    wrong = []
    for number, faces in PRINTED.items():
        for face, (life, rows, shield) in faces.items():
            section = cards.CARDS[number].sections[face]
            if [list(row) for row in section.rows] != [list(row) for row in rows]:
                wrong.append(f'{number}{face} rows')
            if section.life != life:
                wrong.append(f'{number}{face} life')
            if section.features:
                wrong.append(f'{number}{face} feature')
            if ('shield' in section.reactions) != (shield is not None):
                wrong.append(f'{number}{face} block')
            elif shield is not None and list(section.reactions['shield']) != shield:
                wrong.append(f'{number}{face} block actions')
            if set(section.reactions) - {'shield'}:
                wrong.append(f'{number}{face} reaction')
            if section.side != ('monster' if face == 'C' else None):
                wrong.append(f'{number}{face} side')
    assert wrong == []
