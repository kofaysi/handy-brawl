"""
The one turn loop of a Handy Brawl game. play_a_game.py (a human at the keyboard) and simulate.py
(a policy) both play through play(), so a rule about the turns is written down once.

play() talks to the outside through two things only:
    - `choose(menu)`, called for a real choice (never for a single possible outcome), returns a menu index
    - a Listener, which is told what happens and prints it, if it wants to

The menu of a turn
    the engine returns the decks which can follow the card played; they are sorted for the player
    (decreasing hero status, increasing monster status, "do nothing" first). The hero may choose
    "do nothing" (index 0), the monster's menu starts at index 1. A single possible outcome is played
    automatically. An outcome that has been visited in this game already is refused: the same menu is shown
    again without that index. When no index is left the game ends with the outcome 'stuck'.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

import handybrawl as hb
from deck import Deck


@dataclass
class Menu:
    """What the player is shown for one decision. `play` never mutates `decks`."""
    decks: list[Deck]        # the outcomes sorted as shown to the player; the index in the list is the menu number
    played: Deck             # the deck whose top card was played (its hash leads to the report of a stuck game)
    side: str                # 'hero' or 'monster': the owner of the top card of the (first) outcome
    lowest: int              # the first selectable index (0 for the hero, 1 for the monster, if it has a choice)
    candidates: list[int] = field(default_factory=list)  # selectable and not rejected yet, increasing
    auto: bool = False       # exactly one possible outcome: it is played without asking
    visited: dict = field(default_factory=dict)  # the same dict object as GameResult.visited (game in progress)


class Listener:
    """Receives the events of a game. Every method does nothing; a subclass overrides what it needs."""

    def started(self, start: Deck) -> None:
        """The game begins with this deck (before any card is played); deck_played() is not called for it."""

    def menu_shown(self, menu: Menu) -> None:
        """A menu is presented, also again after an outcome has been refused (then with fewer candidates)."""

    def auto_played(self, menu: Menu) -> None:
        """Right after menu_shown() of a menu with a single outcome: it is played without asking."""

    def deck_played(self, new: Deck, status: dict) -> None:
        """The chosen deck, ready for the next turn, and its status ('hero'/'monster' life).
        Called also for a deck that has been played before; already_played() follows then."""

    def already_played(self, index: int) -> None:
        """The deck just reported by deck_played() has been played in this game already: the index is refused."""

    def stuck(self, menu: Menu) -> None:
        """No candidate is left: every possible outcome has been played already. `menu.played` is the last deck."""

    def finished(self, result: 'GameResult') -> None:
        """The game is over, whatever the outcome (called after stuck() too)."""


@dataclass
class GameResult:
    outcome: str             # win, loss, max_turns or stuck
    final: Deck              # the last deck of the game
    turns: list[dict] = field(default_factory=list)
    # one dict per turn: n, before, actor, side, menu, lowest, picks, auto, after, hero, monster
    visited: dict = field(default_factory=dict)
    # result hash -> origin hash of every deck played; the start deck is not a key (hb.walk_chain walks back)


def outcome_of(status: dict) -> str | None:
    """'win', 'loss' or None (the game goes on). All cards exhausted at once is a loss (book p. 5)."""
    if status['monster'] == 0 and status['hero'] > 0:
        return 'win'
    if status['hero'] == 0 or status['monster'] == 0:
        return 'loss'
    return None


def card_str(card) -> str:
    return f'{card[0]}{card[1]}'


def order_menu(decks_new: list[Deck]) -> int:
    """
    Put the outcomes of a turn in the order of the menu (in place) and return the first selectable index.
    The order is hb.menu_key (decreasing hero status, increasing monster status, then the hash), "do nothing" first.
    The monster may not choose "do nothing" (index 0) when it has another outcome: its menu starts at index 1.
    """
    decks_new.sort(key=hb.menu_key, reverse=True)
    # place the "no change, no action, do nothing" deck first
    for i, deck_new_i in enumerate(decks_new):
        if deck_new_i.is_pass:
            decks_new.insert(0, decks_new.pop(i))
            break
    return min(1, len(decks_new) - 1) if decks_new[0].side() == 'monster' else 0


def play(start: Deck, choose: Callable[[Menu], int], listener: Listener | None = None,
         max_turns: int | None = None) -> GameResult:
    """
    Play one complete game from the deck `start`.

    :param start: the deck to start with (it is not changed)
    :param choose: called with a Menu when there is a real choice (`not menu.auto` and candidates left);
        returns one of `menu.candidates`
    :param listener: gets the events of the game
    :param max_turns: stop the game with the outcome 'max_turns' after this number of turns (None: no limit)
    """
    listener = listener or Listener()
    visited = {}         # result hash -> origin hash; it belongs to this game (the start deck is not recorded)

    prev = hb.make_copy(start)
    decks_new = None
    new = prev
    turns = []
    turn = None          # the record of the turn which is currently being decided
    rejected = set()     # menu indexes refused because their outcome had been visited already
    option = None
    outcome = None
    listener.started(start)

    while True:
        if decks_new is not None:
            if turn['menu'] is None:
                lowest = order_menu(decks_new)
                # copy the actions: the engine keeps appending to the very same list objects later
                turn['menu'] = [[d.hash_str, [a.plain for a in d.actions]] for d in decks_new]
                turn['lowest'] = lowest
                turn['picks'] = []

            side = decks_new[0].side()
            lowest = turn['lowest']
            auto = not ((side == 'monster' and len(decks_new) > 2) or (side == 'hero' and len(decks_new) > 1))
            candidates = [i for i in range(lowest, len(decks_new)) if i not in rejected]
            menu = Menu(decks_new, prev, side, lowest, candidates, auto, visited)
            turn['auto'] = auto
            if not candidates:
                # every outcome has been visited: play_a_game.py ends the game here
                outcome = 'stuck'
                new = prev   # the last deck of the game is the one it is stuck on, not a refused outcome
                turns.append(turn)
                listener.stuck(menu)
                break
            listener.menu_shown(menu)
            if auto:
                option = lowest
                listener.auto_played(menu)
            else:
                option = choose(menu)
            turn['picks'].append(option)

            # a copy: the menu stays untouched and the engine may return the played deck itself as an outcome
            new = hb.make_copy(decks_new[option])
            new.set_cards(hb.back_shift(new.cards))
            new.assisted = ()   # the turn has ended: every animal card may assist again (Beastmaster, p. 33)

        status = hb.get_status(new)
        if decks_new is not None:  # the start deck is reported by started()
            listener.deck_played(new, status)
        if new.dead or new.hash_str not in visited:   # a dead deck (the action Death) ends the game: it is a loss
            if new != prev:
                visited[new.hash_str] = prev.hash_str
            if turn is not None:
                turn['after'] = new.hash_str
                turn['hero'] = status['hero']
                turn['monster'] = status['monster']
                turns.append(turn)
                turn = None
            outcome = outcome_of(status)   # book p. 5: all cards exhausted (both sides at once) is a loss
            if outcome is not None:
                break
            if max_turns is not None and len(turns) >= max_turns:
                outcome = 'max_turns'
                break
            # no win or defeat: play the top card
            turn = {'n': len(turns) + 1, 'before': new.hash_str, 'actor': card_str(new.cards[0]),
                    'side': new.side(), 'menu': None}
            rejected = set()
            decks_new = hb.play_card(new)
            prev = new
        else:
            # the outcome has been visited: the game would ask again, the menu stays the same
            rejected.add(option)
            listener.already_played(option)

    result = GameResult(outcome, new, turns, visited)
    listener.finished(result)
    return result
