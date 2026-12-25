"""
Hand-built tests for the rules of the warrior (cards 1-5) and the ogre (cards 6-9) that the code
already follows. See docs/rules/warrior-ogre-check.md: the test name is in the column "Test".

The expected decks are written by hand from the rulebook 2.5 (the printed page is in each comment),
not copied from the engine. A deck is written from the top card down, e.g. '1A2A9A'.
Section letters: A and B are healthy; for the cards used here the wounded section is D
(cards 4 and 5: C) and the exhausted section is C (cards 4 and 5: D).
"""
import re

import deck
import game
import handybrawl as hb
from helpers import outcomes, status


def numbers(hash_str):
    """The card numbers of a deck hash, from the top: '7B1D2A' -> ['7', '1', '2']."""
    return re.findall(r'\d+', hash_str)


def never_asked(menu):
    raise AssertionError('the game asked for a choice, but there should be only one outcome')


# ---------------------------------------------------------------- turn, setup, end of the game

def test_turn_resolves_top_card_then_moves_it_to_the_bottom():
    # R1, p. 3: 1. resolve the top card, 2. move it to the bottom, 3. check the end of the game.
    # 7A hits the closest hero (1A becomes wounded 1D), then 7A rotates to 7B.
    # Then the top card goes to the bottom: 1D 2A 3A 7B.
    result = game.play(deck.Deck('7A1A2A3A'), never_asked, max_turns=1)
    assert result.final.hash_str == '1D2A3A7B'


def test_setup_all_cards_in_section_a_in_given_order_and_loop():
    # R2, p. 1: all cards start with the circle top right (section A); the deck is not shuffled again
    # and the cards loop one by one.
    typed = deck.normalize_hash('1 6 2 7')
    assert deck.Deck(typed).hash_str == '1A6A2A7A'
    cards = deck.Deck('1A6A2A7A').cards
    for _ in range(4):
        cards = hb.back_shift(cards)
    assert deck.Deck(cards).hash_str == '1A6A2A7A'


def test_step2_top_card_goes_to_the_bottom_of_the_deck():
    # R11, p. 4: "Simply move the top card to the bottom of the deck."
    assert deck.Deck(hb.back_shift(deck.Deck('1A2A3A').cards)).hash_str == '2A3A1A'


def test_all_monsters_exhausted_is_a_win_right_after_the_turn():
    # R12, p. 5: you win when all MONSTER cards are exhausted.
    # 3D (wounded) hits 7D (wounded) -> 7C (exhausted); 6C, 8C, 9C are exhausted already.
    start = deck.Deck('3D7D6C8C9C')

    def choose_the_hit(menu):
        return [d.hash_str for d in menu.decks].index('3D7C6C8C9C')

    result = game.play(start, choose_the_hit)
    assert result.outcome == 'win'
    assert result.final.hash_str == '7C6C8C9C3D'   # the top card went to the bottom first
    assert status('7C6C8C9C3D')['monster'] == 0


def test_all_monsters_exhausted_at_the_start_is_a_win():
    # R12, p. 5
    assert status('1A2A6C7C8C9C')['monster'] == 0
    assert game.play(deck.Deck('1A2A6C7C8C9C'), never_asked).outcome == 'win'


def test_all_heroes_exhausted_is_a_loss_right_after_the_turn():
    # R12, p. 5: you lose when all HERO cards are exhausted.
    # 7A hits the closest living hero 3D -> 3C. Heroes 1C 2C 3C 4D 5D are all exhausted.
    result = game.play(deck.Deck('7A3D1C2C4D5D'), never_asked)
    assert result.outcome == 'loss'
    assert result.final.hash_str == '3C1C2C4D5D7B'
    assert status('3C1C2C4D5D7B')['hero'] == 0


def test_all_cards_exhausted_at_the_same_time_is_a_loss():
    # R13, p. 5: "You lose when ... all cards exhausted". The note "(consider this a thematic win)"
    # is ignored by decision (2026-12-25): the result is a loss, never a win and never a draw.
    # 1C, 2C (heroes) and 6C, 7C (monsters) are all exhausted.
    start = '1C2C6C7C'
    s = status(start)
    assert s['hero'] == 0 and s['monster'] == 0
    result = game.play(deck.Deck(start), never_asked)
    assert result.outcome == 'loss'
    assert result.outcome not in ('win', 'draw')


def test_all_cards_exhausted_one_card_per_side_is_a_loss():
    # R13, p. 5: the smallest game, one exhausted hero and one exhausted monster.
    assert game.play(deck.Deck('1C6C'), never_asked).outcome == 'loss'


def test_one_living_hero_and_all_monsters_exhausted_is_still_a_win():
    # R12 stays as it was, p. 5: a hero is alive (1A) and every monster is exhausted: win, not loss.
    s = status('1A6C7C')
    assert s['hero'] > 0 and s['monster'] == 0
    assert game.play(deck.Deck('1A6C7C'), never_asked).outcome == 'win'


def test_one_living_monster_and_all_heroes_exhausted_is_still_a_loss():
    # R12 stays as it was, p. 5: a monster is alive (6A) and every hero is exhausted: loss.
    s = status('1C2C6A')
    assert s['hero'] == 0 and s['monster'] > 0
    assert game.play(deck.Deck('1C2C6A'), never_asked).outcome == 'loss'


def test_a_living_monster_and_a_living_hero_do_not_end_the_game():
    # R12, p. 5: the game goes on while both sides have a card that is not exhausted.
    s = status('1A6C7A')
    assert s['hero'] > 0 and s['monster'] > 0
    result = game.play(deck.Deck('1A6C7A'), lambda menu: menu.candidates[0], max_turns=1)
    assert result.outcome == 'max_turns'


# ---------------------------------------------------------------- how the hero picks a row

