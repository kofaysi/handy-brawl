"""
The animal cards of the Beastmaster (rulebook 2.5, pp. 31-33; docs/rules/beastmaster-check.md R3-R7).

p. 31: "all 4 sections of animal cards have an empty paw icon" and the animal cards "start the game exhausted and will
never change that state". Rulings of the user (2026-12-28): D2 a maneuver may rotate an animal card (its life stays
exhausted), a resurrect may not take one; D4 an animal card on top may play its plain row or no row, never an assist
row, then it goes to the bottom.

The printed cards 37-41 (cards.py, Task 9) are checked and played at the end of this file. The other tests use small
made-up cards with the numbers 37-41, put into cards.CARDS with monkeypatch: 37-39 like the printed hero cards (A and B
healthy, C wounded, D exhausted), 40 and 41 as animal cards (four exhausted sections). The expected decks are worked out
by hand from the rules above.

The action assists (pp. 31-32, beastmaster-check.md R8-R15, "The data shape of the assists"): an action placeholder
`slot_action()` of a Beastmaster row may become the action of one `assist_action(cost, action)` row of an animal card
that is not on top; the animal card pays the cost first (rotate A<->B, C<->D or flip A<->C, B<->D), then the action is
an action of the Beastmaster card (optional, E41). An animal card assists at most once per turn (`Deck.assisted`).

The reaction assists (pp. 32-33, R16-R18): the reaction placeholder of a Beastmaster section is its reaction `slot`
(`sec(..., slot=[slot_action(), rotate()])`); an animal section offers `assist=[assist_reaction(cost, 'shield' or
'dodge')]`. Filled with a block it protects any ally card in range of a hit (p. 33: 38 protects 37); filled with a dodge
only the card itself. The cost is paid first, then the row of the placeholder is played. User D3: the action that fills
a slot of that row cannot reach the cards above the reacting card, but an animal card above it may assist.
"""
import io

import pytest

import cardmodel as cm
import cards
import compare
import deck
import display
import game
import handybrawl as hb
from cardmodel import (ALLY, ANY, ENEMY, EXHAUSTED, HEALTHY, MONSTER, WOUNDED, arrow, card, claws, delay, flip, hit,
                       inspire, quicken, rotate, sec, teleport, validate_card)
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


# ---------------------------------------------------------------- action assists (Task 7)
# The made-up monster card 43 (helper `monster`): A healthy, C wounded, B and D exhausted. A first damage turns 43 A to
# 43 C; a second one to 43 B or 43 D (the player picks the section, E3).

def assisted_by(hash_str, wanted):
    """The `assisted` numbers of the outcome of the turn of `hash_str` whose hash is `wanted`."""
    return [d.assisted for d in hb.play_card(deck.Deck(hash_str)) if d.hash_str == wanted]


def test_slot_and_assist_rows_are_valid_card_data():
    assert cm.amount_kind('free') == cm.amount_kind('rotate') == cm.amount_kind('flip') == 'cost'
    assert cm.slot_action() == cm.Action('slot action')
    assert cm.assist_action('rotate', claws(2, ENEMY)) == cm.Action('assist action', 'rotate', None,
                                                                    (claws(2, ENEMY),))
    # D1 (40 D row 1, 41 D row 3): no cost, then a mandatory rotate of the animal card after the filled action
    assert cm.assist_action('free', claws(3, ENEMY), then='rotate').then == (claws(3, ENEMY), rotate())
    beast_card = card(37, 'beastmaster', 'hero', A=sec('A', HEALTHY, [cm.slot_action(), cm.slot_action(), rotate()]),
                      B=sec('B', HEALTHY), C=sec('C', WOUNDED), D=sec('D', EXHAUSTED))
    animal_card = card(40, 'beastmaster', 'hero',
                       A=sec('A', EXHAUSTED, [cm.assist_action('rotate', claws(2, ENEMY))],
                             [cm.assist_action('free', hit(1, cm.ANY))], [flip()]),
                       B=sec('B', EXHAUSTED), C=sec('C', EXHAUSTED),
                       D=sec('D', EXHAUSTED, [cm.assist_action('free', claws(3, ENEMY), then='rotate')]))
    assert validate_card(beast_card) == []
    assert validate_card(animal_card) == []
    # a cost that is not free, rotate or flip is refused; an assist offers exactly one action
    bad = card(40, 'beastmaster', 'hero',
               A=sec('A', EXHAUSTED, [cm.Action('assist action', 'pay', None, (hit(1, ENEMY),))],
                     [cm.Action('assist action', 'free', None, ())]),
               B=sec('B', EXHAUSTED), C=sec('C', EXHAUSTED), D=sec('D', EXHAUSTED))
    problems = validate_card(bad)
    assert any("'pay'" in p for p in problems)
    assert any('one action' in p for p in problems)


def test_a_slot_can_be_filled_by_an_action_assist_and_the_animal_pays_its_cost(monkeypatch):
    # p. 31-32: the placeholder becomes the action of the assist; the second arrow (rotate) is the cost, paid first by
    # the animal card (40 A -> 40 B). E41: the player may pay and then skip the action.
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [cm.slot_action()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('rotate', hit(2, ENEMY))]))
    monster(monkeypatch, 43)
    assert outcomes('37A40A43A') == sorted(['37A40A43A',    # no row
                                            '37A40B43A',    # 40 paid, the hit skipped
                                            '37A40B43C'])   # 40 paid, 37 hits 43 (range 2 from 37)
    hit_deck = next(d for d in hb.play_card(deck.Deck('37A40A43A')) if d.hash_str == '37A40B43C')
    assert hit_deck.assisted == (40,)
    # the rotation of the cost is marked as an assist (the menu shows 'assist ⟳ 1')
    assert any(e.kind == 'rotate' and e.card == 1 and e.reaction == 'assist' for e in hit_deck.actions)


