"""
Hand-built tests for the huntress (cards 10-14). See docs/rules/huntress-check.md: the test name is in the column "Test".

The expected cards and decks are written by hand from the printed v2.5 cards (gamerules/2.5_-_a4.pdf, PDF page 3 =
sides A/B of cards 10-14, PDF page 4 = sides C/D) and from the rulebook 2.5 (the printed page is in each comment),
not copied from the engine. A deck is written from the top card down, e.g. '11B1A2A'.
Section letters of the huntress: A, B healthy; C, D as in the table C of the check file (the life is in each section).
Colour code of the icons (p. 5): white = any card, black = enemies only, green (the colour of the set) = allies only.
"""
import cards
from cardmodel import (ANY, ENEMY, ALLY, HEALTHY, WOUNDED, EXHAUSTED, hit, delay, quicken, heal, maneuver, rotate,
                       arrow, sec)
from helpers import outcomes


# ---------------------------------------------------------------- card data (table C, kinds K1, K2, K3)

# The 14 sections that changed in Task 7.1, written by hand from the printed card (all rows, bottom sections of
# the printed card read upside down). trap = the trap feature, dodge=[rotate()] = dodge -> rotate.
PRINTED_V25 = {
    # card 10 B: healthy, trap; row 1: quicken 2 (black), maneuver, rot; row 2: heal (white)
    (10, 'B'): sec('B', HEALTHY, [quicken(2, ENEMY), maneuver(), rotate()], [heal(ANY)], features=('trap',)),
    # card 10 C: exhausted, trap; row 1: maneuver; row 2: hit 1 (white); row 3: delay 1 (white)
    (10, 'C'): sec('C', EXHAUSTED, [maneuver()], [hit(1, ANY)], [delay(1, ANY)], features=('trap',)),
    # card 11 A: healthy, dodge -> rot; row 1: arrow, rot; row 2: quicken 2 (black), maneuver, rot;
    # row 3: hit 1 (white), rot
    (11, 'A'): sec('A', HEALTHY, [arrow(1), rotate()], [quicken(2, ENEMY), maneuver(), rotate()],
                   [hit(1, ANY), rotate()], dodge=[rotate()]),
    # card 11 B: healthy; row 1: delay 2 (green); row 2: quicken 2 (black); row 3: maneuver, maneuver
    (11, 'B'): sec('B', HEALTHY, [delay(2, ALLY)], [quicken(2, ENEMY)], [maneuver(), maneuver()]),
    # card 11 C: wounded; row 1: hit 1 (white), hit 1 (white), rot; row 2: quicken 2 (black), maneuver
    (11, 'C'): sec('C', WOUNDED, [hit(1, ANY), hit(1, ANY), rotate()], [quicken(2, ENEMY), maneuver()]),
    # card 11 D: exhausted; row 1: hit 1 (white), maneuver, delay 2 (green)
    (11, 'D'): sec('D', EXHAUSTED, [hit(1, ANY), maneuver(), delay(2, ALLY)]),
    # card 12 B: healthy, trap; row 1: arrow, arrow (double); row 2: delay 2 (green), maneuver
    (12, 'B'): sec('B', HEALTHY, [arrow(2)], [delay(2, ALLY), maneuver()], features=('trap',)),
    # card 12 C: wounded, trap; row 1: delay 2 (green), arrow; row 2: maneuver
    (12, 'C'): sec('C', WOUNDED, [delay(2, ALLY), arrow(1)], [maneuver()], features=('trap',)),
    # card 12 D: exhausted, trap; row 1: delay 2 (green), quicken 2 (black); row 2: maneuver, hit 1 (white)
    (12, 'D'): sec('D', EXHAUSTED, [delay(2, ALLY), quicken(2, ENEMY)], [maneuver(), hit(1, ANY)],
                   features=('trap',)),
    # card 13 A: healthy, trap; row 1: maneuver, rot; row 2: hit 1 (white); row 3: delay 1 (white)
    (13, 'A'): sec('A', HEALTHY, [maneuver(), rotate()], [hit(1, ANY)], [delay(1, ANY)], features=('trap',)),
    # card 13 B: healthy; row 1: arrow, rot; row 2: maneuver, hit 1 (white), rot; row 3: quicken 2 (black)
    (13, 'B'): sec('B', HEALTHY, [arrow(1), rotate()], [maneuver(), hit(1, ANY), rotate()], [quicken(2, ENEMY)]),
    # card 14 B: healthy; row 1: arrow, arrow (double); row 2: delay 2 (green), maneuver; row 3: heal (white)
    (14, 'B'): sec('B', HEALTHY, [arrow(2)], [delay(2, ALLY), maneuver()], [heal(ANY)]),
    # card 14 C: wounded, trap; row 1: delay 2 (green), quicken 2 (black); row 2: maneuver, hit 1 (white)
    (14, 'C'): sec('C', WOUNDED, [delay(2, ALLY), quicken(2, ENEMY)], [maneuver(), hit(1, ANY)],
                   features=('trap',)),
    # card 14 D: exhausted; row 1: arrow; row 2: delay 2 (green); row 3: heal (white)
    (14, 'D'): sec('D', EXHAUSTED, [arrow(1)], [delay(2, ALLY)], [heal(ANY)]),
}


