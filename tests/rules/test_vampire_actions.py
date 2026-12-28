"""
Hand-built tests for the vampire (cards 15-18). See docs/rules/vampire-check.md: the test name is in the column "Test".

The expected decks are written by hand from the printed v2.5 cards (gamerules/2.5_-_a4.pdf, PDF page 3 = sides A/B of
cards 10-18, PDF page 4 = sides C/D) and from the rulebook 2.5 (the printed page is in each comment), not copied from
the engine. A deck is written from the top card down, e.g. '15A1A2A6A'.
Sections of the vampire: A, B healthy; C, D wounded or exhausted (the life is in each section).
Warrior 1: A healthy, D wounded, C exhausted. Ogre 6: A, B healthy, D wounded.
"""
import dataclasses

import cardmodel
import cards
import deck
import handybrawl as hb
from cardmodel import (Action, ENEMY, ALLY, INF, HEALTHY, WOUNDED, hit, pull, push, inspire, resurrect, rotate, flip,
                       exhausted_count, sec)
import simulate
from helpers import outcomes


# ---------------------------------------------------------------- the flip (R1)

def test_vampire_flip_turns_the_face_a_to_c_and_b_to_d_and_back():
    # R1, p. 14: "Flip THIS card along the long edge." The user decided: the top half stays the top half,
    # so the printed face A <-> C and B <-> D. The action is played on the card `actor` (here the top card).
    for start, expected in (('15A', '15C'), ('15B', '15D'), ('15C', '15A'), ('15D', '15B')):
        decks = hb.play_action(deck.Deck(start + '1A'), Action('flip', None, 'self'), 0)
        assert [d.hash_str for d in decks] == [expected + '1A'], start


def test_vampire_flip_turns_only_the_card_that_acts():
    # R1: the actor is the card at the index `actor`; the other cards stay as they are.
    decks = hb.play_action(deck.Deck('1A15A2A'), Action('flip', None, 'self'), 1)
    assert [d.hash_str for d in decks] == ['1A15C2A']


def test_vampire_flip_ends_the_row_of_15a_after_two_hits_of_range_1():
    # R1, p. 14 and p. 9. 15A row 1: hit 1 (black), hit 1 (black), flip. Deck 15A 1A 2A 6A: the closest hero
    # in range 1 is the warrior 1A (healthy). The first hit wounds it (1D), the second one exhausts it (1C),
    # then 15A flips to 15C (wounded). The vampire may also do nothing (the start deck).
    assert outcomes('15A1A2A6A') == sorted(['15C1C2A6A', '15A1A2A6A'])


def test_vampire_flip_of_an_inspired_card_turns_the_inspired_card_not_the_inspirer():
    # R1 + p. 15 (inspire: the inspired card acts as if the cards above it did not exist). 16A row 1: inspire
    # (the closest ally), rotate. Deck 16A 15A 1A 2A: the closest ally is 15A (place 1). 15A plays its row 1 from
    # its own place: hit 1, hit 1 on 1A (place 2 of the deck: 1A -> 1D -> 1C), then flip 15A -> 15C. Then the
    # inspirer 16A rotates to 16B. Nothing else changes.
    assert '16B15C1C2A' in outcomes('16A15A1A2A')


def test_vampire_flip_of_17d_follows_the_pull_5_of_its_row():
    # R1 + p. 9 (pull: the furthest ally card in range comes to the place next to the active card).
    # 17D row 1: pull 5 (green = ally), flip. Deck 17D 1A 2A 16A: the only ally is the vampire 16A (place 3);
    # it is pulled to place 1 (17D 16A 1A 2A) and 17D flips to 17B.
    assert '17B16A1A2A' in outcomes('17D1A2A16A')


# ---------------------------------------------------------------- card data (table C: C2, C6, C9, C16)

