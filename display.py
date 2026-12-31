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

from cards import CARDS

card_colours = dict(warrior=Fore.BLUE,
                    ogre=Fore.GREEN,
                    huntress=Fore.LIGHTGREEN_EX,
                    vampire=Fore.LIGHTBLUE_EX,
                    pyromancer=Fore.LIGHTYELLOW_EX,
                    spider=Fore.LIGHTMAGENTA_EX,
                    werewolf=Fore.LIGHTBLACK_EX,
                    demon=Fore.LIGHTCYAN_EX,
                    beastmaster=Fore.YELLOW,   # the brown border of her cards
                    verdancy=Fore.CYAN,
                    assassin=Fore.MAGENTA)   # the pink border of her cards
card_colours['tangled-hair'] = Fore.LIGHTRED_EX   # the light brown border of her cards (a name with a hyphen)
card_colours['pied-piper'] = Fore.WHITE           # the light blue cards of the Piper and the Rats
card_colours['circus-troupe'] = Fore.RED

card_status_symbols = dict(healthy='◼', wounded='⬓', exhausted='◻')


def colour_card_hash(c):
    # Style.BRIGHT \
    s_out = '' \
            + card_colours[CARDS[c[0]].name] \
            + '{:2d}'.format(c[0]) \
            + c[1] \
            + card_status_symbols[CARDS[c[0]].sections[c[1]].life] \
            + Style.RESET_ALL \
            + ' '
    return s_out


# symbol first, then the word (the word keeps the text readable when a symbol is replaced by `?` in a pipe)
action_symbols = dict(hit='✱', rotate='⟳', delay='<-', quicken='->', heal='+', push='>>', pull='<<', flip='↩',
                      resurrect='+')  # the menu shows a resurrect like a heal: ' + card'