def test_hero_picks_any_one_row_and_does_its_actions_left_to_right():
    # R3, p. 3: the hero may pick ANY ONE row; the icons of a row go one by one from left to right.
    outs = outcomes('1A2A9A')
    # row 1 (hit 2): 9A is at place 2 and becomes wounded
    assert '1A2A9D' in outs
    # row 2 (delay 2, rotate): 2A goes to place 2, 1A rotates to 1B
    assert '1B9A2A' in outs
    # not both rows together
    assert '1B9D2A' not in outs
    # 5A has one row: quicken 2, hit 2. 9A (place 3) is quickened to place 1 first, then it is in
    # range 2 of the hit. Done from right to left, 9A could not be hit.
    assert '5A9D1A2A' in outcomes('5A1A2A9A')


def test_hero_may_choose_no_row():
    # R6, p. 3: "Player may also not choose any row".
    assert '1A2A9A' in outcomes('1A2A9A')


def test_hero_may_skip_any_action_of_the_row_also_the_last_one():
    # R4, p. 3: "Performing an action as the HERO is optional, unless an icon has an additional (!)".
    # For cards 1-9 only the rotate is mandatory (p. 3: "rotating the card, which is mandatory").
    # 5A has one row: quicken 2, hit 2 (no rotate). Deck 5A 1A 2A 9A.
    outs = outcomes('5A1A2A9A')
    # quicken only (the hit is skipped): 2A one place, 9A one or two places
    assert '5A2A1A9A' in outs
    assert '5A1A9A2A' in outs
    assert '5A9A1A2A' in outs
    # quicken, then hit: 9A was quickened into range 2 and is wounded
    assert '5A9D1A2A' in outs
    assert '5A1A9D2A' in outs
    # nothing done
    assert '5A1A2A9A' in outs
    # the hit can not reach 9A at place 3 without the quicken
    assert '5A1A2A9D' not in outs


def test_hero_may_do_only_the_mandatory_rotate_of_a_row():
    # R5, p. 3: "Both of these actions are optional, but will result in rotating the card,
    # which is mandatory". So a row may be chosen and only its rotate done.
    # 1A row 2: delay 2, rotate. Deck 1A 2A 6A.
    outs = outcomes('1A2A6A')
    assert '1B2A6A' in outs                   # rotate only
    assert '1B6A2A' in outs                   # delay 2A, rotate
    assert '1A6A2A' not in outs               # the rotate is mandatory: no delay without rotate
    # 4B row 2: delay 1, quicken 1, rotate. All 4 choices of the two moves, always with the rotate.
    # 4B row 1 (hit 2) may hit the own hero cards 1A and 2A too (R19: white hit = any card, p. 5, p. 9).
    outs = outcomes('4B1A2A3A')
    assert set(outs) == {
        '4B1D2A3A', '4B1A2D3A',               # row 1: hit 1A or 2A (no rotate in row 1)
        '4B1A2A3A',                           # no row (R6)
        '4A1A2A3A',                           # rotate only
        '4A2A1A3A', '4A1A3A2A',               # delay 1 (or quicken 1) once, rotate
        '4A2A3A1A', '4A3A1A2A',               # delay 1 and quicken 1 of different cards, rotate
    }
    # 5B row 1: hit 2, rotate; row 2: quicken 2, rotate. Deck 5B 7A 2A 3A (7A is heavy).
    outs = outcomes('5B7A2A3A')
    assert '5A7A2A3A' in outs                 # rotate only
    assert '5A7D2A3A' in outs                 # hit 7A, rotate
    assert '5A2A7A3A' in outs                 # quicken 2A, rotate
    assert '5A3A7A2A' in outs                 # quicken 3A two places, rotate
    # '5A7A3A2A' (3A one place) is missing until R28 is fixed (sub-task 7e).
    assert '5B7D2A3A' not in outs             # no hit without the rotate
    assert '5B2A7A3A' not in outs             # no quicken without the rotate


# ---------------------------------------------------------------- how the monster picks a row

def test_monster_takes_the_first_row_that_changes_another_card():
    # R7, p. 3 and p. 4: the monster picks the FIRST row that would change the state of any other card.
    # 7B row 1: heal, rotate. Row 2: hit 7, rotate.
    # Nobody is wounded: row 1 changes no other card (its own rotation does not count), so row 2
    # is used: 1A is hit, 7B rotates to 7A.
    outs = outcomes('7B1A2A9A')
    assert '7A1D2A9A' in outs
    assert '7A1A2A9A' not in outs
    # 9D is wounded: row 1 heals it (9A) and 7B rotates; row 2 is not used.
    outs = outcomes('7B1A2A9D')
    assert '7A1A2A9A' in outs
    assert '7A1D2A9D' not in outs


def test_monster_must_do_every_action_of_its_row():
    # R9, p. 3: the monster must pick the first row; only the HERO may skip an action.
    # 7D row 1: push 3, hit 5.
    # Both have a target: 1A is pushed to the bottom, then the closest hero 2A is hit.
    outs = outcomes('7D1A9A2A')
    assert '7D9A2D1A' in outs
    assert '7D9A2A1A' not in outs     # push only
    assert '7D1D9A2A' not in outs     # hit only
    # The push has no target (the only hero is at place 4, range 3): an action without a target
    # simply does nothing, the hit is still done.
    assert '7D6A8A9A1D' in outcomes('7D6A8A9A1A')


def test_monster_plays_row_2_when_row_1_changes_nothing_and_a_hero_has_a_block():
    # R10, p. 3: "When checking if an action would change sth, ignore the reactions".
    # NOT observable with cards 1-9: this test can not tell the rule from its opposite, because the
    # block of 1B changes another card (1B -> 1A) anyway. It only checks that row 2 is played.
    # 7B has nothing to heal (row 1), so it takes row 2, hit 7. The hero may take the damage (1D)
    # or block (1B rotates to 1A, no damage); 7B rotates to 7A in both cases.
    outs = outcomes('7B1B2A')
    assert '7A1D2A' in outs
    assert '7A1A2A' in outs


