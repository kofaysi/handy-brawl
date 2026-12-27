"""The engine does not change its input, a long game is not recursive, a deck refuses a wrong parameter."""
import ast
import copy
import itertools
import pathlib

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


def test_hash_str_follows_a_change():
    d = deck.Deck('1A6A2A')
    assert d.hash_str == '1A6A2A'
    d.set_face(1, 'B')
    assert d.hash_str == '1A6B2A'
    d.set_cards([[2, 'C'], [1, 'A']])
    assert d.hash_str == '2C1A'
    d.set_cards([])
    assert d.hash_str == ''


def test_hash_str_is_the_same_text_as_before_the_cache():
    for d_hash in ('1A6A2A7A3A8A4A9A5A', '12B3D'):
        d = deck.Deck(d_hash)
        old_way = ''.join([str(card[0]) + card[1] for card in d.cards])
        assert d.hash_str == old_way == d_hash
        assert d.hash_str == old_way   # the second read gives the cached text


def test_equal_decks_stay_equal_after_a_change():
    a, b = deck.Deck('1A6A'), deck.Deck('1A6A')
    assert a.hash_str == b.hash_str
    a.set_face(0, 'D')
    assert a != b and hash(a) != hash(b)
    b.set_face(0, 'D')
    assert a == b and hash(a) == hash(b)


def test_a_move_up_does_not_share_its_cards_with_the_input():
    d = deck.Deck('1A6A2A7A')
    moved = hb.move_card(d, 3, 1)
    moved.set_face(0, 'B')
    moved.set_face(1, 'B')
    moved.set_face(2, 'B')
    moved.set_face(3, 'B')
    assert d.hash_str == '1A6A2A7A'


# The names of the Deck methods that a card list may be changed with.
_LIST_MUTATORS = {'append', 'extend', 'insert', 'pop', 'remove', 'clear', 'sort', 'reverse'}
_SKIPPED_DIRS = {'.venv', 'venv', '.git', '.superpowers', 'gamerules', '__pycache__', 'node_modules', '.pytest_cache',
                 '.ruff_cache'}


def _cards_in(node):
    """True if the expression is `<x>.cards`, with any number of [...] after it."""
    while isinstance(node, ast.Subscript):
        node = node.value
    return isinstance(node, ast.Attribute) and node.attr == 'cards'


def _direct_card_writes(source):
    """The line numbers of the writes to `.cards` that do not go through Deck.set_face or Deck.set_cards."""
    found = []

    def check_target(target):
        if isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                check_target(element)
        elif isinstance(target, ast.Starred):
            check_target(target.value)
        elif isinstance(target, (ast.Attribute, ast.Subscript)):
            # `x.cards = ...`, `x.cards[i] = ...`, `x.cards[i][1] = ...`
            if _cards_in(target):
                found.append(target.lineno)
            # `anything[i][1] = ...`: the face of a card, whatever the name of the list is
            elif (isinstance(target, ast.Subscript) and isinstance(target.value, ast.Subscript)
                  and isinstance(target.slice, ast.Constant) and target.slice.value == 1):
                found.append(target.lineno)

    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                check_target(target)
        elif isinstance(node, (ast.AugAssign, ast.AnnAssign)):
            check_target(node.target)
        elif isinstance(node, ast.Delete):
            for target in node.targets:
                check_target(target)
        elif isinstance(node, (ast.For, ast.comprehension)):
            check_target(node.target)
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
              and node.func.attr in _LIST_MUTATORS and _cards_in(node.func.value)):
            found.append(node.lineno)   # `x.cards.append(...)`, `x.cards[i].reverse()`
    return sorted(set(found))


def test_the_check_for_direct_card_writes_sees_the_known_forms():
    source = '\n'.join([
        'd.cards = []',
        'd.cards[0] = x',
        'd.cards[1][1] = "B"',
        'd.cards[1:3] = x',
        'd.cards[i], d.cards[j] = d.cards[j], d.cards[i]',
        'd.cards.append(x)',
        'd.cards[0].reverse()',
        'del d.cards[0]',
        'd.cards += x',
        'x = d.cards[0]',        # a read: not found
        'if d.cards == y: pass',  # a read: not found
        'd.set_face(1, "B")',     # the way to do it: not found
    ])
    assert _direct_card_writes(source) == [1, 2, 3, 4, 5, 6, 7, 8, 9]


def test_no_direct_card_writes_left():
    # Not seen by this test: a write through an alias, like `cards = d.cards` and then `cards.append(x)`,
    # and a write with setattr() or from another language. The review of the engine covers those.
    root = pathlib.Path(__file__).resolve().parent.parent
    found = []
    for path in sorted(root.rglob('*.py')):
        parts = path.relative_to(root).parts
        if set(parts) & _SKIPPED_DIRS or path.name == 'deck.py' or path == pathlib.Path(__file__).resolve():
            continue
        found += [f'{"/".join(parts)}:{line}' for line in _direct_card_writes(path.read_text(encoding='utf-8'))]
    assert found == []
