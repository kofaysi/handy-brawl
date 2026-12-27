"""Guards: characters.py says which cards belong to which character and which characters are playable."""
import characters
import deck
import pytest
from cards import CARDS


def test_characters_agree_with_card_data():
    owner = {}
    for name, numbers in characters.CHARACTERS.items():
        for n in numbers:
            assert n not in owner, f'card {n} belongs to two characters'
            owner[n] = name
    assert set(owner) == set(CARDS)
    for n, name in owner.items():
        assert CARDS[n].name == name


def test_the_registry_lists_the_known_characters_in_card_order():
    assert list(characters.CHARACTERS) == ['warrior', 'ogre', 'huntress', 'vampire', 'pyromancer', 'spider',
                                           'cursed', 'werewolf', 'demon']
    assert characters.CHARACTERS['warrior'] == (1, 2, 3, 4, 5)
    assert characters.CHARACTERS['demon'] == (33, 34, 35, 36)


def test_implemented_cards_are_the_warrior_the_ogre_and_the_huntress():
    assert characters.IMPLEMENTED == {'warrior', 'ogre', 'huntress'}
    assert characters.implemented_cards() == list(range(1, 15))


def test_unimplemented_reason():
    assert characters.unimplemented_reason(3) is None
    assert characters.unimplemented_reason(12) is None
    assert characters.unimplemented_reason(16) == 'Card 16 (vampire) is not implemented yet.'
    assert 'range 1 to 36' in characters.unimplemented_reason(37)
    assert 'range 1 to 36' in characters.unimplemented_reason(0)


def test_validate_hash_refuses_unimplemented_card():
    with pytest.raises(ValueError, match='vampire'):
        deck.validate_hash('15A6A')
    with pytest.raises(ValueError, match='Card 15 '):
        deck.validate_hash('6A15A')  # the first card that is not implemented is named, wherever it is


def test_huntress_cards_are_playable():
    mixed = '10A6A11A7A12A8A13A9A14A'  # the mixed deck of 2023-02-27
    assert deck.validate_hash(mixed) == mixed
    assert {10, 11, 12, 13, 14} <= set(characters.implemented_cards())


def test_validate_hash_keeps_range_message():
    with pytest.raises(ValueError, match='1 to 36'):
        deck.validate_hash('37A')
