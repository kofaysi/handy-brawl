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
    # K1, p. 9 (Hit: "Choose any card in range X and damage it") and p. 5 (white = any card; p. 11 Huntress
    # example: a hero may damage its own HERO card).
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
