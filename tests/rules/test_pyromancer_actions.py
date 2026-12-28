"""
Hand-built tests for the rules of the pyromancer (cards 19-23), see docs/rules/pyromancer-check.md: the row ids
(R1...) are in the comments. The expected decks are written by hand from the rulebook 2.5 and the printed cards,
not copied from the engine. A deck is written from the top card down, e.g. '19A20B1A'.

Cards used: the fire reaction (a gold icon followed by a rotate) is printed on 19 A, 19 D, 20 B, 20 C, 21 B, 21 D,
22 A, 22 C, 23 A, 23 C. Card 19 A: row 1 "F2 heal heal rotate", row 2 "F1 maneuver maneuver delay 2 rotate",
row 3 "delay 1, quicken 1" (no cost). A paying card turns by its own reaction: B -> A, C -> D... (rotate: A<->B, C<->D).
"""
import re

import deck
import handybrawl as hb
from registry import play_action
from cardmodel import Action
from helpers import outcomes


def faces(hash_str):
    """The face of every card of a deck hash, by card number: '19B20A' -> {19: 'B', 20: 'A'}."""
    return {int(n): f for n, f in re.findall(r'(\d+)([ABCD])', hash_str)}


# ---------------------------------------------------------------- the cost and the fire reaction (pp. 17-18)

def test_fire_sources_are_the_other_allies_with_an_active_fire_reaction():
    # R2: 20B shows fire, 1A has none, 22B has none, 21B shows fire. The top card is never a source (R3).
    d = deck.Deck('19A20B1A22B21B')
    assert hb.fire_sources(d, 0) == [1, 4]


def test_the_top_card_cannot_pay_its_own_cost():
    # R3, p. 18 step 2: "the top card cannot use its own [fire] to pay the cost". 19A is the only card with fire:
    # no cost can be paid, so only row 3 (delay 1, quicken 1, no cost) can be played.
    result = outcomes('19A1D2A')
    assert result == ['19A1D2A', '19A2A1D']


def test_a_row_with_a_cost_that_cannot_be_paid_is_not_played():
    # R1: 20B is the only source. Row 1 of 19A needs 2 sources and cannot be played: the wounded 1D is not healed.
    for h in outcomes('19A20B1D2A'):
        assert faces(h)[1] != 'A', h      # 1D may be maneuvered to 1C (row 2), never healed to 1A
    # row 2 (cost 1) can be paid with 20B: 20B turns to 20A and 19A rotates to 19B (rotate is mandatory in the row)
    assert '19B20A1D2A' in outcomes('19A20B1D2A')


def test_cost_two_rotates_exactly_two_other_cards():
    # R1: 19B has row 1 "F3 ablaze, rotate" (needs 3 sources), row 2 "F2 hit 3, hit 3" and row 3 "delay 1, quicken 1,
    # rotate" (no cost). With two sources, 20C and 21D (exhausted, so no hit changes them), only row 2 pays:
    # 20C turns to 20D and 21D to 21C, both or none, never only one.
    result = outcomes('19B20C21D')
    for h in result:
        f = faces(h)
        assert (f[20] == 'D') == (f[21] == 'C'), h
    assert any(faces(h)[20] == 'D' and faces(h)[21] == 'C' for h in result)


def test_two_ways_to_pay_give_different_decks_when_three_cards_have_fire():
    # R1, p. 18 step 5: "There were 3 valid targets and player chose to pay with the 2 cards". Three sources
    # 20B, 21B, 22A; row 1 of 19A (F2) can be paid in 3 ways; the heals and the mandatory rotate can be skipped/done:
    # the decks with the heals skipped show the 3 ways (the top card is rotated: 19B).
    result = outcomes('19A20B21B22A1A')
    assert '19B20A21A22A1A' in result      # paid with 20B and 21B
    assert '19B20A21B22B1A' in result      # paid with 20B and 22A
    assert '19B20B21A22B1A' in result      # paid with 21B and 22A


