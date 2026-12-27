"""The action log of a deck is a list of Event: the text of an event is the text that the engine always had."""
import copy
import json
import os
import pickle

import compare
import deck
import handybrawl as hb
import play_a_game
from events import Event

BASELINE_FILES = ('first', 'last', 'active', 'random')


def test_text_equals_the_old_strings():
    assert Event('move_down', card=1, to=3).text == '3<-1   '
    assert Event('move_up', card=3, to=1).text == '   3->1'
    assert Event('rotate', card=2).text == ' \u27f3 2'
    assert Event('rotate', card=2, reaction='block').text == ' \u27f3 2'
    assert Event('rotate', card=2, reaction='dodge').text == ' \u27f3 2'
    assert Event('hit', card=2).text == ' \u2731 2'
    assert Event('revive', card=2).text == ' + 2'
    assert Event('swap', card=1, to=3).text == '1<->3'
    assert Event('none').text == 'None'
    assert Event('stay').text == '(None,)'
    for event in (Event('move_up', card=1, to=3), Event('rotate', card=2, reaction='block'), Event('none')):
        assert str(event) == event.text


def test_the_plain_value_is_what_the_old_json_had():
    assert Event('none').plain is None
    assert Event('stay').plain == (None,)
    assert Event('hit', card=2).plain == ' \u2731 2'
    assert json.dumps([Event('none').plain, Event('stay').plain]) == '[null, [null]]'


def test_event_is_hashable_and_copy_safe():
    event = Event('rotate', card=2, reaction='block')
    assert hash(event) == hash(Event('rotate', card=2, reaction='block'))
    assert len({event, Event('rotate', card=2, reaction='block'), Event('rotate', card=2)}) == 2
    for clone in (copy.copy(event), copy.deepcopy(event), pickle.loads(pickle.dumps(event))):
        assert clone == event and clone.reaction == 'block'


def _baseline_decks():
    for policy in BASELINE_FILES:
        with open(os.path.join(compare.BASELINE_DIR, f'sim-seed2026-{policy}.json'), encoding='utf-8') as f:
            games = json.load(f)['games']
        yield games[0]['start']
        for turn in games[0]['log'][:4]:
            yield turn['before']


def test_every_outcome_of_the_baseline_decks_has_event_actions():
    decks = list(_baseline_decks())
    assert len(set(decks)) >= 4
    count = 0
    for hash_str in decks:
        for outcome in hb.play_card(deck.Deck(hash_str)):
            assert outcome.actions
            assert all(isinstance(a, Event) for a in outcome.actions), (hash_str, outcome.actions)
            count += len(outcome.actions)
    assert count > 0


def test_pass_is_the_event_none():
    outcomes = hb.play_card(deck.Deck('1A6A2A7A3A8A'))
    passes = [o for o in outcomes if o.is_pass]
    assert len(passes) == 1 and passes[0].actions == [Event('none')]
    assert not any(o.is_pass for o in outcomes if o is not passes[0])


def test_menu_labels_are_unchanged():
    block = [a for o in hb.play_card(deck.Deck('7D9A2A4A6A8A3A5A1A')) for a in o.actions if a.reaction == 'block']
    dodge = [a for o in hb.play_card(deck.Deck('6A11A12A14A')) for a in o.actions if a.reaction == 'dodge']
    maneuver = [a for o in hb.play_card(deck.Deck('13A11A6A')) for a in o.actions if a.text == ' \u27f3 1']
    assert [play_a_game.menu_action_text(a) for a in block] == ['block \u27f3 2']
    assert play_a_game.menu_action_text(dodge[0]) == 'dodge \u27f3 1'
    assert maneuver and play_a_game.menu_action_text(maneuver[0]) == ' \u27f3 1'
    assert play_a_game.menu_action_text(Event('none')) == 'None'


def test_flip_event_text_is_the_symbol_and_the_place_of_the_card():
    # the legend of play_a_game.py names the flip with the symbol ↩
    assert Event('flip', card=0).text == ' \u21a9 0'
    assert Event('flip', card=2).text == ' \u21a9 2'
    assert str(Event('flip', card=1)) == Event('flip', card=1).text
    assert Event('flip', card=1).plain == ' \u21a9 1'