def action_text(action):
    """
    The text of one action: `symbol word range target`, for example '✱ hit 4 enemy', '<- delay 2 any',
    '+ heal ally (any distance)', '⟳ rotate'. An action without a symbol is written as `name range target`.
    The function never raises: whatever is not an action tuple is written as it is.

    :param action: an action (cardmodel.Action, or a tuple name, range, target); the actions of a condition
        follow after ' -> ', for example 'pay fire 2 -> ✱ hit 3 any'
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
        then = rest[2] if len(rest) > 2 else ()
        symbol = action_symbols.get(name)
        if name == 'rotate':
            return symbol + ' rotate'  # the rotation is always of the card itself
        if name == 'flip':
            return symbol + ' flip'  # the flip is always of the card itself
        if name == 'exhausted' and then:  # the condition Exhaustion (p. 16): X or more OTHER exhausted ally cards
            return (f'if {rng}+ other allies exhausted -> '
                    + ', '.join(action_text(inner) for inner in then))
        if name == 'rage' and then:  # the condition Rage (p. 29): X or more counters on the OTHER cards of the set
            return (f'if {rng}+ rage on other allies -> '
                    + ', '.join(action_text(inner) for inner in then))
        if name == 'symbol' and then:  # the condition Stunt with a Partner (p. 43): the suit of the next Circus card
            suit = {'hearts': '♥', 'diamonds': '♦', 'clubs': '♣', 'spades': '♠'}.get(str(rng), str(rng))
            return (f'if the next Circus card is {suit} -> '
                    + ', '.join(action_text(inner) for inner in then))
        if name == 'slot action':  # the action placeholder of the Beastmaster (p. 31)
            return 'slot (an action assist)'
        if name == 'assist action' and then:  # an action assist of an animal card (p. 32): cost, action, rotate after
            cost = {'rotate': ' (cost ⟳ rotate)', 'flip': ' (cost ↩ flip)'}.get(rng, '')
            text = f'assist{cost} -> ' + action_text(then[0])
            return text + ''.join(', then ' + action_text(inner) for inner in then[1:])
        if name == 'assist reaction':  # a reaction assist of an animal card (p. 32): cost, then the block or dodge
            cost = {'rotate': ' (cost ⟳ rotate)', 'flip': ' (cost ↩ flip)'}.get(rng, '')
            return f'assist{cost} -> ' + {'shield': 'block'}.get(target, str(target))
        if name in ('void', 'death'):  # no range and no target to choose: the closest enemy / the game (p. 29)
            return name
        if name in ('fireball', 'ablaze', 'backstab'):  # no range or target to choose: the paid cards decide (p. 19)
            return name
        if name == 'poison':  # any wounded card in the deck (p. 38)
            return name
        if name == 'summon':  # the Rats card turns to its healthy section (p. 41)
            return 'summon the Rats'
        if name == 'hypnosis':  # an exhausted enemy card of the player's choice acts for the hero (p. 41)
            return 'hypnosis (an exhausted enemy)'
        if name == 'claws' and rng in ('odd', 'even'):  # Claws I / II (Verdancy, p. 34): places, not a range
            places = {'odd': 'I (odd places)', 'even': 'II (even places)'}[rng]
            return f'claws {places} {target}' if target else f'claws {places}'
        if name == 'teleport':  # swaps two cards of the kind on the icon (p. 21)
            return 'teleport ' + {'ally': '2 allies', 'enemy': '2 enemies', 'both': '1 ally + 1 enemy'}.get(
                str(target), str(target))
        parts = [name] if symbol is None else [symbol, name]
        if rng == 'any' and symbol is not None:
            if target is not None:
                parts.append(str(target))
            parts.append('(any distance)')
        else:
            parts.extend(str(item) for item in (rng, target) if item is not None)
        text = ' '.join(parts)
        if then and isinstance(then, (tuple, list)):  # a condition: the actions that follow
            text += ' -> ' + ', '.join(action_text(inner) for inner in then)
        return text
    except Exception:  # the display must never stop a game
        return str(action)


def _reaction_text(reaction):
    """A block (shield), dodge, fire or on-damage row: '⟳' (the actions after the arrow) or '(none)' (no arrow)."""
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
        name = CARDS[number].name
        section = CARDS[number].sections[letter]
        features = [name, section.life] + sorted(section.features)
        if 'symbol' in section.props:   # the suit of a Circus Troupe card (p. 43)
            features.append('suit ' + {'hearts': '♥', 'diamonds': '♦', 'clubs': '♣', 'spades': '♠'}.get(
                section.props['symbol'], str(section.props['symbol'])))
        if 'shield' in section.reactions:
            features.append('block ' + _reaction_text(section.reactions['shield']))
        if 'dodge' in section.reactions:
            features.append('dodge ' + _reaction_text(section.reactions['dodge']))
        if 'fire' in section.reactions:
            features.append('fire ' + _reaction_text(section.reactions['fire']))
        if 'skyfall' in section.reactions:   # the reaction of the Assassin (p. 37): stop a move over a card, damage it
            features.append('skyfall ' + _reaction_text(section.reactions['skyfall']))
        if 'modifier' in section.reactions:   # the modifier of the Pied Piper (p. 42): +N or -N, then its rotate
            number = f"{section.props.get('mod', 0):+d}"
            features.append(f"modifier {number} " + _reaction_text(section.reactions['modifier']))
        if 'damage' in section.reactions:   # the on-damage reaction of the Verdancy (p. 35): its row, a must
            features.append('on damage ' + _reaction_text(section.reactions['damage']))
        if 'slot' in section.reactions:   # the reaction placeholder of the Beastmaster (p. 31), then its row
            features.append('slot (a block or dodge assist) -> ' + _reaction_text(section.reactions['slot']))
        if 'assist' in section.reactions:   # the reaction assist of an animal card (p. 32)
            features.extend(action_text(a) for a in section.reactions['assist'])
        lines = [f"Playing {number}{letter} ({', '.join(str(f) for f in features)}):"]
        for k, row in enumerate(section.rows, start=1):
            lines.append(f"  row {k}:  " + '    '.join(action_text(a) for a in row))
        return '\n'.join(lines)
    except Exception:  # an unknown card: say which one, never stop a game
        return f"Playing {card}"
