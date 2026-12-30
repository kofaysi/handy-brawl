"""
The table of action handlers: which function plays which action.

A handler is a function `handler(deck, action, actor) -> list[Deck]`: the deck, the action (cardmodel.Action) and
`actor`, the index of the card that acts (0 is the top card; the block or dodge of a card in the middle of the deck
acts with its own index). Handlers register themselves with the decorator:

    @handler('hit')
    def _hit(d, a, actor):
        return hit_deck(d, r=a.amount, t=a.target)

play_action() finds the handler of an action by its name. The handlers of the engine are in handybrawl.py,
in the section "the action table". An action without a handler is refused with a readable message.
How to add an action: docs/extending-the-engine.md.
"""
from contextlib import contextmanager
from typing import TYPE_CHECKING, Callable

from cardmodel import FEATURE_STOPS, MODIFIABLE_ACTIONS, Action

if TYPE_CHECKING:
    from deck import Deck

Handler = Callable[['Deck', Action, int], list]

HANDLERS: dict[str, Handler] = {}


def handler(*names: str):
    """Decorator: register the function as the handler of the actions with these names."""
    def register(fn: Handler) -> Handler:
        for name in names:
            if name in HANDLERS:
                raise ValueError(f'The action {name!r} has a handler already.')
        for name in names:
            HANDLERS[name] = fn
        return fn
    return register


# The modifier reactions of the Pied Piper (book p. 42): handybrawl sets `modifier_hook` to a function
# (deck, action, actor) -> [(deck, action)], the ways to play the action with the modifiers used (the unmodified way
# first). A monster chooses its row by the printed numbers: `modifiers_off()` turns the offer off while it does.
modifier_hook: 'Callable | None' = None
_modifiers_off = 0


@contextmanager
def modifiers_off():
    """No modifier is offered inside this block (a monster chooses its row by the printed numbers, p. 42)."""
    global _modifiers_off
    _modifiers_off += 1
    try:
        yield
    finally:
        _modifiers_off -= 1


# the names of all stopped actions: one set lookup is the whole cost of the gate for any other action
_STOPPABLE = frozenset().union(*FEATURE_STOPS.values())


def feature_in_front(deck: 'Deck', feature: str) -> bool:
    """
    True if the card behind the top card has the feature (webs, venom).
    A deck of fewer than two cards has no card behind the top card (the tail of an inspire can have one card).
    """
    if len(deck) < 2:
        return False
    return feature in deck.section(1).features


def is_stopped(deck: 'Deck', action_name: str) -> bool:
    """
    True if the action is stopped: the top card is a hero and the card behind it has a feature that stops it
    (webs: delay, quicken, teleport; venom: hit, arrow, maneuver, heal, resurrect, fireball, ablaze, claws).
    The table is cardmodel.FEATURE_STOPS.
    """
    if deck.side(0) != 'hero':
        return False
    for feature, stopped in FEATURE_STOPS.items():
        if action_name in stopped and feature_in_front(deck, feature):
            return True
    return False


def play_action(deck: 'Deck', action: Action, actor: int = 0) -> list:
    """
    Play one action on a deck.

    :param deck: the deck
    :param action: a cardmodel.Action (a plain tuple name, amount, target is accepted as well)
    :param actor: the index of the card that acts
    :return: the list of the decks that can follow; none if a feature stops the action (see is_stopped)
    :raises NotImplementedError: for an action name without a handler
    """
    if type(action) is tuple:
        action = Action(*action)
    fn = HANDLERS.get(action.name)
    if fn is None:
        raise NotImplementedError(f'The action {action.name!r} is not implemented yet.')
    if action.name in _STOPPABLE and is_stopped(deck, action.name):
        return []
    if action.name in MODIFIABLE_ACTIONS and modifier_hook is not None and not _modifiers_off:
        options = modifier_hook(deck, action, actor)
        if len(options) > 1:
            results = []
            for deck_i, action_i in options:
                played = fn(deck_i, action_i, actor)
                results.extend(played)
                if not played and deck_i is not deck and deck.side(actor) == 'monster':
                    # a monster action that now does nothing (the modifiers took its range away): the deck with the
                    # modifiers used is a result; an action of a hero without a target is skipped as always
                    results.append(deck_i)
            return results
    return fn(deck, action, actor)