# ---------------------------------------------------------------- targeting

def test_icon_background_white_any_black_enemies_brown_allies():
    # R14, p. 5: white = any card, black = only enemies, the set colour = only allies.
    # White (warrior delay 2, row 2 of 1A, then rotate to 1B): can move an ally hero ...
    assert '1B3A9A2A' in outcomes('1A2A3A9A')
    # ... and a monster
    assert '1B2A9A3A' in outcomes('1A9A2A3A')
    # Black (ogre push 3 of 9A, twice): pushes the two closest heroes 1A and 2A, never the monster 6A.
    outs = outcomes('9A6A1A2A3A')
    assert '9B6A3A1A2A' in outs
    assert '9B1A2A3A6A' not in outs
    # Brown (ogre pull 4 of 7C, after its hit 5): pulls an ally. 1A is hit (1D); in range 4 the only
    # ally is the monster 8A (place 2). The furthest card, the hero 3A (place 4), is not pulled.
    outs = outcomes('7C1A8A2A3A')
    assert '7C8A1D2A3A' in outs
    assert '7C3A1D8A2A' not in outs


def test_a_card_never_targets_itself():
    # R15, p. 5: a card can NEVER target itself (only rotate does).
    # The hero delay/quicken can not move the active card: it stays on top in every result.
    for start, top in (('1A2A3A', '1'), ('4A1A2A3A', '4')):
        assert all(numbers(o)[0] == top for o in outcomes(start))
    # The monster heal can not heal the active card itself: 9D is wounded, nobody else is.
    outs = outcomes('9D1A2A')
    assert '9D1A2A' in outs
    assert all(o[:2] in ('9C', '9D') for o in outs)   # never 9A or 9B (healed to the start, then rotated)


def test_reaction_is_not_used_by_the_top_card_and_keeps_its_place():
    # R16, p. 7 and p. 10: a reaction can never be activated on the top card; after a reaction
    # the card does not change its position.
    # 1B is the top card and has a block. Row 1: delay 1, hit 2; row 2: delay 2 (no rotate in any row).
    # Since R19 the hit of 1B may target the own hero 2A (p. 9); the block of the top card 1B must
    # still not answer it: no result may turn 1B into 1A.
    outs = outcomes('1B7A2A')
    assert len(outs) == len(set(outs))   # no duplicate results
    assert '1B7D2A' in outs              # the hero hits 7A
    assert '1B7A2D' in outs              # the hero hits its own 2A (R19)
    assert all(o.startswith('1B') for o in outs)
    # 1B in the middle blocks the hit of 7A and rotates to 1A, but stays at place 1.
    outs = outcomes('7A1B2A')
    assert '7B1A2A' in outs
    assert all(numbers(o) == ['7', '1', '2'] for o in outs)


# ---------------------------------------------------------------- damage, rotate, heal

def test_damage_healthy_to_wounded_wounded_to_exhausted_exhausted_untouched():
    # R17, p. 6: 1 damage = one health level down; an exhausted card can not be damaged.
    # 7A hits the closest living hero, then rotates to 7B.
    assert '7B2D3A' in outcomes('7A2A3A')     # healthy -> wounded
    assert '7B2C3A' in outcomes('7A2D3A')     # wounded -> exhausted
    assert '7B2C3D' in outcomes('7A2C3A')     # exhausted 2C is skipped, 3A is hit


def test_rotate_turns_the_card_to_the_other_section_on_the_same_side():
    # R18, p. 9 and the reference card: rotate by 180 degrees, A <-> B and C <-> D.
    assert '7B1D2A' in outcomes('7A1A2A')     # A -> B (7A: hit 4, rotate)
    assert '7A1D2A' in outcomes('7B1A2A')     # B -> A (7B, row 2: hit 7, rotate)
    assert '9C6A1A' in outcomes('9D6D1A')     # D -> C (9D heals 6D, then rotates)
    assert '5D1A' in outcomes('5C1A')         # C -> D (5C, row 1: only the rotate can be done)


def test_hero_hit_choose_any_card_in_range_that_is_not_exhausted():
    # R20, p. 9: the hero hit may take every card in range X that is not exhausted.
    # 1A row 1: hit 2. Places 1 and 2 are in range.
    outs = outcomes('1A9A7A8B')
    assert '1A9D7A8B' in outs
    assert '1A9A7D8B' in outs
    assert '1A9A7A8D' not in outs             # place 3 is out of range
    # an exhausted card is no target
    outs = outcomes('1A9C7A')
    assert '1A9C7D' in outs
    assert all('9C' in o for o in outs)


def test_warrior_hit_icon_is_white_any_card_and_ogre_hit_is_black_enemy():
    # C37, p. 5 (white = any card) and the help card "Damage any non-(exhausted) card in range X".
    # The ogre hit icon stays black = enemy only.
    from cards import cards
    for number in range(1, 10):
        hits = [action for section in 'ABCD' for row in cards[number][section][1:] for action in row
                if action[0] == 'hit']
        expected = 'any' if number <= 5 else 'enemy'
        assert hits and all(action[2] == expected for action in hits), number