def test_a_free_assist_does_not_rotate_the_animal_card(monkeypatch):
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [cm.slot_action()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('free', hit(2, ENEMY))]))
    monster(monkeypatch, 43)
    assert outcomes('37A40A43A') == sorted(['37A40A43A', '37A40A43C'])
    assert assisted_by('37A40A43A', '37A40A43C') == [(40,)]


def test_the_filled_action_is_the_action_of_the_beastmaster_card(monkeypatch):
    # R15: ranges are counted from the Beastmaster card, not from the animal card. Hit 1 enemy from 37 (place 0) reaches
    # place 1 only: 43 at place 2 is out of range (from 40 at place 1 it would be in range).
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [cm.slot_action()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('rotate', hit(1, ENEMY))]))
    monster(monkeypatch, 43)
    assert outcomes('37A40A43A') == sorted(['37A40A43A', '37A40B43A'])


def test_two_slots_of_one_row_need_two_different_animal_cards(monkeypatch):
    # p. 32: "If a player wants to fill 2 different placeholders coming from a single row with action/reaction assists,
    # those assists must come from 2 different animal cards!" Box: [slot][slot] may become [arrow][hit 1] (41 and 40)
    # but not [arrow][delay] (both 41). Here: 38 A "slot, slot, rotate"; 40 A offers hit 4 enemy (rotate cost);
    # 41 A offers hit 4 enemy and delay 1 enemy (both free). Deck 38A 40A 41A 43A 44A, the monsters at places 3 and 4.
    beast(monkeypatch, 38, A=sec('A', HEALTHY, [cm.slot_action(), cm.slot_action(), rotate()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('rotate', hit(4, ENEMY))]))
    animal(monkeypatch, 41, A=sec('A', EXHAUSTED, [cm.assist_action('free', hit(4, ENEMY))],
                                  [cm.assist_action('free', delay(1, ENEMY))]))
    monster(monkeypatch, 43)
    monster(monkeypatch, 44)
    result = outcomes('38A40A41A43A44A')
    # legal: none filled; one filled; 40 + 41 (40 is rotated to B)
    assert '38B40A41A43A44A' in result            # no slot filled, the rotate of 38 is a must
    assert '38B40A41A43C44A' in result            # one hit from 41
    assert '38B40A41A44A43A' in result            # the delay from 41: 43 and 44 change places
    assert '38B40B41A43C44C' in result            # hit 43 from 40, hit 44 from 41
    assert '38B40B41A44A43C' in result            # hit 43 from 40, then the delay from 41
    # not legal: both slots from 41 (hit + delay, or hit + hit): 40 would still be on A
    assert '38B40A41A44A43C' not in result
    assert '38B40A41A43C44C' not in result
    assert '38B40A41A43B44A' not in result and '38B40A41A43D44A' not in result
    # two hits on 43 are legal: one from 40 (rotated to B) and one from 41
    assert '38B40B41A43B44A' in result and '38B40B41A43D44A' in result


def test_the_same_deck_from_two_animal_cards_keeps_both_ways_open(monkeypatch):
    # 38 A: slot, slot. 40 A offers delay 1 ally (free) and hit 1 enemy (rotate cost); 41 A offers quicken 1 enemy
    # (free). Deck 38A 37A 43A 40A 41A: "delay 37" (40) and "quicken 43" (41) both give 38A 43A 37A ... Only after
    # the quicken of 41 may 40 still hit 43, now at place 1 (range 1 from 38): 43 A -> 43 C, 40 A -> 40 B. The other
    # order does not give it (before the swap no enemy is in range 1).
    beast(monkeypatch, 38, A=sec('A', HEALTHY, [cm.slot_action(), cm.slot_action()]))
    beast(monkeypatch, 37)
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('free', delay(1, ALLY))],
                                  [cm.assist_action('rotate', hit(1, ENEMY))]))
    animal(monkeypatch, 41, A=sec('A', EXHAUSTED, [cm.assist_action('free', cm.quicken(1, ENEMY))]))
    monster(monkeypatch, 43)
    assert '38A43C37A40B41A' in outcomes('38A37A43A40A41A')


def test_one_animal_card_cannot_assist_twice_in_a_turn(monkeypatch):
    # p. 33: "it must come from an animal card which hasn't yet assisted this turn". A turn is the whole activation of
    # the top card, an inspired card's nested activation included (R14). 37 A: slot, inspire ally; 38 A: slot. 40 A
    # offers hit 4 enemy (free). If 37 used 40, the inspired 38 finds no animal card that has not assisted.
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [cm.slot_action(), inspire(ALLY)]))
    beast(monkeypatch, 38, A=sec('A', HEALTHY, [cm.slot_action()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('free', hit(4, ENEMY))]))
    monster(monkeypatch, 43)
    # one hit on 43 (from 37, or from the inspired 38), never two
    assert outcomes('37A38A40A43A') == sorted(['37A38A40A43A', '37A38A40A43C'])


def test_filling_no_slot_is_always_a_result(monkeypatch):
    # p. 32: "the player may fill one, both or none of them". No animal card at all: the slot stays empty, the rotate is
    # still played.
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [cm.slot_action(), rotate()]))
    monster(monkeypatch, 43)
    assert outcomes('37A43A') == sorted(['37A43A', '37B43A'])
    assert hb.slot_action_deck(deck.Deck('37A43A'), cm.slot_action(), 0) == []
    # with an animal card that offers an action the empty slot is still a result
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('free', hit(4, ENEMY))]))
    assert outcomes('37A40A43A') == sorted(['37A40A43A', '37B40A43A', '37B40A43C'])


