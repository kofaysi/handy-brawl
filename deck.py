"""
Definition of the deck class.
"""
import re

import characters
from cardmodel import is_rats
from cards import CARDS


def side_of(number, face):
    """'hero' or 'monster': the side of the card `number` with the face `face` up. A section may have its own side
    (the moon sections of the werewolf, book p. 25); otherwise it is the side of the card."""
    card = CARDS[number]
    return card.sections[face].side or card.side


def faction_of(number, face):
    """
    The set a face-up card belongs to, for "ally" and "enemy" (book p. 5, p. 26): the side ('hero' or 'monster'), except
    for the werewolf, whose hero sections and monster sections are two different sets, both enemies of every other set,
    and the Rats of the Pied Piper (p. 41), a set of their own: an enemy of the hero and of every other monster.
    """
    side = side_of(number, face)
    if is_rats(CARDS[number]):
        return 'pied-piper-rats'
    return 'werewolf-' + side if CARDS[number].name == 'werewolf' else side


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


# A user types this mark first to say: the cards are in the order of the screen.
SCREEN_MARK = '<'
# The life symbols that the screen prints after a card, like 5A◼. Keep in step with display.card_status_symbols.
LIFE_SYMBOLS = '◼⬓◻'

_CARD = r'\d+[ABCD]'


def reverse_hash(d_hash: str) -> str:
    """
    Gives the same cards in the opposite order. Each card stays whole.
    Example: '1A6A2B' -> '2B6A1A'.

    :param d_hash: a canonical hash
    :raises ValueError: if the text is not made of cards like 12A
    """
    if not re.fullmatch(f'(?:{_CARD})+', d_hash):
        raise ValueError(f'This is not a canonical deck hash: {d_hash!r}.')
    return ''.join(reversed(re.findall(_CARD, d_hash)))