def test_hero_hit_may_target_any_card_also_an_own_hero_card():
    # R19, p. 9: "Choose any card in range X and damage it"; the warrior hit is white = any card (p. 5);
    # p. 11 (Huntress example): a hero may damage its own HERO card.
    # 1A row 1: hit 2. Places 1 and 2 hold the own heroes 2A and 3A; 7A (place 3) is out of range.
    outs = outcomes('1A2A3A7A')
    assert '1A2D3A7A' in outs                 # 2A healthy -> 2D wounded
    assert '1A2A3D7A' in outs                 # 3A healthy -> 3D wounded
    assert '1A2A3A7D' not in outs             # place 3 is out of range 2
    assert '1A2A3A7A' in outs                 # the hit is optional: no row
    # R15, p. 5: the active card never targets itself: 1A is never damaged (1C or 1D);
    # row 1 keeps 1A, row 2 (delay 2, rotate) gives 1B.
    assert all(o[:2] in ('1A', '1B') for o in outs)
    # R17, p. 6: an exhausted own card can not be damaged. 2C is skipped, 3A may be hit.
    outs = outcomes('1A2C3A')
    assert '1A2C3D' in outs
    assert all('2C' in o for o in outs)
    # A hero hit may also take an own card when a monster with a block is in range: the monster
    # block (6D, no arrow) only answers a hit on a monster (p. 10). 4A: hit 4.
    outs = outcomes('4A7B1A6D2A')
    assert '4A7B1D6D2A' in outs               # own 1A -> 1D
    assert '4A7B1A6D2D' in outs               # own 2A -> 2D


def test_hero_hit_on_an_own_card_may_be_blocked_by_a_hero_block_in_range():
    # p. 10, Block: "Hero - May activate any one (block) that is in range of the attack to negate
    # received damage"; "(block) may be used to negate damage targeted at itself".
    # 1A hit 2 on 1A 2B 3A 7A: 2B (place 1) has a block -> rotate.
    outs = outcomes('1A2B3A7A')
    assert '1A2D3A7A' in outs                 # 2B takes the damage: 2B -> 2D
    assert '1A2B3D7A' in outs                 # 3A takes the damage: 3A -> 3D
    assert '1A2A3A7A' in outs                 # 2B blocks (itself or 3A): 2B rotates to 2A, no damage
    assert '1A2A3D7A' not in outs             # a block and damage together
    assert '1A2C3A7A' not in outs             # one hit is one damage
    # A monster block does not answer a hit on a hero card (wrong fix check).
    # 1A hit 2 on 1A 7B 2A: 7B (place 1) has a block.
    outs = outcomes('1A7B2A')
    assert '1A7B2D' in outs                   # own 2A is hit, 7B does not react
    assert '1A7A2A' in outs                   # 7B is targeted: it must block itself and rotates
    assert '1A7D2A' not in outs               # 7B may not take the damage (the monster block is a must)
    assert '1A7A2D' not in outs               # a block and damage together


def test_hero_own_block_does_not_cancel_the_hero_hit_on_a_monster():
    # R21, p. 10: a block answers only a hit on its own side ("damage targeted at itself" / "targeting
    # an ally card"). 1A hit 2 on 1A 2B 7A 8B: 2B (place 1) has a block; 8B (place 3) is out of range.
    outs = outcomes('1A2B7A8B')
    assert '1A2B7D8B' in outs                 # the hit on the monster 7A is not cancelled by 2B
    assert '1A2D7A8B' in outs                 # the hero may hit its own 2B ...
    assert '1A2A7A8B' in outs                 # ... and 2B may block it (2B rotates to 2A)
    assert '1A2B7A8B' in outs                 # or no hit at all
    assert '1A2B7A8D' not in outs             # 8B is out of range 2
    assert '1A2A7D8B' not in outs             # 2B's block and damage to 7A together


def test_monster_hit_still_takes_only_the_closest_enemy_hero():
    # R22, p. 9: the ogre hit is black = enemy; it takes the closest non-exhausted hero, never an ally.
    # 7A: hit 4, rotate. 8A (place 1) is an ally monster; 1A is the closest hero.
    outs = outcomes('7A8A1A2A')
    assert '7B8A1D2A' in outs
    assert '7B8D1A2A' not in outs             # never the ally monster
    assert '7B8A1A2D' not in outs             # only the closest hero


def test_monster_hit_takes_the_closest_card_that_is_not_exhausted():
    # R22, p. 9: the monster hit goes to the closest non-exhausted card in range X.
    # 7A hit 4: 1C is exhausted, so the closest living hero is 2A, not 3A.
    outs = outcomes('7A1C2A3A')
    assert '7B1C2D3A' in outs
    assert '7B1C2A3D' not in outs


def test_hit_infinity_reaches_the_whole_deck():
    # R23, p. 41 ("infinity"): hit with the infinity sign has the whole deck as range.
    # 9C: hit infinity. 1C is exhausted; the closest living hero 2A is at place 5.
    assert '9C7A8B6C1C2D' in outcomes('9C7A8B6C1C2A')


def test_hero_may_use_any_one_block_in_range_of_the_hit():
    # R24, p. 10: the hero MAY activate any one block that is in range of the hit and then does what
    # follows the arrow (rotate). The card with the block is rotated and nobody is damaged.
    # 7A hit 4 targets 1A. Blocks in range: 2B (place 2) and 4A (place 3).
    outs = outcomes('7A1A2B4A')
    assert '7B1D2B4A' in outs                 # no block: 1A is wounded
    assert '7B1A2A4A' in outs                 # 2B blocks and rotates
    assert '7B1A2B4B' in outs                 # 4A blocks and rotates
    assert '7B1D2A4A' not in outs             # a block and damage together
    assert '7B1D2B4B' not in outs


def test_monster_must_use_the_furthest_block_in_range_of_the_hit():
    # R25, p. 10: the monster MUST activate the furthest block in range of a hit at an ally card
    # (also itself); a block without an arrow only negates the damage.
    # 4A hit 4. Blocks in range: 7B (place 1) and 6D (place 3, block without arrow).
    # The furthest block is 6D: it negates the hit and does not rotate, 7B is not rotated.
    outs = outcomes('4A7B1A6D2A')
    assert '4A7D1A6D2A' not in outs           # 7B hit
    assert '4A7B1A6C2A' not in outs           # 6D hit
    assert '4A7A1A6D2A' not in outs           # 7B used as the block
    # Only 7B has a block (with the arrow, rotate): it blocks the hit on 7B and on 9A.
    outs = outcomes('4A1A7B9A')
    assert '4A1A7A9A' in outs
    assert '4A1A7D9A' not in outs
    assert '4A1A7B9D' not in outs
    # Printed v2.5 cards (2.5_-_a4.pdf page 1): 8A and 9B have a block -> rotate (C29, C34).
    # 4A hit 4 on 4A 8A 1A 9B 2A: the furthest monster block is 9B (place 3); 8A (place 1) is not used.
    outs = outcomes('4A8A1A9B2A')
    assert '4A8A1A9A2A' in outs               # 9B blocks and rotates to 9A
    assert '4A8B1A9B2A' not in outs           # the closer block 8A is not used
    assert '4A8D1A9B2A' not in outs           # no monster is damaged
    assert '4A8A1A9D2A' not in outs


