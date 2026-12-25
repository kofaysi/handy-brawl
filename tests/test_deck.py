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


@pytest.mark.parametrize('bad', ['', '1A1A', '0A', '10A6A11A', '1E2A', 'xyz'])
def test_validate_hash_rejects(bad):
    with pytest.raises(ValueError):
        deck.validate_hash(bad)


def test_validate_hash_accepts():
    assert deck.validate_hash('1A6A2A7A3A8A4A9A5A') == '1A6A2A7A3A8A4A9A5A'


def test_validate_hash_message_for_unimplemented_cards():
    with pytest.raises(ValueError, match='not implemented'):
        deck.validate_hash('10A6A11A')
