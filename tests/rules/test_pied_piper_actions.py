"""
Hand-built tests for the rules of the Pied Piper (cards 55-59), see docs/rules/pied-piper-check.md: the row ids (R1...)
are in the comments. The expected decks are worked out by hand from the rulebook 2.5 (pp. 41-42) and the help card, not
copied from the engine. A deck is written from the top card down, e.g. '55A61C60A'.

The card data of the Piper and the Rats is written later (Task 6). Until then these tests use small made-up cards with
the numbers 55-61, put into cards.CARDS with monkeypatch. A made-up Piper card is a hero: A healthy, B healthy,
C exhausted, D wounded (as printed); a made-up monster has A healthy, B wounded, C and D exhausted.
"""
import pytest

import cards
import deck
import handybrawl as hb
from cardmodel import (ENEMY, EXHAUSTED, HEALTHY, HERO, MONSTER, WOUNDED, card, exhausted_count, hit, hypnosis, rotate,
                       sec)
from helpers import outcomes


@pytest.fixture(autouse=True)
def _fresh_status_cache(monkeypatch):
    # get_status keeps the life of (number, face) in a cache; the made-up cards change from test to test
    monkeypatch.setattr(hb, '_card_status', {})


def piper(monkeypatch, number, A=None, B=None, C=None, D=None):
    """A made-up Piper hero card: A and B healthy, C exhausted, D wounded, no rows by default."""
    sections = {
        'A': A or sec('A', HEALTHY),
        'B': B or sec('B', HEALTHY),
        'C': C or sec('C', EXHAUSTED),
        'D': D or sec('D', WOUNDED),
    }
    monkeypatch.setitem(cards.CARDS, number, card(number, 'pied-piper', HERO, **sections))


def monster(monkeypatch, number, A=None, B=None, C=None, D=None):
    """A made-up monster card: A healthy, B wounded, C and D exhausted, no rows by default."""
    sections = {
        'A': A or sec('A', HEALTHY),
        'B': B or sec('B', WOUNDED),
        'C': C or sec('C', EXHAUSTED),
        'D': D or sec('D', EXHAUSTED),
    }
    monkeypatch.setitem(cards.CARDS, number, card(number, 'test-monster', MONSTER, **sections))


def hypnotizer(monkeypatch, number=55):
    """A Piper card whose face A has the row 1: hypnosis."""
    piper(monkeypatch, number, A=sec('A', HEALTHY, [hypnosis()]))


# ---------------------------------------------------------------- Hypnosis, the target (R6, p. 41)

def test_hypnosis_can_target_only_an_exhausted_enemy(monkeypatch):
    # R6: 61 is a monster in its exhausted section C with the row "hit 1 enemy"; 60 is a healthy monster behind it.
    # Hypnosis may take 61 (it is exhausted) but not 60 (it is not). While hypnotized 61 is an ally of the Piper, so
    # its "hit 1 enemy" damages 60: healthy A -> wounded B.
    hypnotizer(monkeypatch)
    monster(monkeypatch, 61, C=sec('C', EXHAUSTED, [hit(1, ENEMY)]))
    monster(monkeypatch, 60)
    assert outcomes('55A61C60A') == ['55A61C60A', '55A61C60B']


def test_no_exhausted_enemy_gives_no_hypnosis(monkeypatch):
    # R6: 60 is not exhausted, so the row has no target: only "do nothing"
    hypnotizer(monkeypatch)
    monster(monkeypatch, 60, A=sec('A', HEALTHY, [hit(1, ENEMY)]))
    monster(monkeypatch, 61)
    assert outcomes('55A60A61A') == ['55A60A61A']


def test_an_exhausted_ally_cannot_be_hypnotized(monkeypatch):
    # R6: Hypnosis "can target only exhausted enemies": 56 C is an exhausted card of the Piper's own set
    hypnotizer(monkeypatch)
    piper(monkeypatch, 56, C=sec('C', EXHAUSTED, [hit(1, ENEMY)]))
    monster(monkeypatch, 60)
    assert outcomes('55A56C60A') == ['55A56C60A']


def test_an_invulnerable_exhausted_enemy_cannot_be_hypnotized(monkeypatch):
    # R6, p. 16: a card that shows Invulnerability cannot be targeted by an enemy action (card 51 of the Tangled Hair)
    hypnotizer(monkeypatch)
    monster(monkeypatch, 61, C=sec('C', EXHAUSTED, [hit(1, ENEMY)], features=('invulnerability',)))
    monster(monkeypatch, 60)
    assert outcomes('55A61C60A') == ['55A61C60A']


# ---------------------------------------------------------------- Hypnosis, allies and enemies (R7, p. 41)

def test_the_hypnotized_card_does_not_hit_the_piper_cards(monkeypatch):
    # R7: "it treats all the Pied Piper hero cards as allies". 61 C hits "1 enemy", range 1: only the card behind it
    # is in range, and it is 56, a card of the Piper. As a monster 61 would hit it (the control deck below): hypnotized
    # it does not, and nothing changes.
    hypnotizer(monkeypatch)
    piper(monkeypatch, 56)
    monster(monkeypatch, 61, C=sec('C', EXHAUSTED, [hit(1, ENEMY)]))
    monster(monkeypatch, 60)
    assert outcomes('55A61C56A60A') == ['55A61C56A60A']
    # the control: the same 61 C as the top card of a deck hits 56: healthy A -> wounded D
    assert outcomes('61C56A60A') == ['61C56A60A', '61C56D60A']