def test_an_assist_row_is_never_played_as_the_row_of_a_top_card(monkeypatch):
    # p. 32: "Those conditions can never be activated when the animal card is on top of the deck"; user D4: the plain
    # row (here flip) or no row.
    beast(monkeypatch, 37)
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('free', hit(4, ENEMY))], [flip()]))
    monster(monkeypatch, 43)
    assert outcomes('40A37A43A') == sorted(['40A37A43A', '40C37A43A'])
    # an animal card that is inspired is the top card of its tail: the same
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [inspire(ALLY)]))
    assert outcomes('37A40A43A') == sorted(['37A40A43A', '37A40C43A'])


def test_a_flip_cost_flips_the_animal_card_and_it_still_counts_as_used(monkeypatch):
    # p. 31-32 and spec doubt 3 (R10): a flip is the normal flip, A <-> C. 40 C offers a free hit too, but 40 has
    # assisted already: the second slot of 37 cannot use it.
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [cm.slot_action(), cm.slot_action()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('flip', hit(4, ENEMY))]),
           C=sec('C', EXHAUSTED, [cm.assist_action('free', hit(4, ENEMY))]))
    monster(monkeypatch, 43)
    assert outcomes('37A40A43A') == sorted(['37A40A43A', '37A40C43A', '37A40C43C'])
    flipped = next(d for d in hb.play_card(deck.Deck('37A40A43A')) if d.hash_str == '37A40C43A')
    assert any(e.kind == 'flip' and e.card == 1 and e.reaction == 'assist' for e in flipped.actions)
    # B <-> D
    animal(monkeypatch, 40, B=sec('B', EXHAUSTED, [cm.assist_action('flip', hit(4, ENEMY))]))
    assert outcomes('37A40B43A') == sorted(['37A40B43A', '37A40D43A', '37A40D43C'])


def test_the_animal_card_rotates_after_the_filled_action_also_when_it_is_skipped(monkeypatch):
    # D1 (40 D row 1): no cost; the claws 3 is the filled action (optional), then 40 rotates D -> C (a must).
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [cm.slot_action()]))
    animal(monkeypatch, 40, D=sec('D', EXHAUSTED, [cm.assist_action('free', claws(3, ENEMY), then='rotate')]))
    monster(monkeypatch, 43)
    assert outcomes('37A40D43A') == sorted(['37A40D43A', '37A40C43A', '37A40C43C'])
    skipped = next(d for d in hb.play_card(deck.Deck('37A40D43A')) if d.hash_str == '37A40C43A')
    assert skipped.assisted == (40,)
    assert any(e.kind == 'rotate' and e.card == 1 and e.reaction == 'assist' for e in skipped.actions)


def test_assisted_survives_an_inspire_and_is_cleared_when_the_card_goes_to_the_bottom(monkeypatch):
    # 37 A: inspire ally, then slot. The inspired 38 may use 40; then 37 cannot use 40 any more (copied back).
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [inspire(ALLY), cm.slot_action()]))
    beast(monkeypatch, 38, A=sec('A', HEALTHY, [cm.slot_action()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('free', hit(4, ENEMY))]))
    monster(monkeypatch, 43)
    assert outcomes('37A38A40A43A') == sorted(['37A38A40A43A', '37A38A40A43C'])
    assert assisted_by('37A38A40A43A', '37A38A40A43C') == [(40,)]

    # the deck state: copied, not hashed, not compared
    d = deck.Deck('37A38A40A43A')
    assert d.assisted == ()
    d.assisted = (40,)
    assert hb.make_copy(d).assisted == (40,)
    assert hb._tail(d, 1).assisted == (40,)
    assert d == deck.Deck('37A38A40A43A') and d.hash_str == '37A38A40A43A'

    # the turn ends: 37 goes to the bottom, the next turn starts with no animal card used
    def pick_the_hit(menu):
        return next(i for i in menu.candidates if menu.decks[i].hash_str == '37A38A40A43C')
    result = game.play(deck.Deck('37A38A40A43A'), pick_the_hit, max_turns=1)
    assert result.final.hash_str == '38A40A43C37A'
    assert result.final.assisted == ()


def test_the_menu_names_slots_and_assists():
    assert display.action_text(cm.slot_action()) == 'slot (an action assist)'
    assert display.action_text(cm.assist_action('rotate', claws(2, ENEMY))) == 'assist (cost ⟳ rotate) -> claws 2 enemy'
    assert display.action_text(cm.assist_action('free', hit(1, cm.ANY))) == 'assist -> ✱ hit 1 any'
    assert display.action_text(cm.assist_action('flip', hit(1, cm.ANY))) == 'assist (cost ↩ flip) -> ✱ hit 1 any'
    assert (display.action_text(cm.assist_action('free', claws(3, ENEMY), then='rotate'))
            == 'assist -> claws 3 enemy, then ⟳ rotate')


def test_cards_1_to_36_are_unchanged():
    out = io.StringIO()
    assert compare.check(compare.BASELINE_DIR, 'random', 3, out) == 0, out.getvalue()


# ---------------------------------------------------------------- the fixes of the Task 7 review

