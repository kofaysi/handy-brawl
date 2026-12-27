"""Guards for registry.py: the table of action handlers, the actor, and a readable error for a missing action."""
import copy
import pickle

import pytest

import cards
import characters
import handybrawl as hb
import registry
from cardmodel import ACTION_SPECS, ANY, Action, rotate
from deck import Deck
from events import Event


def test_unknown_action_is_refused_readably():
    with pytest.raises(NotImplementedError, match="'fireball'"):
        hb.play_action(Deck('1A6A'), Action('fireball', None, ANY))


def names_in(actions):
    for action in actions:
        yield action.name
        yield from names_in(action.then)


def test_every_action_of_an_implemented_character_has_a_handler():
    names = set()
    for number in characters.implemented_cards():
        for section in cards.CARDS[number].sections.values():
            for row in section.rows:
                names.update(names_in(row))
            for reaction in section.reactions.values():
                names.update(names_in(reaction))
    assert names
    assert names <= set(registry.HANDLERS), sorted(names - set(registry.HANDLERS))


def test_handler_names_are_known_specs():
    assert set(registry.HANDLERS) <= set(ACTION_SPECS)


def test_duplicate_handler_name_is_refused():
    with pytest.raises(ValueError, match="'hit'"):
        registry.handler('hit')(lambda d, a, actor: [d])


def test_rotate_acts_on_the_actor():
    decks = hb.play_action(Deck('1A6A2A'), rotate(), actor=2)
    assert [d.hash_str for d in decks] == ['1A6A2B']
    decks = hb.play_action(Deck('1A6A2A'), rotate())
    assert [d.hash_str for d in decks] == ['1B6A2A']


def test_a_plain_tuple_is_still_an_action():
    decks = hb.play_action(Deck('1A6A2A'), ('rotate', None, 'self'))
    assert [d.hash_str for d in decks] == ['1B6A2A']


def test_deepcopy_and_pickle_of_decks_and_cards():
    outcome = hb.play_card(Deck('1A6A2A'))[-1]
    reaction = Event('rotate', card=2, reaction='block')
    for thing in (outcome, reaction, cards.CARDS[1], rotate()):
        for clone in (copy.deepcopy(thing), pickle.loads(pickle.dumps(thing))):
            assert clone == thing
    assert copy.deepcopy(reaction).reaction == 'block'
    assert pickle.loads(pickle.dumps(reaction)).reaction == 'block'