def test_paid_cards_are_rotated_even_if_the_action_has_no_target():
    # R4, p. 18 step 6: once the cost is paid, the player may perform the actions. 19A row 1: "F2 heal heal rotate".
    # The sources 22C and 21D turn to 22D and 21C (exhausted): nothing is wounded, the heals find no target,
    # the cost is paid anyway and the mandatory rotate of 19A is done.
    assert '19B22D21C' in outcomes('19A22C21D')


def test_the_paid_cards_are_known_by_number_after_a_card_moves():
    # R5 (Task 4 needs it): a delay or a move later in the row changes the places of the cards. Deck.paid holds
    # the card numbers (not the places), and the next decks of the same row keep it.
    d = deck.Deck('20A21B22A1A')
    paid = hb.make_next(d)
    paid.paid = (21, 22)
    moved = play_action(paid, Action('delay', 1, 'any'))
    assert moved
    assert all(sorted(m.paid) == [21, 22] for m in moved)


def test_a_whole_row_leaves_no_paid_cards_in_its_results():
    # the row has ended: the result decks carry no paid cards into the next turn
    d = deck.Deck('20A21B22A')
    decks = hb.pay_fire_deck(d, Action('pay fire', 2, None, ()), 0)
    assert decks
    assert all(r.paid == () for r in decks)


def test_the_fire_reaction_rotation_is_marked_in_the_menu():
    # the paying card turns by its reaction: the event says reaction='fire' (shown as "fire ⟳ 1")
    d = deck.Deck('20A21B1A')
    result = hb.pay_fire_deck(d, Action('pay fire', 1, None, ()), 0)
    marked = [a for r in result for a in r.actions if a.kind == 'rotate' and a.reaction == 'fire']
    assert marked and all(a.card == 1 for a in marked)


# ---------------------------------------------------------------- fireball and ablaze (pp. 19-20)
# Fillers: ogre 7A and 9A (no active block in section A; hit: A -> D wounded -> C exhausted), vampire 15A (A -> C
# wounded -> D exhausted), warrior 3A (A -> D -> C). Pyromancer cards: A healthy, B wounded, C and D exhausted.
# 22A and 23A show the fire reaction, 21B too. Ogre 6A has a block (rotate A -> B), warrior 1B has a block (B -> A).

FIREBALL = Action('fireball', None, 'any')
ABLAZE = Action('ablaze', None, 'all')


def with_paid(hash_str, *numbers):
    """A deck in the middle of a row: the cards `numbers` have paid the fire cost."""
    d = deck.Deck(hash_str)
    d.paid = tuple(numbers)
    return d


def hashes(decks):
    return sorted(d.hash_str for d in decks)


def test_fireball_example_p19_damages_both_adjacent_cards_also_an_ally():
    # R5, p. 19: 22A paid the cost (place 2); the cards at the places 1 and 3 are damaged. 21A is an ally
    # (hero): 21A -> 21B. 7A is an ogre: 7A -> 7D. The paying card itself and the top card are not touched.
    d = with_paid('20B21A22A7A', 22)
    assert hashes(hb.fireball_deck(d, FIREBALL, 0)) == ['20B21B22A7D']


def test_fireball_never_damages_the_top_card():
    # R5, p. 19: "This effect doesn't damage the top card of the deck". 22A is at place 1, next to the top card.
    d = with_paid('20B22A7A3A', 22)
    assert hashes(hb.fireball_deck(d, FIREBALL, 0)) == ['20B22A7D3A']


def test_fireball_with_nothing_to_damage_gives_no_deck():
    d = with_paid('20B22A', 22)
    assert hb.fireball_deck(d, FIREBALL, 0) == []


def test_two_fireballs_need_two_different_paid_cards():
    # R6, p. 19: two fireballs "choose two different cards that were used to pay the cost"; the second one is
    # closer to the top than the first (Double actions, p. 9, E9). Deck: 0:23A 1:7A 2:21B 3:9A 4:22A 5:15A,
    # paid: 21B and 22A. Both: 22A (9A -> 9D, 15A -> 15C), then 21B (7A -> 7D, 9A -> 9C). One of them alone is a result
    # too (a hero action may be skipped). Never the same card twice.
    d = with_paid('23A7A21B9A22A15A', 21, 22)
    row = [FIREBALL, FIREBALL]
    assert hashes(hb.play_hero_row(d, row)) == sorted([
        '23A7D21B9D22A15A',     # only the fireball of 21B
        '23A7A21B9D22A15C',     # only the fireball of 22A
        '23A7D21B9C22A15C',     # both
    ])


