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
from typing import TYPE_CHECKING, Callable

from cardmodel import Action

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


def play_action(deck: 'Deck', action: Action, actor: int = 0) -> list:
    """
    Play one action on a deck.

    :param deck: the deck
    :param action: a cardmodel.Action (a plain tuple name, amount, target is accepted as well)
    :param actor: the index of the card that acts
    :return: the list of the decks that can follow
    :raises NotImplementedError: for an action name without a handler
    """
    if type(action) is tuple:
        action = Action(*action)
    fn = HANDLERS.get(action.name)
    if fn is None:
        raise NotImplementedError(f'The action {action.name!r} is not implemented yet.')
    return fn(deck, action, actor)
