import pytest

import deck


@pytest.mark.parametrize('raw, expected', [
    ('5A9A4A8A3A7A2A6A1A', '5A9A4A8A3A7A2A6A1A'),
    ('5A 9A 4A 8A 3A 7A 2A 6A 1A', '5A9A4A8A3A7A2A6A1A'),
    ('5 9 4 8 3 7 2 6 1', '5A9A4A8A3A7A2A6A1A'),
    ('1a6a2a7a3a8a4a9a5a', '1A6A2A7A3A8A4A9A5A'),
    ('10A6A11A7A12A8A13A9A14A', '10A6A11A7A12A8A13A9A14A'),
    ('  1 6 2 ', '1A6A2A'),
    ('xyz', ''),
    ('', ''),
    ('1A1A', '1A1A'),
    ('0A', '0A'),
    ('9b2b6d5c', '9B2B6D5C'),
])
def test_normalize_hash(raw, expected):
    assert deck.normalize_hash(raw) == expected


@pytest.mark.parametrize('bad', ['', '1A1A', '0A', '46A6A11A', '1E2A', 'xyz'])
def test_validate_hash_rejects(bad):
    with pytest.raises(ValueError):
        deck.validate_hash(bad)


def test_validate_hash_accepts():
    assert deck.validate_hash('1A6A2A7A3A8A4A9A5A') == '1A6A2A7A3A8A4A9A5A'


def test_validate_hash_message_for_unimplemented_cards(monkeypatch):
    import characters
    monkeypatch.setattr(characters, 'IMPLEMENTED', characters.IMPLEMENTED - {'demon'})  # all 36 cards can be played now
    with pytest.raises(ValueError, match='not implemented'):
        deck.validate_hash('33A6A11A')


def test_validate_hash_message_for_a_card_number_out_of_range():
    with pytest.raises(ValueError, match='range 1 to 54'):
        deck.validate_hash('55A6A11A')


def test_validate_hash_message_for_a_card_number_without_data(monkeypatch):
    import cards
    monkeypatch.delitem(cards.CARDS, 37)   # every number 1-45 has data now: make a gap
    with pytest.raises(ValueError, match='Card 37 is not implemented yet'):
        deck.validate_hash('37A6A11A')


def test_reverse_hash():
    assert deck.reverse_hash('1A6A2B') == '2B6A1A'
    assert deck.reverse_hash('10A6C') == '6C10A'
    assert deck.reverse_hash('5A') == '5A'
    for bad in ('xyz', '', '1'):
        with pytest.raises(ValueError):
            deck.reverse_hash(bad)


@pytest.mark.parametrize('raw', [
    '5 9 4 8 3 7 2 6 1',
    '1a6a2a7a3a8a4a9a5a',
    '  1 6 2 ',
    'xyz',
    '',
    '1A1A',
    '0A',
    '9b2b6d5c',
    '10A6A11A7A12A8A13A9A14A',
])
def test_parse_old_forms_are_unchanged(raw):
    assert deck.parse_typed_hash(raw) == (deck.normalize_hash(raw), False)


@pytest.mark.parametrize('text, expected', [
    ('< 5 9 4 8 3 7 2 6 1', '1A6A2A7A3A8A4A9A5A'),
    ('<5a9a1b', '1B9A5A'),
    ('<10A6A', '6A10A'),
])
def test_parse_with_the_mark(text, expected):
    assert deck.parse_typed_hash(text) == (expected, True)


@pytest.mark.parametrize('text, expected', [
    (' 5A◼  9A◼  4A◼  8A◼  3A◼  7A◼  2A◼  6A◼  1A◼ ', '1A6A2A7A3A8A4A9A5A'),
    ('\x1b[34m 5A◼\x1b[0m \x1b[32m 9A◼\x1b[0m ', '9A5A'),
    ('3D⬓  7B◼  2C◻  1A◼', '1A2C7B3D'),
])
def test_parse_a_pasted_deck_line(text, expected):
    assert deck.parse_typed_hash(text) == (expected, True)


def test_parse_a_pasted_menu_line():
    line = '  1 : 5A◼  9A◼  4A◼  8A◼  2A◼  3A◼  7A◼  6A◼  1B◼  (4<-2   ) ( ⟳ 0)'
    assert deck.parse_typed_hash(line) == ('1B6A7A3A2A8A4A9A5A', True)


def test_the_mark_and_the_symbols_reverse_once():
    assert deck.parse_typed_hash('< 5A◼ 1A◼') == ('1A5A', True)


@pytest.mark.parametrize('text, message', [
    ('<', 'empty'),
    ('<xyz', 'empty'),
    ('<1A1B', 'only once'),
])
def test_a_bad_screen_input_is_left_to_validate_hash(text, message):
    d_hash, screen = deck.parse_typed_hash(text)
    assert screen is True
    with pytest.raises(ValueError, match=message):
        deck.validate_hash(d_hash)


def test_life_symbols_match_the_display():
    import display
    assert set(deck.LIFE_SYMBOLS) == set(display.card_status_symbols.values())


def test_parse_a_piped_screen_line_needs_the_mark():
    # A pipe or a log can turn the life symbols into '?'.
    assert deck.parse_typed_hash('< 5A?  9A? ') == ('9A5A', True)
    # Without the mark a '?' does not mean screen order, the old path is unchanged.
    assert deck.parse_typed_hash('5A? 9A?')[1] is False
