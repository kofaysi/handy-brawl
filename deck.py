"""
Definition of the deck class.
"""
import re

import characters
from cards import CARDS


def hash2deck(d_hash):
    """
    Separates numbers and letter in the hash and creates

    :param d_hash: the hash of a deck
    :return: two lists, a list of numbers and a list of faces
    """
    faces = {'A', 'B', 'C', 'D'}
    hash_new = ''
    for i, s in enumerate(d_hash):
        if i > 0 and (d_hash[i - 1] in faces) ^ (s in faces):
            hash_new += ' '
        hash_new += s
    # hash_new = [w for i, s in enumerate(d_hash) if (i > 0 and (d_hash[i - 1] in faces) ^ (s in faces)) else w += s]

    # split the string by the separator ' '
    hash_list = hash_new.split(' ')
    return [[int(hash_list[i]), hash_list[i+1]] for i in range(0, len(hash_list) - 1, 2)]


def normalize_hash(s_hash: str) -> str:
    """
    Turns a hash typed by a user into the canonical form, e.g. '1 6 2' -> '1A6A2A'.
    The result is not checked, use validate_hash() for that.
    """
    # make the hash uppercase
    s_hash = s_hash.strip().upper()
    # remove other than [A, B, C, D] chars
    s_hash = re.sub(r'[E-Z]', '', s_hash)
    # replace spaces between numbers and following chars
    s_hash = re.sub(r'(\d)\s+(?=[ABCD])', r'\1', s_hash)
    # replace spaces between numbers without chars by char 'A'
    s_hash = re.sub(r'(\d)\s+(?=\d)', r'\1A', s_hash)
    # add section A to the number without chars by char 'A' and at the end of the string
    s_hash = re.sub(r'(\d)$', r'\1A', s_hash)
    # extend numbers to double digits, precede by a zero, if single digit number is captured, for sorting purpose
    s_hash = re.sub(r'(\b\d\b)', r'0\g<1>', s_hash)
    # remove spaces
    s_hash = re.sub(r'([ABCD])\s*(?=\d)', r'\1', s_hash)
    return s_hash


def validate_hash(d_hash: str) -> str:
    """
    Checks a canonical hash of a deck that is going to be played.

    :return: the hash itself
    :raises ValueError: with a readable message, if the hash cannot be played
    """
    if not d_hash:
        raise ValueError('The hash is empty. Enter card numbers, for example 1 6 2 7 3 8 4 9 5.')
    if not re.fullmatch(r'(\d+[ABCD])+', d_hash):
        raise ValueError(f'This is not a deck hash: {d_hash!r}. '
                         f'Use card numbers with optional sections A-D, for example 1A6A2A7A3A8A4A9A5A.')
    numbers = [card[0] for card in hash2deck(d_hash)]
    for n in numbers:
        reason = characters.unimplemented_reason(n)
        if reason:
            raise ValueError(reason)
    if len(set(numbers)) != len(numbers):
        raise ValueError('Each card number can be used only once.')
    return d_hash


class Deck:

    def __init__(self, parameter=None):
        if isinstance(parameter, str):
            self.cards = hash2deck(parameter)
        if isinstance(parameter, list):
            self.cards = parameter
        # self.origin = Deck()  # The origin can be assigned without initialisation.
        self.actions = []
        self.prev = None

    def __eq__(self, other):
        # use 'is' to compare for identity of two deck objects
        if not isinstance(other, Deck):
            # don't attempt to compare against unrelated types
            return NotImplemented

        return self.cards == other.cards

    def __hash__(self):
        # necessary for instances to behave sanely in dicts and sets.
        return hash(self.hash_str)

    def __len__(self):
        return len(self.cards)

    @property
    def hash_str(self):
        """
        The method is a property. Use assignment
            new = Deck(other.hash_str)
        to get the hash_str for a new deck
            new.hash_str

        :return: int hash
        """
        return ''.join([str(card[0]) + card[1] for card in self.cards])

    def side(self, i=0):
        """'hero' or 'monster': the side of the i-th card (default: the top card)."""
        return CARDS[self.cards[i][0]].side

    def section(self, i=0):
        """The section (cardmodel.Section) of the i-th card that is face up (default: the top card)."""
        card = self.cards[i]
        return CARDS[card[0]].sections[card[1]]

    def is_ally(self, i):
        """True if the i-th card has the same side as the top card."""
        return CARDS[self.cards[i][0]].side == CARDS[self.cards[0][0]].side

    @property
    def is_pass(self):
        """True for the outcome "do nothing": its first action is None."""
        return self.actions[0] is None

    def add_action(self, action):
        self.actions += [element for element in action]

    def game(self):
        if self.prev:
            return [self.prev] + self.prev.game()
        else:
            return []
