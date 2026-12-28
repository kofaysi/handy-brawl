"""
The animal cards of the Beastmaster (rulebook 2.5, pp. 31-33; docs/rules/beastmaster-check.md R3-R7).

p. 31: "all 4 sections of animal cards have an empty paw icon" and the animal cards "start the game exhausted and will
never change that state". Rulings of the user (2026-12-28): D2 a maneuver may rotate an animal card (its life stays
exhausted), a resurrect may not take one; D4 an animal card on top may play its plain row or no row, never an assist
row, then it goes to the bottom.

The card data of the Beastmaster (37-41) is written in Task 9. These tests use small made-up cards with the numbers
37-41, put into cards.CARDS with monkeypatch: 37-39 like the printed hero cards (A and B healthy, C wounded, D
exhausted), 40 and 41 as animal cards (four exhausted sections). The expected decks are worked out by hand from the
rules above. The assist rows do not exist yet (Task 7), so the rule "an assist row is never played from the top" is
not tested here.
"""
import pytest

import cards
import deck
import game
import handybrawl as hb
from cardmodel import (ALLY, ENEMY, EXHAUSTED, HEALTHY, MONSTER, WOUNDED, card, flip, hit, rotate, sec, teleport,
                       validate_card)
from helpers import outcomes


@pytest.fixture(autouse=True)
def _fresh_status_cache(monkeypatch):
    # get_status keeps the life of (number, face) in a cache; the made-up cards change from test to test
    monkeypatch.setattr(hb, '_card_status', {})


def beast(monkeypatch, number, A=None, B=None, C=None, D=None):
    """A made-up Beastmaster card (37-39): A and B healthy, C wounded, D exhausted, no rows by default."""
    sections = {
        'A': A or sec('A', HEALTHY),
        'B': B or sec('B', HEALTHY),
        'C': C or sec('C', WOUNDED),
        'D': D or sec('D', EXHAUSTED),
    }
    monkeypatch.setitem(cards.CARDS, number, card(number, 'beastmaster', 'hero', **sections))


def animal(monkeypatch, number, A=None, B=None, C=None, D=None):
    """A made-up animal card (40, 41): all four sections exhausted, no rows by default."""
    sections = {
        'A': A or sec('A', EXHAUSTED),
        'B': B or sec('B', EXHAUSTED),
        'C': C or sec('C', EXHAUSTED),
        'D': D or sec('D', EXHAUSTED),
    }
    monkeypatch.setitem(cards.CARDS, number, card(number, 'beastmaster', 'hero', **sections))


def monster(monkeypatch, number, *rows):
    """A made-up monster card with the rows on every section A (healthy) and wounded C, B and D exhausted."""
    monkeypatch.setitem(cards.CARDS, number, card(
        number, 'verdancy', MONSTER,
        A=sec('A', HEALTHY, *rows), B=sec('B', EXHAUSTED), C=sec('C', WOUNDED, *rows), D=sec('D', EXHAUSTED)))


# ---------------------------------------------------------------- the card check

def _animal_card(number=40, **rows):
    return card(number, 'beastmaster', 'hero',
                A=sec('A', EXHAUSTED, *rows.get('A', ())), B=sec('B', EXHAUSTED), C=sec('C', EXHAUSTED),
                D=sec('D', EXHAUSTED))


def test_an_animal_card_with_four_exhausted_sections_is_a_valid_card():
    # p. 31: all four sections show the empty paw: face A is not healthy and not every life appears
    assert validate_card(_animal_card()) == []
    assert validate_card(_animal_card(A=[[flip()]])) == []


def test_an_animal_card_is_still_checked_like_any_other_card():
    broken = card(40, 'beastmaster', 'hero', A=sec('A', EXHAUSTED, features=['no such feature']),
                  B=sec('B', EXHAUSTED), C=sec('C', EXHAUSTED), D=sec('D', EXHAUSTED))
    assert any('unknown feature' in p for p in validate_card(broken))


def test_a_normal_card_without_a_healthy_face_a_is_still_refused():
    # one section that is not exhausted: the card is not an animal card, the old rules hold
    wounded_a = card(37, 'beastmaster', 'hero', A=sec('A', WOUNDED), B=sec('B', HEALTHY), C=sec('C', WOUNDED),
                     D=sec('D', EXHAUSTED))
    assert any('face A must be healthy' in p for p in validate_card(wounded_a))
    three_exhausted = card(37, 'beastmaster', 'hero', A=sec('A', EXHAUSTED), B=sec('B', EXHAUSTED),
                           C=sec('C', EXHAUSTED), D=sec('D', HEALTHY))
    problems = validate_card(three_exhausted)
    assert any('face A must be healthy' in p for p in problems)
    assert any('every life' in p for p in problems)
    # a normal card that is complete is fine
    assert validate_card(card(37, 'beastmaster', 'hero', A=sec('A', HEALTHY), B=sec('B', HEALTHY),
                              C=sec('C', WOUNDED), D=sec('D', EXHAUSTED))) == []


# ---------------------------------------------------------------- never a target

def test_an_animal_card_is_never_damaged(monkeypatch):
    # p. 6: "You cannot deal damage to cards that are already exhausted."; p. 31: they never change that state
    beast(monkeypatch, 37)
    animal(monkeypatch, 40)
    animal(monkeypatch, 41)
    for face in 'ABCD':
        d = deck.Deck(f'37A40{face}41{face}')
        assert hb.damage_card(d, 1) == []
        assert hb.damage_card(d, 2) == []