def test_ablaze_example_p20_damages_all_cards_between_the_two_paid_cards():
    # R7, p. 20: 22A (place 1) and 23A (place 5) paid. Between them: 7A, 3A (an ally hero card, "this effect also
    # damages HERO cards", step 5) and 9A. 15A behind the paid card and the top card are not touched.
    d = with_paid('20A22A7A3A9A23A15A', 22, 23)
    assert hashes(hb.ablaze_deck(d, ABLAZE, 0)) == ['20A22A7D3D9D23A15A']


def test_ablaze_with_three_paid_cards_gives_one_deck_for_each_pair_and_section_choice():
    # R7: "Choose any two (different) cards ... used to pay". Paid: 22A (place 1), 21B (place 3), 23A (place 5).
    # Pairs (1,3): 7A -> 7D. (3,5): 9A -> 9D. (1,5): 7A -> 7D, 21B -> 21C or 21D (two exhausted sections), 9A -> 9D.
    d = with_paid('20A22A7A21B9A23A15A', 22, 21, 23)
    assert hashes(hb.ablaze_deck(d, ABLAZE, 0)) == sorted([
        '20A22A7D21B9A23A15A',
        '20A22A7A21B9D23A15A',
        '20A22A7D21C9D23A15A',
        '20A22A7D21D9D23A15A',
    ])


def test_ablaze_with_nothing_between_the_paid_cards_gives_no_deck():
    d = with_paid('20A22A23A', 22, 23)
    assert hb.ablaze_deck(d, ABLAZE, 0) == []


def test_ablaze_and_fireball_skip_invulnerable_cards():
    # p. 16: invulnerability "cannot be damaged at all (not even by area effects like Pyromancer's Ablaze)".
    # Vampire card 18A has it. Fireball: the card at place 1 is 18A, the other neighbour 7A is damaged.
    d = with_paid('20B18A22A7A', 22)
    assert hashes(hb.fireball_deck(d, FIREBALL, 0)) == ['20B18A22A7D']
    # Ablaze: 18A is between 22A and 23A, 7A is too.
    d = with_paid('20A22A18A7A23A', 22, 23)
    assert hashes(hb.ablaze_deck(d, ABLAZE, 0)) == ['20A22A18A7D23A']


def test_a_monster_block_is_mandatory_against_fireball_for_that_card_only():
    # R17, p. 20-21: "if a targeted enemy card has an active [block], that reaction must be activated ... to that
    # card only". 6A (ogre, block A -> B) is next to the paying card 22A; 3A is damaged anyway.
    d = with_paid('20B3A22A6A', 22)
    assert hashes(hb.fireball_deck(d, FIREBALL, 0)) == ['20B3D22A6B']


def test_a_hero_block_is_optional_against_fireball():
    # R17 (E8): the hero card 1B has a block (B -> A): both the damage (1B -> 1D) and the block are results.
    d = with_paid('20B22A1B', 22)
    assert hashes(hb.fireball_deck(d, FIREBALL, 0)) == ['20B22A1A', '20B22A1D']


def test_the_whole_row_with_cost_and_fireball_uses_the_cards_that_paid():
    # R5 through the cost: 20B row 2 is "F1 fireball". 22A (place 1) and 21B (place 3) have fire. Paying with
    # 21B (-> 21A) and fireball from it damages the places 2 and 4; paying with 22A (-> 22B) damages the place 2
    # (and not the top card).
    result = outcomes('20B22A7A21B9A')
    assert '20B22A7D21A9D' in result     # paid with 21B: 7A -> 7D and 9A -> 9D
    assert '20B22B7D21B9A' in result     # paid with 22A: 7A -> 7D