# The four sections of Task 10.2, written by hand from the printed v2.5 cards (PDF page 3 = sides A/B, PDF page 4 =
# sides C/D, checked at 400 dpi, bottom sections read upside down). 18 D row 1 is the exhaustion condition of
# Task 10.4 (R11: 2 or more other exhausted allies) and its feature stays heavy (C13 is Task 10.3).
PRINTED_V25_VAMPIRE = {
    # card 15 B: healthy; row 1: pull 3 ally, pull 3 ally; row 2: hit 3, hit 3, hit 3 (black), flip (C2)
    (15, 'B'): sec('B', HEALTHY, [pull(3, ALLY), pull(3, ALLY)], [hit(3, ENEMY), hit(3, ENEMY), hit(3, ENEMY), flip()]),
    # card 16 B: healthy; row 1: inspire, inspire (two in a row = the same card), rotate (C6)
    (16, 'B'): sec('B', HEALTHY, [inspire(ALLY), inspire(ALLY), rotate()]),
    # card 17 A: healthy; row 1: pull 3 (black), hit 1 (black), push 3 (black), rotate;
    # row 2: pull 5 (green), rotate (C9)
    (17, 'A'): sec('A', HEALTHY, [pull(3, ENEMY), hit(1, ENEMY), push(3, ENEMY), rotate()], [pull(5, ALLY), rotate()]),
    # card 18 D: wounded, heavy, block (no action after it); row 1: the condition exhausted 2+ (R11), resurrect x3,
    # rotate; row 2: hit inf (black) (C16)
    (18, 'D'): sec('D', WOUNDED, [exhausted_count(2, resurrect(ALLY), resurrect(ALLY), resurrect(ALLY), rotate())],
                   [hit(INF, ENEMY)], features=('heavy',), shield=[]),
}


def test_vampire_card_data_of_the_changed_sections_is_the_printed_v25_card():
    # C2, C6, C9, C16: cards.py must hold the printed v2.5 card.
    assert len(PRINTED_V25_VAMPIRE) == 4
    for (number, letter), expected in PRINTED_V25_VAMPIRE.items():
        assert cards.CARDS[number].sections[letter] == expected, f'{number}{letter}'


# ---------------------------------------------------------------- behaviour of the fixed data

def test_vampire_15b_row_2_hits_three_times_and_flips_to_15d():
    # C2 + R1, p. 9 (hit: the closest card in range X, a monster hits only enemies; hit 3 = range 3) and p. 14 (flip).
    # Deck 15B 1A 2A 3A. Row 1 (pull 3 ally, twice) has no ally to pull, so the monster plays row 2.
    # Hit 1: the closest enemy is 1A (place 1): 1A -> 1D. Hit 2: 1D -> 1C. Hit 3: 1C is exhausted, so the closest
    # card that can be hit is 2A (place 2, in range 3): 2A -> 2D. Then flip: 15B -> 15D (B <-> D). The last
    # icon was a plain rotate (15B -> 15A) before the fix. The only other outcome is "do nothing".
    assert outcomes('15B1A2A3A') == sorted(['15D1C2D3A', '15B1A2A3A'])


def test_vampire_17a_row_2_pulls_the_furthest_ally_in_range_5_and_rotates():
    # C9, p. 9 (pull: "Move the furthest card in range X behind the active one"). Deck 17A 16A 15C 18C: only monsters,
    # so row 1 (pull 3 enemy, hit 1, push 3) has no target (the rotate alone is no change). Row 2: pull 5 ally: the
    # furthest ally in range 5 is 18C (place 3): it goes behind the active card: 17A 18C 16A 15C. Then
    # 17A rotates to 17B. With the old data (hit 5 enemy) nothing could change.
    assert outcomes('17A16A15C18C') == sorted(['17B18C16A15C', '17A16A15C18C'])


def test_vampire_16b_two_inspires_in_a_row_activate_the_same_ally_twice():
    # C6, p. 15: "In case an action row has two or more consecutive inspire actions, they will target the same card."
    # Deck 16B 15C 1A 2A: the closest ally is 15C (wounded vampire). It acts as the top card, by the monster rules
    # (first row that changes something):
    #  1st activation, 15C row 1: hit 1, hit 1 on the closest enemy 1A (1A -> 1D -> 1C), then rotate: 15C -> 15D.
    #  2nd activation, the same card, now 15D (exhausted), row 1: push 3 (black): the closest enemy in range 3
    #  is 1C (place 1 from 15D): it goes to the bottom: 15D 2A 1C.
    # Then 16B rotates to 16A. One inspire (the old data) would end as 16A 15D 1C 2A.
    assert outcomes('16B15C1A2A') == sorted(['16A15D2A1C', '16B15C1A2A'])