def test_an_inspired_card_keeps_both_ways_to_the_same_deck_through_two_animal_cards(monkeypatch):
    # 37 A: inspire ally, then slot. The inspired 38 A: slot. 40 A offers hit 3 enemy (free) and hit 5 enemy (rotate
    # cost); 41 A offers hit 3 enemy (free). Deck 37A 38A 40A 41A 43A 44A. The inspired 38 (the top of its tail) reaches
    # 43 with hit 3 from 40 or from 41: the same cards, another animal card used. Only if 41 was used may 37 then use
    # 40's hit 5 (range 5 from 37: 43 and 44; hit 3 from 37 reaches no enemy): 40 A -> 40 B and 44 A -> 44 C.
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [inspire(ALLY), cm.slot_action()]))
    beast(monkeypatch, 38, A=sec('A', HEALTHY, [cm.slot_action()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('free', hit(3, ENEMY))],
                                  [cm.assist_action('rotate', hit(5, ENEMY))]))
    animal(monkeypatch, 41, A=sec('A', EXHAUSTED, [cm.assist_action('free', hit(3, ENEMY))]))
    monster(monkeypatch, 43)
    monster(monkeypatch, 44)
    result = outcomes('37A38A40A41A43A44A')
    assert '37A38A40A41A43C44A' in result   # the inspired 38 hits 43 (with 40 or 41)
    assert '37A38A40B41A43C44C' in result   # 38 with 41, then 37 with 40's hit 5 on 44
    assert '37A38A40B41A43B44A' in result   # 38 with 41, then 37 with 40's hit 5 on 43 again


