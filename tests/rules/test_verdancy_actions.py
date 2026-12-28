"""
The Sentient Verdancy (rulebook 2.5, pp. 34-35; docs/rules/verdancy-check.md).

The on-damage reaction (p. 35): "Whenever a card with [the reaction] receives damage from any source, before you resolve
that damage, activate the reaction row. After resolving the reaction row, don't forget to resolve the damage that
activated the reaction!" The help card: "You must activate this reaction row" (every action, E11).
The rulings of the user (2026-12-28, verdancy-check.md R10-R16, errata E30-E32):
- the reacting card is treated as the top card for its row (p. 6 Nested activations): the cards above it cannot be
  targeted, the row is played by the rules of the reacting card (R13, R14);
- a block or a dodge comes first: no damage, no reaction; after the row the damage hits the same card (by number),
  one level below its life at that moment, nothing if it is exhausted by then; no second reaction during its own row
  (R15);
- an exhausted or invulnerable card never reacts (R11), nor does the top card (R12).

The card data of the Verdancy (42-45) is written in Task 4. These tests use small made-up cards with the numbers 42-45,
put into cards.CARDS with monkeypatch. Their sections follow the pattern of the printed cards: A healthy, B exhausted,
C and D wounded, unless a test needs another shape. The expected decks are worked out by hand from the rules above.
"""
import hashlib
import io
import json
import os
import random

import pytest

import cards
import compare
import deck
import display
import game
import handybrawl as hb
import registry
import simulate
from helpers import outcomes
from cardmodel import (ALLY, ENEMY, EXHAUSTED, HEALTHY, INF, MONSTER, REACTIONS, WOUNDED, Action, amount_kind, card,
                       claws, claws_even, claws_odd, heal, hit, inspire, pull, push, resurrect, rotate, sec, teleport,
                       validate_card)


@pytest.fixture(autouse=True)
def _fresh_status_cache(monkeypatch):
    # get_status keeps the life of (number, face) in a cache; the made-up cards change from test to test
    monkeypatch.setattr(hb, '_card_status', {})


def verdant(monkeypatch, number, A=None, B=None, C=None, D=None):
    """Put a made-up Verdancy card into cards.CARDS: A healthy, B exhausted, C and D wounded, no rows by default."""
    sections = {
        'A': A or sec('A', HEALTHY),
        'B': B or sec('B', EXHAUSTED),
        'C': C or sec('C', WOUNDED),
        'D': D or sec('D', WOUNDED),
    }
    monkeypatch.setitem(cards.CARDS, number, card(number, 'verdancy', MONSTER, **sections))


def hashes(decks):
    return sorted(d.hash_str for d in decks)


def events_since(result, start):
    """The texts of the events from the deck `start` to `result`, the oldest first (as a menu line shows them)."""
    events = []
    step = result
    while step is not None and step is not start:
        events.extend(step.actions)
        step = step.prev
    return [(str(e), e.reaction) for e in reversed(events)]


# ---------------------------------------------------------------- the reaction itself

def test_damage_is_a_reaction_name_and_a_section_may_carry_it():
    assert 'damage' in REACTIONS
    section = sec('D', WOUNDED, [push(2, ENEMY)], damage=[heal(ALLY), claws(3, ENEMY)])
    assert section.reactions == {'damage': (heal(ALLY), claws(3, ENEMY))}
    assert section.props == {}
    c = card(45, 'verdancy', MONSTER, sec('A', HEALTHY), sec('B', EXHAUSTED), sec('C', WOUNDED), section)
    assert validate_card(c) == []