# ---------------------------------------------------------------- Invulnerability (R10, C13)
# Book p. 16: "A card with that feature cannot be targeted by any enemy action and cannot be damaged at all (not even
# by area effects like Pyromancer's Ablaze). Allies can still target cards with Invulnerability feature."
# Printed: card 18 side A only (the diamond with a person). 18 B and 18 D really show the weight (heavy).
# Faces used (cards.py): hero 1A (row 1 hit 2 any; row 2 delay 2 any, rotate), 2A, 3A (row 1 quicken 2 any, rotate),
# 10A (huntress, trap; row 1 arrow, rotate); ogre 7D (wounded, no block, no feature; exhausted face 7C);
# vampire 15B (row 1 pull 3 ally, twice), 18A (healthy, invulnerability, block with no action; face after a hit 18D).
# The block of 18A always protects 18A itself when a hit is aimed at it (a monster block is a must, p. 10), so the
# tests of the damage also run with a copy of 18A without the block: then only the feature protects the card.

def _without_block(monkeypatch):
    """Card 18 side A as printed, but with no block: only the feature Invulnerability can protect it."""
    section = cards.CARDS[18].sections['A']
    monkeypatch.setitem(cards.CARDS[18].sections, 'A', dataclasses.replace(section, reactions={}))


def test_vampire_18a_has_invulnerability_and_18b_18d_stay_heavy():
    # C13, p. 16: printed 18 A = Invulnerability; 18 B and 18 D = heavy. 18 A keeps the block (no action after it).
    sections = cards.CARDS[18].sections
    assert sections['A'].features == frozenset({'invulnerability'})
    assert sections['A'].reactions == {'shield': ()}
    assert sections['B'].features == frozenset({'heavy'})
    assert sections['D'].features == frozenset({'heavy'})
    assert sections['C'].features == frozenset()
    assert 'invulnerability' in cardmodel.FEATURES
    assert cardmodel.validate_card(cards.CARDS[18]) == []


def test_vampire_hit_of_a_hero_does_not_target_18a(monkeypatch):
    # R10, p. 16 + p. 9. Deck 1A 18A 2A: 1A row 1 = hit 2 (white = any card). The cards in range 2 are 18A (place 1)
    # and the hero 2A (place 2). 18A is no target: the only hit is on 2A (2A -> 2D). Row 2 = delay 2, rotate:
    # nothing can be delayed (18A is no target, 2A is at the end), so only the rotate 1A -> 1B is left.
    # Outcomes: the hit (row 1 has no rotate), the rotate alone (row 2), and "do nothing" (the start deck).
    _without_block(monkeypatch)      # no block: only the feature may protect 18A
    outs = outcomes('1A18A2A')
    assert outs == sorted(['1A18A2D', '1B18A2A', '1A18A2A'])
    assert not [h for h in outs if '18D' in h or '18C' in h]


def test_vampire_the_block_of_18a_still_protects_other_monster_cards():
    # R10 + R9, p. 10: the block of 18A has no action, but it is a must for a hit on a monster card in its range.
    # Deck 1A 18A 7D: the hit 2 can only target 7D (18A is no target); the furthest monster block in range is 18A:
    # it negates the damage, so 7D stays 7D. Row 2: delay 2 on 7D is impossible (end of deck), the rotate gives 1B.
    outs = outcomes('1A18A7D')
    assert outs == sorted(['1B18A7D', '1A18A7D'])
    assert '1A18A7C' not in outs


def test_vampire_arrow_does_not_target_18a(monkeypatch):
    # R10, p. 16 + p. 9 (arrow: any one of the 3 bottom cards). Deck 10A 1A 18A: the cards in reach are 1A (place 1)
    # and 18A (place 2). An arrow on 1A is possible (a hero is a target too): 1A -> 1D. 18A is no target (no
    # outcome shows 18D or 18C). Row 1 = arrow, rotate: 10A -> 10B.
    _without_block(monkeypatch)
    outs = outcomes('10A1A18A')
    assert '10B1D18A' in outs
    assert not [h for h in outs if '18D' in h or '18C' in h]


def test_vampire_double_arrow_does_not_target_18a(monkeypatch):
    # R10. 12B row 1 = double arrow (two arrows on two different cards). Deck 12B 18A 7D 1A: the bottom 3 cards are
    # 18A, 7D, 1A. 18A is no target, so 7D (-> 7C) and 1A (-> 1D) may be hit, never 18A. Row 1 of 12B is the
    # double arrow alone (no rotate): both arrows give 12B 18A 7C 1D.
    _without_block(monkeypatch)
    outs = outcomes('12B18A7D1A')
    assert '12B18A7C1D' in outs
    assert not [h for h in outs if '18D' in h or '18C' in h]


