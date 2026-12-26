"""Guards: characters.py says which cards belong to which character and which characters are playable."""
import characters
import deck
import pytest
from cards import cards


def test_characters_agree_with_card_data():
    owner = {}
    for name, numbers in characters.CHARACTERS.items():
        for n in numbers:
            assert n not in owner, f'card {n} belongs to two characters'
            owner[n] = name
    assert set(owner) == set(cards)
    for n, name in owner.items():
        assert cards[n]['header']['name'] == name


def test_the_registry_lists_the_known_characters_in_card_order():
    assert list(characters.CHARACTERS) == ['warrior', 'ogre', 'huntress', 'vampire', 'pyromancer', 'spider',
                                           'cursed', 'werewolf', 'demon']
    assert characters.CHARACTERS['warrior'] == (1, 2, 3, 4, 5)
    assert characters.CHARACTERS['demon'] == (33, 34, 35, 36)


def test_implemented_cards_are_the_warrior_and_the_ogre():
    assert characters.IMPLEMENTED == {'warrior', 'ogre'}
    assert characters.implemented_cards() == list(range(1, 10))


def test_unimplemented_reason():
    assert characters.unimplemented_reason(3) is None
    assert characters.unimplemented_reason(12) == 'Card 12 (huntress) is not implemented yet.'
    assert 'range 1 to 36' in characters.unimplemented_reason(37)
    assert 'range 1 to 36' in characters.unimplemented_reason(0)


def test_validate_hash_refuses_unimplemented_card():
    with pytest.raises(ValueError, match='huntress'):
        deck.validate_hash('10A6A')
    with pytest.raises(ValueError, match='Card 10 '):
        deck.validate_hash('6A10A')  # the first card that is not implemented is named, wherever it is


def test_validate_hash_keeps_range_message():
    with pytest.raises(ValueError, match='1 to 36'):
        deck.validate_hash('37A')
