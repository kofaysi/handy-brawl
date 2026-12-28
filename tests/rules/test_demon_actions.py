"""
Hand-built tests for the rules of the blood demon (cards 33-36), see docs/rules/demon-check.md (R1-R13, C1-C16).
The expected decks are written by hand from the rulebook 2.5 pp. 29-30, the help card and the printed cards, not copied
from the engine. A deck is written from the top card down, e.g. '34A1A33C'. Rotate turns A<->B and C<->D.

The demon cards: A healthy (rage 0), B wounded, C and D exhausted; the rage counters (dots in the health icon):
33 B2 C2 D1, 34 B1 C2 D1, 35 B2 C2 D1, 36 B1 C2 D1. Fillers: the warrior 1-4 (hero; 1A, 2A, 3A healthy, 1B and 2B have a
block, 1C, 2C, 3C are exhausted, 1D, 2D, 3D wounded; 4A healthy with a block, 4C wounded, 4D exhausted), the vampire 18A
(invulnerable) and the pyromancer 19A (healthy; exhausted sections C and D).
"""
import cards
import deck
import handybrawl as hb
import registry
from cardmodel import (ALLY, ENEMY, EXHAUSTED, HEALTHY, INF, WOUNDED, Action, claws, death, hit, pull, push, rage_count,
                       rotate, void)
from helpers import outcomes

E, A = ENEMY, ALLY
R = rotate


def hashes(decks):
    return sorted(d.hash_str for d in decks)


# ---------------------------------------------------------------- the printed cards (C1-C16)

PRINTED = {
    33: dict(A=('healthy', 0, [[rage_count(3, pull(INF, E), hit(1, E), hit(1, E))], [rage_count(2, pull(INF, E), hit(1, E))],
                               [push(3, E), push(3, E)]], None),
             B=('wounded', 2, [[rage_count(3, pull(5, A), R())], [rage_count(2, pull(5, A), push(5, E))],
                               [hit(3, E), push(3, E)]], None),
             C=('exhausted', 2, [[rage_count(4, void())], [rage_count(2, hit(1, E), hit(2, E), hit(3, E))],
                                 [hit(2, E), hit(2, E), R()]], [R()]),
             D=('exhausted', 1, [[rage_count(4, death())], [rage_count(3, claws(4, E), R())], [pull(5, A), R()]], [R()])),
    34: dict(A=('healthy', 0, [[rage_count(5, death())], [rage_count(3, void())], [hit(INF, E)]], None),
             B=('wounded', 1, [[rage_count(4, void(), R())], [rage_count(2, hit(INF, E))], [claws(3, E)]], None),
             C=('exhausted', 2, [[rage_count(4, death())],
                                 [rage_count(3, pull(5, E), hit(1, E), hit(1, E), push(1, E))],
                                 [pull(5, E), hit(1, E), hit(1, E)]], [R()]),
             D=('exhausted', 1, [[rage_count(4, death())], [rage_count(2, hit(INF, E), push(INF, E), R())],
                                 [hit(INF, E), R()]], [R()])),
    35: dict(A=('healthy', 0, [[rage_count(5, claws(INF, E))], [rage_count(2, claws(4, E))], [claws(2, E)]], None),
             B=('wounded', 2, [[rage_count(4, claws(6, E), R())], [rage_count(3, claws(4, E), R())], [hit(INF, E)]], None),
             C=('exhausted', 2, [[rage_count(4, death())], [claws(3, E), R()]], [R()]),
             D=('exhausted', 1, [[rage_count(5, death())], [rage_count(3, hit(INF, E), hit(INF, E), R())],
                                 [hit(INF, E), R()]], [R()])),
    36: dict(A=('healthy', 0, [[rage_count(3, void())], [rage_count(2, hit(4, E), hit(4, E))], [hit(INF, E)]], None),
             B=('wounded', 1, [[rage_count(4, hit(INF, E), hit(INF, E), R())], [rage_count(3, hit(INF, E), R())],
                               [hit(4, E)]], None),
             C=('exhausted', 2, [[rage_count(5, death())], [rage_count(3, void())], [pull(5, A), R()]], [R()]),
             D=('exhausted', 1, [[rage_count(4, void())],
                                 [rage_count(3, pull(5, E), hit(1, E), pull(5, E), hit(1, E), R())],
                                 [pull(5, E), hit(1, E), R()]], [R()])),
}


