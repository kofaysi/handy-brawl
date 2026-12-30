"""
Hand-built tests for the rules of the Tangled Hair (cards 51-54), see docs/rules/tangled-hair-check.md: the row ids
(R1...) are in the comments. The expected decks are worked out by hand from the rulebook 2.5 (pp. 39-40) and the
printed cards, not copied from the engine. A deck is written from the top card down, e.g. '46A47B60A'.

The tests of the Wall use small made-up cards (monkeypatch into cards.CARDS): a monster 60 with the feature Wall,
heroes 46-48, a monster 61 and 62.
"""
import pytest

import cards
import deck
import handybrawl as hb
from cardmodel import (ALLY, ANY, ENEMY, EXHAUSTED, HEALTHY, HERO, INF, MONSTER, WOUNDED, card, death, delay, flip,
                       heal, hit, inspire, pull, push, quicken, rotate, sec, teleport, validate_card)
from helpers import outcomes


@pytest.fixture(autouse=True)
def _fresh_status_cache(monkeypatch):
    monkeypatch.setattr(hb, '_card_status', {})


def hero(monkeypatch, number, A=None):
    """A made-up hero card: A wounded (with the given section), the others plain."""
    monkeypatch.setitem(cards.CARDS, number, card(
        number, 'assassin', HERO, A=A or sec('A', WOUNDED), B=sec('B', WOUNDED), C=sec('C', EXHAUSTED),
        D=sec('D', EXHAUSTED)))


def monster(monkeypatch, number, A=None, B=None, C=None, D=None):
    """A made-up monster card: A healthy, B wounded, C and D exhausted, no rows by default."""
    monkeypatch.setitem(cards.CARDS, number, card(
        number, 'ogre', MONSTER, A=A or sec('A', HEALTHY), B=B or sec('B', WOUNDED), C=C or sec('C', EXHAUSTED),
        D=D or sec('D', EXHAUSTED)))


def monster_turn(start):
    """The decks after the turn of the monster on top of `start`: the menu without "do nothing" (the monster may not
    choose it when it has another outcome, game.py)."""
    return [h for h in outcomes(start) if h != start]


def wall(monkeypatch, number=60):
    """A monster card whose face A shows the feature Wall."""
    monster(monkeypatch, number, A=sec('A', HEALTHY, features=('wall',)))


# ---------------------------------------------------------------- Wall (R1-R4, p. 39)

def test_a_hero_delay_cannot_move_a_card_over_a_wall(monkeypatch):
    # R1: "Enemy actions cannot move anything over a card with a Wall feature." 46 A: delay 2 ally. 47 would pass the
    # Wall 60 at its first step: no result for it. 48 is the last card before the Wall: it cannot pass it either.
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [delay(2, ALLY)]))
    hero(monkeypatch, 47)
    wall(monkeypatch)
    monster(monkeypatch, 61)
    assert outcomes('46A47A60A61A') == ['46A47A60A61A']


def test_a_delay_goes_as_far_as_the_card_before_the_wall(monkeypatch):
    # R2 (E50): "up to X spaces": 47 goes one place (over 48) and stops in front of the Wall; no second step.
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [delay(2, ALLY)]))
    hero(monkeypatch, 47)
    hero(monkeypatch, 48)
    wall(monkeypatch)
    assert outcomes('46A47A48A60A') == ['46A47A48A60A', '46A48A47A60A']


def test_a_hero_quicken_cannot_move_a_card_over_a_wall(monkeypatch):
    # R1, R2: 46 A: quicken 2 ally. 47 (place 2) is behind the Wall 60 (place 1): no move. 48 (place 3) passes 47 and
    # stops in front of the Wall.
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [quicken(2, ALLY)]))
    hero(monkeypatch, 47)
    hero(monkeypatch, 48)
    wall(monkeypatch)
    assert outcomes('46A60A47A48A') == ['46A60A47A48A', '46A60A48A47A']


def test_a_hero_delay_of_an_enemy_card_cannot_cross_the_wall_either(monkeypatch):
    # R1: the Wall stops every card that an enemy action moves, also an enemy card (hero 46 delays the monster 61).
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [delay(1, ENEMY)]))
    monster(monkeypatch, 61)
    wall(monkeypatch)
    # 61 (place 1) would pass the Wall 60 (place 2): no move. The Wall itself may move over 62 (place 3).
    monster(monkeypatch, 62)
    assert outcomes('46A61A60A62A') == ['46A61A60A62A', '46A61A62A60A']


def test_teleport_can_swap_cards_across_a_wall(monkeypatch):
    # R3: "You can use Teleport to swap places of 2 cards, even if they are on the different sides of the card with
    # a Wall feature." 47 and 48 swap over the Wall 60.
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [teleport(ALLY)]))
    hero(monkeypatch, 47)
    hero(monkeypatch, 48)
    wall(monkeypatch)
    assert '46A48A60A47A' in outcomes('46A47A60A48A')