def test_huntress_card_data_of_the_changed_sections_is_the_printed_v25_card():
    # C2, C3, C5-C8, C10-C14, C18-C20 (kinds K1, K2, K3): cards.py must hold the printed v2.5 card.
    assert len(PRINTED_V25) == 14
    for (number, letter), expected in PRINTED_V25.items():
        assert cards.CARDS[number].sections[letter] == expected, f'{number}{letter}'
    # K3: the delay icon is green = ally; the old target 'hero' is gone from every huntress action.
    for number in range(10, 15):
        for section in cards.CARDS[number].sections.values():
            for row in section.rows:
                assert all(action.target != 'hero' for action in row), (number, section.face)
    # K1: every huntress hit icon is white = any card in range, none is black any more.
    hits = [action for number in range(10, 15) for section in cards.CARDS[number].sections.values()
            for row in section.rows for action in row if action.name == 'hit']
    assert len(hits) == 9 and all(action == hit(1, ANY) for action in hits)


# ---------------------------------------------------------------- delay on a green icon (K3)

def test_huntress_delay_green_moves_an_ally_card_up_to_x_places_also_past_a_heavy_card():
    # K3, p. 5 (the set colour = allies only) and p. 7 (delay: "Move target card up to X spaces" to the bottom);
    # p. 11 + Part A R27: a card may pass a heavy card when its own side moves it.
    # 11B row 1 is delay 2 (green), no rotate. Deck 11B 1A 2A 6A 7A 8A: the allies of the huntress are the
    # heroes 1A (place 1) and 2A (place 2); 7A is the heavy ogre (never a target, it is no ally).
    outs = outcomes('11B1A2A6A7A8A')
    assert '11B2A1A6A7A8A' in outs        # 1A one place
    assert '11B2A6A1A7A8A' in outs        # 1A two places
    assert '11B1A6A2A7A8A' in outs        # 2A one place
    assert '11B1A6A7A2A8A' in outs        # 2A two places, past the heavy 7A
    assert '11B1A2A6A7A8A' in outs        # the delay is optional
    # a monster is no target of a green icon
    assert '11B1A2A7A6A8A' not in outs    # 6A one place
    assert '11B1A2A7A8A6A' not in outs    # 6A two places


# ---------------------------------------------------------------- heal on a white icon (K2)

def test_huntress_heal_white_returns_any_wounded_card_also_a_monster_to_its_starting_position():
    # K2, p. 9 (Heal: "Choose any card in the deck and rotate it to its starting position") and p. 5
    # (white = any card). 6D is a wounded ogre (section D = wounded), 1A is healthy.
    # 10B row 2 is a single heal (no rotate in that row): the monster goes back to section A.
    assert '10B6A1A' in outcomes('10B6D1A')
    # 14D row 3 is a single heal too.
    assert '14D6A1A' in outcomes('14D6D1A')