# ---------------------------------------------------------------- heavy

def test_heavy_card_can_not_be_moved_by_enemies_but_allies_may_move_it():
    # R26, p. 11: cards with the Weight icon can not be moved by enemy cards, allies may move them.
    # The hero delay (1A row 2) and quicken (5A) can not move the heavy ogre 7A.
    outs = outcomes('1A7A9A2A')
    assert '1B7A2A9A' in outs                 # 9A is delayed instead
    assert '1B9A7A2A' not in outs
    assert '1B9A2A7A' not in outs
    for o in outcomes('5A1A2A7A'):
        assert numbers(o).index('7') == 3     # 7A stays at its place in every result
    for o in outcomes('1A7A9A2A'):
        assert numbers(o).index('7') == 1
    # The ogre 7C pulls its ally, the heavy ogre 8B: 1A is hit first, then 8B is the furthest ally.
    assert '7C8B1D9A' in outcomes('7C1A9A8B')


# ---------------------------------------------------------------- quicken, delay, pull, push

def test_quicken_moves_up_to_x_places_but_never_in_front_of_the_active_card():
    # R29, p. 7: quicken moves a card up to X spaces to the front, never in front of the active one.
    # 4A row 2: quicken 2.
    outs = outcomes('4A1A2A3A')
    assert '4A2A1A3A' in outs                 # 2A one place
    assert '4A1A3A2A' in outs                 # 3A one place
    assert '4A3A1A2A' in outs                 # 3A two places
    assert all(o.startswith('4A') for o in outs)


def test_delay_moves_up_to_x_places_but_not_past_the_bottom():
    # R30, p. 7: delay moves a card up to X spaces to the bottom of the deck; the bottom is the furthest.
    # 1A row 2: delay 2, rotate (1A becomes 1B).
    outs = outcomes('1A2A3A4A')
    assert '1B3A2A4A' in outs                 # 2A one place
    assert '1B3A4A2A' in outs                 # 2A two places (to the bottom)
    assert '1B2A4A3A' in outs                 # 3A one place (it can not go two)
    # nothing else with a moved card: the only other 1B deck is "rotate only" (1B2A3A4A)
    moved = {o for o in outs if o.startswith('1B')} - {'1B2A3A4A'}
    assert moved == {'1B3A2A4A', '1B3A4A2A', '1B2A4A3A'}


def test_delay_may_move_a_card_past_a_heavy_card_book_example():
    # R27, p. 8 example: deck 1C 8A 7A 5A, 1C row 2 = delay 2. The highlighted card 8A is delayed
    # 2 spaces past the heavy 7A: 1C 7A 5A 8A (the heavy card shifts up by one place).
    outs = outcomes('1C8A7A5A')
    assert '1C7A5A8A' in outs                 # the book result
    assert '1C7A8A5A' in outs                 # 8A one place (still allowed)
    # R26 still holds: the heavy 7A is never the target of the delay
    assert '1C8A5A7A' not in outs             # 7A delayed one place
    # 5A is at place 3 (the bottom): it can not be delayed (R30)
    assert all(numbers(o)[0] == '1' for o in outs)
    assert all(numbers(o).index('5') >= 2 for o in outs)


def test_delay_near_a_heavy_card_keeps_every_distance_and_passes_it():
    # R27, p. 7 (up to X spaces) and p. 8: deck 1A 2A 7A 3A 4A, 1A row 2 = delay 2, rotate.
    outs = outcomes('1A2A7A3A4A')
    assert '1B7A2A3A4A' in outs               # 2A one place, past the heavy 7A
    assert '1B7A3A2A4A' in outs               # 2A two places, past 7A and 3A
    assert '1B2A7A4A3A' in outs               # 3A one place (the bottom is the furthest)
    assert '1B2A3A7A4A' not in outs           # 7A is not moved by the hero (R26)


def test_quicken_passes_a_heavy_card_book_example():
    # R27, p. 7 example: deck 5A 7A 8A 1C, 5A row 1 = quicken 2, hit 2. The highlighted card 1C (place 3)
    # is quickened 2 spaces, past the heavy 7A, to place 1: 5A 1C 7A 8A.
    outs = outcomes('5A7A8A1C')
    assert '5A1C7A8A' in outs                 # the book result (two places, past the heavy 7A)
    assert '5A7A1C8A' in outs                 # one place


def test_quicken_keeps_every_distance_when_the_far_place_holds_a_heavy_card():
    # R28, p. 7 (up to X spaces): deck 5B 7A 2A 3A, 5B row 2 = quicken 2, rotate (5B becomes 5A).
    outs = outcomes('5B7A2A3A')
    assert '5A7A3A2A' in outs                 # 3A one place
    assert '5A3A7A2A' in outs                 # 3A two places, past the heavy 7A
    assert '5A2A7A3A' in outs                 # 2A one place, past the heavy 7A
    # never in front of the active card (R29)
    assert all(numbers(o)[0] == '5' for o in outs)
    assert all(numbers(o).index('5') == 0 for o in outs)