def test_vampire_delay_and_quicken_of_a_hero_do_not_move_18a():
    # R10, p. 16 + p. 7 (delay / quicken: move ANY card). Only the cards that are no target move; 18A stays.
    # Delay 2 (white = any) on 3A 18A 7D 2A: 18A (place 1) is no target; 7D (place 2) goes 1 place down (it ends
    # at the bottom, 2A comes up); 2A (place 3) is at the end. Result: 3A 18A 2A 7D only.
    decks = hb.play_action(deck.Deck('3A18A7D2A'), Action('delay', 2, 'any'))
    assert [d.hash_str for d in decks] == ['3A18A2A7D']
    # Quicken 2 (white = any) on 3A 7D 2A 18A: 7D (place 1) is next to the active card (0 steps); 2A (place 2) goes
    # 1 place up; 18A (place 3) is no target. Result: 3A 2A 7D 18A only.
    decks = hb.play_action(deck.Deck('3A7D2A18A'), Action('quicken', 2, 'any'))
    assert [d.hash_str for d in decks] == ['3A2A7D18A']


def test_vampire_hero_push_and_pull_of_enemies_do_not_move_18a():
    # R10, p. 16 + p. 8. A hero action that pushes (closest enemy to the bottom) or pulls (furthest enemy behind the
    # active card) an enemy: 18A is no target. Deck 3A 18A 7D 2A: push 3 enemy: 18A (place 1, the closest) is no
    # target, so the closest target is 7D (place 2): 3A 18A 2A 7D. Pull 3 enemy on 3A 7D 2A 18A: 7D is next to the
    # active card already (no change); 18A (the furthest) is no target: no deck at all.
    pushed = hb.move_deck(deck.Deck('3A18A7D2A'), 3, 'enemy')
    assert [d.hash_str for d in pushed] == ['3A18A2A7D']
    assert hb.move_deck(deck.Deck('3A7D2A18A'), -3, 'enemy') == []


def test_vampire_teleport_of_a_hero_does_not_swap_18a():
    # R10, p. 16 (teleport swaps two cards; a teleport that swaps an enemy card targets it). Deck 3A 18A 7D 2A:
    # teleport enemy (two enemy cards): the only two enemies are 18A and 7D: 18A is no target: no swap at all.
    # Teleport both (one enemy, one ally): the active card 3A may be swapped (E4), so the pairs 7D-3A and 7D-2A
    # (the pairs with 18A would swap 18A): 7D 18A 3A 2A and 3A 18A 2A 7D.
    assert hb.teleport_deck(deck.Deck('3A18A7D2A'), 'enemy') == []
    swapped = sorted(d.hash_str for d in hb.teleport_deck(deck.Deck('3A18A7D2A'), 'both'))
    assert swapped == ['3A18A2A7D', '7D18A3A2A']


def test_vampire_allies_may_target_18a_pull_ally_brings_it_next_to_the_active_card():
    # R10, p. 16: "Allies can still target cards with Invulnerability feature." 15B row 1 = pull 3 ally (twice).
    # Deck 15B 1A 2A 18A: the furthest ally in range 3 is 18A (place 3): it goes behind the active card:
    # 15B 18A 1A 2A. The second pull has the card there already. The vampire may also do nothing.
    assert outcomes('15B1A2A18A') == sorted(['15B18A1A2A', '15B1A2A18A'])


def test_vampire_trap_does_not_damage_18a_pulled_over_it(monkeypatch):
    # R10 + R13, p. 13 and p. 16 ("cannot be damaged at all"). Deck 15B 10A 1A 18A: 15B pulls its ally 18A
    # (place 3) 2 places up: step 1 passes 1A (no trap), step 2 passes the trap card 10A of the enemy hero.
    # Without the feature that is 1 damage (18A -> 18D); 18A is invulnerable: no damage: 15B 18A 10A 1A.
    # Checked with a copy of 18A without the block too (a block would negate the damage in any case).
    assert '15B18A10A1A' in outcomes('15B10A1A18A')
    _without_block(monkeypatch)
    outs = outcomes('15B10A1A18A')
    assert '15B18A10A1A' in outs
    assert not [h for h in outs if '18D' in h or '18C' in h]


