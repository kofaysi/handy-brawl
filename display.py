"""
Terminal display helpers for the Handy Brawl cards (colours and status symbols).

Kept apart from the engine (handybrawl.py) so that the engine can be imported anywhere without colorama.

Variables:

- card_status_symbols : dict
    Dictionary of status names and symbols for displaying in terminal.
- card_colours : dict
    Dictionary of card names and colours for displaying in terminal.

- action_symbols : dict
    Symbols of the actions for the text of a card (the word of the action follows the symbol).

Functions:

- colour_card_hash(c : list) -> str:
    Returns a card as a coloured string: the card number, the section letter and the life symbol.
- action_text(action : tuple) -> str:
    The text of one action, for example '✱ hit 4 enemy'. Never raises.
- describe_card(card : list) -> str:
    The text block of a card (number, section): the header line and one line per row of actions.
"""

from colorama import Fore, Style  # , Back

from cards import cards

card_colours = dict(warrior=Fore.BLUE,
                    ogre=Fore.GREEN,
                    huntress=Fore.LIGHTGREEN_EX,
                    vampire=Fore.LIGHTBLUE_EX,
                    pyromancer=Fore.LIGHTYELLOW_EX,
                    spider=Fore.LIGHTMAGENTA_EX,
                    werewolf=Fore.LIGHTBLACK_EX,
                    demon=Fore.LIGHTCYAN_EX)

card_status_symbols = dict(healthy='◼', wounded='⬓', exhausted='◻')


def colour_card_hash(c):
    # Style.BRIGHT \
    s_out = '' \
            + card_colours[cards[c[0]]['header'].get('name')] \
            + '{:2d}'.format(c[0]) \
            + c[1] \
            + card_status_symbols[cards[c[0]][c[1]][0].get('life')] \
            + Style.RESET_ALL \
            + ' '
    return s_out


# symbol first, then the word (the word keeps the text readable when a symbol is replaced by `?` in a pipe)
action_symbols = dict(hit='✱', rotate='⟳', delay='<-', quicken='->', heal='+', push='>>', pull='<<')


def action_text(action):
    """
    The text of one action: `symbol word range target`, for example '✱ hit 4 enemy', '<- delay 2 any',
    '+ heal ally (any distance)', '⟳ rotate'. An action without a symbol is written as `name range target`.
    The function never raises: whatever is not an action tuple is written as it is.

    :param action: an action tuple (name, range, target) as in cards.py
    :return: str
    """
    try:
        if action is None:
            return 'no action'
        if not isinstance(action, (tuple, list)):
            return str(action)
        name, *rest = action
        if name is None:
            return ' '.join(str(item) for item in action if item is not None) or 'no action'
        rng = rest[0] if len(rest) > 0 else None
        target = rest[1] if len(rest) > 1 else None
        symbol = action_symbols.get(name)
        if name == 'rotate':
            return symbol + ' rotate'  # the rotation is always of the card itself
        parts = [name] if symbol is None else [symbol, name]
        if rng == 'any' and symbol is not None:
            if target is not None:
                parts.append(str(target))
            parts.append('(any distance)')
        else:
            parts.extend(str(item) for item in (rng, target) if item is not None)
        return ' '.join(parts)
    except Exception:  # the display must never stop a game
        return str(action)


def _reaction_text(reaction):
    """A block (shield) or dodge: '⟳' (the actions after the arrow) or '(none)' (no arrow)."""
    if not reaction:
        return '(none)'
    return ' '.join(action_symbols['rotate'] if a[0] == 'rotate' else action_text(a) for a in reaction)


def describe_card(card):
    """
    The text block of the card [number, section]: the header line and one line per row of the section.

        Playing 7A (ogre, healthy, heavy):
          row 1:  ✱ hit 4 enemy    ⟳ rotate

    :param card: a card of a deck, [number, section letter]
    :return: str, lines joined by newlines (no newline at the end)
    """
    try:
        number, letter = card
        name = cards[number]['header'].get('name')
        section = cards[number][letter]
        header, rows = section[0], section[1:]
        features = [name, header.get('life')] + sorted(header.get('feature') or [])
        if 'shield' in header:
            features.append('block ' + _reaction_text(header['shield']))
        if 'dodge' in header:
            features.append('dodge ' + _reaction_text(header['dodge']))
        lines = [f"Playing {number}{letter} ({', '.join(str(f) for f in features)}):"]
        for k, row in enumerate(rows, start=1):
            lines.append(f"  row {k}:  " + '    '.join(action_text(a) for a in row))
        return '\n'.join(lines)
    except Exception:  # an unknown card: say which one, never stop a game
        return f"Playing {card}"