def test_the_reaction_row_is_played_before_the_damage(monkeypatch):
    # The example of p. 35, rebuilt: 13A 45D 44A 11C 43C (the huntress, the Verdancy, the huntress, the Verdancy).
    # 1. 13A hits 1: the first Verdant card, 45D. It has the reaction, so its row comes first.
    # 2. heal (ally): the closest wounded Verdant card is the last one, 43C -> 43A.
    # 3. claws 3 from 45D: places 1-3 below it are 44A (ally), 11C (enemy), 43 (ally): 11C -> 11D.
    # 4. then the damage of the hit: 45D (wounded) -> 45B (exhausted).
    verdant(monkeypatch, 45, D=sec('D', WOUNDED, damage=[heal(ALLY), claws(3, ENEMY)]))
    verdant(monkeypatch, 44)
    verdant(monkeypatch, 43)
    start = deck.Deck('13A45D44A11C43C')
    results = hb.hit_deck(start, 1, 'any')
    assert hashes(results) == ['13A45B44A11D43A']
    # the events in the order they happened: the heal and the claws of the row (marked 'damage'), then the hit
    assert events_since(results[0], start) == [(' + 4', 'damage'), (' \u2731 3', 'damage'), (' \u2731 1', None)]


def test_the_damage_is_still_resolved_after_the_row(monkeypatch):
    # 13A 45D 44A: the row finds nothing (no wounded ally to heal, no enemy in claws 3). Every action of the row is
    # still tried and simply has no effect (E11); then the damage: 45D -> 45B.
    verdant(monkeypatch, 45, D=sec('D', WOUNDED, damage=[heal(ALLY), claws(3, ENEMY)]))
    verdant(monkeypatch, 44)
    assert hashes(hb.hit_deck(deck.Deck('13A45D44A'), 1, 'any')) == ['13A45B44A']


def test_the_damage_hits_the_same_card_after_the_row_moved_it(monkeypatch):
    # A made-up row "teleport two allies" (the active card may be one of them, E4) moves the reacting card 42 itself.
    # 13A 42A 44A 11A 43A, 13A hits 42A. In the row the cards are 42A 44A 11A 43A (42 is the top card); the ally
    # pairs: 42<->44, 42<->43, 44<->43. Then 42 (healthy, one wounded face C) is damaged where it is now: 42C.
    verdant(monkeypatch, 42, A=sec('A', HEALTHY, damage=[teleport(ALLY)]), D=sec('D', HEALTHY))
    verdant(monkeypatch, 44)
    verdant(monkeypatch, 43)
    assert hashes(hb.hit_deck(deck.Deck('13A42A44A11A43A'), 1, 'any')) == sorted([
        '13A44A42C11A43A',   # 42<->44: 42 is now at place 2
        '13A43A44A11A42C',   # 42<->43: 42 is now at the bottom
        '13A42C43A11A44A',   # 44<->43: 42 did not move
    ])


def test_a_card_that_the_row_exhausts_takes_no_damage(monkeypatch):
    # A made-up row "rotate": 42A turns to 42B, which is exhausted. The damage that waits finds an exhausted card:
    # nothing more happens, the row stays done.
    verdant(monkeypatch, 42, A=sec('A', HEALTHY, damage=[rotate()]))
    verdant(monkeypatch, 44)
    start = deck.Deck('13A42A44A')
    results = hb.hit_deck(start, 1, 'any')
    assert hashes(results) == ['13A42B44A']
    assert events_since(results[0], start) == [(' \u27f3 1', 'damage')]


def test_a_reaction_row_that_damages_its_own_card_does_not_loop(monkeypatch):
    # Two cards with a row "hit inf (ally)". 13A hits 42A: the row of 42 hits the closest ally below it, 44A; 44 reacts,
    # its row hits the closest ally below 44: 43A -> 43C. Then 44A -> 44C, then 42A -> 42C. The row of 44 cannot reach
    # 42 (it is above 44), so the chain ends.
    verdant(monkeypatch, 42, A=sec('A', HEALTHY, damage=[hit(INF, ALLY)]), D=sec('D', HEALTHY))
    verdant(monkeypatch, 44, A=sec('A', HEALTHY, damage=[hit(INF, ALLY)]), D=sec('D', HEALTHY))
    verdant(monkeypatch, 43, D=sec('D', HEALTHY))
    assert hashes(hb.hit_deck(deck.Deck('13A42A44A43A'), 1, 'any')) == ['13A42C44C43C']
    # A card whose number is in Deck.reacting (its own row is running) takes the damage without a second reaction.
    d = deck.Deck('13A42A44A43A')
    d.reacting = (42,)
    assert hashes(hb.damage_card(d, 1)) == ['13A42C44A43A']