def test_the_monster_of_the_wall_card_may_pull_over_it(monkeypatch):
    # R1 (E50): the actor 61 is an ally of the Wall 60, so it is not an enemy action: 61 pulls its furthest ally 62
    # in front of the hero 47 and over the Wall 60.
    monster(monkeypatch, 61, A=sec('A', HEALTHY, [pull(INF, ALLY)]))
    hero(monkeypatch, 47)
    wall(monkeypatch)
    monster(monkeypatch, 62)
    assert '61A62A47A60A' in outcomes('61A47A60A62A')


def test_a_wall_that_is_not_face_up_does_not_stop_anything(monkeypatch):
    # R1: the feature is on the face that is up. 60 shows face B (plain): the delay is not stopped.
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [delay(2, ALLY)]))
    hero(monkeypatch, 47)
    wall(monkeypatch)
    assert outcomes('46A47A60B') == ['46A47A60B', '46A60B47A']


# ---------------------------------------------------------------- the mandatory row (R5, p. 39)

def test_a_mandatory_row_that_only_rotates_is_played(monkeypatch):
    # R5: 53 C is "!1: rotate" on an exhausted section: the card goes C -> D (E10: a rotate is a change of the game).
    hero(monkeypatch, 46)
    monster(monkeypatch, 61, C=sec('C', EXHAUSTED, [rotate()]))
    assert monster_turn('61C46A') == ['61D46A']


def test_a_mandatory_row_flips_when_its_heal_has_no_target(monkeypatch):
    # R5: 51 B is "!1: heal ally, flip". No ally is wounded: the heal does nothing, the flip B -> D is done.
    hero(monkeypatch, 46)
    monster(monkeypatch, 61, B=sec('B', EXHAUSTED, [heal(ALLY), flip()]))
    assert monster_turn('61B46A') == ['61D46A']


def test_a_mandatory_row_heals_and_flips_when_it_can(monkeypatch):
    # R5, R16: the heal has a target (62 is wounded on face B): it returns to its starting section, then the flip.
    hero(monkeypatch, 46)
    monster(monkeypatch, 61, B=sec('B', EXHAUSTED, [heal(ALLY), flip()]))
    monster(monkeypatch, 62)
    assert monster_turn('61B46A62B') == ['61D46A62A']


# ---------------------------------------------------------------- the card data (Table C, printed cards v2.5)

# number -> face -> (life, features, block, rows); the block is None (none), [] (a bare block) or the actions after it
_INV_WALL = {'invulnerability', 'wall'}
PRINTED = {
    51: {'A': (EXHAUSTED, _INV_WALL, None, [[pull(INF, ALLY), rotate()]]),
         'B': (EXHAUSTED, _INV_WALL, [], [[heal(ALLY), flip()]]),
         'C': (EXHAUSTED, _INV_WALL, None, [[death()]]),
         'D': (EXHAUSTED, _INV_WALL, [], [[push(INF, ENEMY), pull(INF, ALLY), rotate()]])},
    52: {'A': (HEALTHY, {'heavy'}, [rotate()], []),
         'B': (HEALTHY, set(), [flip()], [[rotate()]]),
         'C': (EXHAUSTED, set(), None, []),
         'D': (WOUNDED, {'heavy'}, [rotate()], [[flip()]])},
    53: {'A': (HEALTHY, {'heavy'}, [rotate()], []),
         'B': (HEALTHY, set(), [flip()], []),
         'C': (EXHAUSTED, set(), None, [[rotate()]]),
         'D': (WOUNDED, {'heavy'}, [rotate()], [[flip()]])},
    54: {'A': (HEALTHY, set(), [rotate()], []),
         'B': (HEALTHY, {'heavy'}, [flip()], [[rotate()]]),
         'C': (EXHAUSTED, set(), None, [[rotate()]]),
         'D': (WOUNDED, set(), [rotate()], [])},
}


def test_the_tangled_hair_cards_match_the_printed_cards():
    wrong = []
    for number, faces in PRINTED.items():
        c = cards.CARDS[number]
        if (c.name, c.side) != ('tangled-hair', 'monster'):
            wrong.append(f'{number} name/side')
        assert validate_card(c) == [], number
        for face, (life, features, block, rows) in faces.items():
            section = c.sections[face]
            if [list(row) for row in section.rows] != rows:
                wrong.append(f'{number}{face} rows')
            if section.life != life:
                wrong.append(f'{number}{face} life')
            if set(section.features) != features or section.props or section.side is not None:
                wrong.append(f'{number}{face} feature/property/side')
            expected = {} if block is None else {'shield': tuple(block)}
            if section.reactions != expected:
                wrong.append(f'{number}{face} reaction')
    assert wrong == []


# ---------------------------------------------------------------- the block that flips (R9)

def test_the_flip_of_a_block_is_marked_as_the_block_in_the_menu(monkeypatch):
    # R9: card 61 B (like 52 B): healthy, a block that flips the card (B -> D). The hero hit 1 is negated, the monster
    # must block: the flip is the reaction of the block, not an action of the card.
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [hit(1, ENEMY)]))
    monster(monkeypatch, 61, B=sec('B', HEALTHY, shield=[flip()]))
    blocked = [d for d in hb.play_card(deck.Deck('46A61B')) if d.hash_str == '46A61D']
    assert blocked
    assert [a.reaction for a in blocked[0].actions if a.kind == 'flip'] == ['block']