# ---------------------------------------------------------------- hit on a white icon (K1)

def test_huntress_hit_white_damages_any_card_in_range_also_an_own_hero_card():
    # K1, p. 9 (Hit: "Choose any card in range X and damage it") and p. 5 (white = any card, so an own
    # hero card is a legal target).
    # 13A row 2 is a single hit, range 1. Deck 13A 1A 6B 7A: 1A (place 1) is in range, healthy -> wounded (1D).
    assert '13A1D6B7A' in outcomes('13A1A6B7A')
    # the same hit on a monster: deck 13A 6B 1A, 6B (healthy, no block) -> 6D wounded.
    assert '13A6D1A' in outcomes('13A6B1A')


# ---------------------------------------------------------------- dodge belongs to the targeted card (R8, R9, R10)

def test_huntress_dodge_belongs_to_the_targeted_card_only():
    # R8, p. 12: dodge reacts "to any action that targets a card with active dodge"; p. 9: a monster hits the
    # closest non-exhausted enemy in range. Deck 8A 1A 11A 6A: the ogre 8A (row 1: hit 4, rot) targets the
    # warrior 1A (place 1, healthy, no dodge). 11A (dodge) is behind it and is NOT targeted: no dodge result.
    # Results: 1A is wounded (1D) and 8A rotates (8B); or the monster does nothing (the start deck).
    assert outcomes('8A1A11A6A') == sorted(['8B1D11A6A', '8A1A11A6A'])


def test_huntress_dodge_of_the_target_is_one_more_result_next_to_the_damage():
    # R8 + R10, p. 12 and p. 10 (the reaction is the choice of the player). Deck 8A 11A 1A 6A: the closest hero
    # is the huntress 11A (healthy, dodge = rot, wounded face C), so she is the target. The player may let her
    # take the hit (8B 11C ...), or dodge (11A rotates A -> B, nobody is damaged: 8B 11B ...), the monster may
    # also do nothing (the start deck).
    assert outcomes('8A11A1A6A') == sorted(['8B11C1A6A', '8B11B1A6A', '8A11A1A6A'])


def test_huntress_dodge_card_never_removes_the_hits_of_the_hero_on_other_cards():
    # R9, p. 12: the dodge only protects the card that has it. Deck 4A 11A 6B 7A: the warrior 4A (row 1: hit 4,
    # white = any card) has 11A, 6B and 7A in range 3 (the last card is place 3). 6B and 7A are healthy ogres
    # without a block; each hit wounds one card: 11A -> 11C, 6B -> 6D, 7A -> 7D.
    # On a hero's turn no dodge result is made (R12: the own side is not dodged), the hit only damages.
    outs = outcomes('4A11A6B7A')
    assert '4A11C6B7A' in outs   # the hit on 11A (an ally with a dodge)
    assert '4A11A6D7A' in outs   # the hit on 6B
    assert '4A11A6B7D' in outs   # the hit on 7A
    # no dodge result of 11A (A -> B) on the hero's own turn
    assert '4A11B6B7A' not in outs


# ---------------------------------------------------------------- arrow (R1, R2, R3)

def test_huntress_arrow_may_damage_a_hero_card_among_the_bottom_3_cards():
    # R1, p. 11 Arrow ("Choose any one card from the bottom 3 cards of the deck and damage it") and its example:
    # "Last card is a HERO card. You can damage it, but it's probably not the best idea."
    # Deck 10A 6D 8B 1A: the bottom 3 are 6D, 8B and 1A (places 1, 2, 3). 10A row 1 = arrow, rotate (10A -> 10B).
    # 1A is a healthy warrior: wounded face D.
    assert '10B6D8B1D' in outcomes('10A6D8B1A')


def test_huntress_arrow_never_targets_the_active_card_in_a_deck_of_3_cards():
    # R1, p. 11: the bottom 3 cards of a deck of 3 are the whole deck, but the card in the first place is the
    # active card, it is not a target (the hit rules of p. 9 also start at the card behind the active one).
    # Deck 10A 6B 1A: the arrow offers 6B -> 6D (healthy ogre, no block) and 1A -> 1D, then 10A rotates to 10B.
    outs = outcomes('10A6B1A')
    assert '10B6D1A' in outs
    assert '10B6B1D' in outs
    # the active card 10 is never damaged: it shows side A or B (healthy) in every result
    assert all(o.startswith('10A') or o.startswith('10B') for o in outs)