def test_a_block_that_negates_the_damage_runs_no_reaction(monkeypatch):
    # 42A has a block (rotate) and the reaction "heal (ally)". 13A hits 42A: a monster must use the block (p. 10),
    # the damage is negated, so there is no reaction (R15): 43C is not healed.
    verdant(monkeypatch, 42, A=sec('A', HEALTHY, shield=[rotate()], damage=[heal(ALLY)]))
    verdant(monkeypatch, 43)
    assert hashes(hb.hit_deck(deck.Deck('13A42A43C'), 1, 'any')) == ['13A42B43C']


def test_exhausted_and_invulnerable_cards_do_not_react(monkeypatch):
    # made-up: the reaction also on the exhausted face B and on an invulnerable face A
    verdant(monkeypatch, 42,
            A=sec('A', HEALTHY, features=('invulnerability',), damage=[heal(ALLY)]),
            B=sec('B', EXHAUSTED, damage=[heal(ALLY)]), D=sec('D', HEALTHY))
    verdant(monkeypatch, 43)
    # exhausted: no damage at all, no reaction
    assert hb.damage_card(deck.Deck('13A42B43C'), 1) == []
    # invulnerable: no reaction (43C stays wounded); the damage itself is as before
    assert hashes(hb.damage_card(deck.Deck('13A42A43C'), 1)) == ['13A42C43C']
    # area damage skips an invulnerable card (p. 16): no damage, no reaction
    assert hashes(hb._area_damage(deck.Deck('13A42A43C'), 1)) == ['13A42A43C']


def test_the_top_card_does_not_react(monkeypatch):
    # p. 7: "a Reaction can never be activated on the top card" (R12)
    verdant(monkeypatch, 42, A=sec('A', HEALTHY, damage=[heal(ALLY)]), D=sec('D', HEALTHY))
    verdant(monkeypatch, 43)
    assert hashes(hb.damage_card(deck.Deck('42A43C'), 0)) == ['42C43C']


def test_two_wounded_sections_still_give_two_results_after_the_row(monkeypatch):
    # 42A (healthy, C and D wounded) reacts with "heal (ally)": 43C -> 43A; then the damage: the player picks C or D
    # (E3), so one result per section.
    verdant(monkeypatch, 42, A=sec('A', HEALTHY, damage=[heal(ALLY)]))
    verdant(monkeypatch, 43)
    assert hashes(hb.hit_deck(deck.Deck('13A42A43C'), 1, 'any')) == ['13A42C43A', '13A42D43A']


def test_the_row_does_not_reach_the_cards_above_the_reacting_card(monkeypatch):
    # R14: the reacting card is the top card for its row. 10A shoots an arrow at 45D (place 2 of 10A 11C 45D 44A).
    # claws 3 of 45D would reach 11C if it counted the cards above; it does not: only 45D -> 45B.
    verdant(monkeypatch, 45, D=sec('D', WOUNDED, damage=[heal(ALLY), claws(3, ENEMY)]))
    verdant(monkeypatch, 44)
    results = hashes(hb.arrow_deck(deck.Deck('10A11C45D44A'), 1))
    assert '10A11C45B44A' in results
    assert '10A11D45B44A' not in results


