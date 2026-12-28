"""
Damage with a choice of sections (rulebook 2.5, pp. 5-6 "Damage" and the "health distribution" of the pyromancer,
the werewolf and the blood demon): a card that is damaged rotates to a section with the next lower life level
(healthy -> wounded, wounded -> exhausted). If two sections have that level, the player may pick any of them
(errata E3: the player picks in every case), so every such section is a result.
"""
import cards
import deck
import handybrawl as hb
from cardmodel import EXHAUSTED, HEALTHY, WOUNDED

NEXT_LIFE = {HEALTHY: WOUNDED, WOUNDED: EXHAUSTED}


def test_damage_of_pyromancer_19b_offers_both_exhausted_sections():
    # Card 19 (pp. 17-19): B is wounded, C and D are exhausted. A hit on 19B may leave it in C or in D.
    d = deck.Deck('1A19B6A')
    results = hb.damage_card(d, 1)
    assert sorted(r.hash_str for r in results) == ['1A19C6A', '1A19D6A']


def test_a_hit_on_pyromancer_19b_reaches_the_menu_with_both_sections():
    d = deck.Deck('1A19B6A')
    hashes = {r.hash_str for r in hb.hit_deck(d, 1, 'any')}
    assert hashes == {'1A19C6A', '1A19D6A'}


def test_damage_of_a_card_with_one_next_section_gives_one_deck():
    # Card 1 (warrior): A and B are healthy, D is the only wounded section, C the only exhausted one.
    d = deck.Deck('6A1A2A')
    assert [r.hash_str for r in hb.damage_card(d, 1)] == ['6A1D2A']
    d = deck.Deck('6A1D2A')
    assert [r.hash_str for r in hb.damage_card(d, 1)] == ['6A1C2A']


def test_damage_of_an_exhausted_card_gives_no_deck():
    assert hb.damage_card(deck.Deck('6A1C2A'), 1) == []


def test_cards_1_to_18_have_exactly_one_next_lower_section_so_nothing_changes_for_them():
    # The choice appears only when two sections have the same level; the cards 1-18 never have it.
    for number in range(1, 19):
        c = cards.CARDS[number]
        for face in 'ABCD':
            life = c.sections[face].life
            if life in NEXT_LIFE:
                same_level = [f for f in 'ABCD' if c.sections[f].life == NEXT_LIFE[life]]
                assert len(same_level) == 1, (number, face)
                d = deck.Deck(f'6A{number}{face}')
                assert [r.hash_str for r in hb.damage_card(d, 1)] == [f'6A{number}{same_level[0]}']
