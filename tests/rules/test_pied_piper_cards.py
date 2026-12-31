"""
Tests of the Pied Piper cards 55-58 and the Rats 59 as printed (docs/rules/pied-piper-check.md, Table C and the rules
R1-R5): the data against the printed cards, Summon the Rats, the Rats as a set of their own, the rows of the Rats and
the win rule. The expected decks are worked out by hand from the rulebook 2.5 (pp. 41-42) and the printed cards.
A deck is written from the top card down, e.g. '55C59A60A'.
"""
import pytest

import cards
import deck
import handybrawl as hb
from cardmodel import (ALLY, ANY, ENEMY, EXHAUSTED, HEALTHY, HERO, MONSTER, WOUNDED, arrow, death, delay, hit, hypnosis,
                       is_rats, maneuver, quicken, rotate, sec, summon, teleport, validate_card)
from helpers import monster, outcomes, piper, status


@pytest.fixture(autouse=True)
def _fresh_status_cache(monkeypatch):
    # get_status keeps the life of (number, face) in a cache; the made-up cards change from test to test
    monkeypatch.setattr(hb, '_card_status', {})


# ---------------------------------------------------------------- the card data (Table C, printed cards v2.5)

# the actions as the printed cards show them (pied-piper-check.md, "Notation of Table C")
TOKENS = {'arrow': arrow(1), 'tp': teleport(ENEMY), 'man': maneuver(), 'hyp': hypnosis(), 'summon': summon(),
          'rot': rotate(), 'h0': hit(0, ANY), 'q2 (A)': quicken(2, ALLY), 'q1 (A)': quicken(1, ALLY),
          'q1 (E)': quicken(1, ENEMY), 'q2 (E)': quicken(2, ENEMY), 'd1 (A)': delay(1, ALLY),
          'd1 (E)': delay(1, ENEMY)}
LIFE = {'A': HEALTHY, 'B': HEALTHY, 'C': EXHAUSTED, 'D': WOUNDED}
PRINTED = {   # number: {face: (modifier, rotate after it?, rows)}
    55: {'A': (-2, True, ['arrow', 'tp, man']),
         'B': (1, True, ['hyp, rot', 'h0, rot', 'q2 (A)']),
         'C': (1, False, ['hyp', 'summon', 'tp, man']),
         'D': (1, True, ['hyp', 'arrow, tp', 'man'])},
    56: {'A': (-2, True, ['hyp, rot', 'summon, tp', 'man']),
         'B': (1, True, ['arrow, d1 (A)', 'h0, q1 (E)', 'man, man, rot']),
         'C': (-1, False, ['arrow, q1 (E)', 'tp, man']),
         'D': (-1, True, ['hyp', 'summon', 'tp'])},
    57: {'A': (1, True, ['h0, q1 (E)', 'tp, rot']),
         'B': (-1, True, ['arrow, tp', 'q1 (A)']),
         'C': (1, False, ['arrow, q1 (E)', 'h0, man']),
         'D': (1, True, ['hyp', 'summon', 'h0, tp'])},
    58: {'A': (1, True, ['hyp, q2 (E)', 'summon, d1 (A)', 'q1 (E), man']),
         'B': (-1, True, ['tp, arrow, rot', 'd1 (A), man']),
         'C': (-1, False, ['hyp', 'summon', 'h0, d1 (E)']),
         'D': (-1, True, ['arrow, tp', 'q2 (E), man'])},
}


def printed_row(text):
    return [TOKENS[token] for token in text.split(', ')]


def test_the_piper_cards_match_the_printed_cards():
    # C1-C16: the rows, the lives and the modifier of every section (a rotate after it, except on C)
    wrong = []
    for number, faces in PRINTED.items():
        c = cards.CARDS[number]
        if (c.name, c.side) != ('pied-piper', HERO):
            wrong.append(f'{number} name/side')
        assert validate_card(c) == [], number
        for face, (modifier, rotates, rows) in faces.items():
            section = c.sections[face]
            if [list(row) for row in section.rows] != [printed_row(text) for text in rows]:
                wrong.append(f'{number}{face} rows')
            if section.life != LIFE[face]:
                wrong.append(f'{number}{face} life')
            if section.props != {'mod': modifier} or section.features or section.side is not None:
                wrong.append(f'{number}{face} modifier/feature/side')
            if section.reactions != {'modifier': (rotate(),) if rotates else ()}:
                wrong.append(f'{number}{face} reaction')
    assert wrong == []