def test_an_assist_in_a_verdancy_damage_row_counts_as_used_afterwards(monkeypatch):
    # 37 A: hit 1 enemy, then slot. 45 (made up): on damage, hit 1 enemy (p. 35: the row first, then the damage). Deck
    # 37A 45A 38A 40A 43A: 37 hits 45; its row hits 38 (the closest enemy below 45); 38 blocks with the assist of 40
    # (40 A -> 40 B, 38 A -> 38 B); then 45 takes the damage (45 C). 40 has assisted: the slot of 37 cannot use the hit
    # that 40 B offers.
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [hit(1, ENEMY), cm.slot_action()]))
    beast(monkeypatch, 38, A=sec('A', HEALTHY, slot=[cm.slot_action(), rotate()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, assist=[cm.assist_reaction('rotate', 'shield')]),
           B=sec('B', EXHAUSTED, [cm.assist_action('free', hit(4, ENEMY))]))
    monkeypatch.setitem(cards.CARDS, 45, card(45, 'verdancy', MONSTER, A=sec('A', HEALTHY, damage=[hit(1, ENEMY)]),
                                              B=sec('B', EXHAUSTED), C=sec('C', WOUNDED), D=sec('D', EXHAUSTED)))
    monster(monkeypatch, 43)
    result = outcomes('37A45A38A40A43A')
    assert '37A45C38C40A43A' in result       # 38 takes the hit of the row
    assert '37A45C38B40B43A' in result       # 38 blocks it with 40
    assert '37A45C38B40B43C' not in result   # 40 would assist twice
    blocked = [d for d in hb.play_card(deck.Deck('37A45A38A40A43A')) if d.hash_str == '37A45C38B40B43A']
    assert [d.assisted for d in blocked] == [(40,)]


# ---------------------------------------------------------------- reaction assists (Task 8)

def p33_cards(monkeypatch):
    """The cards of the example of p. 33 as printed (Table C): 37 A and 38 A have the reaction placeholder with the row
    "slot, rotate" (C1, C5; their rows are not needed here); 40 A and B (C13, C14), 41 A and B (C17, C18). 16 and 17 are
    the real vampire cards (17 C: hit 5 enemy / pull 5 ally; 16 A healthy, 16 C its only wounded section)."""
    beast(monkeypatch, 37, A=sec('A', HEALTHY, slot=[cm.slot_action(), rotate()]))
    beast(monkeypatch, 38, A=sec('A', HEALTHY, slot=[cm.slot_action(), rotate()]))
    animal(monkeypatch, 40,
           A=sec('A', EXHAUSTED, [cm.assist_action('rotate', claws(2, ENEMY))], [cm.assist_action('free', hit(1, ANY))],
                 [cm.assist_action('free', quicken(1, ALLY))], [flip()],
                 assist=[cm.assist_reaction('rotate', 'shield')]),
           B=sec('B', EXHAUSTED, [cm.assist_action('free', quicken(1, ALLY))], [rotate()]))
    animal(monkeypatch, 41,
           A=sec('A', EXHAUSTED, [cm.assist_action('rotate', arrow(1))], [cm.assist_action('free', delay(1, ENEMY))],
                 [flip()], assist=[cm.assist_reaction('rotate', 'dodge')]),
           B=sec('B', EXHAUSTED, [cm.assist_action('free', delay(1, ENEMY))], [rotate()]))


def test_example_p33_reaction_assist_then_action_assist_by_another_animal(monkeypatch):
    # beastmaster-check.md "The example of p. 33, step by step"
    p33_cards(monkeypatch)
    start = '17C41A37A38A40A16A'
    step3 = '17C41A37A38A40B16A'   # 38 uses the block of 40: 40 pays, A -> B; the damage to 37 is negated
    paid_41 = '17C41B37A38A40B16A'  # step 5: the slot of 38 is filled with the arrow of 41: 41 pays, A -> B
    step5 = '17C41B37A38A40B16C'   # the arrow from 38: bottom 3 = 38, 40, 16; 38 acts, 40 is exhausted: 16 A -> 16 C
    step6 = '17C41B37A38B40B16C'   # the rotate of 38
    step7 = '41B37A38B40B16C17C'   # 17 goes to the bottom

    # steps 2-6 as the block of 38 (place 3) against the hit on 37
    blocks = hb.reaction_results(deck.Deck(start), 3, 'shield')
    book = next(d for d in blocks if d.hash_str == step6)
    assert [d.hash_str for d in [book] + book.game()] == [step6, step5, paid_41, step3, start]
    assert book.assisted == (40, 41)
    events = [(e.kind, e.card, e.reaction) for d in [book] + book.game() for e in d.actions]
    assert events == [('rotate', 3, 'block'), ('hit', 5, None), ('rotate', 1, 'assist'), ('rotate', 4, 'assist')]

    # step 1-2: the whole turn of 17 offers the book's choice, the damage, and 37's own placeholder (block or dodge)
    result = outcomes(start)
    assert step6 in result
    assert '17C41A37C38A40A16A' in result     # 37 takes the damage (step 2: "Card 37 would receive damage")
    assert '17C41A37A38B40B16A' in result     # 38 blocks with 40, no slot filled
    assert '17C41B37A38B40B16A' in result     # 38 blocks with 40, the slot filled by 41's arrow, the arrow skipped
    assert '17C41A37B38A40B16A' in result     # 37 blocks with 40 itself
    assert '17C41B37B38A40A16A' in result     # 37 dodges with 41 (37 is the target)
    # 38 with the dodge of 41 is not offered: 38 is not the target (step 2)
    assert '17C41B37A38B40A16A' not in result
    # step 4: after the block of 40 only 41 offers its action assists (arrow, rotate cost; delay 1 enemy, free); the
    # quicken 1 ally of 40 B is not offered (40 has assisted)
    blocked = deck.Deck(step3)
    blocked.assisted = (40,)
    assert hb.assist_offers(blocked, 3, 'action') == [(1, cm.assist_action('rotate', arrow(1))),
                                                       (1, cm.assist_action('free', delay(1, ENEMY)))]
    blocked.assisted = ()
    assert (4, cm.assist_action('free', quicken(1, ALLY))) in hb.assist_offers(blocked, 3, 'action')

    # step 7: the turn ends, 17 goes to the bottom, every animal card may assist again
    def pick_the_book(menu):
        return next(i for i in menu.candidates if menu.decks[i].hash_str == step6)
    played = game.play(deck.Deck(start), pick_the_book, max_turns=1)
    assert played.final.hash_str == step7
    assert played.final.assisted == ()


def test_a_block_assist_negates_the_damage_and_the_animal_pays(monkeypatch):
    # p. 33 step 3. 43 A: hit 1 enemy, the target is 38. 38 A: the placeholder, then slot, rotate. 40 A: block (rotate).
    beast(monkeypatch, 38, A=sec('A', HEALTHY, slot=[cm.slot_action(), rotate()]),
          C=sec('C', WOUNDED, slot=[cm.slot_action()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, assist=[cm.assist_reaction('rotate', 'shield')]),
           C=sec('C', EXHAUSTED, assist=[cm.assist_reaction('flip', 'shield')]))
    monster(monkeypatch, 43, [hit(1, ENEMY)])
    assert outcomes('43A38A40A') == sorted(['43A38A40A',    # "do nothing" of the menu
                                            '43A38C40A',    # 38 takes the damage
                                            '43A38B40B'])   # 40 pays (A -> B), 38 blocks, then rotates
    blocked = next(d for d in hb.play_card(deck.Deck('43A38A40A')) if d.hash_str == '43A38B40B')
    assert blocked.assisted == (40,)
    assert {(e.kind, e.card, e.reaction) for e in blocked.actions} == {('rotate', 2, 'assist'), ('rotate', 1, 'block')}
    # 38 C: the row after the placeholder is only "slot" (no rotate); 40 C pays with a flip (C -> A)
    assert outcomes('43A38C40C') == sorted(['43A38C40C', '43A38D40C', '43A38C40A'])


def test_a_reaction_assist_cannot_come_from_the_same_animal_as_an_earlier_assist_of_the_turn(monkeypatch):
    # p. 33: "it must come from an animal card which hasn't yet assisted this turn". 37 A: slot, hit 2 any (white: also
    # its own cards); 40 A offers hit 4 enemy (free) and a block (rotate). Deck 37A 38A 40A 43A: the hit 2 can only
    # reach 38 (40 is exhausted). 38 may block it with 40 only if 40 did not fill the slot of 37 before.
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [cm.slot_action(), hit(2, ANY)]))
    beast(monkeypatch, 38, A=sec('A', HEALTHY, slot=[cm.slot_action(), rotate()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, [cm.assist_action('free', hit(4, ENEMY))],
                                  assist=[cm.assist_reaction('rotate', 'shield')]))
    monster(monkeypatch, 43)
    assert outcomes('37A38A40A43A') == sorted([
        '37A38A40A43A',   # no row
        '37A38C40A43A',   # slot empty, 37 hits 38
        '37A38B40B43A',   # slot empty, 37 hits 38, 38 blocks with 40
        '37A38A40A43C',   # 40 fills the slot: 37 hits 43; the hit 2 skipped
        '37A38C40A43C',   # 40 fills the slot, then 37 hits 38: no block, 40 has assisted
    ])
    # the deck state alone: an animal card in Deck.assisted offers nothing
    d = deck.Deck('43A38A40A')
    d.assisted = (40,)
    assert hb.reaction_results(d, 1, 'shield') == []


def test_the_assist_dodge_does_not_protect_another_card(monkeypatch):
    # p. 33: "[dodge] can only negate damage targeted at a card with [dodge] on it". 43 A: hit 2 enemy, the target is 37
    # (place 1); 38 (place 2) has the placeholder and 41 offers a dodge: 38 cannot dodge for 37.
    beast(monkeypatch, 37)
    beast(monkeypatch, 38, A=sec('A', HEALTHY, slot=[cm.slot_action(), rotate()]))
    animal(monkeypatch, 41, A=sec('A', EXHAUSTED, assist=[cm.assist_reaction('rotate', 'dodge')]))
    monster(monkeypatch, 43, [hit(2, ENEMY)])
    assert outcomes('43A37A38A41A') == sorted(['43A37A38A41A', '43A37C38A41A'])
    # the target itself may dodge with it: 38 A -> 38 B after 41 A -> 41 B
    assert outcomes('43A38A37A41A') == sorted(['43A38A37A41A', '43A38C37A41A', '43A38B37A41B'])


def test_the_assist_block_protects_any_ally_in_range_of_a_hit_but_only_its_own_card_against_claws(monkeypatch):
    # R16, p. 10: a hero block in range of the hit may negate it (38 protects 37 in the p. 33 example). Claws (p. 28
    # step 3) and the area damage (E23): only the block of the damaged card helps.
    beast(monkeypatch, 37)
    beast(monkeypatch, 38, A=sec('A', HEALTHY, slot=[cm.slot_action(), rotate()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, assist=[cm.assist_reaction('rotate', 'shield')]))
    monster(monkeypatch, 43, [hit(2, ENEMY)])
    assert outcomes('43A37A38A40A') == sorted(['43A37A38A40A', '43A37C38A40A', '43A37A38B40B'])
    # out of range: 38 at place 3, the hit 2 reaches places 1-2 only
    assert outcomes('43A37A40A38A') == sorted(['43A37A40A38A', '43A37C40A38A'])
    # claws 3: 37 and 38 are both damaged, the most distant first; 38 may block its own damage, never 37's
    monster(monkeypatch, 43, [claws(3, ENEMY)])
    assert outcomes('43A37A38A40A') == sorted(['43A37A38A40A', '43A37C38C40A', '43A37C38B40B'])


def test_the_action_of_a_reaction_row_cannot_reach_the_cards_above_the_reacting_card(monkeypatch):
    # User D3 (R17, E40): the reacting card is the top card for its row, so the filled action cannot target the cards
    # above it; an animal card above it may still assist (p. 33: 41 above 38). Deck 43A 44A 41A 38A 40A 45A: 43 hits 38
    # (44 is its ally, 41 exhausted); 38 blocks with 40 (40 A -> 40 B); the slot of 38 may take 41's delay 1 enemy
    # (rotate cost) or hit 1 any (free). Below 38 only 40 (exhausted) and 45 (the last card) are left: no target.
    beast(monkeypatch, 38, A=sec('A', HEALTHY, slot=[cm.slot_action(), rotate()]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, assist=[cm.assist_reaction('rotate', 'shield')]))
    animal(monkeypatch, 41, A=sec('A', EXHAUSTED, [cm.assist_action('rotate', delay(1, ENEMY))],
                                  [cm.assist_action('free', hit(1, ANY))]))
    monster(monkeypatch, 43, [hit(5, ENEMY)])
    monster(monkeypatch, 44)
    monster(monkeypatch, 45)
    result = outcomes('43A44A41A38A40A45A')
    assert '43A44A41A38B40B45A' in result       # the block, the slot empty
    assert '43A44A41B38B40B45A' in result       # 41 (above 38) pays, the delay finds no target
    assert '43A41B44A38B40B45A' not in result   # the delay may not move 44, above 38
    assert '43A44C41A38B40B45A' not in result   # the hit 1 counts from 38: 44 is not in range


def test_no_animal_card_no_reaction(monkeypatch):
    # R16: the placeholder alone is no reaction. No animal card, or one without a reaction assist (40 B): only damage.
    beast(monkeypatch, 38, A=sec('A', HEALTHY, slot=[cm.slot_action(), rotate()]))
    animal(monkeypatch, 40, B=sec('B', EXHAUSTED, [cm.assist_action('free', hit(1, ANY))]))
    monster(monkeypatch, 43, [hit(1, ENEMY)])
    assert outcomes('43A38A') == sorted(['43A38A', '43A38C'])
    assert outcomes('43A38A40B') == sorted(['43A38A40B', '43A38C40B'])
    assert hb.reaction_results(deck.Deck('43A38A40B'), 1, 'shield') == []
    # an animal card never reacts itself: its reaction assist is an offer, not a block
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, assist=[cm.assist_reaction('rotate', 'shield')]))
    assert hb.reaction_results(deck.Deck('43A40A38A'), 1, 'shield') == []
    # an animal card on top never assists (p. 32), also not a reaction of a card below it
    assert hb.assist_offers(deck.Deck('40A38A43A'), 1, 'reaction') == []
    assert hb.assist_offers(deck.Deck('43A40A38A'), 2, 'reaction') == [(1, cm.assist_reaction('rotate', 'shield'))]