def test_the_row_is_played_by_the_rules_of_the_reacting_card(monkeypatch):
    # R13: in the hero's turn the row of a Verdant card is played by the monster rules: "heal (ally)" heals only the
    # closest wounded Verdant card (43C, not 44C) and never a hero card (11C, a wounded huntress card).
    verdant(monkeypatch, 45, D=sec('D', WOUNDED, damage=[heal(ALLY)]))
    verdant(monkeypatch, 43)
    verdant(monkeypatch, 44)
    assert hashes(hb.hit_deck(deck.Deck('13A45D11C43C44C'), 1, 'any')) == ['13A45B11C43A44C']


def test_two_reacting_targets_of_one_claws_react_in_turn_from_the_bottom(monkeypatch):
    # R16. A made-up hero card 99 with claws 3 on top of 99A 42A 11A 44A 43C. The targets are fixed at the start: the
    # enemies in places 1-3, 42A and 44A (11A is an ally of 99; 43C at place 4 is out of range). The bottom one first:
    # 44A reacts with "heal (ally)": 43C -> 43A; then 44A -> 44C (its only wounded face).
    # Then 42A reacts with "push inf (enemy)": the closest enemy below 42 is 11A. The huntress may dodge (11A has a
    # dodge, p. 12): pushed to the bottom, or it rotates (11B) and stays. Then 42A -> 42C.
    monkeypatch.setitem(cards.CARDS, 99, card(99, 'warrior', 'hero', sec('A', HEALTHY, [claws(3, ENEMY)]),
                                              sec('B', HEALTHY), sec('C', EXHAUSTED), sec('D', WOUNDED)))
    verdant(monkeypatch, 42, A=sec('A', HEALTHY, damage=[push(INF, ENEMY)]), D=sec('D', HEALTHY))
    verdant(monkeypatch, 44, A=sec('A', HEALTHY, damage=[heal(ALLY)]), D=sec('D', HEALTHY))
    verdant(monkeypatch, 43)
    assert hashes(hb.claws_deck(deck.Deck('99A42A11A44A43C'), 3, ENEMY, actor=0)) == sorted([
        '99A42C44C43A11A',   # 11A pushed to the bottom
        '99A42C11B44C43A',   # 11A dodged
    ])


# ---------------------------------------------------------------- Claws I and II

def play(hash_or_cards, action, actor=0):
    return registry.play_action(deck.Deck(hash_or_cards), action, actor)


def test_claws_i_damages_only_enemy_cards_at_odd_places_from_the_acting_card():
    # p. 34 example: "Counting from the next card, that action damages all the enemy cards with odd position
    # numbers." Three places behind the acting hero 1A: 2A (an ally, place 1), 7A (place 2), 7A (place 3).
    # Only the card at place 3 is damaged: place 1 is an ally, place 2 is even. 7A turns to 7D (as in the werewolf
    # tests).
    assert hashes(play('1A2A7A7A', claws_odd())) == ['1A2A7A7D']


def test_claws_ii_damages_even_places():
    # Claws II: the places 2 and 4 behind the acting card (the whole deck below, not a range): 1A 2A 7A 7A 7A.
    # Place 1 (2A) is an ally, place 2 (7A) and place 4 (7A) are damaged, place 3 is odd.
    assert hashes(play('1A2A7A7A7A', claws_even())) == ['1A2A7D7A7D']


def test_claws_odd_counts_from_an_inspired_card_not_from_the_top():
    # p. 34: "counted relatively to the position of the card performing the Claws action and not from the top of the
    # deck". An inspired card (the actor here is index 2) counts from itself: places 1-3 are the indexes 3, 4, 5.
    # 7A at index 1 would be an odd place from the top, but it is above the acting card: never hit (E29).
    assert hashes(play('1A7A2A7A7A7A', claws_odd(), actor=2)) == ['1A7A2A7D7A7D']
    assert hashes(play('1A7A2A7A7A7A', claws_even(), actor=2)) == ['1A7A2A7A7D7A']


