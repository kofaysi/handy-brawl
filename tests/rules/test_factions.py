"""
The side and the faction of a card follow the face that is up (rulebook 2.5, p. 25-26 "A Hero or a Monster?").

A werewolf card shows a sun health icon in its hero sections and a moon health icon in its monster sections. The hero
and the monster sections of the werewolf are enemies, and the werewolf monster and any other monster set are
enemies too.
Every other character keeps one side for all its sections.
"""
import glob
import json
import os

import pytest

import game
import handybrawl as hb
import simulate
from cards import CARDS
from deck import Deck

HERE = os.path.dirname(os.path.abspath(__file__))
BASELINES = sorted(glob.glob(os.path.join(HERE, '..', 'baseline', 'sim-seed2026-*.json')))


@pytest.mark.parametrize('number', [28, 29, 30, 31, 32])
def test_a_werewolf_card_in_section_c_is_a_monster_and_in_the_other_sections_a_hero(number):
    # p. 25: a sun health icon = hero card, a moon health icon = monster card; the wounded section C is the moon one
    assert Deck(f'{number}C').side(0) == 'monster'
    for face in 'ABD':
        assert Deck(f'{number}{face}').side(0) == 'hero'


def test_the_side_of_a_card_that_rotates_changes_with_its_face():
    d = Deck('28A6A')
    assert d.side(0) == 'hero'
    d.set_face(0, 'C')
    assert d.side(0) == 'monster'
    assert d.side(1) == 'monster'  # the ogre is a monster in all its sections


def test_the_other_characters_keep_one_side_in_all_their_sections():
    for number in range(1, 28):
        for face in 'ABCD':
            assert Deck(f'{number}{face}').side(0) == CARDS[number].side


def test_werewolf_hero_and_werewolf_monster_are_enemies():
    # p. 26: "Even though the hero and monster Werewolf sections come from the same set of cards, they are considered
    # to be enemies!"
    d = Deck('28A29C30D31C')
    assert [d.faction(i) for i in range(4)] == [
        'werewolf-hero', 'werewolf-monster', 'werewolf-hero', 'werewolf-monster']
    assert [d.is_ally(i) for i in range(4)] == [True, False, True, False]
    d = Deck('29C28A31C30D')
    assert [d.is_ally(i) for i in range(4)] == [True, False, True, False]


def test_werewolf_monster_and_another_monster_set_are_enemies():
    # p. 26: "What's more, Werewolf monster and any other monster set are considered to be enemies as well!"
    d = Deck('29C6A33A')
    assert d.faction(1) == 'monster' and d.faction(2) == 'monster'
    assert d.is_ally(0) and not d.is_ally(1) and not d.is_ally(2)
    d = Deck('6A29C')
    assert not d.is_ally(1)
    assert Deck('6A33A').is_ally(1)  # two monster sets that are not the werewolf stay allies, as today


def test_the_werewolf_hero_and_the_other_heroes_are_enemies_by_set():
    assert not Deck('28A1A').is_ally(1)
    assert Deck('1A10A').is_ally(1)  # as today: all the other heroes are allies


def test_the_faction_of_the_other_characters_is_their_side():
    for number in range(1, 28):
        assert Deck(f'{number}A').faction(0) == CARDS[number].side


def test_the_game_is_lost_when_all_non_exhausted_werewolf_cards_are_monsters():
    # p. 28: "... all non-exhausted Werewolf cards are currently in their Monster sections!" (the hero is defeated)
    lost = Deck('28C29C30B6A')  # 30 B is an exhausted hero section
    assert hb.get_status(lost)['hero'] == 0
    assert game.outcome_of(hb.get_status(lost)) == 'loss'
    going = Deck('28C29A30B6A')  # 29 A is a healthy hero section
    assert hb.get_status(going)['hero'] > 0
    assert game.outcome_of(hb.get_status(going)) is None


def test_a_werewolf_monster_section_counts_for_the_monster_life_not_the_hero_life():
    only_hero = hb.get_status(Deck('28A6A'))
    with_moon = hb.get_status(Deck('28C6A'))
    assert only_hero == {'hero': 1.0, 'monster': 1.0}
    assert with_moon == {'hero': 0.0, 'monster': 1.5}


def _baseline_hashes():
    for path in BASELINES:
        with open(path, encoding='utf-8') as f:
            for g in json.load(f)['games']:
                yield g['start']


def test_all_decks_of_characters_1_to_27_have_the_same_is_ally_as_before():
    hashes = list(_baseline_hashes())
    hashes += [simulate.random_deck_hash(7, i, ('warrior', 'ogre', 'huntress', 'vampire', 'pyromancer', 'spider'))
               for i in range(200)]
    assert len(hashes) >= 200
    for h in hashes:
        d = Deck(h)
        for face in ('A', 'B', 'C', 'D'):  # also the decks that the play reaches, with every face on top
            d2 = Deck([[number, face] for number, _ in d.cards])
            for i in range(len(d2)):
                old = CARDS[d2.cards[i][0]].side == CARDS[d2.cards[0][0]].side
                assert d2.is_ally(i) == old, (d2.hash if hasattr(d2, 'hash') else h, i)