def test_the_real_tangled_hair_cards_have_a_text_and_a_colour():
    import display
    text = display.describe_card([51, 'D'])
    assert 'invulnerability' in text and 'wall' in text and 'block' in text
    assert 'row 1:' in text and '>> push' in text and '<< pull' in text
    assert 'block \u21a9 flip' in display.describe_card([52, 'B'])
    for number in (51, 52, 53, 54):
        assert display.colour_card_hash([number, 'A'])   # no KeyError: the card has a colour


# ---------------------------------------------------------------- the real cards in play (worked out by hand)

def test_the_real_51_c_is_death_and_the_hero_loses(monkeypatch):
    # R13: 51 C row 1 is Death: the game is lost at once.
    hero(monkeypatch, 46)
    result = [d for d in hb.play_card(deck.Deck('51C46A52A')) if d.hash_str != '51C46A52A']
    assert result and all(d.dead for d in result)
    assert hb.get_status(result[0])['hero'] == 0


def test_card_51_counts_as_exhausted_for_the_win(monkeypatch):
    # R12 (E49): the hero wins when 52, 53 and 54 are exhausted; 51 (white hearts on every section) does not prevent it.
    hero(monkeypatch, 46)
    assert hb.get_status(deck.Deck('46A51A52C53C54C'))['monster'] == 0
    assert hb.get_status(deck.Deck('46A51A52C53C54B'))['monster'] > 0


def test_a_hero_cannot_hurt_card_51(monkeypatch):
    # R6: 51 is Invulnerable. A hit 3 at 51 A (place 1) and 52 A (place 2): only 52 can be the target; 52 A shows a
    # block that rotates it (A -> B) and the monster must use it. 51 never changes.
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [hit(3, ENEMY)]))
    result = outcomes('46A51A52A')
    assert result == ['46A51A52A', '46A51A52B']


def test_a_hero_delay_cannot_pass_the_real_51(monkeypatch):
    # R1: 51 is a Wall on every section: 47 (place 1) would pass 51 (place 2).
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [delay(2, ALLY)]))
    hero(monkeypatch, 47)
    assert outcomes('46A47A51B52A') == ['46A47A51B52A']


def test_the_bare_block_of_51_b_negates_the_hit_on_the_card_in_front_of_it(monkeypatch):
    # R9: "Must activate the furthest block that is in range of a hit that is targeting an ally card". Hit 3: 51 B
    # (place 2) is the furthest block in range of the hit at 52 (place 1). It negates the damage with no rotation:
    # 52 A neither turns nor is hurt (its own block would turn it to 52 B).
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [hit(3, ENEMY)]))
    assert outcomes('46A52A51B') == ['46A52A51B']


# ---------------------------------------------------------------- Invulnerability and inspire, heal (R6, pp. 16, 40)

def test_a_werewolf_cannot_inspire_the_invulnerable_card_51():
    # R6: "cannot be targeted by any enemy action". 28 B: inspire enemy, then a heal. Inspiring 51 C would be Death.
    # The real pair werewolf / Tangled Hair: no result is dead, and 51 never turns.
    result = hb.play_card(deck.Deck('28B51C52A29A'))
    assert not any(d.dead for d in result)
    assert all('51C' in d.hash_str for d in result)


def test_an_enemy_inspire_skips_a_card_that_cannot_be_targeted(monkeypatch):
    # R6: 46 A: inspire enemy. 60 is an enemy with Invulnerability: it cannot be inspired; 61 can (it rotates itself).
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [inspire(ENEMY)]))
    monster(monkeypatch, 60, A=sec('A', HEALTHY, [rotate()], features=('invulnerability',)))
    monster(monkeypatch, 61, A=sec('A', HEALTHY, [rotate()]))
    assert outcomes('46A60A61A') == ['46A60A61A', '46A60A61B']


def test_an_ally_inspire_still_reaches_an_invulnerable_ally(monkeypatch):
    # p. 16: "Allies can still target cards with Invulnerability."
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [inspire(ALLY)]))
    monster(monkeypatch, 60)
    hero(monkeypatch, 47, A=sec('A', WOUNDED, [rotate()], features=('invulnerability',)))
    assert outcomes('46A47A60A') == ['46A47A60A', '46A47B60A']


def test_a_white_heal_skips_an_enemy_card_that_cannot_be_targeted(monkeypatch):
    # R6: 46 A: heal any (white). 60 is a wounded enemy with Invulnerability on face B: it is not healed; 61 is.
    hero(monkeypatch, 46, A=sec('A', WOUNDED, [heal(ANY)]))
    monster(monkeypatch, 60, B=sec('B', WOUNDED, features=('invulnerability',)))
    monster(monkeypatch, 61)
    assert outcomes('46A60B61B') == ['46A60B61A', '46A60B61B']