def test_claws_odd_skips_own_faction_and_invulnerable_cards():
    carrier = next((n, f) for n, c in cards.CARDS.items() if c.side == 'monster' and n < 33
                   for f, s in c.sections.items() if 'invulnerability' in s.features and s.life != 'exhausted')
    # places: 1 invulnerable monster, 2 7A, 3 2A (ally of the hero 1A), 4 7A, 5 7A. Odd places: 1 is invulnerable
    # (no target), 3 is an ally; only place 5 is damaged.
    d = deck.Deck([[1, 'A'], list(carrier), [7, 'A'], [2, 'A'], [7, 'A'], [7, 'A']])
    expected = deck.Deck([[1, 'A'], list(carrier), [7, 'A'], [2, 'A'], [7, 'A'], [7, 'D']])
    assert hashes(registry.play_action(d, claws_odd(), 0)) == [expected.hash_str]
    # the same without the card at place 5: nothing to damage
    d = deck.Deck([[1, 'A'], list(carrier), [7, 'A'], [2, 'A'], [7, 'A']])
    assert registry.play_action(d, claws_odd(), 0) == []


def test_claws_odd_on_a_two_card_deck_does_nothing_and_does_not_crash():
    assert play('1A2A', claws_odd()) == []        # the only place is an ally
    assert play('1A7A', claws_even()) == []       # there is no place 2
    assert play('1A7A', claws_odd(), actor=1) == []   # the acting card is the last one: no place behind it
    assert play('7A', claws_odd()) == [] and play('7A', claws_even()) == []


def test_venom_stops_claws_i():
    # pp. 23-24 and cardmodel.FEATURE_STOPS: a hero card on top with a venom card right behind it cannot damage.
    # 24A has venom: the same deck without it gives a result.
    assert play('1A24A7A7A', claws_odd()) == []
    assert play('1A24A7A7A', claws_even()) == []
    assert hashes(play('1A7A7A7A', claws_odd())) == ['1A7D7A7D']


def test_claws_i_and_ii_are_valid_card_data():
    section = sec('A', HEALTHY, [claws_odd()], [claws_even()], damage=[claws_odd()])
    other = sec('B', EXHAUSTED)
    monster = card(98, 'made-up', MONSTER, section, other, sec('C', WOUNDED), sec('D', WOUNDED))
    assert validate_card(monster) == []
    assert (claws_odd().amount, claws_even().amount) == ('odd', 'even')
    assert amount_kind('odd') == amount_kind('even') == 'parity'
    bad = card(98, 'made-up', MONSTER, sec('A', HEALTHY, [Action('claws', 'sideways', ENEMY)]), other,
               sec('C', WOUNDED), sec('D', WOUNDED))
    assert any("may not have the amount 'sideways'" in problem for problem in validate_card(bad))


def test_the_menu_names_claws_i_and_ii():
    assert display.action_text(claws_odd()) == 'claws I (odd places) enemy'
    assert display.action_text(claws_even()) == 'claws II (even places) enemy'


# ---------------------------------------------------------------- Deck.reacting and the menu

def test_reacting_is_copied_not_hashed_and_cleared_in_the_results(monkeypatch):
    d = deck.Deck('13A42A43C')
    assert d.reacting == ()
    d.reacting = (42,)
    assert hb.make_copy(d).reacting == (42,)
    assert d == deck.Deck('13A42A43C') and d.hash_str == '13A42A43C'
    verdant(monkeypatch, 42, A=sec('A', HEALTHY, damage=[heal(ALLY)]))
    verdant(monkeypatch, 43)
    results = hb.hit_deck(deck.Deck('13A42A43C'), 1, 'any')
    assert results and all(r.reacting == () for r in results)


def test_the_menu_names_the_reaction(monkeypatch):
    verdant(monkeypatch, 45, D=sec('D', WOUNDED, [push(2, ENEMY)], damage=[heal(ALLY), claws(3, ENEMY)]))
    text = display.describe_card([45, 'D'])
    assert 'on damage + heal ally' in text and 'claws 3 enemy' in text


# ---------------------------------------------------------------- cards 1-36