def test_monster_block_rules_are_unchanged(monkeypatch):
    # p. 10: a monster MUST use the furthest block in range of a hero hit (ogre 6 A: block, rotate). 37 A: hit 2 enemy
    # on 7 A (place 1) or 6 A (place 2): the block of 6 negates it, no monster card is damaged. An animal card with a
    # block assist changes nothing: it helps hero cards only, and only through a placeholder.
    beast(monkeypatch, 37, A=sec('A', HEALTHY, [hit(2, ENEMY)]))
    animal(monkeypatch, 40, A=sec('A', EXHAUSTED, assist=[cm.assist_reaction('rotate', 'shield')]))
    assert outcomes('37A7A6A') == sorted(['37A7A6A', '37A7A6B'])
    assert outcomes('37A7A6A40A') == sorted(['37A7A6A40A', '37A7A6B40A'])


def test_reaction_assists_are_valid_card_data_and_have_a_menu_text(monkeypatch):
    assert cm.assist_reaction('rotate', 'shield') == cm.Action('assist reaction', 'rotate', 'shield')
    beast_card = card(37, 'beastmaster', 'hero', A=sec('A', HEALTHY, slot=[cm.slot_action(), rotate()]),
                      B=sec('B', HEALTHY), C=sec('C', WOUNDED, slot=[cm.slot_action()]), D=sec('D', EXHAUSTED))
    animal_card = card(40, 'beastmaster', 'hero',
                       A=sec('A', EXHAUSTED, assist=[cm.assist_reaction('rotate', 'shield')]), B=sec('B', EXHAUSTED),
                       C=sec('C', EXHAUSTED, assist=[cm.assist_reaction('flip', 'dodge')]), D=sec('D', EXHAUSTED))
    assert validate_card(beast_card) == []
    assert validate_card(animal_card) == []
    bad = card(40, 'beastmaster', 'hero', A=sec('A', EXHAUSTED, assist=[cm.assist_reaction('rotate', 'fire')]),
               B=sec('B', EXHAUSTED, [cm.assist_reaction('free', 'shield')]),
               C=sec('C', EXHAUSTED, assist=[hit(1, ANY)]), D=sec('D', EXHAUSTED))
    problems = validate_card(bad)
    assert any("'fire'" in p for p in problems)
    assert any('B row 0' in p and 'reaction assist' in p for p in problems)
    assert any('C assist' in p and 'reaction assist' in p for p in problems)

    assert display.action_text(cm.assist_reaction('rotate', 'shield')) == 'assist (cost ⟳ rotate) -> block'
    assert display.action_text(cm.assist_reaction('flip', 'dodge')) == 'assist (cost ↩ flip) -> dodge'
    monkeypatch.setitem(cards.CARDS, 37, beast_card)
    monkeypatch.setitem(cards.CARDS, 40, animal_card)
    assert display.describe_card([37, 'A']) == ('Playing 37A (beastmaster, healthy, '
                                                'slot (a block or dodge assist) -> slot (an action assist) ⟳):')
    assert display.describe_card([40, 'A']) == 'Playing 40A (beastmaster, exhausted, assist (cost ⟳ rotate) -> block):'