def test_heavy_card_is_still_no_quicken_target_and_never_moves_by_itself():
    # R26 together with R27/R28: deck 5A 1C 8A 7A, 5A row 1 = quicken 2. The heavy 7A (place 3) can not
    # be chosen by the hero, so 7A never goes up one or two places.
    outs = outcomes('5A1C8A7A')
    assert '5A8A1C7A' in outs                 # 8A one place, past 1C (allowed)
    assert '5A1C7A8A' not in outs             # 7A one place
    assert '5A7A1C8A' not in outs             # 7A two places


def test_pull_takes_the_furthest_card_in_range_and_skips_exhausted_heroes():
    # R31, p. 8: pull moves the furthest card in range X behind the active one; when pulling heroes,
    # do not target exhausted enemies.
    # 8D: pull 4, then hit 1. In range 4 are 1A, 7A, 2A, 3C. 3C is exhausted, so 2A is the furthest
    # target; it goes to place 1 and the hit takes it (2D).
    outs = outcomes('8D1A7A2A3C')
    assert '8D2D1A7A3C' in outs
    assert '8D3C1A7A2A' not in outs           # an exhausted hero was pulled


def test_push_takes_the_closest_card_in_range_and_may_take_an_exhausted_one():
    # R32, p. 8: push moves the closest card in range X to the bottom of the deck.
    # 9A: push 3, push 3, rotate. Range 3: 7A, 1C, 2A. The closest enemy is the exhausted 1C
    # (nothing says exhausted cards are skipped): 1C goes to the bottom. The second push: 2A is closest.
    outs = outcomes('9A7A1C2A3A')
    assert '9B7A3A1C2A' in outs
    assert '9B7A1C2A3A' not in outs           # 1C skipped


# ---------------------------------------------------------------- heal

def test_monster_heal_takes_the_closest_wounded_ally():
    # R34, p. 9: the monster heals the closest wounded card (brown icon: ally).
    # 7B row 1: heal, rotate. 1D is a wounded hero (not an ally). 6D is closer than 8D.
    outs = outcomes('7B1D6D8D')
    assert '7A1D6A8D' in outs
    assert '7A1D6D8A' not in outs
    assert '7A1A6D8D' not in outs


def test_heal_turns_the_card_to_section_a_the_starting_position():
    # R35, p. 1 and p. 9: the starting position is section A (circle in the top right corner).
    # 2B row 1: heal, rotate. 4C is wounded in section C and 3D in section D.
    outs = outcomes('2B3D4C')
    assert '2A3A4C' in outs
    assert '2A3D4A' in outs
    assert '2A3B4C' not in outs
    assert '2A3D4B' not in outs


def test_warrior_heal_icon_is_white_any_card_and_ogre_heal_is_brown_ally():
    # R33, C38, p. 5 (white = any card, brown = allies) and the help card "Return any (wounded) card
    # to its starting position". Warrior heals: 2B, 2D, 4D. Ogre heals: 7B, 8B, 9D.
    from cards import cards
    for number in range(1, 10):
        heals = [action for section in 'ABCD' for row in cards[number][section][1:] for action in row
                 if action[0] == 'heal']
        expected = 'any' if number <= 5 else 'ally'
        assert all(action[2] == expected for action in heals), number
    assert [n for n in range(1, 10) if any(a[0] == 'heal' for s in 'ABCD' for r in cards[n][s][1:] for a in r)] \
        == [2, 4, 7, 8, 9]


def test_hero_heal_may_target_a_wounded_monster_book_example():
    # R33, p. 9 (Heal): "Choose any (wounded) card in the deck and rotate it to its starting position".
    # 2B row 1: heal, rotate. 3D and 4C are wounded heroes, 6D is a wounded monster (card 6: D wounded).
    # Healing goes to section A; the rotate turns 2B to 2A (p. 9, Rotate); the rotate of a chosen row is mandatory (R5).
    outs = outcomes('2B3D6D4C')
    assert '2A3D6A4C' in outs                 # the monster 6D -> 6A (the new case)
    assert '2B3D6A4C' not in outs             # no heal without the rotate (R5)
    assert '2A3A6D4C' in outs                 # an own hero card 3D -> 3A (worked before)
    assert '2A3D6D4A' in outs                 # an own hero card 4C -> 4A (worked before)
    # a heal only returns to section A, never to B
    assert '2A3D6B4C' not in outs
    # the heal does not change two cards at once (one heal in this row)
    assert '2A3A6A4C' not in outs
    assert '2A3A6D4A' not in outs


def test_hero_heal_reaches_a_wounded_monster_at_any_distance_and_from_2d():
    # R33, p. 9: "any (wounded) card in the deck" has no range. 2B heals 9D at the last place (8).
    assert '2A1A3A4A5A6A7A8A9A' in outcomes('2B1A3A4A5A6A7A8A9D')
    # 2D row 1 is a heal too (C38). Its rotate turns 2D to 2C (D <-> C, p. 9), the heal 6D -> 6A.
    outs = outcomes('2D6D')
    assert '2C6A' in outs
    assert '2D6A' not in outs                 # no heal without the rotate (R5)


def test_hero_heal_does_not_heal_exhausted_or_healthy_cards():
    # R33, p. 9: only a (wounded) card can be healed. 3C and 6C are exhausted, 4B is healthy.
    # 4B is not the start section: a wrong heal of 4B would show as 4A.
    # 2B has no hit: no section of the cards 3, 4 and 6 may change, only 2B -> 2A is possible.
    outs = outcomes('2B3C6C4B')
    for o in outs:
        assert sorted(re.findall(r'\d[ABCD]', o)) == sorted(['3C', '6C', '4B', o[:2]]), o
        assert o[:2] in ('2A', '2B')
    assert '2A3C6C4B' in outs
    assert '2A3C6C4A' not in outs