def digest(outcomes):
    """As in tests/test_engine_speed_equivalence.py: the outcomes in their order, with their actions."""
    text = '\n'.join(f'{o.hash_str}|{[a.plain for a in o.actions]!r}' for o in outcomes)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def test_cards_1_to_36_make_the_same_decks_as_before():
    out = io.StringIO()
    assert compare.check(compare.BASELINE_DIR, 'random', 3, out) == 0, out.getvalue()
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(here, 'engine_order_reference.json'), encoding='utf-8') as f:
        reference = json.load(f)
    checked = 0
    for index in range(30):   # the first 30 seeded decks of tests/test_engine_speed_equivalence.py
        rng = random.Random(f'speed:{index}')
        d = deck.Deck(simulate.random_deck_hash(2026, index))
        for _ in range(5):
            outcomes = hb.play_card(d)
            assert digest(outcomes) == reference[d.hash_str], d.hash_str
            checked += 1
            menu = list(outcomes)
            pick = rng.choice(menu[game.order_menu(menu):])
            d = deck.Deck(pick.hash_str)
            d.set_cards(hb.back_shift(d.cards))
            status = hb.get_status(d)
            if status['hero'] == 0 or status['monster'] == 0:
                break
    assert checked > 100


# ---------------------------------------------------------------- the printed cards (verdancy-check.md, C1-C16)
# Hand-read from the printed v2.5 cards (gamerules/2.5_-_a4.pdf, PDF page 9 = sides A/B, PDF page 10 = sides C/D),
# row 1 first (B and D are printed upside down). Per section: (life, heavy, rows, the on-damage row or None).
# 42 A follows the printed card, not the book picture of p. 34 (C1, the user's decision, E33).
# hit/heal/resurrect/pull/inspire of an ally are in the Verdancy colour; push, claws and the other hits are black.

V_A, V_E = ALLY, ENEMY
B_ROWS = [[hit(3, V_E)], [heal(V_A)], [hit(INF, V_A), heal(V_A)]]   # 43 B and 44 B have the same rows (C6, C10)
PRINTED = {
    42: dict(A=('healthy', False, [[hit(INF, V_A), heal(V_A)], [resurrect(V_A)]], [push(INF, V_E), push(INF, V_E)]),
             B=('exhausted', False, [[heal(V_A)], [hit(3, V_A), heal(V_A)], [resurrect(V_A)]], None),
             C=('wounded', True, [[heal(V_A), claws(2, V_E)], [push(3, V_E), hit(4, V_E)]],
                [push(INF, V_E), pull(INF, V_A)]),
             D=('wounded', True, [[push(2, V_E), push(3, V_E)]], [claws_odd()])),
    43: dict(A=('healthy', False, [[claws(2, V_E)], [hit(4, V_E)]], [claws(4, V_E)]),
             B=('exhausted', False, B_ROWS, None),
             C=('wounded', True, [[inspire(V_A)]], [claws_even()]),
             D=('wounded', True, [[hit(3, V_E), push(2, V_E)]], [claws_odd()])),
    44: dict(A=('healthy', False, [[hit(4, V_E)]], [claws(4, V_E)]),
             B=('exhausted', False, B_ROWS, None),
             C=('wounded', True, [[hit(3, V_E)]], [claws_odd()]),
             D=('wounded', True, [[hit(3, V_E)]], [claws_even()])),
    45: dict(A=('healthy', False,
                [[hit(2, V_E), push(2, V_E)], [resurrect(V_A)], [heal(V_A), hit(4, V_A), pull(5, V_A)]],
                [heal(V_A), heal(V_A)]),
             B=('exhausted', False, [[heal(V_A), hit(3, V_E)], [hit(6, V_E)]], None),
             C=('wounded', True, [[push(2, V_E), push(2, V_E)]], [resurrect(V_A)]),
             D=('wounded', True, [[push(2, V_E), push(2, V_E)]], [heal(V_A), claws(3, V_E)])),
}