def test_heal_resurrect_and_teleport_do_not_change_an_animal_card_but_maneuver_may(monkeypatch):
    beast(monkeypatch, 37)
    beast(monkeypatch, 38)
    animal(monkeypatch, 40)

    # heal needs a wounded card: an animal card is exhausted, so it is never healed (38 C is)
    d = deck.Deck('37A40C38C')
    assert [x.hash_str for x in hb.revive_deck(d, 'heal', 'any')] == ['37A40C38A']

    # resurrect (the white icon takes any exhausted card, E5): 38 D yes, the animal card never (user D2)
    d = deck.Deck('37A40C38D')
    assert [x.hash_str for x in hb.revive_deck(d, 'resurrect', 'any')] == ['37A40C38A']
    assert [x.hash_str for x in hb.revive_deck(d, 'resurrect', 'ally')] == ['37A40C38A']
    # nothing to resurrect but an animal card: no result at all
    assert hb.revive_deck(deck.Deck('37A40C38A'), 'resurrect', 'any') == []
    assert hb.revive_deck(deck.Deck('37A40A38B'), 'resurrect', 'any') == []

    # teleport swaps two places, it changes no section: the animal card keeps its face (book: it is not protected)
    d = deck.Deck('37A40C38A')
    swapped = [x.hash_str for x in hb.teleport_deck(d, 'ally')]
    assert sorted(swapped) == sorted(['40C37A38A', '38A40C37A', '37A38A40C'])

    # a maneuver may rotate an animal card: its life stays exhausted (p. 12: "health doesn't increase"), user D2
    d = deck.Deck('37A40A38A')
    assert sorted(x.hash_str for x in hb.maneuver_deck(d)) == sorted(['37A40B38A', '37A40A38B'])


# ---------------------------------------------------------------- the loss

def test_a_deck_with_the_animal_cards_is_not_a_loss_at_the_start(monkeypatch):
    for n in (37, 38, 39):
        beast(monkeypatch, n)
    animal(monkeypatch, 40)
    animal(monkeypatch, 41)
    # 6 points of life in all (two per Beastmaster card): the animal cards count nothing
    start = hb.get_status(deck.Deck('37A38A39A40A41A'))
    assert start['hero'] == 3.0
    assert game.outcome_of({**start, 'monster': 1.0}) is None
    # a wounded Beastmaster card and the animal cards in any section: still alive
    assert hb.get_status(deck.Deck('37C38D39D40B41C'))['hero'] == 0.5
    # all three Beastmaster cards exhausted: a loss, whatever the animal cards show
    for animals in ('40A41A', '40B41C', '40D41D'):
        status = hb.get_status(deck.Deck(f'37D38D39D{animals}'))
        assert status['hero'] == 0.0
        assert game.outcome_of({**status, 'monster': 1.0}) == 'loss'


# ---------------------------------------------------------------- an animal card on top

def test_an_animal_card_on_top_may_play_its_plain_row_or_none_and_never_an_assist_row(monkeypatch):
    # user D4: the plain rows (40 A flip, 40 B rotate, 40 D teleport ally) are hero rows, played by the normal rules;
    # no row is always a result. The assist rows are not in the engine yet (Task 7): only the plain rows are tested.
    beast(monkeypatch, 37)
    beast(monkeypatch, 38)
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [flip()]), B=sec('B', EXHAUSTED, [rotate()]),
           D=sec('D', EXHAUSTED, [teleport(ALLY)]))
    # flip is mandatory when played (the "!"): 40 A -> 40 C, or no row at all
    assert outcomes('40A37A38A') == sorted(['40C37A38A', '40A37A38A'])
    # rotate: 40 B -> 40 A, or no row
    assert outcomes('40B37A38A') == sorted(['40A37A38A', '40B37A38A'])
    # teleport ally: any two of the three allies swap places (E4: the top card may be one of them), or no row
    assert outcomes('40D37A38A') == sorted(['37A40D38A', '38A37A40D', '40D38A37A', '40D37A38A'])
    # after its turn the card goes to the bottom of the deck like any top card
    d = deck.Deck('40A37A38A')
    flipped = next(x for x in hb.play_card(d) if x.hash_str == '40C37A38A')
    assert [list(c) for c in hb.back_shift(flipped.cards)] == [[37, 'A'], [38, 'A'], [40, 'C']]


# ---------------------------------------------------------------- the monster

def test_monster_hit_skips_animal_cards(monkeypatch):
    # p. 33: "The monster card on top performs an action [hit 5]. It ignores the first hero card, because it's an
    # exhausted animal card (41)." The closest non-exhausted enemy in range is 37 (place 2): 37 A -> 37 C.
    beast(monkeypatch, 37)
    beast(monkeypatch, 38)
    animal(monkeypatch, 40)
    animal(monkeypatch, 41)
    monster(monkeypatch, 43, [hit(5, ENEMY)])
    assert outcomes('43A41A37A38A40A') == sorted(['43A41A37C38A40A', '43A41A37A38A40A'])
    # only animal cards in range: nothing to hit, the monster stays as it is
    assert outcomes('43A41A40A') == ['43A41A40A']
