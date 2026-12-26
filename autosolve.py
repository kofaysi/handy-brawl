"""
Solve a deck by itself: the line with the fewest turns (`shortest`) or the line that ends with the most hero life
(`safest`).

The rulebook forces the monster (it takes the first row that changes something, the closest or furthest target);
every real choice belongs to the one player. So a deck is a puzzle for one player, and the deck hash is the
whole state of it. The search is a breadth-first search over decks with one "seen" set: the first visit of a deck
is by a shortest path, so a later arrival can only be longer.

A result says whether it is `proven`: the exact optimum (inside `max_depth`, when one is given). A search that
stopped at `max_states` decks proves nothing.
"""

from dataclasses import dataclass

import deck
import handybrawl as hb

OBJECTIVES = ('shortest', 'safest')
DEFAULT_MAX_STATES = 1_000_000


@dataclass(frozen=True)
class Solution:
    start: str                    # the start deck hash
    objective: str                # 'shortest' or 'safest'
    found: bool                   # a winning game has been found
    proven: bool                  # the answer is the exact optimum (inside max_depth), see the module text
    turns: int | None             # turns of the game found
    hero: float | None            # hero life at the end of the game found
    monster: float | None         # monster life at the end of the game found (0 for a win)
    chain: tuple[str, ...]        # the deck hashes from the start deck to the final one, () if not found
    states: int                   # distinct decks seen
    depth: int                    # the number of layers (turns) that have been expanded

    def to_dict(self) -> dict:
        d = dict(self.__dict__)
        d['chain'] = list(self.chain)
        return d


def after_turn(d: deck.Deck) -> deck.Deck:
    """A fresh deck with the cards of `d` after its top card went to the bottom (as game.play does after a choice).
    The copy has no `prev` and no `actions`: a search keeps many decks and must not keep their histories alive."""
    new = deck.Deck(d.hash_str)
    new.cards = hb.back_shift(new.cards)
    return new


def successors(d: deck.Deck) -> list[deck.Deck]:
    """The decks that can follow the deck `d` at the start of the next turn, in the engine's order."""
    return [after_turn(o) for o in hb.play_card(d)]


def outcome(status: dict) -> str | None:
    """'win', 'loss' or None (the game goes on). All cards exhausted at once is a loss (book p. 5)."""
    if status['monster'] == 0 and status['hero'] > 0:
        return 'win'
    if status['hero'] == 0 or status['monster'] == 0:
        return 'loss'
    return None


def _chain(parent: dict, last: str) -> tuple[str, ...]:
    chain = []
    while last is not None:
        chain.append(last)
        last = parent[last]
    return tuple(reversed(chain))


def _answer(start, objective, parent, wins, states, depth, proven) -> Solution:
    if not wins:
        return Solution(start, objective, False, proven, None, None, None, (), states, depth)
    if objective == 'shortest':
        best = min(wins, key=lambda w: (w[2], -w[1]))
    else:
        best = min(wins, key=lambda w: (-w[1], w[2]))
    final, hero, turns = best
    monster = hb.get_status(deck.Deck(final))['monster']
    return Solution(start, objective, True, proven, turns, hero, monster, _chain(parent, final), states, depth)


def _check(start_hash: str, objective: str) -> str:
    if objective not in OBJECTIVES:
        raise ValueError(f'Unknown objective {objective!r}. Use one of: {", ".join(OBJECTIVES)}.')
    return deck.validate_hash(start_hash.strip().upper())


def _search(start_hash, objective, max_states, max_depth, prune=None) -> tuple:
    """
    The layered search. `prune(layer) -> layer` (optional) cuts a layer before it is expanded (beam search).

    :return: (start_hash, parent map, wins, depth, capped); wins are (hash, hero, turns) in discovery order
    """
    start = deck.Deck(start_hash)
    parent = {start_hash: None}
    wins = []
    status = hb.get_status(start)
    first = outcome(status)
    if first == 'win':
        wins.append((start_hash, status['hero'], 0))
    layer = [start] if first is None else []
    depth = 0
    capped = False
    while layer and (max_depth is None or depth < max_depth):
        if objective == 'shortest' and wins:
            break
        following = []
        for d in layer:
            for new in successors(d):
                key = new.hash_str
                if key in parent:
                    continue
                if len(parent) >= max_states:
                    capped = True
                    break
                parent[key] = d.hash_str
                status = hb.get_status(new)
                result = outcome(status)
                if result == 'win':
                    wins.append((key, status['hero'], depth + 1))
                elif result is None:
                    following.append(new)
            if capped:
                break
        depth += 1
        if capped:
            break
        layer = prune(following) if prune else following
    return start_hash, parent, wins, depth, capped


def solve(start_hash: str, objective: str = 'shortest', max_states: int = DEFAULT_MAX_STATES,
          max_depth: int | None = None) -> Solution:
    """
    Search the game exactly.

    :param start_hash: the start deck, e.g. '1A6A2A8A3A' (cards 1-9, each card once)
    :param objective: 'shortest' (fewest turns, then the most hero life) or
                      'safest' (the most hero life, then the fewest turns)
    :param max_states: stop after this many distinct decks (the result is then not proven)
    :param max_depth: look at games of at most this many turns (the result is then exact inside this bound)
    :raises ValueError: for a hash that cannot be solved or an unknown objective
    """
    start_hash = _check(start_hash, objective)
    start_hash, parent, wins, depth, capped = _search(start_hash, objective, max_states, max_depth)
    return _answer(start_hash, objective, parent, wins, len(parent), depth, proven=not capped)