# ---------------------------------------------------------------- the condition Exhaustion (R11, R12, C13, C14, C16)
# Book p. 16: "Conditional icons - Red Background. Activate, if enough exhausted cards. ... The condition is met only if
# X or more OTHER [exhausted] ally cards are present in the deck." The red icon of cards 18 A, 18 B, 18 D shows "2+".
# p. 10: a monster "must activate the first row of actions for which the condition is met" and the row must change at
# least 1 other card; else the next row. p. 14 (resurrect): the closest exhausted ally card goes to its section A.
# p. 15 (inspire, steps 3-5) and p. 5 (nested activations): the cards above an inspired card still count for the
# condition, but the resurrects only reach the cards below the active card.
# Faces used (cards.py): 15 A healthy, 15 D exhausted; 16 D exhausted (row 1: inspire ally); 17 A healthy,
# 17 C exhausted; 18 A healthy (row 1: condition, resurrect x3, rotate; row 2: hit inf, push 5), 18 B healthy (row 1:
# condition, resurrect x3, flip), 18 D wounded (row 1: condition, resurrect x3, rotate; row 2: hit inf);
# warrior 1 A healthy, 1 D wounded, 1 C exhausted; 2 A healthy, 2 D wounded.

def _condition(then_last):
    return Action('exhausted', 2, None, (resurrect(ALLY), resurrect(ALLY), resurrect(ALLY), then_last))


def test_vampire_18_condition_data_is_exhausted_2_or_more():
    # R11, C13, C14, C16: the action is `exhausted` with the amount 2 ("2 or more"), not `wounded` with '>2'.
    sections = cards.CARDS[18].sections
    assert sections['A'].rows[0] == (_condition(rotate()),)
    assert sections['B'].rows[0] == (_condition(flip()),)
    assert sections['D'].rows[0] == (_condition(rotate()),)
    assert exhausted_count(2, rotate()) == Action('exhausted', 2, None, (rotate(),))
    assert cardmodel.validate_card(cards.CARDS[18]) == []


def test_vampire_18a_condition_not_met_plays_row_2():
    # R11, p. 16 + p. 10. Deck 18A 15A 1A 2A: no exhausted ally: row 1 is not played. Row 2: hit inf on the closest
    # non-exhausted enemy 1A (place 2): 1A -> 1D; push 5 the closest enemy (1D, place 2) to the bottom: 18A 15A 2A 1D.
    assert outcomes('18A15A1A2A') == sorted(['18A15A2A1D', '18A15A1A2A'])


def test_vampire_18a_inspired_counts_the_exhausted_ally_above_it():
    # R11 + R12, the book p. 15 example in miniature (steps 3-5) and p. 5. Deck 16D 18A 15D 1A: 16D (exhausted) row 1
    # = inspire ally: the closest ally is 18A (place 1). 18A counts 16D (above it) and 15D: 2 others: met. Resurrect
    # #1 takes the closest exhausted ally below 18A: 15D -> 15A; resurrects #2, #3 have no target (16D is above the
    # active card); 18A rotates to 18B. Then the row of 16D ends (no rotate).
    assert outcomes('16D18A15D1A') == sorted(['16D18B15A1A', '16D18A15D1A'])


def test_vampire_18a_condition_met_resurrects_the_closest_exhausted_allies():
    # R11 + R12, p. 16 + p. 14. Deck 18A 17C 15D 1A: 17C and 15D are exhausted allies: met. Resurrect #1: the closest,
    # 17C -> 17A; #2: 15D -> 15A; #3: no exhausted ally left; rotate 18A -> 18B.
    assert outcomes('18A17C15D1A') == sorted(['18B17A15A1A', '18A17C15D1A'])


def test_vampire_18a_one_exhausted_ally_is_not_enough():
    # R11, p. 16 ("X or more", X = 2). Deck 18A 17C 15A 1A: only 17C is exhausted: not met. Row 2: hit inf: the
    # closest non-exhausted enemy is 1A (place 3): 1A -> 1D; push 5: the closest enemy 1D is at the bottom already:
    # no change. Result: 18A 17C 15A 1D.
    assert outcomes('18A17C15A1A') == sorted(['18A17C15A1D', '18A17C15A1A'])


def test_vampire_18a_exhausted_enemies_do_not_count():
    # R11, p. 16: only ALLY cards count. Deck 18A 1C 15D 2A: 1C (exhausted hero) does not count, 15D alone is 1:
    # not met. Row 2: hit inf: 1C is exhausted (no target), the closest is 2A (place 3): 2A -> 2D; push 5: the closest
    # enemy is 1C (place 1): it goes to the bottom: 18A 15D 2D 1C.
    assert outcomes('18A1C15D2A') == sorted(['18A15D2D1C', '18A1C15D2A'])