def test_the_hypnotized_card_hits_the_closest_enemy_in_its_own_range(monkeypatch):
    # R7: "all Pied Piper's enemies as enemies": 61 C hits "2 enemy", range counted from 61: the places 2 and 3 of the
    # deck are 56 (an ally while hypnotized, skipped) and 60 (a monster, an enemy): 60 A -> 60 B
    hypnotizer(monkeypatch)
    piper(monkeypatch, 56)
    monster(monkeypatch, 61, C=sec('C', EXHAUSTED, [hit(2, ENEMY)]))
    monster(monkeypatch, 60)
    assert outcomes('55A61C56A60A') == ['55A61C56A60A', '55A61C56A60B']


def test_the_card_is_a_monster_again_after_the_activation(monkeypatch):
    # R7: the change lasts only for the activation: no result deck keeps it
    hypnotizer(monkeypatch)
    monster(monkeypatch, 61, C=sec('C', EXHAUSTED, [hit(1, ENEMY)]))
    monster(monkeypatch, 60)
    results = hb.play_card(deck.Deck('55A61C60A'))
    assert all(result.lent is None for result in results)
    assert all(result.faction(1) == 'monster' for result in results)
    assert all(result.is_ally(1) is False for result in results)


def test_a_lent_faction_belongs_to_the_top_card_of_the_deck_only(monkeypatch):
    # R7: the faction that a deck "lends" to its top card makes that card an ally of the cards of that faction
    # and an enemy of its own set; the other cards keep their own
    piper(monkeypatch, 56)
    monster(monkeypatch, 61)
    monster(monkeypatch, 60)
    d = deck.Deck('61C56A60A')
    assert [d.faction(i) for i in range(3)] == ['monster', 'hero', 'monster']
    d.lent = 'hero'
    assert [d.faction(i) for i in range(3)] == ['hero', 'hero', 'monster']
    assert d.is_ally(1) and not d.is_ally(2)


# ---------------------------------------------------------------- Hypnosis, the activation (R6, R8)

def test_conditional_rows_are_skipped_while_hypnotized(monkeypatch):
    # R8: "the conditional rows are always skipped". 61 C has the row 1 "1 or more other exhausted allies -> hit 2
    # enemy" and the row 2 "hit 1 enemy". 56 C is exhausted and a Piper card: for the hypnotized 61 it is an ally, so
    # the condition would be met and 60 would be hit. The row is skipped; the row 2 hits no enemy in range 1 (56 is
    # an ally). Nothing changes.
    hypnotizer(monkeypatch)
    piper(monkeypatch, 56)
    monster(monkeypatch, 61, C=sec('C', EXHAUSTED, [exhausted_count(1, hit(2, ENEMY))], [hit(1, ENEMY)]))
    monster(monkeypatch, 60)
    assert outcomes('55A61C56C60A') == ['55A61C56C60A']
    # the control: as the top card of '61C62C56A' the same 61 C meets its condition (62 C is an exhausted monster
    # ally) and its "hit 2 enemy" hits the hero 56: healthy A -> wounded D
    monster(monkeypatch, 62)
    assert outcomes('61C62C56A') == ['61C62C56A', '61C62C56D']


def test_a_row_without_a_condition_is_played_after_a_skipped_conditional_row(monkeypatch):
    # R8: the first row is skipped, the second one is the first row that is not conditional: hit 3 enemy hits 60
    hypnotizer(monkeypatch)
    piper(monkeypatch, 56)
    monster(monkeypatch, 61, C=sec('C', EXHAUSTED, [exhausted_count(1, hit(1, ENEMY))], [hit(3, ENEMY)]))
    monster(monkeypatch, 60)
    assert outcomes('55A61C56C60A') == ['55A61C56C60A', '55A61C56C60B']


def test_the_cards_above_the_hypnotized_card_do_not_exist(monkeypatch):
    # R6, Inspire p. 13: the hypnotized card acts as the top card, the cards above it "didn't exist". 62 A is a monster
    # right above 61: it is not hit by "hit 1 enemy" (only the places behind 61 count): 60 is the one hit
    hypnotizer(monkeypatch)
    monster(monkeypatch, 62)
    monster(monkeypatch, 61, C=sec('C', EXHAUSTED, [hit(1, ENEMY)]))
    monster(monkeypatch, 60)
    assert outcomes('55A62A61C60A') == ['55A62A61C60A', '55A62A61C60B']


def test_the_hypnotized_card_stays_in_its_place_and_the_row_of_the_piper_goes_on(monkeypatch):
    # R6: "do not put the inspired card to the bottom of the deck, come back to the top card and continue": the
    # Piper's row is "hypnosis, rotate" (the rotate is mandatory): 55 turns A -> B with or without the hypnosis
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [hypnosis(), rotate()]))
    monster(monkeypatch, 61, C=sec('C', EXHAUSTED, [hit(1, ENEMY)]))
    monster(monkeypatch, 60)
    assert outcomes('55A61C60A') == ['55A61C60A', '55B61C60A', '55B61C60B']