def parse_typed_hash(text: str) -> tuple[str, bool]:
    """
    Reads a deck typed or pasted by a user, in one of two orders.

    Hash order is the old form, the top card is first, like the hash:
        '1 6 2' -> ('1A6A2A', False)
    Screen order has the top card last (on the right), like the deck line on the screen.
    It starts with the mark '<' or has life symbols, like a pasted line:
        '< 1 6 2' -> ('2A6A1A', True)
        ' 1A◼  6A◼  2A◼ ' -> ('2A6A1A', True)
    A pasted menu line is also read: its number and its action groups are dropped.
    With the mark, a '?' is dropped too (a pipe turns the life symbols into '?').

    The result is not checked, use validate_hash() for that.

    :return: the canonical hash and True if the text was read as screen order
    """
    text = re.sub(r'\x1b\[[0-9;]*m', '', text).strip()
    screen = text.startswith(SCREEN_MARK) or any(c in text for c in LIFE_SYMBOLS)
    if screen:
        if text.startswith(SCREEN_MARK):
            text = text[len(SCREEN_MARK):]
        text = re.sub(r'^\s*\d+\s*:', '', text)
        text = text.split('(')[0]
        text = re.sub(f'[{LIFE_SYMBOLS}?]', '', text)
    d_hash = normalize_hash(text)
    if screen and re.fullmatch(f'(?:{_CARD})+', d_hash):
        d_hash = reverse_hash(d_hash)
    return d_hash, screen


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
        """
        :param parameter: a hash (str), a list of [number, face] cards, or None for an empty deck
        :raises TypeError: for anything else
        """
        self._dead = False
        if isinstance(parameter, str):
            if parameter.endswith('!'):   # a dead deck, see set_dead()
                parameter = parameter[:-1]
                self._dead = True
            self.cards = hash2deck(parameter)
        elif isinstance(parameter, list):
            self.cards = parameter
        elif parameter is None:
            self.cards = []
        else:
            raise TypeError(f'A deck is made from a hash (str) or a list of cards, not {type(parameter).__name__}')
        self._hash = None   # the cached hash_str, cleared by set_face() and set_cards()
        # self.origin = Deck()  # The origin can be assigned without initialisation.
        self.actions = []
        self.prev = None
        # The cards above an inspired card: an inspire plays the card on a tail of the deck (handybrawl._tail), the
        # cards above it "don't exist" for its actions, but they still count for the conditions (book p. 5, p. 15).
        # Only the condition 'exhausted' reads it. It is not part of the hash or of ==.
        self.above = []
        # The numbers of the cards that paid the fire cost of the row that is being played (the pyromancer, book p. 17):
        # fireball and ablaze choose among them. Card numbers, not places, because a card may move later in the row.
        # make_copy() keeps it while the row goes on; the handler of the cost clears it when the row ends.
        # Not part of the hash or of ==.
        self.paid = ()
        # The numbers of the cards whose on-damage reaction row is running (the Verdancy, book p. 35): such a card takes
        # a damage during its own row without a second reaction (verdancy-check.md R15). make_copy() keeps it inside
        # the row; the decks after the row have the value from before it. Not part of the hash or of ==.
        self.reacting: tuple[int, ...] = ()
        # The numbers of the animal cards that have assisted in this turn (the Beastmaster, book p. 33: an assist "must
        # come from an animal card which hasn't yet assisted this turn"). A turn is the whole activation of the top
        # card: make_copy() keeps it, an inspired tail gets it and gives it back (handybrawl._tail, inspire_deck),
        # game.play clears it when the top card goes to the bottom. Not part of the hash or of ==.
        self.assisted: tuple[int, ...] = ()
        # The faction that the top card of this deck has for the moment (the Pied Piper, book p. 41, pied-piper-check.md
        # R7): a hypnotized card is an ally of the Piper's set while it activates its row, so the deck of its activation
        # (handybrawl._tail) lends it that faction. faction() and so is_ally() read it for the place 0 only.
        # make_copy() keeps it inside the activation; the decks after it are made from the deck before. Not part of
        # the hash or of ==.
        self.lent: str | None = None

    def __eq__(self, other):
        # use 'is' to compare for identity of two deck objects
        if not isinstance(other, Deck):
            # don't attempt to compare against unrelated types
            return NotImplemented

        return self.cards == other.cards and self._dead == other._dead

    def __hash__(self):
        # necessary for instances to behave sanely in dicts and sets.
        return hash(self.hash_str)

    def __len__(self):
        return len(self.cards)

    @property
    def hash_str(self):
        """
        The hash of the deck as text, like '1A6A2A'. A dead deck (set_dead) has a '!' at the end, '1A6A2A!': it is
        another deck than the living one with the same cards. It is a property, and it is cached:
        the cache is cleared by set_face(), set_cards() and set_dead().
            new = Deck(other.hash_str)

        :return: str hash
        """
        if self._hash is None:
            self._hash = ''.join([str(card[0]) + card[1] for card in self.cards]) + ('!' if self._dead else '')
        return self._hash

    @property
    def dead(self):
        """True if the player has lost the game by the action Death (the blood demon, book p. 29)."""
        return self._dead

    def set_dead(self):
        """The player loses the game at once: the deck stays as it is and is dead
        (a loss, see handybrawl.get_status)."""
        self._dead = True
        self._hash = None

    def set_face(self, i, face):
        """Turn the i-th card to the face (section letter 'A'-'D'). Use this, never write to `cards[i][1]`."""
        self.cards[i][1] = face
        self._hash = None

    def set_cards(self, cards):
        """Give the deck another list of [number, face] cards. Use this, never write to `cards`."""
        self.cards = cards
        self._hash = None

    def side(self, i=0):
        """'hero' or 'monster': the side of the i-th card (default: the top card)."""
        number, face = self.cards[i]
        return side_of(number, face)

    def faction(self, i=0):
        """The set of the i-th card (faction_of): 'hero', 'monster', 'werewolf-hero' or 'werewolf-monster'."""
        if i == 0 and self.lent is not None:
            return self.lent
        number, face = self.cards[i]
        return faction_of(number, face)

    def section(self, i=0):
        """The section (cardmodel.Section) of the i-th card that is face up (default: the top card)."""
        card = self.cards[i]
        return CARDS[card[0]].sections[card[1]]

    def is_ally(self, i):
        """True if the i-th card is of the same set as the top card (the active card of the row, see faction)."""
        return self.same_faction(i, 0)

    def same_faction(self, i, j):
        """True if the i-th and the j-th card are of the same set, i.e. allies of each other."""
        return self.faction(i) == self.faction(j)

    def is_invulnerable(self, i):
        """True if the i-th card shows the feature Invulnerability (book p. 16)."""
        return 'invulnerability' in self.section(i).features

    def can_be_targeted(self, i):
        """
        False if the i-th card cannot be the target of the action of the top card: it shows Invulnerability and is an
        enemy of the top card (book p. 16: "cannot be targeted by any enemy action ... Allies can still target").
        """
        return not (self.is_invulnerable(i) and not self.is_ally(i))

    @property
    def is_pass(self):
        """True for the outcome "do nothing": its first action is the event 'none'."""
        return self.actions[0].kind == 'none'

    def add_action(self, action):
        self.actions += [element for element in action]

    def game(self):
        """The decks before this one, the newest first: [prev, prev.prev, ...]."""
        decks = []
        d = self.prev
        while d:
            decks.append(d)
            d = d.prev
        return decks