def test_vampire_18b_condition_met_ends_with_the_flip():
    # R11 + R1 (C14). Deck 18B 17C 15D 1A: met (17C, 15D). Resurrects 17C -> 17A, 15D -> 15A; flip 18B -> 18D.
    assert outcomes('18B17C15D1A') == sorted(['18D17A15A1A', '18B17C15D1A'])


def test_vampire_18d_condition_met_rotates_to_18c():
    # R11 (C16). Deck 18D 17C 15D 1A: 18D is wounded (not exhausted, and the card itself never counts). Met (17C, 15D).
    # Resurrects 17C -> 17A, 15D -> 15A; rotate 18D -> 18C (D <-> C).
    assert outcomes('18D17C15D1A') == sorted(['18C17A15A1A', '18D17C15D1A'])


def test_vampire_condition_counts_the_cards_hidden_above_an_inspired_card():
    # R11, p. 5 + p. 15: an inspire plays the inspired card on a tail of the deck; the cards above it are kept in
    # `Deck.above` and still count for the condition. Two exhausted allies above (16D, 15D), none below: the condition
    # is met; the resurrects have no target, the rotate turns 18A to 18B.
    tail = deck.Deck('18A1A')
    tail.above = [[16, 'D'], [15, 'D']]
    assert [d.hash_str for d in hb.play_action(tail, _condition(rotate()), 0)] == ['18B1A']
    # Only one exhausted ally above (16D; 15A is healthy): not met, no result.
    tail = deck.Deck('18A1A')
    tail.above = [[16, 'D'], [15, 'A']]
    assert hb.play_action(tail, _condition(rotate()), 0) == []
    # An exhausted hero above does not count (16D + 1C: one ally only).
    tail = deck.Deck('18A2A')
    tail.above = [[16, 'D'], [1, 'C']]
    assert hb.play_action(tail, _condition(rotate()), 0) == []


def test_vampire_condition_met_but_only_the_card_itself_changes_uses_the_next_row():
    # R11 + p. 10 ("those actions would have to change the state of at least 1 other card"). The tail 18A 1A with
    # 16D and 15D above: row 1 is met but only turns 18A itself (18A -> 18B), so row 2 is played: hit inf 1A -> 1D,
    # push 5: 1D is at the bottom already. The outcomes: 18A 1D and "do nothing".
    tail = deck.Deck('18A1A')
    tail.above = [[16, 'D'], [15, 'D']]
    assert sorted(d.hash_str for d in hb.play_card(tail)) == sorted(['18A1D', '18A1A'])


def test_vampire_decks_play_to_the_end():
    """Smoke test: seeded decks of the vampire with the warrior and with the huntress, two policies, no exception
    (no NotImplementedError for any vampire card any more). simulate.run does not check characters.IMPLEMENTED."""
    for heroes in ('warrior', 'huntress'):
        for policy in ('first', 'random'):
            games = simulate.run(2026, 10, policy, 200, progress=False, characters=('vampire', heroes))
            assert len(games) == 10
            for g in games:
                assert g['outcome'] in ('win', 'loss', 'stuck'), (g['start'], g['outcome'], g.get('error'))


def test_exhausted_allies_does_not_count_the_actor_itself():
    # p. 16: "X or more OTHER ally cards". Hand-built decks (vampire 17 and 18 and ogre 6 are monster cards, warrior 1
    # is a hero card; 17C and 6C are exhausted, 1C is exhausted too).
    assert hb.exhausted_allies(deck.Deck('17C1A'), 0) == 0  # the actor is exhausted: not counted; 1A is an enemy
    # the actor 18A: the exhausted allies 6C and 17C count, the exhausted hero 1C does not
    assert hb.exhausted_allies(deck.Deck('18A6C17C1C'), 0) == 2
    assert hb.exhausted_allies(deck.Deck('18A6C17C1C'), 2) == 1  # the actor 17C: 6C only, 17C itself is not counted
    assert hb.exhausted_allies(deck.Deck('18A6C17C1C'), 3) == 0  # the actor 1C (hero): no other exhausted hero
    # the cards above an inspired card still count
    tail = deck.Deck('18A1A')
    tail.above = [[16, 'D'], [15, 'D']]
    assert hb.exhausted_allies(tail, 0) == 2