# ---------------------------------------------------------------- the printed cards 37-41 (Task 9)

# beastmaster-check.md Table C, read again from gamerules/2.5_-_a4.pdf (PDF page 9 = A/B, page 10 = C/D). Row 1 first;
# the lower half (B, D) upside down: row 1 is the row next to the health icon, its icons read from right to left.
# Every hit, heal and resurrect on 37-41 is white (any); quicken and delay are white on 37-38, black on 39 D and the
# animal cards, brown (ally) for the quicken 1 of card 40; maneuver is ally; teleport by its two colours.
# Notation: (life, slot row or None, rows, reaction assist or None); trap only on 41 D.
sA = cm.slot_action


def AA(cost, action, then=None):
    return cm.assist_action(cost, action, then)


PRINTED = {
    37: dict(A=('healthy', [sA(), rotate()], [[sA(), sA(), rotate()], [teleport(ENEMY), sA()], [teleport(ALLY), sA()]],
                None),
             B=('healthy', None, [[sA(), sA(), rotate()], [hit(2, ANY), sA()], [cm.maneuver(), arrow(1)]], None),
             C=('wounded', [sA()], [[sA(), hit(2, ANY)], [quicken(2, ANY), sA()], [cm.maneuver(), sA()]], None),
             D=('exhausted', None, [[hit(2, ANY), sA()], [sA(), sA()], [cm.maneuver(), cm.maneuver()]], None)),
    38: dict(A=('healthy', [sA(), rotate()], [[sA(), sA(), rotate()], [sA(), hit(2, ANY)], [delay(2, ANY), sA()]],
                None),
             B=('healthy', None, [[sA(), quicken(2, ANY)], [hit(2, ANY), sA()], [cm.maneuver(), rotate()]], None),
             C=('wounded', [sA()], [[sA(), hit(1, ANY)], [sA(), sA()], [teleport(ALLY)]], None),
             D=('exhausted', None, [[quicken(1, ANY), delay(1, ANY)], [sA(), sA()], [teleport(ENEMY), sA()]], None)),
    39: dict(A=('healthy', [sA(), rotate()], [[hit(2, ANY), sA(), rotate()], [teleport(ENEMY), sA()],
                                              [sA(), cm.maneuver()]], None),
             B=('healthy', None, [[cm.maneuver(), teleport(ALLY), rotate()], [teleport(ENEMY), sA()], [sA(), sA()]],
                None),
             C=('wounded', [sA()], [[sA(), cm.maneuver()], [arrow(1), sA()], [sA(), teleport(ALLY)]], None),
             D=('exhausted', None, [[quicken(2, ENEMY), sA(), delay(2, ENEMY)], [sA(), sA()], [teleport(ENEMY), sA()]],
                None)),
    40: dict(A=('exhausted', None, [[AA('rotate', claws(2, ENEMY))], [AA('free', hit(1, ANY))],
                                    [AA('free', quicken(1, ALLY))], [flip()]], ('rotate', 'shield')),
             B=('exhausted', None, [[AA('free', quicken(1, ALLY))], [rotate()]], None),
             C=('exhausted', None, [[AA('flip', claws(2, ENEMY))], [AA('free', hit(1, ANY))],
                                    [AA('free', quicken(1, ALLY))], [rotate()]], ('flip', 'shield')),
             D=('exhausted', None, [[AA('free', claws(3, ENEMY), then='rotate')], [AA('rotate', teleport(cm.BOTH))],
                                    [AA('free', hit(2, ANY))], [teleport(ALLY)]], ('rotate', 'shield'))),
    41: dict(A=('exhausted', None, [[AA('rotate', arrow(1))], [AA('free', delay(1, ENEMY))], [flip()]],
                ('rotate', 'dodge')),
             B=('exhausted', None, [[AA('free', delay(1, ENEMY))], [rotate()]], None),
             C=('exhausted', None, [[AA('flip', arrow(1))], [AA('flip', cm.heal(ANY))], [AA('free', delay(1, ENEMY))],
                                    [rotate()]], ('flip', 'dodge')),
             D=('exhausted', None, [[AA('rotate', arrow(1))], [AA('flip', cm.resurrect(ANY))],
                                    [AA('free', teleport(ENEMY), then='rotate')], [delay(1, ENEMY)]],
                ('rotate', 'dodge'))),
}


