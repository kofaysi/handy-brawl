"""Guards: characters.py says which cards belong to which character and which characters are playable."""
import characters
import deck
import pytest
from cards import CARDS
from cardmodel import EXHAUSTED, card, sec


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
                                           'werewolf', 'demon', 'beastmaster', 'verdancy', 'assassin',
                                           'tangled-hair', 'pied-piper', 'circus-troupe']
    assert characters.CHARACTERS['warrior'] == (1, 2, 3, 4, 5)
    assert characters.CHARACTERS['werewolf'] == (28, 29, 30, 31, 32)  # one set: the sun and the moon sections (p. 25)
    assert characters.CHARACTERS['demon'] == (33, 34, 35, 36)
    assert characters.CHARACTERS['beastmaster'] == (37, 38, 39, 40, 41)  # her animal cards 40, 41 too (p. 31)
    assert characters.CHARACTERS['verdancy'] == (42, 43, 44, 45)
    assert characters.CHARACTERS['assassin'] == (46, 47, 48, 49, 50)
    assert characters.CHARACTERS['tangled-hair'] == (51, 52, 53, 54)
    assert characters.CHARACTERS['pied-piper'] == (55, 56, 57, 58, 59)  # the Rats card 59 is in the set (p. 41)
    assert characters.CHARACTERS['circus-troupe'] == (60, 61, 62, 63)


def test_every_character_is_implemented():
    assert characters.IMPLEMENTED == {'warrior', 'ogre', 'huntress', 'vampire', 'pyromancer', 'spider', 'werewolf',
                                       'demon', 'beastmaster', 'verdancy', 'assassin', 'tangled-hair', 'pied-piper',
                                       'circus-troupe'}
    assert characters.implemented_cards() == list(range(1, 64))


def test_unimplemented_reason():
    assert characters.unimplemented_reason(3) is None
    assert characters.unimplemented_reason(12) is None
    assert characters.unimplemented_reason(16) is None
    assert characters.unimplemented_reason(19) is None
    assert characters.unimplemented_reason(23) is None
    assert characters.unimplemented_reason(24) is None
    assert characters.unimplemented_reason(27) is None
    assert characters.unimplemented_reason(28) is None
    assert characters.unimplemented_reason(32) is None
    assert characters.unimplemented_reason(33) is None
    assert characters.unimplemented_reason(36) is None
    assert characters.unimplemented_reason(42) is None
    assert characters.unimplemented_reason(45) is None
    assert characters.unimplemented_reason(37) is None
    assert characters.unimplemented_reason(41) is None
    assert characters.unimplemented_reason(46) is None
    assert characters.unimplemented_reason(50) is None
    assert characters.unimplemented_reason(51) is None
    assert characters.unimplemented_reason(54) is None
    assert characters.unimplemented_reason(55) is None
    assert characters.unimplemented_reason(59) is None
    assert characters.unimplemented_reason(60) is None
    assert characters.unimplemented_reason(63) is None
    assert 'range 1 to 63' in characters.unimplemented_reason(64)
    assert 'range 1 to 63' in characters.unimplemented_reason(0)


def test_validate_hash_refuses_unimplemented_card(monkeypatch):
    # every card of 1-36 can be played now: make the demon "not implemented" to test the message
    monkeypatch.setattr(characters, 'IMPLEMENTED', characters.IMPLEMENTED - {'demon'})
    with pytest.raises(ValueError, match='demon'):
        deck.validate_hash('33A6A')
    with pytest.raises(ValueError, match='Card 33 '):
        deck.validate_hash('6A33A')  # the first card that is not implemented is named, wherever it is


def test_huntress_cards_are_playable():
    mixed = '10A6A11A7A12A8A13A9A14A'  # the mixed deck of 2023-02-27
    assert deck.validate_hash(mixed) == mixed
    assert {10, 11, 12, 13, 14} <= set(characters.implemented_cards())


def test_vampire_cards_are_playable():
    mixed = '1A15A2A16A3A17A4A18A5A'  # the warrior and all four vampire cards
    assert deck.validate_hash(mixed) == mixed
    assert deck.validate_hash('10A15B11A16B12A17C13A18D14A') == '10A15B11A16B12A17C13A18D14A'
    assert {15, 16, 17, 18} <= set(characters.implemented_cards())


def test_pyromancer_cards_are_playable():
    mixed = '19A6A20A7A21A8A22A9A23A'  # all five pyromancer cards and the ogre
    assert deck.validate_hash(mixed) == mixed
    assert deck.validate_hash('1A19B15A20C2A21D16A22B3A23A') == '1A19B15A20C2A21D16A22B3A23A'
    assert {19, 20, 21, 22, 23} <= set(characters.implemented_cards())


def test_spider_cards_are_playable():
    mixed = '1A24A2A25A3A26A4A27A5A'  # the warrior and all four spider cards
    assert deck.validate_hash(mixed) == mixed
    assert deck.validate_hash('10A24B19A25C11A26D20A27A12A') == '10A24B19A25C11A26D20A27A12A'
    assert {24, 25, 26, 27} <= set(characters.implemented_cards())


def test_verdancy_cards_are_playable():
    real = '1A42A2A43A3A44A4A45A5A'  # the warrior and all four Verdancy cards
    assert deck.validate_hash(real) == real
    assert deck.validate_hash('10A42B19A43C11A44D20A45A12A') == '10A42B19A43C11A44D20A45A12A'
    assert {42, 43, 44, 45} <= set(characters.implemented_cards())


def test_validate_hash_keeps_range_message():
    with pytest.raises(ValueError, match='1 to 63'):
        deck.validate_hash('64A')
    assert deck.validate_hash('37A') == '37A'


def test_the_animal_cards_carry_the_name_of_their_hero_set(monkeypatch):
    # book p. 31: cards 37-39 (hand icon) and 40-41 (paw icon) are one hero set. The registry groups made-up cards with
    # the name `beastmaster` into one character, in card order (the printed cards: see the registry test above).
    patched = dict(CARDS)
    for n in range(37, 42):
        patched[n] = card(n, 'beastmaster', 'hero', *(sec(f, EXHAUSTED) for f in 'ABCD'))
    built = characters.build_characters(patched)
    assert built['beastmaster'] == (37, 38, 39, 40, 41)
    assert list(built)[-3:] == ['tangled-hair', 'pied-piper', 'circus-troupe']
    assert built['verdancy'] == (42, 43, 44, 45)


def test_a_gap_in_the_card_numbers_names_the_card(monkeypatch):
    # a card number below the last card without data (a character not written yet; none today) names the card
    monkeypatch.delitem(CARDS, 40)
    assert characters.unimplemented_reason(40) == 'Card 40 is not implemented yet.'
    assert 'range 1 to 63' in characters.unimplemented_reason(64)


def test_beastmaster_cards_are_playable():
    real = '37A42A38A43A39A44A40A45A41A'  # the real pair: all five Beastmaster cards against the Verdancy
    assert deck.validate_hash(real) == real
    for number in range(37, 42):
        for face in 'ABCD':
            assert deck.validate_hash(f'{number}{face}6A') == f'{number}{face}6A'
    assert {37, 38, 39, 40, 41} <= set(characters.implemented_cards())