def test_huntress_arrow_target_block_negates_the_damage_other_blocks_do_not_help():
    # R2, p. 11: "If a targeted enemy has an active block, they must use it to negate the damage. Another block
    # cannot assist in negating damage inflicted on another card."
    # Deck 10A 1A 8A 6B 7D: bottom 3 = 8A (block: rotate), 6B (healthy, no block), 7D (wounded, no block).
    # Arrow on 8A: the block is a must: 8A rotates to 8B, nobody is damaged (no 8D). Then 10A -> 10B.
    outs = outcomes('10A1A8A6B7D')
    assert '10B1A8B6B7D' in outs
    assert '10B1A8D6B7D' not in outs
    # arrow on 6B: the block of 8A (another card) does not help: 6B -> 6D (wounded)
    assert '10B1A8A6D7D' in outs
    # arrow on 7D (wounded) -> exhausted face C
    assert '10B1A8A6B7C' in outs


def test_huntress_arrow_on_a_hero_card_with_a_block_may_use_the_block_or_take_the_damage():
    # R2 + p. 10 (a hero block is the choice of the player). Deck 10A 6B 4A: 4A (healthy warrior) has a block
    # (rotate: 4A -> 4B). The arrow on 4A gives the damage (4C, wounded) and the block (4B, no damage).
    outs = outcomes('10A6B4A')
    assert '10B6B4C' in outs
    assert '10B6B4B' in outs


def test_huntress_double_arrow_takes_different_cards_the_second_closer_to_the_top():
    # R3, p. 9 (Double actions: "the second action's target must be closer to the top of the deck than first
    # action's target") and the help card (Double arrow: "Two arrow actions that must target different cards
    # (targeting only one card is allowed)").
    # Deck 12B 1A 6B 8B 7D: 12B row 1 = double arrow, no rotate. Bottom 3 = 6B, 8B, 7D (places 2, 3, 4), all
    # healthy/wounded without block: 6B -> 6D, 8B -> 8D, 7D (wounded) -> 7C (exhausted).
    outs = outcomes('12B1A6B8B7D')
    # one arrow: 3 results
    assert '12B1A6D8B7D' in outs
    assert '12B1A6B8D7D' in outs
    assert '12B1A6B8B7C' in outs
    # two arrows: the first on a (closer to the bottom), the second on b closer to the top: 3 pairs
    assert '12B1A6D8D7D' in outs   # 8B then 6B
    assert '12B1A6D8B7C' in outs   # 7D then 6B
    assert '12B1A6B8D7C' in outs   # 7D then 8B


def test_huntress_double_arrow_never_damages_the_same_card_twice():
    # R3, help card: the two arrows "must target different cards". 6B twice would be 6C (exhausted face);
    # 8B twice would be 8C. In the deck 12B 1A 6B 8B 7D no result has such a card.
    outs = outcomes('12B1A6B8B7D')
    assert not any('6C' in o or '8C' in o for o in outs)


def test_huntress_double_arrow_each_arrow_resolves_its_own_block():
    # R3 + R2, p. 11: the block of the targeted card negates its damage; no other block assists.
    # Deck 12B 1A 8A 6B 7D: 8A (place 2) has a block (rotate), 6B (place 3) and 7D (place 4) have none.
    outs = outcomes('12B1A8A6B7D')
    # pair 7D, then 8A: 7D -> 7C, the block of 8A rotates it to 8B, no damage on it
    assert '12B1A8B6B7C' in outs
    # pair 6B, then 8A: 6B -> 6D, 8A -> 8B
    assert '12B1A8B6D7D' in outs
    # pair 7D, then 6B: both damaged, the block of 8A does not help
    assert '12B1A8A6D7C' in outs
    # the singles
    assert '12B1A8B6B7D' in outs
    assert '12B1A8A6D7D' in outs
    assert '12B1A8A6B7C' in outs
    # 8A is never damaged: the block is a must
    assert not any('8D' in o for o in outs)