def test_hero_heal_never_targets_the_active_card():
    # R15, p. 5: a card can NEVER target itself. 2D is wounded and active, nobody else is wounded:
    # a heal of the active card would give 2A or 2B, which must never appear (2C is the rotate).
    outs = outcomes('2D3A6A')
    assert '2C3A6A' in outs
    assert all(o[:2] in ('2C', '2D') for o in outs)


def test_monster_heal_never_targets_a_hero_even_if_it_is_closer():
    # R34, p. 5 and p. 9: the ogre heal icon is brown = allies; heroes are never healed by a monster.
    # 7B row 1: heal, rotate. The hero 1D is the closest wounded card, the monster 6D is the next one.
    outs = outcomes('7B1D6D')
    assert '7A1D6A' in outs
    assert not any('1A' in o or '1B' in o for o in outs)
    # no wounded ally: the heal does nothing for the heroes 1D and 2D (row 2 hits the closest hero)
    outs = outcomes('7B1D2D6A')
    assert not any(h in o for o in outs for h in ('1A', '1B', '2A', '2B'))


# ---------------------------------------------------------------- card data v2.5 (C4, C8, C9, C15, C21, C22, C29, C34)
# The printed cards: gamerules/2.5_-_a4.pdf, PDF page 1 = sections A/B, page 2 = sections C/D.
# Section letters of the ogre: A, B healthy, D wounded, C exhausted.

# Every changed section, written by hand from the printed card: (life and block, row 1, row 2).
PRINTED_V25 = {
    # card 1 D (page 2): wounded; row 1: delay 3, hit 2, hit 2, rotate; row 2: quicken 2
    (1, 'D'): (dict(life='wounded'),
               (('delay', 3, 'any'), ('hit', 2, 'any'), ('hit', 2, 'any'), ('rotate', 0, 'self')),
               (('quicken', 2, 'any'),)),
    # card 2 D (page 2): wounded; row 1: heal, heal, rotate; row 2: delay 3
    (2, 'D'): (dict(life='wounded'),
               (('heal', 'any', 'any'), ('heal', 'any', 'any'), ('rotate', 0, 'self')),
               (('delay', 3, 'any'),)),
    # card 3 A (page 1): healthy; row 1: quicken 2, rotate; row 2: delay 2, rotate
    (3, 'A'): (dict(life='healthy'),
               (('quicken', 2, 'any'), ('rotate', 0, 'self')),
               (('delay', 2, 'any'), ('rotate', 0, 'self'))),
    # card 4 C (page 2): wounded; row 1: hit 4; row 2: quicken 1, quicken 1
    (4, 'C'): (dict(life='wounded'),
               (('hit', 4, 'any'),),
               (('quicken', 1, 'any'), ('quicken', 1, 'any'))),
    # card 6 A (page 1): healthy, block -> rotate; row 1: pull 5, hit 1 (no rotate)
    (6, 'A'): (dict(life='healthy', shield=(('rotate', None, 'self'),)),
               (('pull', 5, 'enemy'), ('hit', 1, 'enemy'))),
    # card 6 B (page 1): healthy, no block; row 1: hit 4, push 3, rotate
    (6, 'B'): (dict(life='healthy'),
               (('hit', 4, 'enemy'), ('push', 3, 'enemy'), ('rotate', 0, 'self'))),
    # card 8 A (page 1): healthy, block -> rotate; row 1: hit 4, rotate
    (8, 'A'): (dict(life='healthy', shield=(('rotate', None, 'self'),)),
               (('hit', 4, 'enemy'), ('rotate', 0, 'self'))),
    # card 9 B (page 1): healthy, block -> rotate; row 1: hit 5, rotate
    (9, 'B'): (dict(life='healthy', shield=(('rotate', None, 'self'),)),
               (('hit', 5, 'enemy'), ('rotate', 0, 'self'))),
}


def test_card_data_of_the_changed_sections_is_the_printed_v25_card():
    # C4, C8, C9, C15, C21, C22, C29, C34: cards.py must hold the printed v2.5 card (an edit by mistake fails here).
    from cards import cards
    for (number, letter), expected in PRINTED_V25.items():
        assert cards[number][letter] == expected, f'{number}{letter}'


def test_1d_row1_delay_hit_hit_rotate_and_row2_quicken():
    # C4, printed card 1 D (2.5_-_a4.pdf page 2); rules p. 3 (hero: every action optional, rotate
    # mandatory), p. 7 (delay), p. 9 (hit, rotate D -> C).
    # Deck 1D 9A 7A: no card has a block, 7A is heavy (the hero can not move it, R26).
    # Row 1: delay 3 can move only 9A (one place, to the bottom): 9A 7A or 7A 9A.
    # Then up to two hits of range 2 (9A: A -> D -> C, 7A: A -> D -> C), then 1D rotates to 1C.
    row1 = ['9A7A', '7A9A',                              # no hit
            '9D7A', '9A7D', '7D9A', '7A9D',              # one hit
            '9C7A', '9D7D', '9A7C', '7C9A', '7D9D', '7A9C']  # two hits
    # Row 2: quicken 2 has no target (9A is already at place 1, 7A is heavy).
    expected = {'1C' + rest for rest in row1} | {'1D9A7A'}   # 1D9A7A = no row (R6)
    assert set(outcomes('1D9A7A')) == expected
    assert '1D9D7A' not in expected                      # the old card (hit 4, no rotate)


def test_2d_row1_heals_two_wounded_cards_then_rotates():
    # C8, printed card 2 D (2.5_-_a4.pdf page 2): row 1 heal, heal, rotate; row 2 delay 3.
    # Rules p. 9 (heal: any wounded card to section A; rotate D -> C), p. 7 (delay).
    # Deck 2D 3D 4C: 3D and 4C are wounded.
    expected = {
        '2C3D4C',                                        # row 1, rotate only
        '2C3A4C', '2C3D4A',                              # one heal
        '2C3A4A',                                        # two heals (new in v2.5)
        '2D4C3D',                                        # row 2: delay 3 moves 3D one place (bottom)
        '2D3D4C',                                        # no row
    }
    assert set(outcomes('2D3D4C')) == expected