def test_the_beastmaster_cards_match_the_printed_cards():
    wrong = []
    for number, faces in PRINTED.items():
        c = cards.CARDS[number]
        if (c.name, c.side) != ('beastmaster', 'hero'):
            wrong.append(f'{number} name/side')
        assert validate_card(c) == [], number
        for face, (life, slot, rows, offer) in faces.items():
            section = c.sections[face]
            if [list(row) for row in section.rows] != [list(row) for row in rows]:
                wrong.append(f'{number}{face} rows')
            if section.life != life:
                wrong.append(f'{number}{face} life')
            trap = number == 41 and face == 'D'
            if section.features != (frozenset({'trap'}) if trap else frozenset()):
                wrong.append(f'{number}{face} feature')
            if section.props or section.side is not None:
                wrong.append(f'{number}{face} property/side')
            expected = {}
            if slot is not None:
                expected['slot'] = tuple(slot)
            if offer is not None:
                expected['assist'] = (cm.assist_reaction(*offer),)
            if section.reactions != expected:
                wrong.append(f'{number}{face} reaction')
    assert wrong == []


# ---------------------------------------------------------------- the real cards 37-41 in play (worked out by hand)

def test_the_quicken_of_40_moves_only_an_ally():
    # 40 A row 3: assist (free) -> quicken 1 ally (the brown stopwatch). 37 A row 1: slot, slot, rotate. Deck 37A 38A
    # 40A 16A: the quicken from 37 may move 40 (place 2) up over 38; 38 (place 1) cannot go to place 0. 16 is an enemy:
    # the brown colour never moves it. The second slot stays empty (40 has assisted, no 41), then 37 A -> 37 B.
    result = outcomes('37A38A40A16A')
    assert '37B40A38A16A' in result
    assert '37B38A16A40A' not in result


def test_the_claws_of_40d_then_the_animal_card_rotates_d1():
    # 40 D row 1: assist (free) -> claws 3 enemy, then 40 rotates (user D1, E37). 37 A row 1: slot, slot, rotate. Deck
    # 37A 40D 16A: the claws from 37 reach places 1-2: 40 is an exhausted ally, 16 A (healthy) -> 16 C (its only
    # wounded section). 40 D -> 40 C also when the claws is skipped. 37 A -> 37 B.
    result = outcomes('37A40D16A')
    assert '37B40C16C' in result   # claws, then 40 rotates
    assert '37B40C16A' in result   # claws skipped, 40 rotates anyway
    assert '37B40D16C' in result   # 40 D row 3: hit 2 any (free), no rotate


def test_an_animal_card_on_top_plays_its_printed_plain_row():
    # User D4 (R7): 40 A on top plays its plain row "flip" (40 A -> 40 C) or no row; 41 D its row "delay 1 enemy".
    assert outcomes('40A37A16A') == sorted(['40A37A16A', '40C37A16A'])
    assert outcomes('41D37A16A38A') == sorted(['41D37A16A38A', '41D37A38A16A'])


def test_the_trap_of_41d_damages_an_enemy_moved_over_it():
    # R21: 41 D has the trap. 38 D row 1: quicken 1 any, delay 1 any. Deck 38D 41D 16A: the quicken moves 16 A up over
    # 41 D: 16 A -> 16 C.
    assert '38D16C41D' in outcomes('38D41D16A')


def test_a_hero_hit_on_its_own_beastmaster_card_may_be_blocked_with_an_assist():
    # Provisional ruling (claude, 2026-12-28, beastmaster-check.md R25, E42): the book is silent; the engine lets a hero
    # block its own hit, so a white hit (any) on an own Beastmaster card also offers its slot block. 37 B row 2: hit 2
    # any, slot. Deck 37B 38A 40A 16A: the only target in range 2 is 38 (40 is exhausted). 38 blocks with the block of
    # 40 A (40 A -> 40 B), the slot of 38 stays empty (40 has assisted, no 41), 38 A -> 38 B; the slot of 37 stays
    # empty.
    result = outcomes('37B38A40A16A')
    assert '37B38C40A16A' in result   # 38 takes the hit
    assert '37B38B40B16A' in result   # 38 blocks with 40
    blocked = [d for d in hb.play_card(deck.Deck('37B38A40A16A')) if d.hash_str == '37B38B40B16A']
    assert [d.assisted for d in blocked] == [(40,)]