# ---------------------------------------------------------------- maneuver (R4, R5, R6)

def test_huntress_maneuver_may_rotate_the_last_card_of_the_deck():
    # R5, p. 12: "You may rotate any other card in the deck" - the last card is a legal target.
    # Deck 11B 6A 7A 1A. Card 11 side B: row 1 delay 2 (green): the only ally is the last card, it cannot move
    # further down; row 2 quicken 2 (black): 6A is at place 1 and 7A is heavy: no result; row 3: maneuver,
    # maneuver. Card 1 sides A and B are both healthy (the rotation 1A -> 1B does not raise the health).
    outs = outcomes('11B6A7A1A')
    assert '11B6A7A1B' in outs


def test_huntress_maneuver_rotating_to_a_lower_health_is_allowed():
    # R4, p. 12: "it may stay the same or decrease". Card 4 side C is wounded, side D is exhausted:
    # the rotation C -> D lowers the health, so it is allowed (4C is the last card, see R5).
    assert '11B6A7A4D' in outcomes('11B6A7A4C')


def test_huntress_maneuver_never_raises_the_health():
    # R4, p. 12: "its health level doesn't increase". Card 4 side D is exhausted; the rotation D -> C would
    # make it wounded (a higher health): refused. Nothing else can happen in this deck.
    outs = outcomes('11B6A7A4D')
    assert not any('4C' in o for o in outs)
    assert set(outs) == {'11B6A7A4D'}


def test_huntress_maneuver_is_for_allies_only():
    # R6, p. 5 (green icon = allies only): the deck 11B 6B 7A has no hero except the active card, so the
    # maneuver has no target and no monster card is rotated; rows 1 and 2 have no target either
    # (7A is heavy, 6B stands at place 1).
    assert set(outcomes('11B6B7A')) == {'11B6B7A'}


# ---------------------------------------------------------------- trap (R13-R17, R22)
# Book p. 13: "If an enemy card is moved in any way OVER a card with [trap] feature, that enemy card suffers
# damage." A card moved by X places passes over X cards, one per step (also the card that was in its end place).
# The faces used here (cards.py): 10A, 10C, 13A have trap; 1A healthy warrior (wounded face D); 7D wounded ogre,
# no block (exhausted face C); 9A healthy ogre, no block (wounded face D, exhausted face C = heavy);
# 8A healthy ogre with block -> rotate (8B = healthy, heavy). 4A row 2 = quicken 2 (white = any card).

def test_huntress_trap_damages_an_enemy_card_quickened_over_it():
    # R13, p. 13. Deck 4A 10A 1A 7D: 4A quickens 7D (place 3). Step 1 passes 1A (no trap): 4A 10A 7D 1A.
    # Step 2 passes the trap card 10A: 7D takes 1 damage -> 7C (exhausted): 4A 7C 10A 1A.
    outs = outcomes('4A10A1A7D')
    assert '4A10A7D1A' in outs          # one step: no trap passed
    assert '4A7C10A1A' in outs          # two steps: the trap 10A damaged it
    assert '4A7D10A1A' not in outs      # never over the trap without the damage


def test_huntress_trap_damages_an_enemy_card_delayed_over_it():
    # R13, p. 13 ("moved in any way"). 13A row 3 = delay 1 (white). Deck 13A 7D 10A 1A: 7D (place 1) is delayed
    # 1 place, it passes the trap card 10A: 13A 10A 7C 1A. (13A has a trap too, but it is the active card: it is
    # never passed.)
    outs = outcomes('13A7D10A1A')
    assert '13A10A7C1A' in outs
    assert '13A10A7D1A' not in outs