def test_the_demon_cards_match_the_printed_cards():
    wrong = []
    for number, faces in PRINTED.items():
        assert cards.CARDS[number].side == 'monster'
        for face, (life, rage, rows, shield) in faces.items():
            section = cards.CARDS[number].sections[face]
            if [list(row) for row in section.rows] != [list(row) for row in rows]:
                wrong.append(f'{number}{face} rows')
            if section.life != life:
                wrong.append(f'{number}{face} life')
            if section.props.get('rage', 0) != rage:
                wrong.append(f'{number}{face} rage')
            if section.features:
                wrong.append(f'{number}{face} feature')
            if ('shield' in section.reactions) != (shield is not None):
                wrong.append(f'{number}{face} block')
            elif shield is not None and list(section.reactions['shield']) != shield:
                wrong.append(f'{number}{face} block actions')
            if set(section.reactions) - {'shield'}:
                wrong.append(f'{number}{face} reaction')
    assert wrong == []


def test_every_demon_card_is_healthy_wounded_exhausted_exhausted():
    # R1 / E20: A healthy, B wounded, C and D exhausted on all four cards, so a damaged card can always find a next life
    for number in (33, 34, 35, 36):
        lives = [cards.CARDS[number].sections[f].life for f in 'ABCD']
        assert lives == ['healthy', 'wounded', 'exhausted', 'exhausted'], number


def test_a_wounded_demon_card_may_be_damaged_to_either_exhausted_section():
    # R1, p. 29: "you may choose which section to rotate the card to": B -> C or D
    assert hashes(hb.damage_card(deck.Deck('1A33B'), 1)) == ['1A33C', '1A33D']
    assert hashes(hb.damage_card(deck.Deck('1A33A'), 1)) == ['1A33B']


# ---------------------------------------------------------------- the rage condition (R2-R5, p. 29-30)

def test_rage_total_counts_the_dots_of_the_other_demon_cards():
    # R3: 33C has 2 dots, 35D 1, 36B 1: 4 counters (the example of p. 30). The warrior has none.
    d = deck.Deck('34A1A33C35D36B')
    assert hb.rage_total(d, 0) == 4


def test_the_top_cards_own_rage_is_not_counted():
    # R3, p. 30 step 1: "even if there were any rage counters on the top card, they would not be counted"
    assert hb.rage_total(deck.Deck('35B34D'), 0) == 1      # 35B has 2 dots of its own: only 34D counts
    assert hb.rage_total(deck.Deck('34D35B'), 0) == 2


def test_the_rage_of_exhausted_and_healthy_cards_counts_alike():
    # R3: the dots are in the health icon of the active section, whatever its life: 33A 0, 33B 2, 33C 2, 33D 1
    assert [hb.rage_total(deck.Deck(f'34A33{f}'), 0) for f in 'ABCD'] == [0, 2, 2, 1]


def test_rage_of_cards_above_an_inspired_tail_counts():
    # R4 / E27: 36B (1 dot) is inspired; 33C (2 dots) is above it and 34D (1 dot) is below. Own dots do not count.
    d = deck.Deck('33C1A36B34D')
    tail = hb._tail(d, 2)
    assert tail.hash_str == '36B34D'
    assert hb.rage_total(tail, 0) == 3


def test_the_rage_of_another_monster_set_is_not_counted():
    # R13: the ogre is not a demon: only demon cards carry rage counters of the demon
    assert hb.rage_total(deck.Deck('34A7A33C'), 0) == 2


def test_the_condition_needs_x_or_more_counters():
    # R2: "X or more". 3 counters meet a 3+ condition, 2 do not.
    condition = rage_count(3, hit(INF, E))
    assert hb.rage_condition_deck(deck.Deck('34A1A33C35D'), condition, 0)    # 2 + 1 = 3: met, the hit is played
    assert hb.rage_condition_deck(deck.Deck('34A1A33C'), condition, 0) == []  # 2: not met


def test_example_p30_four_counters_are_not_enough_for_five_but_enough_for_three():
    # R5, p. 30: first row 5+ death (not met: the player does not lose), second row 3+ void (met: the closest
    # non-exhausted enemy, the warrior 1A, is exhausted). Row 3 is not played.
    assert outcomes('34A1A33C35D36B') == ['34A1A33C35D36B', '34A1C33C35D36B']


def test_not_enough_counters_for_any_condition_takes_the_next_row_without_condition():
    # R5: 2 counters: rows 1 (5+) and 2 (3+) are skipped, row 3 hits the closest non-exhausted enemy: 1A -> wounded 1D
    assert outcomes('34A1A33C') == ['34A1A33C', '34A1D33C']


def test_a_met_condition_that_changes_nothing_takes_the_next_row():
    # R5, p. 3: 35B has 4 counters (33C 2, 34D 1, 36D 1) so row 1 (4+: claws 6, rotate) and row 2 (3+: claws 4, rotate)
    # are met, but every enemy within 6 places is exhausted (1C, 2C, 3C): nothing changes. Row 3 (hit inf) wounds the
    # healthy warrior 4A far away: 4A -> 4C (wounded).
    assert outcomes('35B33C34D36D1C2C3C4A') == ['35B33C34D36D1C2C3C4A', '35B33C34D36D1C2C3C4C']
