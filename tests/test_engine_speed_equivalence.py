"""
Guards for the speed work on the engine: get_status, make_copy and the order of play_card() give the same
results as before. The reference file tests/engine_order_reference.json was recorded with the engine before the
speed work (`python tests/test_engine_speed_equivalence.py --record` writes it again: only for a change of rules).
"""
import hashlib
import json
import os
import random
import sys

import cards
import deck
import game
import handybrawl as hb
import simulate

HERE = os.path.dirname(os.path.abspath(__file__))
REFERENCE = os.path.join(HERE, 'engine_order_reference.json')
DECKS = 40       # seeded decks of the cards 1-9
TURNS = 5        # turns walked per deck (sections B-D appear after a few turns)


def states():
    """Seeded states of games: (hash of the deck before the top card is played, play_card() outcomes)."""
    for index in range(DECKS):
        rng = random.Random(f'speed:{index}')
        d = deck.Deck(simulate.random_deck_hash(2026, index))
        for _ in range(TURNS):
            outcomes = hb.play_card(d)
            yield d.hash_str, outcomes
            menu = list(outcomes)
            lowest = game.order_menu(menu)
            pick = rng.choice(menu[lowest:])
            d = deck.Deck(pick.hash_str)
            d.set_cards(hb.back_shift(d.cards))
            status = hb.get_status(d)
            if status['hero'] == 0 or status['monster'] == 0:
                break


def digest(outcomes):
    """The outcomes in the order the engine returns them, with their actions (as the plain values of the old log)."""
    text = '\n'.join(f'{o.hash_str}|{[a.plain for a in o.actions]!r}' for o in outcomes)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def record_reference():
    reference = {}
    for start, outcomes in states():
        reference[start] = digest(outcomes)
    with open(REFERENCE, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(reference, f, indent=0, sort_keys=True)
        f.write('\n')
    return reference


def plain_status(d):
    """The definition of get_status before the speed work."""
    status = {'hero': 0., 'monster': 0.}
    for card in d.cards:
        card_type = cards.CARDS[card[0]].side
        card_score = hb.score.get(cards.CARDS[card[0]].sections[card[1]].life)
        status[card_type] += card_score
    return status


def test_get_status_equals_the_plain_definition():
    count = 0
    for start, outcomes in states():
        for d in [deck.Deck(start)] + list(outcomes):
            assert hb.get_status(d) == plain_status(d), d.hash_str
            count += 1
    assert count > 500


def test_make_copy_is_independent():
    source = hb.play_card(deck.Deck(simulate.random_deck_hash(2026, 3)))[0]
    source.actions = [('hit', 1, 'any')]
    copy = hb.make_copy(source)
    assert copy.hash_str == source.hash_str and copy.prev is source.prev
    before = source.hash_str
    copy.set_face(0, 'D' if copy.cards[0][1] != 'D' else 'C')
    copy.actions.append(('x',))
    assert source.hash_str == before
    assert source.actions == [('hit', 1, 'any')]
    assert copy is not source and copy.actions is not source.actions


def test_play_card_order_is_unchanged():
    with open(REFERENCE, encoding='utf-8') as f:
        reference = json.load(f)
    seen = {}
    for start, outcomes in states():
        seen[start] = digest(outcomes)
    assert seen.keys() == reference.keys()
    wrong = [h for h in seen if seen[h] != reference[h]]
    assert not wrong, f'play_card() gives other outcomes (or another order) for {wrong[:5]}'


if __name__ == '__main__':
    if '--record' in sys.argv:
        print(len(record_reference()), 'states recorded')