def test_huntress_trap_never_damages_an_ally_card_of_the_trap():
    # R14, p. 13: "Ally cards don't suffer damage when moving over cards with [trap] features."
    # Deck 4A 10A 1A 6A: 4A quickens the hero 1A (place 2) by 1 over the trap card 10A: 1A stays healthy.
    outs = outcomes('4A10A1A6A')
    assert '4A1A10A6A' in outs
    assert '4A1D10A6A' not in outs


def test_huntress_trap_two_traps_in_one_movement_give_two_damages():
    # R15, p. 13: "One trap inflicts one damage, but single movement may result in triggering more traps".
    # Deck 4A 10A 13A 9A: 4A quickens 9A (place 3) by 2. Step 1 passes the trap 13A: 9A -> 9D (wounded, no
    # heavy, the move goes on). Step 2 passes the trap 10A: 9D -> 9C (exhausted).
    outs = outcomes('4A10A13A9A')
    assert '4A10A9D13A' in outs         # stop after step 1: one damage
    assert '4A9C10A13A' in outs         # both steps: two damages
    assert '4A9D10A13A' not in outs     # never only one damage after passing two traps
    assert '4A9A10A13A' not in outs


def test_huntress_trap_block_of_the_moved_monster_must_negate_the_damage_other_blocks_do_not_help():
    # R16, p. 13: "[Block] icon on a MONSTER card must be activated when triggering a trap to negate suffering
    # damage. Cards other than the one triggering the trap cannot use their [block]".
    # Deck 4A 10A 6A 8A (the brief's deck): 4A quickens 8A (place 3) by 2. Step 1 passes 6A (no trap):
    # 4A 10A 8A 6A. Step 2 passes the trap 10A: 8A must block (rotate 8A -> 8B), no damage: 4A 8B 10A 6A.
    outs = outcomes('4A10A6A8A')
    assert '4A10A8A6A' in outs
    assert '4A8B10A6A' in outs
    assert '4A8D10A6A' not in outs      # no damage: the block is a must
    assert '4A8A10A6A' not in outs      # never over the trap without the block
    # another card's block does not help. Deck 4A 10A 8A 7D: 7D passes 8A (no trap), then the trap 10A:
    # 7D -> 7C; the block of 8A is not used (8A stays 8A).
    outs = outcomes('4A10A8A7D')
    assert '4A7C10A8A' in outs
    assert '4A7D10A8B' not in outs
    assert '4A7D10A8A' not in outs


def test_huntress_trap_stops_the_move_when_the_moved_card_shows_an_active_heavy():
    # R17, p. 13 example: a hero quickens a monster 2 places, the 1st step triggers a trap, the block negates the
    # damage, its rotate gives the card an active heavy feature: "HERO must stop moving that card at that exact
    # spot". Deck 4A 1A 10A 8A: step 1 passes the trap 10A: 8A blocks -> 8B (heavy): 4A 1A 8B 10A. Step 2 is
    # impossible.
    outs = outcomes('4A1A10A8A')
    assert '4A1A8B10A' in outs
    assert '4A8B1A10A' not in outs
    assert '4A8A1A10A' not in outs
    assert '4A1A8A10A' not in outs      # the block is a must


def test_huntress_trap_damages_a_monster_pulled_by_its_ally_monster():
    # R14, p. 13 "moved in any way". 7C: row 1 = hit 5 (enemy), pull 4 (ally). Deck 7C 10C 9A: the hit has no
    # target (10C is exhausted). The pull takes the furthest ally in range, 9A (place 2), to place 1: it passes
    # the trap 10C (exhausted, the trap is still on the face): 9A -> 9D.
    assert outcomes('7C10C9A') == sorted(['7C9D10C', '7C10C9A'])


def test_huntress_trap_never_damages_a_hero_pulled_over_it():
    # R14, p. 13: allies of the trap card take no damage. 8C: row 1 = pull 6 (enemy), hit 1 (enemy).
    # Deck 8C 10C 1A: 1A (place 2) is pulled to place 1 over 10C: no damage; then the hit 1 wounds 1A -> 1D.
    assert outcomes('8C10C1A') == sorted(['8C1D10C', '8C10C1A'])


