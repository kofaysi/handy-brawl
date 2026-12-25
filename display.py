"""
Terminal display helpers for the Handy Brawl cards (colours and status symbols).

Kept apart from the engine (handybrawl.py) so that the engine can be imported anywhere without colorama.

Variables:

- card_status_symbols : dict
    Dictionary of status names and symbols for displaying in terminal.
- card_colours : dict
    Dictionary of card names and colours for displaying in terminal.

Functions:

- colour_card_hash(c : list) -> str:
    Returns a card as a coloured string: the card number, the section letter and the life symbol.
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
