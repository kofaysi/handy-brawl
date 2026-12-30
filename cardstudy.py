"""
Card value study: which cards and options of a card are used in the winning lines that the beam search finds.

Stage 1 of docs/superpowers/plans/2026-12-30-card-value-study.md. The searches are autosolve.solve_beam() and the
start orders are pairs.order_hash(): no game logic is copied here. A won line is replayed with game.play() and
autosolve.chooser(), and the turns are kept as small records (see replay()); the metrics read only those records.

The beam finds wins, it does not prove optimal play, and the objective is "shortest", so damage is favoured and
defence actions look unused. "Not chosen in the line found" does not mean "useless".
"""

import autosolve
import deck
import game
import handybrawl as hb


def event_code(event) -> str:
    """The kind of an event, with its reaction when it has one: 'hit', 'move_up', 'rotate:block', ..."""
    return f'{event.kind}:{event.reaction}' if event.reaction else event.kind


class _Snapshots(game.Listener):
    """Keeps, for every deck whose top card is played, the event codes of every outcome of its (last) menu.
    The engine appends to the action lists of the decks later, so the codes are copied when the menu is shown."""

    def __init__(self):
        self.menus: dict[str, list[list[str]]] = {}

    def menu_shown(self, menu):
        self.menus[menu.played.hash_str] = [[event_code(e) for e in d.actions] for d in menu.decks]


def replay(start_hash: str, chain) -> list[dict]:
    """
    Replay the line `chain` (the deck hashes from the start deck to the final one, as in autosolve.Solution) and
    return one record per turn:
        n, actor ('6A'), card (6), section ('A'), side ('hero'/'monster'),
        real_choice (the menu had more than one candidate, so the line made a choice),
        picked (the menu index taken), options (the event codes of every menu entry, in menu order),
        events (the event codes of the entry taken), hero, monster (life after the turn),
        hero_delta, monster_delta (the change of life in this turn, negative = life lost).
    """
    chain = tuple(chain)
    line = autosolve.Solution(start_hash, 'shortest', True, False, len(chain) - 1, None, None, chain, 0, 0)
    snapshots = _Snapshots()
    result = game.play(deck.Deck(start_hash), autosolve.chooser(line), snapshots)
    status = hb.get_status(deck.Deck(start_hash))
    hero, monster = status['hero'], status['monster']
    records = []
    for t in result.turns:
        picked = t['picks'][-1]
        options = snapshots.menus[t['before']]
        # a candidate is a menu entry that may be taken: the monster may not "do nothing" (entry 0)
        n_candidates = len(options) - t['lowest']
        records.append({
            'n': t['n'], 'actor': t['actor'], 'card': int(t['actor'][:-1]), 'section': t['actor'][-1],
            'side': t['side'], 'real_choice': not t['auto'] and n_candidates > 1, 'picked': picked,
            'options': options, 'events': options[picked], 'hero': t['hero'], 'monster': t['monster'],
            'hero_delta': t['hero'] - hero, 'monster_delta': t['monster'] - monster,
        })
        hero, monster = t['hero'], t['monster']
    return records