def test_the_rats_card_matches_the_printed_card():
    # C17-C20 and R3, R4: A exhausted (claws 0), B healthy (Death), C and D wounded; no reaction, no feature
    rats = cards.CARDS[59]
    assert (rats.name, rats.side) == ('pied-piper', MONSTER) and is_rats(rats)
    assert validate_card(rats) == []
    expected = {'A': (EXHAUSTED, [[TOKEN_CLAWS_0]]), 'B': (HEALTHY, [[death()]]), 'C': (WOUNDED, [[TOKEN_CLAWS_2]]),
                'D': (WOUNDED, [[hit(2, ENEMY), hit(2, ENEMY)]])}
    for face, (life, rows) in expected.items():
        section = rats.sections[face]
        assert (section.life, [list(row) for row in section.rows]) == (life, rows), face
        assert not section.reactions and not section.props and not section.features and section.side is None


TOKEN_CLAWS_0 = cards.CARDS[59].sections['A'].rows[0][0]   # claws 0: range 0 (the exhausted Rats do nothing)
TOKEN_CLAWS_2 = cards.CARDS[59].sections['C'].rows[0][0]


def test_the_rats_claws_numbers_are_0_and_2():
    assert (TOKEN_CLAWS_0.name, TOKEN_CLAWS_0.amount, TOKEN_CLAWS_0.target) == ('claws', 0, ENEMY)
    assert (TOKEN_CLAWS_2.name, TOKEN_CLAWS_2.amount, TOKEN_CLAWS_2.target) == ('claws', 2, ENEMY)


def test_only_the_rats_card_is_the_rats():
    assert [n for n in cards.CARDS if is_rats(cards.CARDS[n])] == [59]


# ---------------------------------------------------------------- Summon the Rats (R5, p. 41)

def test_summon_turns_the_rats_to_their_healthy_section(monkeypatch):
    # R5: a made-up Piper card on top with the row "summon"; the Rats on A (exhausted), C or D (wounded) turn to B.
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [summon()]))
    for face in 'ACD':
        assert outcomes(f'55A59{face}') == sorted([f'55A59{face}', '55A59B'])


def test_summon_changes_nothing_when_the_rats_are_healthy_already(monkeypatch):
    # R5: the Rats on B already: the row changes nothing, so only "do nothing" is offered
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [summon()]))
    assert outcomes('55A59B') == ['55A59B']


def test_summon_reaches_the_rats_anywhere_in_the_deck_and_only_the_rats(monkeypatch):
    # R5: "can target only the Rats card": the other monsters stay as they are, the Rats are found at any place
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [summon()]))
    monster(monkeypatch, 60)
    monster(monkeypatch, 61)
    assert outcomes('55A60C61D59A') == sorted(['55A60C61D59A', '55A60C61D59B'])


def test_summon_without_the_rats_in_the_deck_does_nothing(monkeypatch):
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [summon()]))
    monster(monkeypatch, 60)
    assert outcomes('55A60C') == ['55A60C']


def test_the_real_55_c_summons_the_rats():
    # C3: 55 C row 2 is "summon" (row 1 is a hypnosis of the exhausted Rats, who have nothing to do; row 3 needs two
    # enemies and an ally)
    assert outcomes('55C59A') == ['55C59A', '55C59B']


# ---------------------------------------------------------------- the Rats are a set of their own (R1, R2, p. 41)

def test_the_rats_are_enemies_of_the_hero_and_of_every_other_monster():
    # R1: "The hero and Rats treat each other as enemies. Rats and different monsters treat each other as enemies as
    # well." The Piper hero cards are allies of each other, and so are two cards of another monster set.
    d = deck.Deck('59A55A56A60A61A')
    assert d.faction(0) == 'pied-piper-rats'
    assert [d.is_ally(i) for i in range(1, 5)] == [False, False, False, False]
    assert deck.Deck('55A56A59A60A').is_ally(1) and not deck.Deck('55A56A59A60A').is_ally(2)
    assert deck.Deck('60A61A59A').is_ally(1) and not deck.Deck('60A61A59A').is_ally(2)