def test_vampire_r13_a_card_pulled_by_a_monster_stops_at_the_trap_that_made_it_heavy():
    # Vampire R13 (user decision `bug`, 2026-12-27), p. 13: "if as a result of enemy card moving over a trap, the
    # enemy card is damaged and now has an active [heavy] feature, HERO must stop moving that card at that exact
    # spot". The stop applies also when a MONSTER pulls its own ally over the trap.
    # Deck 7C 1A 10A 6B. 7C row 1: hit 5 (enemy): the closest enemy 1A -> 1D. Then pull 4 (ally): the furthest
    # ally in range 4 is 6B (place 3), it is pulled to place 1. Step 1 passes the trap card 10A (place 2): 6B has
    # no block, it takes 1 damage -> 6D (wounded, shield=[] = no block; feature heavy). It now shows heavy, so the
    # pull ends at place 2: 7C 1D 6D 10A. The pull is a must: no shorter, no longer variant.
    outs = outcomes('7C1A10A6B')
    assert outs == sorted(['7C1A10A6B', '7C1D6D10A'])   # "do nothing" or the whole row
    assert '7C1D10A6B' not in outs      # the pull always happens (the monster does every action)
    assert '7C6D1D10A' not in outs      # the old result: the pull went on to place 1 over the hero card 1D


def test_vampire_r13_the_block_rotation_that_makes_a_pulled_card_heavy_also_stops_it():
    # Vampire R13, p. 13: the block replaces the damage (R16); if its rotate gives the card the heavy feature it
    # "now has" it, the move stops. Deck 7C 1A 10A 8A: hit 1A -> 1D; the pull takes 8A (place 3) over the trap 10A:
    # 8A must block (rotate 8A -> 8B, healthy, heavy): it stops at place 2: 7C 1D 8B 10A.
    outs = outcomes('7C1A10A8A')
    assert outs == sorted(['7C1A10A8A', '7C1D8B10A'])
    assert '7C8B1D10A' not in outs      # the pull did not go on to place 1


def test_vampire_r13_a_pulled_card_that_does_not_show_heavy_after_the_damage_goes_on():
    # Control, p. 13: only a card that now shows heavy is stopped. Deck 7C 1A 10A 8B: hit 1A -> 1D; the pull takes
    # 8B (place 3; 8B is heavy, an ally may move a heavy card, p. 11) over the trap 10A: 8B has no block, it takes
    # 1 damage -> 8D (wounded, no heavy). It does not show heavy, so it goes on over 1D to place 1:
    # 7C 8D 1D 10A.
    outs = outcomes('7C1A10A8B')
    assert outs == sorted(['7C1A10A8B', '7C8D1D10A'])
    assert '7C1D8D10A' not in outs      # no stop at the trap card
    # a card with no heavy face at all: 9A (healthy ogre, no block) -> 9D (wounded, no heavy) goes on too
    outs = outcomes('7C1A10A9A')
    assert outs == sorted(['7C1A10A9A', '7C9D1D10A'])


def test_huntress_trap_card_moved_itself_damages_nobody():
    # R22, p. 13: "[Trap] never inflicts damage when being moved itself!" Deck 4A 7D 10A: 4A quickens the trap
    # card 10A by 1, 7D is shifted down: no damage to 7D.
    outs = outcomes('4A7D10A')
    assert '4A10A7D' in outs
    assert '4A10A7C' not in outs


def test_huntress_trap_does_nothing_in_step_2_of_the_turn():
    # R22, p. 13: the trap damages "only during 1st step of the turn (It doesn't damage enemy cards when they are
    # put to the bottom of the deck as a natural course of the turn in step 2)". Deck 8A 10C 1A: 8A row 1 =
    # hit 4, rotate; 10C is exhausted, so the closest target is 1A -> 1D, then 8A rotates -> 8B (heavy, no block).
    # Step 2 puts 8B to the bottom, over the trap 10C: no damage (a damage would give 8D).
    import game
    import deck
    result = game.play(deck.Deck('8A10C1A'), choose=lambda menu: menu.candidates[0], max_turns=1)
    assert result.turns[0]['after'] == '10C1D8B'
