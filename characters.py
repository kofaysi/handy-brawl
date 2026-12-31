"""
Which cards belong to which character, and which characters can be played.

The card numbers come from the card data (cards.py): the name of a card is its character.
A character is added to IMPLEMENTED when (and only when) its rules have been checked with the book and its
actions work in the engine; deck.validate_hash() refuses the cards of the others with a readable message.
"""

from cards import CARDS


def build_characters(cards) -> dict[str, tuple[int, ...]]:
    """The characters of a card table: name -> card numbers, in card order. The animal cards of the Beastmaster carry
    her name, so cards 37-41 are one character."""
    characters: dict[str, tuple[int, ...]] = {}
    for number in sorted(cards):
        name = cards[number].name
        characters[name] = characters.get(name, ()) + (number,)
    return characters


CHARACTERS: dict[str, tuple[int, ...]] = build_characters(CARDS)

IMPLEMENTED: set[str] = {'warrior', 'ogre', 'huntress', 'vampire', 'pyromancer', 'spider', 'werewolf', 'demon',
                         'beastmaster', 'verdancy', 'assassin', 'tangled-hair', 'pied-piper', 'circus-troupe'}

LAST_CARD = max(CARDS)


def implemented_cards() -> list[int]:
    """The numbers of the cards that can be played, sorted."""
    return sorted(n for name in IMPLEMENTED for n in CHARACTERS[name])


def unimplemented_reason(n: int) -> str | None:
    """None for a card that can be played, else a sentence that says why not."""
    if n not in CARDS:
        if 1 <= n < LAST_CARD:   # a gap in the numbers: a character whose cards are not written yet (none today)
            return f'Card {n} is not implemented yet.'
        return f'Card numbers must be in the range 1 to {LAST_CARD}.'
    name = CARDS[n].name
    if name not in IMPLEMENTED:
        return f'Card {n} ({name}) is not implemented yet.'
    return None