def test_the_rats_count_as_a_monster_card_for_the_win_rule():
    # R2 (the user's reading): the hero wins when every monster card is exhausted, the Rats too. 60 D .. 63 D are
    # the exhausted Circus Troupe cards, 59 A the exhausted Rats; the Rats on B or C keep the game going.
    assert status('55A60D61D62D63D59A')['monster'] == 0
    for face in 'BCD':
        assert status(f'55A60D61D62D63D59{face}')['monster'] > 0
    assert status('55A60D61D62D63D59A')['hero'] > 0


def test_the_rats_never_count_as_hero_sections():
    # R2: the hero loses when the four Piper cards are exhausted; a healthy Rats card does not keep the hero alive
    assert status('55C56C57C58C59B')['hero'] == 0
    assert status('55C56C57C58C59B')['monster'] > 0


# ---------------------------------------------------------------- the rows of the Rats (R3, R4, C17-C20)

def test_the_exhausted_rats_on_top_play_a_harmless_row():
    # C17: claws with range 0 reaches no card: nothing changes
    assert outcomes('59A55A56A') == ['59A55A56A']


def test_the_healthy_rats_on_top_kill_the_hero():
    # R4, C18: Death, the game is lost at once ("off leash")
    result = [d for d in hb.play_card(deck.Deck('59B55A56A')) if d.hash_str != '59B55A56A']
    assert result and all(d.dead for d in result)
    assert hb.get_status(result[0])['hero'] == 0


def test_the_wounded_rats_claws_2_reach_two_places(monkeypatch):
    # C19: claws 2 enemy damages every enemy in range 2 (made-up Piper cards without a modifier). 55 at place 1
    # (healthy A -> wounded D) and the monster 60 at place 2 (A -> wounded B) are enemies of the Rats; 56 at place 3
    # is out of reach.
    piper(monkeypatch, 55)
    piper(monkeypatch, 56)
    monster(monkeypatch, 60)
    assert outcomes('59C55A60A56A') == sorted(['59C55A60A56A', '59C55D60B56A'])


def test_the_wounded_rats_hit_twice(monkeypatch):
    # C20 (D): hit 2, hit 2: the two hits fall on the one hero in range: healthy A -> wounded D -> exhausted C
    piper(monkeypatch, 55)
    assert outcomes('59D55A') == sorted(['59D55A', '59D55C'])


def test_a_piper_modifier_may_take_the_range_of_the_rats_claws_away():
    # C19 with the real 55 A: the modifier -2 turns the claws 2 into claws 0 (the Piper card rotates to B: a modifier
    # reaction always rotates, except on C); without a modifier the claws hit (55 D)
    assert outcomes('59C55A') == sorted(['59C55A', '59C55B', '59C55D'])


# ---------------------------------------------------------------- damage to the Rats (R3)

def test_damage_to_the_rats_goes_b_then_c_or_d_then_a(monkeypatch):
    # R3: B -> C or D (the player chooses, rule E3) -> A (exhausted); a hit on A changes nothing
    piper(monkeypatch, 55, A=sec('A', HEALTHY, [hit(1, ENEMY)]))
    assert outcomes('55A59B') == sorted(['55A59B', '55A59C', '55A59D'])
    assert outcomes('55A59C') == sorted(['55A59C', '55A59A'])
    assert outcomes('55A59D') == sorted(['55A59D', '55A59A'])
    assert outcomes('55A59A') == ['55A59A']


# ---------------------------------------------------------------- healing the Rats (R3, errata E56, user 2026-12-31)

def test_a_heal_never_reaches_the_rats():
    # R3 / E56: the Rats cannot be healed (like an animal card): the Warrior's heal (2 B: "heal any, rotate") would send
    # a wounded Rats card to its starting section A, which is exhausted, and so finish it off. The heal has no target:
    # only the mandatory rotate (2 A) and the second row (quicken 2, 59 moves behind 60) are left.
    for face in 'CD':
        assert outcomes(f'2B59{face}60D') == sorted([f'2B59{face}60D', f'2A59{face}60D', f'2B60D59{face}'])


def test_a_heal_still_reaches_a_wounded_card_of_another_monster_set(monkeypatch):
    # the exception is the Rats only: a made-up monster 60 wounded on B returns to A (healthy)
    monster(monkeypatch, 60)
    assert '2A60A59A' in outcomes('2B60B59A')