def test_3a_rows_quicken_2_and_delay_2_both_with_rotate():
    # C9, printed card 3 A (2.5_-_a4.pdf page 1): row 1 quicken 2, rotate; row 2 delay 2, rotate.
    # The hero may pick any row (p. 3), so the row order does not change play; the shape test checks the order.
    # Deck 3A 1A 2A 4A; every result with an action is rotated to 3B.
    expected = {
        '3B1A2A4A',                                      # rotate only
        '3B2A1A4A',                                      # quicken 2A one place (or delay 1A one place)
        '3B1A4A2A',                                      # quicken 4A one place (or delay 2A one place)
        '3B4A1A2A',                                      # quicken 4A two places
        '3B2A4A1A',                                      # delay 1A two places
        '3A1A2A4A',                                      # no row
    }
    assert set(outcomes('3A1A2A4A')) == expected


def test_4c_row2_quicken_1_twice():
    # C15, printed card 4 C (2.5_-_a4.pdf page 2): row 1 hit 4; row 2 quicken 1, quicken 1 (no rotate).
    # Rules p. 7 (quicken up to X places, never in front of the active card), p. 9 (hit).
    # Deck 4C 1A 2A 3A.
    expected = {
        '4C1A2A3A',                                      # no row (or a card quickened and back)
        '4C2A1A3A', '4C1A3A2A',                          # one quicken
        '4C2A3A1A', '4C3A1A2A',                          # two quickens (new in v2.5)
        '4C1D2A3A', '4C1A2D3A', '4C1A2A3D',              # row 1: hit 4
    }
    assert set(outcomes('4C1A2A3A')) == expected


def test_6a_has_a_block_and_its_row_has_no_rotate():
    # C21, printed card 6 A (2.5_-_a4.pdf page 1): healthy, block -> rotate; row 1 pull 5, hit 1 (no rotate).
    # R25, p. 10: the monster must use the furthest block in range of a hit that targets a monster.
    # 1A hit 2 on 1A 6A 2A: 6A (place 1) is in range and has a block: it blocks and rotates to 6B.
    outs = outcomes('1A6A2A')
    assert set(outs) == {
        '1A6B2A',                                        # 6A blocks the hit on itself
        '1A6A2D',                                        # the hero hits its own 2A (no hero block)
        '1B6A2A', '1B2A6A',                              # row 2: rotate only, delay 6A
        '1A6A2A',                                        # no row
    }
    assert '1A6D2A' not in outs                          # 6A is never damaged: the block is a must
    # 6A active: pull 5 takes the furthest hero 2A to place 1, hit 1 wounds it; 6A does not rotate
    # (no rotate in the row) and its own block does nothing on its own turn.
    outs = outcomes('6A1A2A')
    assert '6A2D1A' in outs
    assert not any(o.startswith('6B') for o in outs)


def test_6b_has_no_block_and_rotates_after_hit_and_push():
    # C22, printed card 6 B (2.5_-_a4.pdf page 1): healthy, no block; row 1 hit 4, push 3, rotate.
    # A hero hit on 6B damages it (6B -> 6D wounded), no block.
    outs = outcomes('1A6B2A')
    assert '1A6D2A' in outs
    assert '1A6A2A' not in outs                          # no block, so no rotate by a block
    # 6B active, deck 6B 1A 2A 3A: hit 4 wounds the closest hero 1A, push 3 moves the closest hero
    # (1D) to the bottom, then 6B rotates to 6A.
    outs = outcomes('6B1A2A3A')
    assert set(outs) == {'6A2A3A1D', '6B1A2A3A'}         # 6B1A2A3A = "do nothing", never used by a monster
    assert '6B2A3A1D' not in outs                        # the rotate is in the row


def test_8a_has_a_block():
    # C29, printed card 8 A (2.5_-_a4.pdf page 1): healthy, block -> rotate; row 1 hit 4, rotate.
    # 1A hit 2 on 1A 8A 2A: 8A blocks (R25, p. 10) and rotates to 8B; it is never damaged (8D).
    outs = outcomes('1A8A2A')
    assert '1A8B2A' in outs
    assert '1A8D2A' not in outs


def test_9b_has_a_block_and_a_hero_can_not_hit_it_directly():
    # C34, printed card 9 B (2.5_-_a4.pdf page 1): healthy, block -> rotate; row 1 hit 5, rotate.
    # Deck 1D 6A 9B 7A (the old data let 1D hit 9B). 1D row 1: delay 3, hit 2, hit 2, rotate (C4).
    # 6A and 9B have a block (C21, C34), 7A is heavy. A hero hit at a monster is always answered by the
    # furthest monster block in range 2 (R25, p. 10), then that card rotates (6A -> 6B, 9B -> 9A).
    # Delay 3: 6A one place, 6A two places (past the heavy 7A, R27), or 9B one place.
    no_hit = ['6A9B7A', '9B6A7A', '9B7A6A', '6A7A9B']
    # first hit: the furthest block in places 1-2 rotates
    one_hit = ['6A9A7A', '9B6B7A', '9A7A6A', '6B7A9B']
    # second hit: a block is still in range for the first two; the last two have no block in range,
    # so the hit damages a card
    two_hits = ['6B9A7A', '9A6B7A', '9D7A6A', '9A7D6A', '6D7A9B', '6B7D9B']
    expected = {'1C' + rest for rest in no_hit + one_hit + two_hits}
    expected |= {'1D9B6A7A',                             # row 2: quicken 2 moves 9B to place 1
                 '1D6A9B7A'}                             # no row
    outs = outcomes('1D6A9B7A')
    assert set(outs) == expected
    assert '1D6A9D7A' not in outs                        # the old result: 9B hit directly
    assert '1C6A9D7A' not in outs                        # 9B hit directly after a skipped delay
