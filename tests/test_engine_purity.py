"""The engine does not change its input, a long game is not recursive, a deck refuses a wrong parameter."""
import copy
import itertools

import pytest

import deck
import handybrawl as hb


def test_play_card_does_not_change_its_input():
    changed = []
    for numbers in itertools.permutations([1, 2, 6, 7]):
        d = deck.Deck([[n, 'A'] for n in numbers])
        before = (copy.deepcopy(d.cards), list(d.actions), d.prev)
        hb.play_card(d)
        after = (d.cards, list(d.actions), d.prev)
        if after != before:
            changed.append(d.hash_str)
    assert changed == []


def test_play_card_does_not_change_a_deck_where_no_row_does_anything():
    # These decks gave the input itself as an outcome, and play_card put "do nothing" on it.
    changed = []
    for d_hash in ('6A', '1B', '2C', '6A7A8A', '6C7A8A', '6A7A9A'):
        d = deck.Deck(d_hash)
        before = (copy.deepcopy(d.cards), list(d.actions), d.prev)
        hb.play_card(d)
        if (d.cards, list(d.actions), d.prev) != before:
            changed.append(d_hash)
    assert changed == []


def test_deck_game_is_iterative():
    chain = [deck.Deck('1A')]
    for _ in range(4999):
        d = deck.Deck('1A')
        d.prev = chain[-1]
        chain.append(d)
    result = chain[-1].game()
    assert len(result) == 4999
    assert result[0] is chain[-1].prev
    assert result[-1] is chain[0]


def test_deck_game_of_a_short_chain_is_listed_from_the_newest():
    a, b, c = deck.Deck('1A'), deck.Deck('2A'), deck.Deck('6A')
    b.prev = a
    c.prev = b
    assert c.game() == [b, a]
    assert c.game()[0] is b and c.game()[1] is a
    assert b.game() == [a]
    assert a.game() == []


def test_a_wrong_deck_parameter_is_refused():
    for wrong in (5, ('1A',)):
        with pytest.raises(TypeError) as error:
            deck.Deck(wrong)
        assert 'hash' in str(error.value) and 'list' in str(error.value)


def test_no_parameter_still_makes_an_empty_deck():
    d = deck.Deck()
    assert d.cards == [] and d.actions == [] and d.prev is None