def test_the_verdancy_cards_match_the_printed_cards():
    wrong = []
    for number, faces in PRINTED.items():
        c = cards.CARDS[number]
        if (c.name, c.side) != ('verdancy', 'monster'):
            wrong.append(f'{number} name/side')
        assert validate_card(c) == [], number
        for face, (life, heavy, rows, on_damage) in faces.items():
            section = c.sections[face]
            if [list(row) for row in section.rows] != [list(row) for row in rows]:
                wrong.append(f'{number}{face} rows')
            if section.life != life:
                wrong.append(f'{number}{face} life')
            if section.features != (frozenset({'heavy'}) if heavy else frozenset()):
                wrong.append(f'{number}{face} feature')
            if section.props or section.side is not None:
                wrong.append(f'{number}{face} property/side')
            expected = {} if on_damage is None else {'damage': tuple(on_damage)}
            if section.reactions != expected:
                wrong.append(f'{number}{face} reaction')
    assert wrong == []


# ---------------------------------------------------------------- the real cards 42-45 in play (worked out by hand)

def test_the_example_of_page_35_with_the_printed_cards():
    # p. 35: 13A hits 1: 45D. Its row first: heal (ally) -> the closest wounded ally below 45D is 43C -> 43A;
    # claws 3 from 45D: 44A (ally), 11C (enemy, wounded -> exhausted 11D), 43A (ally). Then the hit: 45D -> 45B.
    d = deck.Deck('13A45D44A11C43C')
    assert hashes(hb.hit_deck(d, 1, 'any')) == ['13A45B44A11D43A']


def test_the_reaction_of_42c_pushes_and_pulls_only_below_itself():
    # R14 (the user's example, doubt 1): 13A hits 42C. The row of 42C: push inf enemy -> the closest enemy below 42C
    # is 10A (13A above it cannot be targeted) -> to the bottom; pull inf ally -> the furthest ally below 42C is 44A
    # -> behind 42C. Then the hit: 42C (wounded) -> 42B (exhausted).
    d = deck.Deck('13A42C45D10A11A12A43A44A14A')
    assert hashes(hb.hit_deck(d, 1, 'any')) == ['13A42B44A45D11A12A43A14A10A']


def test_the_pull_of_an_ally_in_the_reaction_moves_a_heavy_verdancy_card():
    # R2 (p. 11): Weight stops enemy cards only. 1A hits 42C; push inf enemy: 2A -> bottom (42C 44A 43C 2A); pull inf
    # ally: the furthest ally is 43C (heavy) -> behind 42C. Then 42C -> 42B.
    d = deck.Deck('1A42C44A2A43C')
    assert hashes(hb.hit_deck(d, 1, 'any')) == ['1A42B43C44A2A']


def test_43c_inspires_the_closest_ally_which_plays_without_the_cards_above_it():
    # R9: inspire (ally) = the first ally behind 43C: 44A. 44A plays as the top card of 44A 2A: hit 4 enemy -> 2A
    # (healthy) -> 2D (its only wounded face). 4A above 44A cannot block (p. 6, the cards above cannot react).
    assert outcomes('43C4A44A2A') == ['43C4A44A2A', '43C4A44A2D']


def test_45a_hits_and_pushes_the_closest_enemy():
    # 45 A row 1: hit 2 enemy -> 1A (place 2, the first enemy) -> 1D; push 2 enemy -> 1D to the bottom.
    assert outcomes('45A42A1A2A') == ['45A42A1A2A', '45A42A2A1D']


def test_42a_hits_its_ally_which_reacts_and_is_healed_again():
    # 42 A row 1: hit inf ally -> 43A (the closest ally). 43A reacts first: claws 4 enemy -> 1A -> 1D; then the hit:
    # 43A -> 43C or 43D. heal (ally): the closest wounded ally is 43 again -> 43A. Both choices end the same.
    assert outcomes('42A43A1A44C') == ['42A43A1A44C', '42A43A1D44C']
