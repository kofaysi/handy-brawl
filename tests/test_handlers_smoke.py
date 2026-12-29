"""
Every handler of the action table is played on a short real deck, with every amount and target its spec allows.
A handler gives a list of decks or says NotImplementedError: it never crashes with another error.
The tests for inspire and teleport use made-up cards (numbers 91 and up), put into cards.CARDS by monkeypatch.
"""
import pytest

import cards
import handybrawl as hb
import play_a_game
import registry
from cardmodel import (ACTION_SPECS, ALLY, ENEMY, EXHAUSTED, HEALTHY, HERO, MONSTER, WOUNDED, Action, card, hit,
                       inspire, push, rotate, sec, teleport)
from deck import Deck
from events import Event

AMOUNTS = {'int': 1, 'inf': 'inf', 'any': 'any', 'all': 'all', 'none': None, 'parity': 'odd', 'cost': 'free'}
DECKS = ('1A6A2A7A3A', '6A1A7A2A3A')  # a hero on top, a monster on top


def _combinations():
    for name in sorted(registry.HANDLERS):
        spec = ACTION_SPECS[name]
        targets = sorted(spec.targets) or [None]
        for kind in sorted(spec.amounts):
            if kind not in AMOUNTS:
                continue
            for target in targets:
                yield Action(name, AMOUNTS[kind], target)


def test_every_handler_gives_decks_or_not_implemented():
    failures = []
    for action in _combinations():
        for start in DECKS:
            try:
                result = registry.play_action(Deck(start), action)
            except NotImplementedError:
                continue
            except Exception as error:  # the test collects every crash in one run
                failures.append(f'{start} {action}: {type(error).__name__}: {error}')
                continue
            if not isinstance(result, list) or not all(isinstance(d, Deck) for d in result):
                failures.append(f'{start} {action}: not a list of decks: {result!r}')
    assert failures == []


def test_void_and_death_are_played_since_the_blood_demon_is_implemented():
    # the last two stubs: void exhausts the closest non-exhausted enemy of the top card, death kills the game (p. 29)
    void = registry.play_action(Deck('6A1A2A'), Action('void', 'any', ENEMY))
    assert [d.hash_str for d in void] == ['6A1C2A']
    death = registry.play_action(Deck('6A1A2A'), Action('death', 'all', ENEMY))
    assert [d.hash_str for d in death] == ['6A1A2A!']


@pytest.mark.parametrize('name', ['push', 'pull'])
def test_push_and_pull_accept_inf(name):
    start = Deck('1A6A2A')
    result = registry.play_action(start, Action(name, 'inf', ENEMY))
    assert isinstance(result, list)
    same = registry.play_action(start, Action(name, len(start) - 1, ENEMY))
    assert [d.hash_str for d in result] == [d.hash_str for d in same]


def test_range_of_inf_is_the_deck_length_minus_one():
    assert hb._range_of('inf', Deck('1A6A2A')) == 2
    assert hb._range_of(3, Deck('1A6A2A')) == 3


def test_tail_is_a_fresh_deck_of_copies():
    start = Deck('1A6A2A')
    tail = hb._tail(start, 1)
    assert tail.hash_str == '6A2A'
    tail.set_face(0, 'B')
    assert start.hash_str == '1A6A2A'


def _hero(number, *rows):
    """A hero card with the same rows on the healthy sections A and B."""
    return card(number, 'made-up hero', HERO,
                sec('A', HEALTHY, *rows), sec('B', HEALTHY, *rows),
                sec('C', EXHAUSTED), sec('D', WOUNDED))


def _monster(number):
    return card(number, 'made-up monster', MONSTER,
                sec('A', HEALTHY), sec('B', HEALTHY), sec('C', EXHAUSTED), sec('D', WOUNDED))


def _add(monkeypatch, *made_up):
    for c in made_up:
        monkeypatch.setitem(cards.CARDS, c.number, c)


def test_teleport_swaps_two_allies(monkeypatch):
    _add(monkeypatch, _hero(91, [teleport(ALLY)]), _hero(92, [rotate()]), _hero(93, [rotate()]))
    result = registry.play_action(Deck('91A92A93A'), teleport(ALLY))
    hashes = {d.hash_str for d in result}
    # the active card 91 may be swapped too (errata E4, answered): three pairs
    assert hashes == {'92A91A93A', '93A92A91A', '91A93A92A'}
    assert all(d.actions for d in result)


def test_the_teleport_action_text_is_shown_in_a_menu_line(monkeypatch):
    _add(monkeypatch, _hero(91, [teleport(ALLY)]), _hero(92, [rotate()]), _hero(93, [rotate()]))
    result = registry.play_action(Deck('91A92A93A'), teleport(ALLY))
    assert sorted(play_a_game.menu_action_text(d.actions[0]) for d in result) == ['0<->1', '0<->2', '1<->2']


def test_teleport_swaps_the_cards_without_touching_the_start_deck(monkeypatch):
    _add(monkeypatch, _hero(91, [teleport(ALLY)]), _hero(92, [rotate()]), _hero(93, [rotate()]))
    start = Deck('91A92A93A')
    registry.play_action(start, teleport(ALLY))
    assert start.hash_str == '91A92A93A'


def test_inspire_runs_the_other_card_and_terminates(monkeypatch):
    _add(monkeypatch, _hero(91, [inspire(ALLY)]), _hero(92, [hit(1, ENEMY)]), _monster(93))
    result = registry.play_action(Deck('91A92A93A'), inspire(ALLY))
    assert isinstance(result, list) and result
    assert '91A92A93D' in {d.hash_str for d in result}
    assert all(d.actions for d in result)


def test_inspire_leaves_the_cards_above_the_inspired_one_untouched(monkeypatch):
    _add(monkeypatch, _hero(91, [inspire(ALLY)]), _hero(92, [hit(1, ENEMY)]), _hero(93, [rotate()]), _monster(94))
    start = Deck('91A92A93A94A')
    result = registry.play_action(start, inspire(ALLY))
    hashes = {d.hash_str for d in result}
    assert '91A92A93B94A' in hashes  # the card 93 is inspired and rotates, the cards above stay as they are
    assert all(d.cards[0] == [91, 'A'] for d in result)
    assert start.hash_str == '91A92A93A94A'


def _texts(start, action, target):
    """The action texts of the outcome `target` of the action played on the deck `start`."""
    result = registry.play_action(Deck(start), action)
    return [[a.text for a in d.actions] for d in result if d.hash_str == target]


def test_inspire_numbers_the_hit_card_from_the_top_of_the_deck(monkeypatch):
    _add(monkeypatch, _hero(91, [inspire(ALLY)]), _hero(92, [hit(1, ENEMY)]), _hero(93, [rotate()]), _monster(94))
    # the card 94 is at the place 2 of the full deck (at the place 1 of the tail that is played)
    assert _texts('91A92A94A', inspire(ALLY), '91A92A94D') == [[' \u2731 2']]


def test_inspire_numbers_the_rotated_card_from_the_top_of_the_deck(monkeypatch):
    _add(monkeypatch, _hero(91, [inspire(ALLY)]), _hero(92, [hit(1, ENEMY)]), _hero(93, [rotate()]), _monster(94))
    # the card 93 is at the place 1 of the full deck (at the place 0 of the tail that is played)
    assert _texts('91A93A92A94A', inspire(ALLY), '91A93B92A94A') == [[' \u27f3 1']]


def test_inspire_numbers_the_swapped_cards_from_the_top_of_the_deck(monkeypatch):
    _add(monkeypatch, _hero(91, [inspire(ALLY)]), _hero(92, [teleport(ALLY)]), _hero(93, [rotate()]),
         _hero(94, [rotate()]))
    # the inspired card 92 teleports the cards behind it (the places 2 and 3), not itself
    assert _texts('91A92A93A94A', inspire(ALLY), '91A92A94A93A') == [['2<->3']]


def test_inspire_numbers_the_moved_cards_from_the_top_of_the_deck(monkeypatch):
    _add(monkeypatch, _hero(91, [inspire(ALLY)]), _hero(92, [push(1, ALLY)]), _hero(93, [rotate()]),
         _hero(94, [rotate()]))
    # the card 93 moves behind the card 94: from the place 2 to the place 3 (from 1 to 2 in the tail)
    assert _texts('91A92A93A94A', inspire(ALLY), '91A92A94A93A') == [['3<-2   ']]


def test_shift_event_moves_the_card_places_only():
    assert hb._shift_event(Event('hit', card=1), 2) == Event('hit', card=3)
    assert hb._shift_event(Event('move_up', card=3, to=1), 2) == Event('move_up', card=5, to=3)
    assert hb._shift_event(Event('rotate', card=0, reaction='block'), 1) == Event('rotate', card=1, reaction='block')
    assert hb._shift_event(Event('none'), 4) == Event('none')
    assert hb._shift_event(Event('stay'), 4) == Event('stay')
