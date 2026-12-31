"""
Functions to manipulate the virtual deck of cards according to the Handy Brawl game rules.

A deck is a deck.Deck. Its cards is a list of [number, face] pairs, like [1, 'A'], from the top card
(index 0) to the bottom card (index len(deck)-1).

This module turns a deck (a deck.Deck) into every deck that can follow it: play_card() plays the top card,
and play_action() runs one action of a card row. The actions (hit, push, delay, heal...) are the *_deck
functions of this file; the section "the action table" at the end connects an action name to its function
(the registry is in registry.py).
The cards themselves (their sides, lives, rows and reactions) are data in cards.py.

The engine keeps no game state (the visited decks of a game belong to game.play()) and prints nothing.
It has no terminal display code and needs no colorama; colours and symbols live in display.py.
"""

import itertools
from dataclasses import replace

from cardmodel import ASSIST_COSTS, ASSIST_REACTIONS, CONDITIONS, INF, MODIFIABLE_ACTIONS, is_rats
from cards import CARDS
import registry
from registry import handler, play_action
import deck
from deck import faction_of, side_of
from events import Event

sections = ['A', 'B', 'C', 'D']


def _trap_triggers(seg, start, k):
    """
    True if the card that is moved (the card `start` of the deck `seg`) suffers a trap when it passes the card `k`
    of `seg` (book p. 13): the passed card shows the feature 'trap', it is an enemy of the moved card (an ally of
    the trap takes no damage), the moved card is not exhausted (an exhausted card cannot be damaged, p. 4) and
    it is not invulnerable (p. 16: "cannot be damaged at all").
    The trap card that is moved itself is never passed over by the card it moves past, so it damages nobody.
    """
    return ('trap' in seg.section(k).features
            and not seg.same_faction(k, start)
            and seg.section(start).life != 'exhausted'
            and not seg.is_invulnerable(start))


def _damage_with_block(d, k):
    """
    The decks after the card k suffered one damage that is not a hit (the damage of a trap, book p. 13; of a fireball or
    an ablaze, pp. 19-21): the block of that card (and only of that card) negates it, the actions after the arrow
    are done (mostly a rotate). On a MONSTER card the block is a must; on a hero card it is the choice of the player
    (p. 10), so both results are given.
    """
    blocked = reaction_results(d, k, 'shield')
    if not blocked:
        return damage_card(d, k)
    if d.side(k) == 'monster':
        return blocked
    return damage_card(d, k) + blocked


def _move_over_traps(d, i, steps):
    """
    Move the card i of the deck d by `steps` places (steps > 0: towards the bottom, steps < 0: towards the top),
    one place per step. At each step the card passes over one card; if that card has an active trap, the moved
    card first resolves the damage (_damage_with_block) and then goes on. If the damage (or the rotation of the block
    that replaces it) made the moved card show an active heavy feature that it did not show before, the move ends
    at that exact spot (p. 13: "now has an active [heavy] feature, HERO must stop moving that card at that exact
    spot"). The stop applies to every mover: also a monster that pulls its own ally over the trap stops there
    (vampire R13, decided by the user).
    A moved card that shows Skyfall (the Assassin, p. 37, assassin-check.md R13-R19) may stop after any step, also
    when an ally (delay, quicken) or an enemy (push, pull) moves it: see _skyfall_stops. That ends the move there,
    as the heavy stop does: the rest of the steps is lost.
    A card that shows a Wall (Tangled Hair, p. 39, tangled-hair-check.md R1-R2, E50) cannot be passed by a card that an
    enemy of the Wall card moves: the actor is the top card of the deck d (as for the target of delay and pull). The
    step onto the other side of the Wall is not made, so a move "up to X" ends in front of it and a move that has
    to go the whole way gives no result. Teleport does not come here (a swap), nor does the end-of-turn move.

    The move is recorded as one move event per piece between two traps, so a move that passes no trap has
    exactly the one event of move_card(d, i, j).

    :return: a list with one entry per step 1..|steps| (shorter if every way had to stop): the list of
             (deck, stopped) where the move may end after that step; stopped is True when the heavy rule or Skyfall
             ended the move there
    """
    direction = 1 if steps > 0 else -1
    states = [(d, i)]   # (the deck where the last piece of the move starts, the place of the card in it)
    pos = i
    per_step = []
    for _ in range(abs(steps)):
        nxt = pos + direction
        ends, going_on = [], []
        for seg, start in states:
            if 'wall' in seg.section(nxt).features and not seg.same_faction(nxt, 0):
                continue   # the Wall of an enemy of the actor is in the way: this step is not made
            moved = move_card(seg, start, nxt)
            if 'skyfall' in seg.section(start).reactions and seg.cards[start][0] not in seg.reacting:
                # the card moved over is now at the place before the moved card (nxt - direction)
                ends.extend((d_stop, True) for d_stop in _skyfall_stops(
                    moved, nxt, nxt - direction, _trap_passed(seg, start, nxt)))
            if _trap_triggers(seg, start, nxt):
                for after in _damage_with_block(moved, nxt):
                    stopped = ('heavy' in after.section(nxt).features
                               and 'heavy' not in seg.section(start).features)
                    ends.append((after, stopped))
                    if not stopped:
                        going_on.append((after, nxt))
            else:
                ends.append((moved, False))
                going_on.append((seg, start))
        per_step.append(ends)
        states = going_on
        pos = nxt
        if not states:
            break
    return per_step


def _trap_passed(seg, start, k):
    """True if the card `start` of `seg` passes a card that shows a trap and is an enemy of it at the step onto the
    place k (the part of _trap_triggers that belongs to the passed card; the moved card is looked at later, see
    _skyfall_stops)."""
    return 'trap' in seg.section(k).features and not seg.same_faction(k, start)


def _skyfall_stops(moved, place, passed, trap):
    """
    The decks after the card at the place `place` of `moved` (it has just been moved one step and shows Skyfall) stops
    its movement (the Assassin, p. 37; assassin-check.md R13-R19, E43-E45).

    Game rules applicable:
        "Whenever a card with [Skyfall] is being moved over a different card, you may activate this reaction to
        immediately stop the movement and deal damage to the last card that you moved over." The card moved over is the
        one at the place `passed` of `moved`. It may be an ally, and it may be exhausted or invulnerable: then the stop
        is allowed and nobody is damaged. The block of the damaged card negates the damage (the user, E43: a monster
        must use it). After the damage the actions after the arrow are done (the rotate of the moved card, E45; the
        events are marked 'skyfall'). The card whose Skyfall row is running does not stop again (Deck.reacting, no
        loop).
        If the card moved over shows a trap (`trap`), the trap damages the moved card after Skyfall has been resolved,
        and a block that the rotation has made active may negate it (p. 45).
    The moved card may be at another place after the damage (an on-damage row of the Verdancy moves cards), so it is
    found again by its number.

    :param moved: the deck after the step
    :param place: the place of the moved card in `moved`
    :param passed: the place of the card that was moved over
    :param trap: True if the card moved over showed a trap and is an enemy of the moved card
    :return: the decks after the stop (the stop after the first step is a result next to the plain step)
    """
    number = moved.cards[place][0]
    if moved.section(passed).life == 'exhausted' or moved.is_invulnerable(passed):
        damaged = [moved]
    else:
        damaged = _damage_with_block(moved, passed)
    results = []
    for d_hit in damaged:
        here = next(p for p, c in enumerate(d_hit.cards) if c[0] == number)
        saved = d_hit.reacting
        d_hit.reacting = saved + (number,)
        try:
            rows = reaction_results(d_hit, here, 'skyfall')
        finally:
            d_hit.reacting = saved
        for d_row in rows:
            d_row.reacting = saved
            here = next(p for p, c in enumerate(d_row.cards) if c[0] == number)
            if trap and d_row.section(here).life != 'exhausted' and not d_row.is_invulnerable(here):
                results.extend(_damage_with_block(d_row, here))
            else:
                results.append(d_row)
    return get_unique_items(results)


def rotate(f):
    """
    rotate the card, top side becomes the bottom and the bottom side becomes the top, sides do not change

    Game rules applicable:
        Rotate: Rotate this card 180° without changing the side. This action is mandatory.

    :param f: the section of the card to be rotated
    :return: the new section
    """
    # todo transcribe a werewolf feature of the section into the head of the card
    sections_rotated = ['B', 'A', 'D', 'C']
    return sections_rotated[sections.index(f)]


def flip(f):
    """
    flip the card along the long edge: the top half stays the top half, so the face A becomes C and B becomes D

    Game rules applicable:
        Flip: Flip THIS card along the long edge (rulebook 2.5, p. 14). A <-> C and B <-> D (decided by the user,
        docs/rules/vampire-check.md R1).

    :param f: the section of the card to be flipped
    :return: the new section
    """
    sections_flipped = ['C', 'D', 'A', 'B']
    return sections_flipped[sections.index(f)]


def back_shift(tup, n=1):
    """
    Send n (int) top cards to the bottom of the deck, one-by-one
    By default, a single (the top) card goes to the bottom of the deck

    :param tup: the current deck
    :param n: the number of positions to backshift by
    :return: the new deck
    """
    try:
        n = n % len(tup)
    except ZeroDivisionError:
        return tuple()
    return tup[n:] + tup[0:n]


def deck_changed(d1, d2, i=1) -> bool:
    """
    Check whether two decks are unique or differing, all cards are check except the top card

    :param d1: a deck of cards
    :param d2: a deck of cards
    :param i: a start index to slice the lists for comparison d[start:]
    :return: bool True if decks are differing (a dead deck, the action Death, differs from the living one)
    """
    return d1.cards[i:] != d2.cards[i:] or d1.dead != d2.dead


def adjust_deck(d, p, t):
    """
    move_card() any possible card by p (int) positions within the deck

    Game rules applicable:
    hero:
        Quicken: Move any card up to X spaces towards top of the deck.
        Delay: Move any card up to X spaces towards the bottom of the deck.
        Feature: Trap Master
            If an enemy card moves over a card with this feature, deal damage to it.
        Feature: Webs
            Prevents an enemy card directly in front of this card from performing actions that change cards position:
            DELAY, QUICKEN, TELEPORT.

    :param d: the current deck
    :param p: number of positions to take the action by: p > 0: delay (towards the bottom),
              p < 0: quicken (towards the front); the action table passes the amount for delay
              and minus the amount for quicken
    :param t: target side
    :return: new decks
    """
    ds_new = []
    for i in range(1, len(d.cards)):
        if ((t == 'ally' or t == 'any')
            and d.is_ally(i)) \
                or ((t == 'enemy' or t == 'any')
                    and not d.is_ally(i)
                    and d.can_be_targeted(i)
                    and 'heavy' not in d.section(i).features):
            # the card may go 1..|p| places, never to the place of the active card and never out of the deck
            steps = max(p, 1 - i) if p < 0 else min(p, len(d.cards) - 1 - i)
            if steps == 0:
                continue
            # A card may pass a heavy card (book p. 7 and 8 examples): no stop at a heavy card.
            # The trap (p. 13) is resolved at every step, see _move_over_traps.
            per_step = _move_over_traps(d, i, steps)
            if p < 0:
                per_step.reverse()  # the order of the quicken results: the furthest place first (as before)
            ds_new.extend(d_new for ends in per_step for d_new, _ in ends)
    ds_new = get_unique_items(ds_new)
    return ds_new


def make_next(d):
    d_new = make_copy(d)
    d_new.prev = d
    d_new.actions = []
    return d_new


def make_copy(d):
    # the cards are copied one by one: the lists inside are shared by decks made with back_shift()
    d_new = deck.Deck([[card[0], card[1]] for card in d.cards])
    d_new.actions = list(d.actions)
    d_new.prev = d.prev
    d_new.above = d.above  # the cards above an inspired card never change while it acts (see _tail)
    d_new.paid = d.paid    # the cards that paid the fire cost of this row (see pay_fire_deck)
    d_new.reacting = d.reacting  # the cards whose on-damage row is running (see damage_card)
    d_new.assisted = d.assisted  # the animal cards that have assisted in this turn (see slot_action_deck)
    d_new.lent = d.lent    # the faction that the hypnotized top card has during its activation (hypnosis_deck)
    if d.dead:
        d_new.set_dead()
    return d_new


def _tail(d, i):
    """
    A new deck of copies of the cards from the i-th card down. The deck d does not change.
    The cards above (also the ones hidden from d itself) go to `above` of the tail: a condition still counts them
    (book p. 5: the cards above an inspired card "are still taken into consideration when e.g. checking conditions").
    """
    tail = deck.Deck([[card[0], card[1]] for card in d.cards[i:]])
    tail.above = d.above + [[card[0], card[1]] for card in d.cards[:i]]
    tail.assisted = d.assisted   # the same turn goes on in the tail (an inspire gives it back, see inspire_deck)
    return tail


def _range_of(amount, d):
    """The range as an int: 'inf' is the whole deck below the top card, an int stays as it is."""
    return len(d) - 1 if amount == 'inf' else amount


def move_deck(d, r, t):
    """
    move_card() for any possible card within the deck

    Game rules applicable:
    hero:
        Quicken: Move ANY card up to X spaces towards the top of the deck.
        Delay: Move ANY card up to X spaces towards the bottom of the deck.
    monster:
        Pull: Move the furthest card in range X behind the active card.
              Don't target exhausted enemy cards.
        Push: Move the closest enemy card in range to the bottom of the deck.
    huntress:
        Trap (p. 13): "If an enemy card is moved in any way OVER a card with [trap] feature, that enemy card
        suffers damage", also when a monster pulls or pushes its own ally card (see _move_over_traps).

    :param d: current deck
    :param r: range
    :param t: target side
    :return: new collected decks
    """
    ds_new = []
    # t = a.split()[1] if ' ' in a else 'any'
    move_range = range(1, min(abs(r) + 1, len(d)))
    if r < 0:
        move_range = reversed(move_range)
    for i in list(move_range):
        if (
                (t == 'ally' or t == 'any') and
                d.is_ally(i)
        ) or (
                    (
                            (t == 'enemy' or t == 'any') and
                            not d.is_ally(i)
                            # Invulnerability (p. 16): no enemy action may target the card.
                            and d.can_be_targeted(i)
                            # Heavy card cannot be moved by any enemy action.
                            and 'heavy' not in d.section(i).features
                    ) and
                    # for monster: do not pull exhausted enemies
                    not (d.side(0) == 'monster'
                         and r < 0
                         and d.section(i).life == 'exhausted')
        ):
            end_position = 1 if r < 0 else len(d) - 1
            if end_position == i:
                ds_new.append(move_card(d, i, end_position))
            else:
                # the whole way is a must; the trap may end it earlier (p. 13), see _move_over_traps
                per_step = _move_over_traps(d, i, end_position - i)
                last = abs(end_position - i)
                ds_new.extend(d_new for n, ends in enumerate(per_step, 1) for d_new, stopped in ends
                              if stopped or n == last)
            # No `not d.is_ally(i)` guard for the dodge here (hit_deck has one, huntress-check.md R12): a move of an own
            # card also offers its dodge (pre-existing; with the Beastmaster also a dodge assist of 41). Not changed.
            ds_new.extend(d_new for d_new in reaction_results(d, i, 'dodge') if d_new is not d)
            if d.side(0) == 'monster':
                break
    return ds_new if ds_new != [d] else []


def move_card(d, i, j):
    """
    move the i-th card to the j-th position in the deck, shift the cards inbetween

    Game rules applicable:
        Pull: Move the closest enemy card in range X to the bottom of the deck.
        Push: Move the furthest card in range X behind the active card.

    :param d: the current deck
    :param i: the i-the card to be moved
    :param j: the j-the position to be moved to
    :return: the new deck
    """
    d_new = make_next(d)

    if i < j:
        d_new.set_cards(d_new.cards[:i] + back_shift(d_new.cards[i:j + 1]) + d_new.cards[j + 1:])
        d_new.add_action([Event('move_down', card=i, to=j)])
    else:
        # the cards of d_new, not of d: the new deck must not share a card with its input
        d_new.set_cards(d_new.cards[:j] + back_shift(d_new.cards[j:i + 1], i - j) + d_new.cards[i + 1:])
        d_new.add_action([Event('move_up', card=i, to=j)])
    return d_new


def _mark_reaction(decks, kind):
    """
    Mark the rotation and flip events in the actions of the decks made by a reaction (block or dodge) of a card:
    the event gets `reaction=kind`, so the menu can tell it from a rotation that an action made
    (the huntress maneuver has the same text). The block of the Tangled Hair flips the card (p. 40, R9).
    The decks come from a fresh play_action() (make_next() starts with `actions = []`), so their actions are only
    the ones of the reaction: a rotation that an earlier action made (the huntress maneuver) is never in the list.
    Keep it so when a reaction can start a chain of actions: then mark only the reaction's own rotation.
    A rotation that is marked already (the cost of an assist, 'assist') keeps its mark.
    """
    for d in decks:
        d.actions = [replace(a, reaction=kind) if a.kind in ('rotate', 'flip') and a.reaction is None else a
                     for a in d.actions]
    return decks


# the mark of the rotation of each reaction
REACTION_MARKS = {'shield': 'block', 'dodge': 'dodge', 'fire': 'fire', 'skyfall': 'skyfall', 'modifier': 'modifier'}


def _modifier_users(d):
    """The places of the cards of d that show a modifier reaction (the Pied Piper, p. 42), in deck order. The top
    card is one of them: it may modify its own action (user's answer, pied-piper-check.md R10)."""
    return [i for i in range(len(d)) if 'modifier' in d.section(i).reactions]


def modifier_options(d, action, actor=0):
    """
    The ways to play `action` of the card `actor` of d with the modifier reactions of the Pied Piper (book p. 42,
    pied-piper-check.md R9-R11): a list of (deck, action), the unmodified way first. The deck is d after the modifiers
    that were used (their rotations, marked 'modifier'); the action has the changed number. A modifier adds its number
    to the range or the power of an action that has one (MODIFIABLE_ACTIONS): the result is never below zero, and an
    infinite range stays infinite. The cards that show a modifier may be used any number of times, each time on the
    face they show then: a card with a rotate turns after the use and may modify again if the new face shows a
    modifier; a bare modifier (the exhausted section C) is used once per card per action (R9, the user's answer).
    Only the cards of d are used: the cards above an inspired or hypnotized card do not exist (p. 6).
    A number above the size of the deck is cut to it (the same effect), so the search ends.

    :param d: the current deck
    :param action: the action about to be played
    :param actor: the place of the card that acts
    :return: [(d, action)] when no modifier can be used (the action has no number, or no card shows a modifier)
    """
    amount = action.amount
    if action.name not in MODIFIABLE_ACTIONS or not (
            amount == INF or (isinstance(amount, int) and not isinstance(amount, bool))):
        return [(d, action)]   # no number (heal, resurrect, arrow, maneuver...) or a condition (p. 42)
    if not _modifier_users(d):
        return [(d, action)]
    options = [(d, action)]
    top = len(d)
    seen = {(d.hash_str, amount, frozenset())}
    queue = [(d, amount, frozenset())]
    while queue:
        current, value, bare_used = queue.pop(0)
        for i in _modifier_users(current):
            number = current.cards[i][0]
            then = current.section(i).reactions['modifier']
            if not then and number in bare_used:
                continue   # a bare modifier works once per card per action
            new_value = value if value == INF else min(top, max(0, value + current.section(i).props['mod']))
            used = bare_used if then else bare_used | {number}
            for d_new in (play_reaction(current, then, actor=i, kind='modifier') if then else [current]):
                key = (d_new.hash_str, new_value, used)
                if key in seen:
                    continue
                seen.add(key)
                options.append((d_new, action._replace(amount=new_value)))
                queue.append((d_new, new_value, used))
    return options


registry.modifier_hook = modifier_options


def reaction_results(d, i, kind):
    """
    The decks that the card i of d can offer as its reaction `kind` ('shield' = block, 'dodge', 'fire'): the actions
    after the arrow of its own reaction, played by play_reaction (their rotations marked 'block', 'dodge' or 'fire').
    A reaction without an arrow (a block that only negates) gives [d] itself. [] if the card has no such reaction.
    The caller decides when the reaction may be used (in range of the hit, the target itself...) and whether it is a
    must (a monster block) or a choice (a hero block or dodge).
    A Beastmaster card with a reaction placeholder (the reaction `slot`) offers one more result per reaction assist of
    that kind (slot_reaction_results): its own reaction first, then the assists.

    :param d: the current deck
    :param i: the index of the card that reacts
    :param kind: 'shield', 'dodge' or 'fire'
    :return: list of decks
    """
    reactions = d.section(i).reactions
    actions = reactions.get(kind)
    if actions is None:
        own = []
    elif not actions:
        own = [d]
    else:
        own = play_reaction(d, actions, actor=i, kind=REACTION_MARKS[kind])
    if 'slot' in reactions:
        return own + slot_reaction_results(d, i, kind)
    return own


def play_reaction(d, actions, actor, kind, skip_empty=False):
    """
    The actions after the arrow of a block or a dodge of the card `actor`, one after the other: each action is
    played on every deck made so far. The rotations of the reaction are marked with `kind` ('block' or 'dodge',
    see _mark_reaction); with kind=None nothing is marked.
    With skip_empty=True the actions are played as in a monster row: an action without a result is skipped (E11) and
    the decks so far go on to the next action (the on-damage row, see damage_card); [d] if no action had a result.

    :param d: the current deck
    :param actions: the actions after the arrow (cardmodel.Action)
    :param actor: the index of the card that reacts
    :param kind: 'block', 'dodge' or None
    :param skip_empty: True: an action without a result is skipped; False: it ends the reaction with no deck
    :return: list of decks
    """
    decks = [d]
    for action in actions:
        decks_new = [d_new for deck_j in decks for d_new in play_action(deck_j, action, actor)]
        if decks_new or not skip_empty:
            decks = get_unique_items(decks_new) if skip_empty else decks_new
    return _mark_reaction(decks, kind) if kind else decks


def rotate_card(d, i=0):
    """
    rotate() the i-th card in the deck, default is the top card (i=0)

    Game rules applicable:
        Rotate: Rotate this card 180° without changing the side. This action is mandatory.

    :param d: the current deck
    :param i: the i-th card in the deck
    :return: list of multiple new decks
    """
    d_new = make_next(d)
    d_new.set_face(i, rotate(d_new.cards[i][1]))
    d_new.add_action([Event('rotate', card=i)])
    return d_new


def hit_deck(d, r=0, t='enemy'):
    """
    Deal damage to a card in the deck d within range r.
    Collect every possible optional result (new deck).

    Game rules applicable:
        Hit (p. 9): hero: damage any non-exhausted card in range X (the target colour t decides
            which cards: 'any', 'enemy', 'ally'); monster: damage the closest one.
        Reaction: Block (p. 10), it reacts only to a hit on a card of its own side:
            hero: may activate any one block in range of the hit (a hero card is the target);
            monster: must activate the furthest block in range of the hit (a monster card is the target).
            A block negates the damage; then the actions after the arrow (rotate) are done.
        Feature: Venom
            Prevents an enemy card directly in front of this card from performing actions
            that change the side or rotation of cards: HIT, ARROW, MANEUVER, HEAL, RESURRECT, FIREBALL, ABLAZE, CLAWS.

    :param d: the current deck
    :param r: the hit range, int or 'inf'
    :param t: the target colour of the hit icon: 'any', 'enemy' or 'ally'
    :return: the new decks
    """
    first_card_type = d.side(0)

    def block_results(i):
        # the block card i does the actions after the arrow (a block with no arrow gives no new deck)
        return [d_new for d_new in reaction_results(d, i, 'shield') if d_new is not d]

    ds_new = []
    if r == 'inf' or r > len(d.cards) - 1:  # the infinite hit range or correction for overshoot
        r = len(d.cards) - 1
    in_range = list(range(1, r + 1))  # never the active card (place 0)
    if first_card_type == 'hero':
        # for hero targeting monster, use the furthest shield first
        hit_list = list(reversed(in_range))
    else:
        # for monster targeting hero, follow hit order
        hit_list = in_range

    # the cards that the hit may target: not exhausted, of the colour t, not invulnerable if an enemy (p. 16)
    targets = [i for i in hit_list
               if d.section(i).life != 'exhausted'
               and d.can_be_targeted(i)
               and (t == 'any'
                    or (t == 'enemy' and not d.is_ally(i))
                    or (t == 'ally' and d.is_ally(i)))]
    if first_card_type == 'monster':
        targets = targets[:1]  # the monster hits only the closest target
    hero_targets = [i for i in targets if d.side(i) == 'hero']
    monster_targets = [i for i in targets if d.side(i) == 'monster']

    # Block of a hero card: it answers a hit on a hero card. The hero MAY use any one block in range.
    if hero_targets:
        for i in hit_list:
            if d.side(i) == 'hero':
                ds_new.extend(block_results(i))

    # Block of a monster card: it answers a hit on a monster card. The monster MUST use the furthest
    # block in range: then no monster card is damaged.
    monster_blocked = False
    if monster_targets:
        for i in reversed(in_range):
            if d.side(i) == 'monster' and 'shield' in d.section(i).reactions:
                ds_new.extend(block_results(i))
                monster_blocked = True
                break

    # Dodge (huntress, p. 12): a reaction of the card that is TARGETED by the hit, not of any card in range.
    # Only a target of the other side may dodge (a hit on an own card is an own-side action, no dodge, R12).
    # The dodge is one more result next to the damage (the player chooses), it never removes the damage results.
    for i in targets:
        if not d.is_ally(i):
            ds_new.extend(d_new for d_new in reaction_results(d, i, 'dodge') if d_new is not d)

    # Damage the targets. A hero card may take the damage instead of using a block (the block is optional).
    # A monster card is not damaged when a monster block was used (the block is a must).
    for i in targets:
        if d.side(i) == 'monster' and monster_blocked:
            continue
        ds_new.extend(d_new for d_new in damage_card(d, i) if d_new != d)
    return get_unique_items(ds_new)


def damage_card(d, i):
    """
    The decks after the i-th card in the deck is damaged: the card rotates to a section with the next lower life
    level (healthy -> wounded, wounded -> exhausted). Every such section is one result, because when several
    sections have that level the player may pick any of them (rulebook 2.5, pp. 5-6; the pyromancer, the werewolf
    and the blood demon have two; errata E3: the player picks in every case). A card with one such section gives
    one deck. An exhausted card cannot be damaged: no deck.

    Game rules applicable:
    hero:
        Hit: Damage any non-[empty heart] (unexhausted) card in range X
    monster:
        Hit: Damage closest non-[empty heart] (unexhausted) enemy card in range X.

    On-damage reaction (the Verdancy, book p. 35, verdancy-check.md R10-R16): "Whenever a card with [the reaction]
    receives damage from any source, before you resolve that damage, activate the reaction row." If the section of
    card i has the reaction `damage`, the row is played first (_damage_row_decks), then the damage is resolved on the
    card with the same number, wherever the row has put it, one level below its life at that moment; nothing more if
    it is exhausted by then (the deck after the row is the result). A block or a dodge is decided by the caller before
    damage_card is called: a negated damage never comes here, so it runs no reaction (R15). No reaction on the top
    card (p. 7), on an invulnerable card (p. 16), or on a card whose own row is running (Deck.reacting, R15).
    Every damage of the engine comes through here (hit, arrow, claws, fireball, ablaze, trap), so all of them
    trigger it. Several targets of one action (claws, fireball, ablaze) are found before the first damage and resolved
    from the bottom (R16); a row is played below its card only, so it cannot move a target that waits above it.

    :param d: the current deck
    :param i: the i-th card in the deck [0, 1...]
    :return: list of new decks (one per section the card may rotate to), in the order of the sections A-D
    """
    life = d.section(i).life
    if life == 'exhausted':
        return []
    row = d.section(i).reactions.get('damage')
    number = d.cards[i][0]
    if row is None or i == 0 or d.is_invulnerable(i) or number in d.reacting:
        return _damage_sections(d, i)
    results = []
    for d_row in _damage_row_decks(d, i, row):
        places = [p for p, c in enumerate(d_row.cards) if c[0] == number]
        damaged = _damage_sections(d_row, places[0]) if places else []
        results.extend(damaged or [d_row])   # exhausted by the row (or gone): the row stays done, no damage
    return get_unique_items(results)


def _damage_sections(d, i):
    """The damage of card i without a reaction: one deck per section of the next lower life (see damage_card)."""
    life = d.section(i).life
    if life == 'exhausted':
        return []
    expected_life = 'wounded' if life == 'healthy' else 'exhausted'

    ds_new = []
    for f in sections:
        if CARDS[d.cards[i][0]].sections[f].life == expected_life:
            d_new = make_next(d)
            d_new.set_face(i, f)
            d_new.add_action([Event('hit', card=i)])
            ds_new.append(d_new)
    return ds_new


def _damage_row_decks(d, i, row):
    """
    The decks after the card i of d has played its on-damage reaction row (book p. 35), before its damage.
    The reacting card is treated as the top card (p. 6 Nested activations, R14): the row is played on the tail of the
    deck from the card i down (_tail), so the cards above it cannot be targeted and cannot use their reactions or
    features (they still count for conditions, Deck.above), and the actions follow the rules of the reacting card
    (monster rules for a Verdant card, also in the hero's turn, R13). The row is a must: every action is played, an
    action without a result has no effect (help card, E11). While it runs, the number of the card is in
    Deck.reacting. The events of the row are marked with the reaction 'damage' (a block inside it keeps 'block').
    [d] if no action of the row had a result.
    """
    tail = _tail(d, i)
    tail.reacting = d.reacting + (d.cards[i][0],)
    decks = play_reaction(tail, row, actor=0, kind=None, skip_empty=True)
    if len(decks) == 1 and decks[0] is tail:
        return [d]
    results = []
    for d_i in decks:
        d_new = _from_tail(d, i, tail, d_i)   # reacting, paid and above as in d: the row has ended
        d_new.actions = [event if event.reaction else replace(event, reaction='damage') for event in d_new.actions]
        results.append(d_new)
    return get_unique_items(results)


def _from_tail(d, i, tail, d_i):
    """
    The deck d after a nested activation of its card i: the cards from the place i down are the cards of d_i, a result
    of the tail `tail` = _tail(d, i). The events of every step from the tail to d_i (newest first, as a turn squashes
    them), with the places of d. Death and the animal cards that assisted (Deck.assisted) come back from d_i; reacting,
    paid and above stay as in d. prev is d.
    """
    events = []      # each action made its own step from the tail
    step = d_i
    while step is not None and step is not tail:
        events.extend(step.actions)
        step = step.prev
    d_new = make_next(d)
    d_new.set_cards([[card[0], card[1]] for card in d.cards[:i]] + [[card[0], card[1]] for card in d_i.cards])
    if d_i.dead:
        d_new.set_dead()
    d_new.assisted = d_i.assisted   # an animal card that assisted in the nested activation stays used (R14)
    d_new.actions = [_shift_event(event, i) for event in events]
    return d_new


def _play_as_top(d, i, action):
    """
    The decks after the card i of d plays `action` as if it were the top card (p. 6 Nested activations: "treat it as a
    top card ... the cards above the active one cannot be interacted with"): on the tail of d from i (_tail), put back
    into d (_from_tail). The action of a hero reaction row (the Beastmaster, user D3, R17, E40) is played so. For the
    top card itself (i = 0) the action is played on d.
    """
    if i == 0:
        return play_action(d, action, 0)
    tail = _tail(d, i)
    tail.reacting = d.reacting   # an on-damage row that runs around the reaction still runs (damage_card)
    return [_from_tail(d, i, tail, d_i) for d_i in play_action(tail, action, 0)]


# noinspection PyShadowingNames
def revive_deck(d, a, t='ally'):
    """
    Heal or resurrect a card in the deck.
    Collect every possible optional result (new deck).

    Game rules applicable:
        Heal: Return any [half leaf] (wounded) to its starting position.
        Target colour (rulebook 2.5, p. 5): white = any card, brown/black = a card of the own side.
        So a heal with the target 'any' (the warrior) may also take a wounded card of the other side,
        a heal with another target (the ogre) takes only the cards of the type of the active card, and the black
        heal of the werewolf (p. 27) takes only a card of another set (an enemy).
        Resurrect: Return closest ally card to its starting position (teal icon, the vampire); with the white
            icon (the pyromancer, p. 19): any exhausted card of the deck, the player chooses (E5).
        An animal card (Beastmaster, p. 31: all four sections exhausted) is never taken: it never changes that state.
        Nor are the Rats (card 59): a heal would send them to their exhausted start A (errata E56).
        Feature: Venom
            Prevents an enemy card directly in front of this card from performing actions
            that change the side or rotation of cards: HIT, ARROW, MANEUVER, HEAL, RESURRECT, FIREBALL, ABLAZE, CLAWS.

    :param d: the current deck
    :param a: action 'resurrect' or 'heal'
    :param t: the target of the icon; only 'any' (white) reaches the cards of both sides
    :return: new decks
    """
    ds_new = []
    any_side = t == 'any'   # white icon: any card of either side (the warrior's heal, the pyromancer's heal/resurrect)
    for i in range(1, len(d.cards)):
        if CARDS[d.cards[i][0]].is_animal:
            continue   # an animal card never changes its exhausted state (p. 31, user D2): no heal, no resurrect
        if is_rats(CARDS[d.cards[i][0]]):
            continue   # the Rats are never healed: their start A is exhausted (user 2026-12-31, errata E56)
        if not d.can_be_targeted(i):
            continue   # Invulnerability (p. 16): an enemy card that shows it cannot be targeted by a heal
        # black icon of the werewolf (p. 27): an enemy card; every other colour: a card of the own side as before
        if any_side or d.is_ally(i) != (t == 'enemy'):
            # a card that shows its starting section A already is not returned to it (a wounded Assassin card on A)
            if d.cards[i][1] != 'A' and ((a == 'heal' and d.section(i).life == 'wounded')
                                         or (a == 'resurrect' and d.section(i).life == 'exhausted')):
                d_new = revive_card(d, i)
                ds_new.append(d_new)
                if d.side(0) == 'monster':
                    break

    return ds_new


def revive_card(d, i):
    """
    Turn the i-th card in the deck to its starting ('A') position.

    Game rules applicable:
        Heal: Return any [half leaf] (wounded) to its starting position.
        Resurrect: Return closest ally card to its starting position.

    :param d: the current deck
    :param i: the index of the card to be revived
    :return: a new card
    """
    d_new = make_next(d)
    d_new.set_face(i, 'A')
    d_new.add_action([Event('revive', card=i)])
    return d_new


def get_unique_items(lst) -> 'list':
    """
    Get unique deck items out of the lst (list).
    The items must be Decks (they have `hash_str`): two decks are the same when their hash_str is the same and the same
    animal cards have assisted in the turn (Deck.assisted, the Beastmaster): inside a turn two decks with the same cards
    but other animal cards used are both kept, a later placeholder or reaction may have other offers. Without the
    Beastmaster (no animal card has `assisted`) it is always (), so the key is the hash_str. The menu of a turn
    merges them (_unique_cards).
    The first occurrence of each item is kept and the original order is preserved,
    so the result does not depend on PYTHONHASHSEED (a set() would order the decks by their randomised hash).

    :param lst: a list of decks possibly containing duplicates
    :return: a list of unique decks
    """
    unique = {}
    for item in lst:
        # equal cards <=> equal hash_str; a str and a tuple key never collide
        unique.setdefault((item.hash_str, item.assisted) if item.assisted else item.hash_str, item)
    return list(unique.values())


def _unique_cards(lst):
    """get_unique_items by the cards only (hash_str): the menu of a turn, where the turn ends and Deck.assisted no
    longer matters (game.play clears it)."""
    unique = {}
    for item in lst:
        unique.setdefault(item.hash_str, item)
    return list(unique.values())


score = {'healthy': 1., 'wounded': 0.5, 'exhausted': 0.}


_card_status = {}  # (card number, section) -> (side, life score): the card data never change while the program runs


def get_status(d):
    """
    Check on the health status of the hero(s) and  monster(s).
    Calculate a simple numerical health score.

    :param d: the deck
    :return: the health status (dict('hero'=float, 'monster'=float))
    """
    status = {'hero': 0., 'monster': 0.}
    for card in d.cards:
        key = (card[0], card[1])
        try:
            card_type, card_score = _card_status[key]
        except KeyError:
            card_type = side_of(card[0], card[1])
            card_score = score.get(CARDS[card[0]].sections[card[1]].life)
            _card_status[key] = (card_type, card_score)
        status[card_type] += card_score

    if d.dead:   # the action Death: the player has lost, whatever the cards show (p. 29)
        status['hero'] = 0.
    return status


lives = ['exhausted', 'wounded', 'healthy']


# noinspection PyShadowingNames
def maneuver_deck(d):
    """
    Rotate an ally card in the deck, without increasing its life level.
    Collect every possible optional result (new deck).

    Game rules applicable:
        Maneuver: Rotate other ally card in a way that its health level doesn't increase.
        Feature: Venom
            Prevents an enemy card directly in front of this card from performing actions
            that change the side or rotation of cards: HIT, ARROW, MANEUVER, HEAL, RESURRECT, FIREBALL, ABLAZE, CLAWS.

    :param d: the current deck
    :return: list of new decks
    """
    ds_new = []
    for i in range(1, len(d.cards)):
        section_rotated = rotate(d.cards[i][1])
        if d.is_ally(i):
            life_rotated = CARDS[d.cards[i][0]].sections[section_rotated].life
            life_current = d.section(i).life
            if lives.index(life_current) >= lives.index(life_rotated):
                d_new = rotate_card(d, i)
                ds_new.append(d_new)
    return ds_new


def arrow_deck(d, n=1, e=-3):
    """
    Deal damage to a card at the end of the deck.
    Collect every possible optional result (new deck).
    Only a hero action.

    Game rules applicable:
    hero:
        Arrow: Deal damage to any one of the 3 (and) bottom cards.
        Double arrow: Two arrow actions that shall target different cards (targeting only one card is allowed).
        Feature: Venom
            Prevents an enemy card directly in front of this card from performing actions
            that change the side or rotation of cards: HIT, ARROW, MANEUVER, HEAL, RESURRECT, FIREBALL, ABLAZE, CLAWS.

    :param d: the current deck
    :param n: the number of targets, different cards targets are targeted
    :param e: number (int) of the cards att the end of the deck to be targeted possibly
    :return: new decks
    """
    if e < 0:
        # the last -e cards of the deck, never the active card (place 0)
        targets = list(range(max(1, len(d) + e), len(d)))
    else:
        # target positions at the beginning of the deck (possible future actions)
        targets = list(range(1, min(e, len(d) - 1) + 1))
    # start resolving damages from the targets closest to the bottom of the deck
    targets.reverse()

    def one_arrow(deck, i):
        """The decks after one arrow on the card i of `deck` (p. 11). A target is a card of either side."""
        blocked = reaction_results(deck, i, 'shield')
        if deck.side(i) == 'monster':
            # the block of the target card is a must; a block with no actions changes nothing ([deck])
            return blocked or damage_card(deck, i)
        # a hero card: the block is a choice of the player, so the damage and the block are both results
        return damage_card(deck, i) + [d_new for d_new in blocked if d_new is not deck]

    # a card that is exhausted cannot be damaged; an enemy card with Invulnerability cannot be targeted (p. 16)
    targets = [i for i in targets if d.section(i).life != 'exhausted' and d.can_be_targeted(i)]

    ds_new = []
    for i in targets:
        ds_new.extend(one_arrow(d, i))
    if n == 2:
        # double arrow: the second arrow on a different card closer to the top than the first (p. 9)
        for i in targets:
            for d_first in one_arrow(d, i):
                for j in targets:
                    if j < i:
                        ds_new.extend(one_arrow(d_first, j))
    return get_unique_items(ds_new)


def teleport_deck(d, t):
    """
    Swap any of two cards (of corresponding sides, target).
    Collect every possible optional result (new deck).

    Game rules applicable:
        Teleport: Swap places of 2 cards (of corresponding sides)
        Feature: Webs
            Prevents an enemy card directly in front of this card from performing actions that change cards position:
            DELAY, QUICKEN, TELEPORT.

    :param d: the current deck
    :param t: the target of teleport: 'ally' (two allies), 'enemy' (two enemies), 'both' (one of each), p. 21
    :return: the new decks
    """
    ds_new = []

    # "any two different cards" of the deck: the active card (place 0) may be one of them (errata E4, answered by the
    # user on 2026-12-28). The turn still ends with "move the top card to the bottom": the card that is on top after
    # the swap does not act, it goes to the bottom (game.play, back_shift).
    for i in range(len(d)):
        for j in range(i+1, len(d)):
            # Invulnerability (p. 16): no enemy action may swap such a card
            if not (d.can_be_targeted(i) and d.can_be_targeted(j)):
                continue
            if ((t == 'both' and d.is_ally(i) != d.is_ally(j))
                    or (t == 'ally' and d.is_ally(i) and d.is_ally(j))
                    or (t == 'enemy' and not d.is_ally(i) and not d.is_ally(j))):
                d_new = make_next(d)
                cards = list(d_new.cards)
                cards[i], cards[j] = cards[j], cards[i]
                d_new.set_cards(cards)
                d_new.add_action([Event('swap', card=i, to=j)])
                ds_new.append(d_new)
    return ds_new


def _shift_event(event, i):
    """The event of a tail that starts at the place i, with the card places of the full deck (the places + i)."""
    return replace(event,
                   card=None if event.card is None else event.card + i,
                   to=None if event.to is None else event.to + i)


def flip_card(d, i=0):
    """
    flip() the i-th card in the deck, default is the top card (i=0)

    :param d: the current deck
    :param i: the i-th card in the deck (the card that acts)
    :return: the new deck
    """
    d_new = make_next(d)
    d_new.set_face(i, flip(d_new.cards[i][1]))
    d_new.add_action([Event('flip', card=i)])
    return d_new


def inspire_deck(d, t='enemy'):
    """
    Play the card i of the deck as if the cards above it did not exist.
    Collect every possible optional result (new deck).

    Game rules applicable:
        Inspire: Activate other closest ally card from the middle of the deck.
            Treat all the cards above it as if they didn't exist.
    The text says "other" card: the top card does not inspire itself, so i starts at 1 (E16).

    :param d: the current deck
    :param t: target
    :return: the new decks
    """
    ds_new = []
    is_monster_turn = d.side(0) == 'monster'
    for i in range(1, len(d)):
        if not d.can_be_targeted(i):
            continue   # Invulnerability (p. 16, 40): no enemy action may inspire such a card; an ally still can
        if (t == 'ally' and d.is_ally(i)) or \
                (t == 'enemy' and not d.is_ally(i)) or \
                t == 'any':
            ds_new.extend(_activate_tail(d, i))
            if is_monster_turn:
                return ds_new
    return ds_new


def _activate_tail(d, i, lent=None):
    """
    The decks after the card i of d has acted as if it were the top card of the deck (the cards above it do not exist,
    the ranges are counted from its place): the activation of an inspired or a hypnotized card. `lent` is the faction
    that the card has during the activation (Deck.lent); the decks that are returned do not keep it. Only the decks that
    differ from d are returned.
    """
    ds_new = []
    tail = _tail(d, i)
    tail.lent = lent
    for d_new_i in play_card(tail):
        d_new = make_next(d)
        d_new.set_cards([[card[0], card[1]] for card in d.cards[:i]] + d_new_i.cards)
        if d_new_i.dead:   # Death in a nested activation ends the game (p. 29)
            d_new.set_dead()
        d_new.assisted = d_new_i.assisted   # an animal card that assisted the inspired card stays used (R14)
        d_new.actions = [_shift_event(event, i) for event in d_new_i.actions]
        if deck_changed(d, d_new, 0):
            ds_new.append(d_new)
    return ds_new


def hypnosis_deck(d, actor=0):
    """
    The Pied Piper's Hypnosis (book p. 41, pied-piper-check.md R6-R8): the player chooses any exhausted enemy card of
    the deck; it activates its own row as if it were the top card (as Inspire does) and, for that activation only,
    treats the cards of the actor's set as allies and every other card as an enemy (Deck.lent). The conditional rows
    of the card are skipped (see _play_top_card). An invulnerable card cannot be targeted (p. 16).

    :param d: the current deck
    :param actor: the place of the card that acts (the Piper)
    :return: the new decks
    """
    ds_new = []
    faction = d.faction(actor)
    for i in range(actor + 1, len(d)):
        if d.same_faction(i, actor) or d.section(i).life != 'exhausted' or d.is_invulnerable(i):
            continue
        ds_new.extend(_activate_tail(d, i, lent=faction))
    return ds_new


def summon_deck(d, actor=0):
    """
    The Pied Piper's Summon the Rats (book p. 41, pied-piper-check.md R5): turn the Rats card to its healthy section B.
    Only the Rats card can be targeted. If the Rats are on B already nothing changes and no deck is offered.

    :param d: the current deck
    :param actor: the place of the card that acts (the Piper)
    :return: the new decks (at most one: there is one Rats card)
    """
    ds_new = []
    for i in range(actor + 1, len(d)):
        if is_rats(CARDS[d.cards[i][0]]) and d.cards[i][1] != 'B':
            d_new = make_next(d)
            d_new.set_face(i, 'B')
            d_new.add_action([Event('summon', card=i)])
            ds_new.append(d_new)
    return ds_new


def walk_chain(turns, last):
    """
    Walk back from the deck hash `last` to the start deck of the game: turns[result] = origin.
    A chain that runs in a circle (the game returned to a deck it had before) is cut at the first repeated deck.

    :param turns: dict, deck hash of a result -> deck hash of its origin
    :param last: the hash of the last deck
    :return: (list of hashes from the first deck to `last`, True if a circle has been cut)
    """
    chain, seen, d_hash = [], set(), last
    while d_hash:
        if d_hash in seen:
            return chain[::-1], True
        seen.add(d_hash)
        chain.append(d_hash)
        d_hash = turns.get(d_hash)
    return chain[::-1], False


MANDATORY_ACTIONS = ('rotate', 'flip')   # the red "!" icons of a hero row (book pp. 3, 14)


def play_hero_row(d, row, actor=0):
    """
    All the results of one row of a hero card.

    Game rules applicable (book p. 3):
        "Performing an action as the HERO is optional, unless an icon has an additional (!)".
        The rotate (and the flip, p. 14) is mandatory. For cards 1-9 the rotate is the only mandatory action.
    So every choice of the other actions (done or skipped, always from left to right) is a result,
    followed by the rotate if the row has one. The row with all actions skipped and no rotate is
    "do nothing": it is not returned here (play_card adds it).

    An action placeholder (`slot action`, the Beastmaster) is optional like any action: empty, or filled by an assist
    (slot_action_deck). Two decks with the same cards but other animal cards used (Deck.assisted) are both kept inside
    the row (get_unique_items): the next placeholder may have other offers.

    :param d: input deck
    :param row: the actions of the row
    :return: list of decks, without duplicates, in a fixed order (fewer actions done come first)
    """
    decks = [d]
    for action in row:
        decks_new = [d_new for deck_j in decks for d_new in play_action(deck_j, action, actor)]
        if action[0] in MANDATORY_ACTIONS:
            decks = decks_new                 # mandatory: every result is rotated (or flipped)
        else:
            decks = decks + decks_new         # optional: the action is skipped or done
        decks = get_unique_items(decks)
    return [deck_j for deck_j in decks if deck_j is not d]


# ---------------------------------------------------------------- the assists of the Beastmaster (pp. 31-33)

def _pay_assist(d, j, cost):
    """The deck after the animal card j of d paid the cost of its assist: 'free' a copy, 'rotate' A<->B, C<->D, 'flip'
    A<->C, B<->D (R10). The event is marked 'assist' (the menu shows 'assist ⟳ 2'). None if the cost cannot be paid."""
    if cost == 'free':
        return make_next(d)
    turn = {'rotate': rotate_card, 'flip': flip_card}.get(cost)
    if turn is None:
        return None
    d_new = turn(d, j)
    d_new.actions = [replace(event, reaction='assist') for event in d_new.actions]
    return d_new


def _can_pay_assist(d, j, cost):
    """True if the card j of d can pay the cost. On the printed cards every cost can be paid: every animal section can
    rotate and flip (any face has a rotated and a flipped face), and venom and webs stop no cost (R10). So the deck and
    the card are not needed today; they are the arguments a future cost that depends on them would need. The check
    stays generic for other data: an unknown cost cannot be paid."""
    return cost in ASSIST_COSTS


def assist_offers(d, actor, kind):
    """
    The assists that the card `actor` of d may use to fill a placeholder (book p. 32): for every other ally card j of d
    whose number is not in d.assisted (an animal card assists at most once per turn, p. 33, R13-R14), every
    `assist <kind>` of its active section whose cost can be paid: the action assists are rows, the reaction assist is
    the reaction `assist` of the section. Only the cards of d are looked at: the cards above an inspired card do not
    exist (p. 6); the cards above a reacting card do (user D3: in the p. 33 example 41 above 38 assists). The top card
    never assists (p. 32: "can never be activated when the animal card is on top of the deck"). The order is the order
    of the deck, then of the rows (the menu order).

    :param d: the current deck
    :param actor: the index of the Beastmaster card with the placeholder
    :param kind: 'action' or 'reaction'
    :return: list of (j, the assist Action)
    """
    name = 'assist ' + kind
    offers = []
    for j in range(1, len(d)):
        if j == actor or d.cards[j][0] in d.assisted or not d.same_faction(j, actor):
            continue
        section = d.section(j)
        if kind == 'reaction':
            candidates = section.reactions.get('assist', ())
        else:
            candidates = [row[0] for row in section.rows if row]
        offers.extend((j, a) for a in candidates if a.name == name and _can_pay_assist(d, j, a.amount))
    return offers


def slot_action_deck(d, a, actor=0):
    """
    An action placeholder of the Beastmaster card `actor` filled with an action assist (book pp. 31-32).

    Game rules applicable:
        "an action placeholder can be filled only with action assist" (p. 32). For each offer (assist_offers): the
        animal card pays the cost first (p. 32: "before the player activates the action ... they must first pay the
        cost"), its number goes to Deck.assisted; then the offered action is an action of the Beastmaster card
        (ranges from it, R15; in a reaction row the card is the top card, so the cards above it cannot be reached,
        user D3, _play_as_top) and, like every hero action, may be skipped after the cost was paid (E41); then the
        actions of the animal card itself after it (40 D row 1, 41 D row 3: a rotate of the animal card, a must, also
        when the filled action is skipped; user D1, E37).
    The empty placeholder is not a result here: play_hero_row keeps the deck before the placeholder (optional).

    :param d: the current deck
    :param a: the action 'slot action'
    :param actor: the index of the Beastmaster card
    :return: the new decks, [] if no animal card offers an action
    """
    results = []
    for j, offer in assist_offers(d, actor, 'action'):
        number = d.cards[j][0]
        paid = _pay_assist(d, j, offer.amount)
        paid.assisted = d.assisted + (number,)
        filled, *after = offer.then
        decks = _play_as_top(paid, actor, filled)
        if after or offer.amount != 'free':
            decks = [paid] + decks   # the cost (or the rotate after) changed the deck: skipping the action is a result
        for _rotate in after:   # validate_card allows only a rotate here: of the animal card, wherever it is now
            decks = [_mark_assist(rotate_card(deck_j, _place_of(deck_j, number))) for deck_j in decks]
        results.extend(decks)
    return get_unique_items(results)


def slot_reaction_results(d, i, kind):
    """
    The reaction placeholder of the Beastmaster card i (its reaction `slot`, pp. 32-33) filled with a reaction assist.

    Game rules applicable:
        "a reaction placeholder can be filled only with a reaction assist" (p. 32); p. 33: "[reaction placeholder] ->
        [action placeholder] [rotate] becomes [block] -> [action placeholder] [rotate]". For each offer of the reaction
        `kind` ('shield' = block, 'dodge'; assist_offers(d, i, 'reaction')): the animal card pays the cost first (p. 33
        step 3: "rotating the animal card 40"), its number goes to Deck.assisted, the card i reacts as with its own
        block or dodge (the caller decides when: a block in range of a hit protects any ally, a dodge only the target
        itself, R16), then the row after the arrow of the placeholder is played by the hero rules: an action
        placeholder may stay empty or be filled by another animal card (slot_action_deck, p. 33 steps 4-5), the rotate
        is a must (step 6). An animal card above the card i may assist (user D3); the filled action cannot reach above
        the card i. The rotations of the row are marked as the reaction ('block' or 'dodge'), the costs stay 'assist'.
    [] if the card has no placeholder or no animal card offers that kind.

    :param d: the current deck
    :param i: the index of the Beastmaster card that reacts
    :param kind: 'shield' or 'dodge' ('fire' and the others: [])
    :return: list of decks
    """
    row = d.section(i).reactions.get('slot')
    if row is None or kind not in ASSIST_REACTIONS:
        return []
    mandatory = any(action.name in MANDATORY_ACTIONS for action in row)
    results = []
    for j, offer in assist_offers(d, i, 'reaction'):
        if offer.target != kind:
            continue
        paid = _pay_assist(d, j, offer.amount)
        paid.assisted = d.assisted + (d.cards[j][0],)
        decks = play_hero_row(paid, row, actor=i)
        results.extend(_mark_reaction(decks if mandatory else [paid] + decks, REACTION_MARKS[kind]))
    return get_unique_items(results)


def _place_of(d, number):
    """The place of the card `number` in d."""
    return next(i for i, card in enumerate(d.cards) if card[0] == number)


def _mark_assist(d):
    d.actions = [replace(event, reaction='assist') for event in d.actions]
    return d


def swarm_group(d):
    """
    The places of the Spider Swarm cards that act before the top card (book p. 24): "If the top card of the deck is
    a MONSTER card AND a continuous group of one or more Spider Swarm cards is positioned directly behind it".
    A Spider Swarm card is a card whose active section has a swarm row. The group is the unbroken run of such cards
    from the place 1 down (the top card itself needs not be a spider).

    :param d: the current deck
    :return: the places in the group, the most distant one first; [] if there is no group
    """
    if d.side(0) != 'monster':
        return []
    group = []
    for i in range(1, len(d)):
        if not _swarm_action(d, i):
            break
        group.append(i)
    return group[::-1]


def _swarm_action(d, i):
    """The swarm action (the red spider icon with the actions after it) of the active section of the card i, or None."""
    for row in d.section(i).rows:
        for action in row:
            if action.name == 'swarm':
                return action
    return None


def _swarm_row_decks(d, i):
    """
    The decks after the card i of d plays its swarm row (book p. 24: "treat the card it is on as if it was now the
    top card of the deck", so the cards above it do not exist and a pull cannot bring a card above it).
    The actions after the arrow are played as in a monster row: one after the other on every deck made so far; an
    action without a result is skipped. A row that changes nothing gives no deck.
    """
    swarm = _swarm_action(d, i)
    tail = _tail(d, i)
    decks = [tail]
    for action in swarm.then:
        decks_new = [d_new for deck_j in decks for d_new in play_action(deck_j, action, 0)]
        if decks_new:
            decks = get_unique_items(decks_new)
    results = []
    for d_i in decks:
        d_new = make_next(d)
        d_new.set_cards([[card[0], card[1]] for card in d.cards[:i]] + d_i.cards)
        if d_i.dead:
            d_new.set_dead()
        d_new.actions = [_shift_event(event, i) for event in d_i.actions]
        if deck_changed(d, d_new, 0):
            results.append(d_new)
    return results


def play_swarm_rows(d, group):
    """
    Every deck after all the swarm rows of the group have been played, the most distant card first (p. 24). The cards
    of the group are found again by their number before each row (an earlier row may have moved them).
    The decks keep the actions of the rows in `actions`, and `prev` is d.
    """
    numbers = [d.cards[i][0] for i in group]
    bases = [d]
    for number in numbers:
        bases_new = []
        for base in bases:
            places = [i for i, card in enumerate(base.cards) if card[0] == number and i > 0]
            results = _swarm_row_decks(base, places[0]) if places else []
            if results:
                for result in results:
                    if base is not d:
                        result.actions = result.actions + base.actions   # newest first, like the rest of the log
                    result.prev = d
                bases_new.extend(results)
            else:
                bases_new.append(base)
        bases = get_unique_items(bases_new)
    return bases


def play_card(d):
    """
    Activate all icons/action on the top card of the deck.
    Manipulate all the possible cards and collect every possible optional result (new decks).
    A monster on top with Spider Swarm cards directly behind it first lets those cards play their swarm rows
    (swarm_group, play_swarm_rows), then plays its own row as usual (the swarm row of the top card is never played).

    :param d: input deck
    :return: list of decks
    """
    group = swarm_group(d)
    if not group:
        return _play_top_card(d)
    results = []
    for base in play_swarm_rows(d, group):
        for d_new in _play_top_card(base):
            if d_new.is_pass:
                continue
            d_new.actions = d_new.actions + base.actions if base is not d else d_new.actions
            d_new.prev = d
            results.append(d_new)
    results = _turn_unique(d)(results)
    results.sort(key=menu_key, reverse=True)
    d_none = make_next(d)
    d_none.add_action([Event('none')])
    return results + [d_none]


def _turn_unique(d):
    """The dedup of the results of the turn of d: by the cards only for the menu of a real turn (_unique_cards); in a
    nested activation (d is a tail, d.above is not empty) the decks with other animal cards used (Deck.assisted) are
    kept apart (get_unique_items), the activation that inspired it goes on after it."""
    return get_unique_items if d.above else _unique_cards


def _monster_row(d, row):
    """The decks after a monster plays all the actions of `row` on d (an action without a result is skipped), or the
    copy of d with the event 'stay' when no action had a result."""
    decks = [d]
    decks_new_j = []
    for action in row:
        if decks_new_j:
            # the monster shall make all the available actions
            decks = decks_new_j[:]
            # else decks have not changed by the previous action and are going to suffer the next action
        decks_new_j = [d
                       for deck_j in decks
                       for d in play_action(deck_j, action)]
        if decks_new_j:
            decks_new_j = get_unique_items(decks_new_j)
    # if no valid result has been generated, use the input as the outcome; its empty actions become [Event('stay')]
    if not decks_new_j:
        # the input itself is never changed: its copy (same cards, actions and prev) gets the action
        decks_new_j = [make_copy(d_j) if d_j is d else d_j for d_j in decks]
        [d_j.add_action([Event('stay')]) for d_j in decks_new_j if d_j.actions == []]
    return decks_new_j


def _play_top_card(d):
    """The turn of the top card of d without the swarm group (see play_card)."""
    unique = _turn_unique(d)
    decks_new_i = []
    decks_new_i_prev_unchanged_rows = []
    is_hero = d.side() == 'hero'

    # the swarm row of a card on top is never activated (p. 24); nor is an assist row of an animal card (p. 32, user D4)
    rows = [row for row in d.section().rows if not (row and row[0].name in ('swarm', 'assist action'))]
    if d.lent is not None:
        # a hypnotized card never plays a conditional row (the Pied Piper, p. 41)
        rows = [row for row in rows if not (row and row[0].name in CONDITIONS)]
    for i, row in enumerate(rows):
        if is_hero:
            # the hero may skip any action of the row, but not the rotate (book p. 3)
            decks_new_i.extend(play_hero_row(d, row))
            decks_new_i = unique(decks_new_i)
            continue
        # the monster chooses its row by the printed numbers: the modifiers of the Pied Piper come after (p. 42)
        with registry.modifiers_off():
            decks_new_j = _monster_row(d, row)
        # collect deck_changed bools
        decks_new_j_changed = [deck_changed(d_j, d) for d_j in decks_new_j]

        # if any deck changed
        if any(decks_new_j_changed):
            if _modifier_users(d):
                # this is the chosen row: play it again, now with the ways to use the modifiers
                decks_new_j = _monster_row(d, row)
                decks_new_j_changed = [deck_changed(d_j, d) for d_j in decks_new_j]
            if not all(decks_new_j_changed):
                decks_new_j = [deck_new_j for m, deck_new_j in enumerate(decks_new_j) if decks_new_j_changed[m]]
            decks_new_i.extend(decks_new_j)
            decks_new_i = unique(decks_new_i[:])
            if d.side() == 'monster':
                break
        # all the decks stale, no new deck show new configuration
        else:
            decks_new_i_prev_unchanged_rows.extend(decks_new_j)
        # if the last row has been reached
        if not decks_new_i and i == len(rows) - 1:
            if decks_new_i_prev_unchanged_rows:
                decks_new_i = unique(decks_new_i_prev_unchanged_rows[:])
            else:
                # when no row generated a valid results, turn back to the original deck, the input
                # todo: check on the algo
                decks_new_i = [make_copy(d)]

    # a monster whose card has no row but the swarm row (27 B) stays as it is
    if not is_hero and not decks_new_i:
        d_same = make_copy(d)
        d_same.add_action([Event('stay')])
        decks_new_i = [d_same]

    # the hero can do nothing in any row: the input is the outcome, as for the monster above
    if is_hero and not decks_new_i:
        d_same = make_copy(d)
        if d_same.actions == []:
            d_same.add_action([Event('stay')])
        decks_new_i = [d_same]

    # sort results by their decreasing her status, and increasing monster status
    decks_new_i.sort(key=menu_key, reverse=True)

    # the hero has an option not to apply any action and do nothing
    # if cards[deck.cards[0][0]]['header']['type'] == 'hero':
    d_new = make_next(d)
    d_new.add_action([Event('none')])
    decks_new_i.append(d_new)

    decks_new_i = unique(decks_new_i[:])

    # squash the actions into a single turn
    for deck_new_i in decks_new_i:
        game = deck_new_i.game()
        if len(game) > 0:
            try:
                deck_new_i.add_action([actions for pointer in game[:game.index(d)] for actions in pointer.actions])
                deck_new_i.prev = d
            except ValueError:
                pass

    return decks_new_i


def menu_key(d_i):
    """
    The sort key of the outcomes of a turn: hero status, minus the monster status, and the hash as the last
    tie-break. play_card() and game.order_menu() both order the menu by it.
    """
    status = get_status(d_i)
    return status.get('hero'), -status.get('monster'), d_i.hash_str


def exhausted_allies(d, actor=0):
    """
    The number of OTHER exhausted ally cards of the card `actor` in the whole deck (book p. 16): every card of d but the
    actor, and the cards above an inspired card (d.above, see _tail), which still count (p. 5, p. 15 step 3).
    """
    faction = d.faction(actor)
    below = sum(1 for i in range(len(d))
                if i != actor and d.faction(i) == faction and d.section(i).life == 'exhausted')
    above = sum(1 for number, face in d.above
                if faction_of(number, face) == faction and CARDS[number].sections[face].life == 'exhausted')
    return below + above


def rage_total(d, actor=0):
    """
    The number of Rage counters on the OTHER ally cards of the card `actor` (book p. 29): the dots in the health icon of
    the active section of every demon card of the deck but the actor ("even if there were any rage counters on the top
    card, they would not be counted", p. 30), and of the cards above an inspired card (d.above, errata E27), whatever
    the life of the section.
    """
    faction = d.faction(actor)
    below = sum(d.section(i).props.get('rage', 0) for i in range(len(d)) if i != actor and d.faction(i) == faction)
    above = sum(CARDS[number].sections[face].props.get('rage', 0) for number, face in d.above
                if faction_of(number, face) == faction)
    return below + above


def _play_after_condition(d, a, actor):
    """The actions after the arrow of a condition, played as in a monster row: one after the other on every deck made so
    far; an action without a result is skipped. The decks that changed, [] if nothing changed."""
    decks = [d]
    for action in a.then:
        decks_new = [d_new for deck_j in decks for d_new in play_action(deck_j, action, actor)]
        if decks_new:
            decks = get_unique_items(decks_new)
    return [d_j for d_j in decks if d_j is not d]


def rage_condition_deck(d, a, actor=0):
    """
    The condition Rage (red bubble with the blue diamond and "X+", the blood demon).

    Game rules applicable:
        "The condition is met only if X or more Rage counters are present on other ally cards in the deck" (p. 29).
        Met: the actions after it are played. Not met: no result, so the monster goes on with the next row (p. 30
        example, p. 3). The actions are played as in a monster row (see _play_after_condition); a row whose actions
        change nothing gives no result either.

    :param d: the current deck
    :param a: the action 'rage' (amount = X, then = the actions after it)
    :param actor: the index of the card that acts
    :return: the new decks, [] if the condition is not met
    """
    if rage_total(d, actor) < a.amount:
        return []
    return _play_after_condition(d, a, actor)


def partner_suit(d, actor=0):
    """The suit (`symbol`) of the next closest Circus Troupe card behind the card `actor` of d (Stunt with a Partner,
    p. 43, circus-troupe-check.md R2): the first card below it that shows a symbol, whatever its section and life. A
    hero, the Rats or a monster of another set has no symbol and is skipped. None if there is no such card."""
    for i in range(actor + 1, len(d)):
        suit = d.section(i).props.get('symbol')
        if suit is not None:
            return suit
    return None


def symbol_condition_deck(d, a, actor=0):
    """
    The condition Stunt with a Partner (red circle with a suit, the Circus Troupe).

    Game rules applicable:
        "Whenever a Circus Troupe card is activated, activate the conditional row whose symbol matches the symbol of
        next closest Circus Troupe card. ... If there's no Circus Troupe card in front of the currently active one, no
        row is activated" (p. 43). A card has a row for each of the other three suits, so at most one row matches; a
        row of another suit is not met and gives no result.
        Met: the actions after it are played as in a monster row (see _play_after_condition).

    :param d: the current deck
    :param a: the action 'symbol' (amount = the suit, then = the actions after it)
    :param actor: the index of the card that acts
    :return: the new decks, [] if the condition is not met
    """
    if partner_suit(d, actor) != a.amount:
        return []
    return _play_after_condition(d, a, actor)


def exhausted_condition_deck(d, a, actor=0):
    """
    The condition Exhaustion (red icon with the tombstone and "X+", card 18).

    Game rules applicable:
        "Activate, if enough exhausted cards. ... The condition is met only if X or more OTHER [exhausted] ally cards
        are present in the deck" (p. 16). Met: the actions after it are played (resurrect x3, rotate or flip). Not met:
        no result, so the monster goes on with the next row (p. 10, play_card).
    The actions after the condition are played as in a monster row: one after the other on every deck made so far;
    an action without a result (a resurrect with no exhausted ally below the card, p. 15 step 5) is skipped.

    :param d: the current deck
    :param a: the action 'exhausted' (amount = X, then = the actions after it)
    :param actor: the index of the card that acts
    :return: the new decks, [] if the condition is not met
    """
    if exhausted_allies(d, actor) < a.amount:
        return []
    return _play_after_condition(d, a, actor)


def fire_sources(d, actor=0, reaction='fire'):
    """
    The places of the cards that can pay a cost of the card `actor` (book p. 17): the OTHER ally cards of the deck whose
    active section shows the reaction `reaction`: `fire` for the cost of the Pyromancer, `dodge` for the cost of the
    Assassin (p. 37, assassin-check.md R1). The acting card never pays its own cost (p. 18 step 2).
    The cards above an inspired card do not exist (p. 7), so only the cards of the deck d are looked at.
    """
    return [i for i in range(len(d))
            if i != actor and d.same_faction(i, actor) and reaction in d.section(i).reactions]


def pay_fire_deck(d, a, actor=0):
    """
    The condition "pay the cost" (red fire icon with a number X, the pyromancer, p. 17).

    Game rules applicable:
        "To pay the cost, you must find exactly X other cards with [fire] in their active section and rotate them."
        "After you pay the cost, you may activate the icons following the [arrow]." So: one result for every choice
        of exactly X sources (fire_sources); each source turns by its own `fire` reaction (the rotate after its
        arrow, marked with the reaction 'fire'); then the actions after the arrow are played by the hero rules
        (optional, but the rotate and the flip are mandatory, play_hero_row). Paying and doing none of the optional
        actions is a result too: the paid cards stay rotated even if the next action finds no target.
        Fewer sources than X: no result (the row cannot be played; the hero takes another row, p. 18 step 4).
    While the actions after the arrow are played, `Deck.paid` holds the numbers of the cards that paid
    (fireball and ablaze choose among them); the result decks have it cleared (the row has ended).

    :param d: the current deck
    :param a: the action 'pay fire' (amount = X, then = the actions after the arrow)
    :param actor: the index of the card that acts (a hero: the top card)
    :return: the new decks
    """
    return _pay_deck(d, a, actor, 'fire')


def pay_dodge_deck(d, a, actor=0):
    """
    The cost of the Assassin (red icon with a swirl and a number X, p. 37): "This resource system works exactly the
    same way, but instead of paying with [fire] reactions, player must pay with [dodge] instead." So the same as
    pay_fire_deck, but the sources are the other cards that show `dodge`, each rotated by its own dodge row. The
    dodge reaction can still be used in the regular way (p. 37), that is a different path (hit_deck, move_deck...).
    """
    return _pay_deck(d, a, actor, 'dodge')


def _pay_deck(d, a, actor, reaction):
    """The cost `a` (amount X, then = the actions after the arrow) paid with the cards that show `reaction`."""
    sources = fire_sources(d, actor, reaction)
    if len(sources) < a.amount:
        return []
    mandatory = any(action[0] in MANDATORY_ACTIONS for action in a.then)
    results = []
    for combo in itertools.combinations(sources, a.amount):
        decks = [d]
        for i in combo:
            decks = [d_new for deck_j in decks
                     for d_new in reaction_results(deck_j, i, reaction)]
        for d_paid in decks:
            d_paid.paid = tuple(d_paid.cards[i][0] for i in combo)
            outs = play_hero_row(d_paid, a.then, actor)
            results.extend(outs if mandatory else [d_paid] + outs)
    for d_new in results:
        d_new.paid = ()
    return get_unique_items(results)


def _area_damage(d, k):
    """
    The decks after the card k of d suffers the damage of a fireball or an ablaze (book pp. 19-21): the block of that
    card negates it (a monster card must use it, a hero card may; the other cards are not protected, E23).
    The top card, an exhausted card (p. 4) and a card with Invulnerability ("not even by area effects like Ablaze",
    p. 16, ally or not) are not damaged: [d].
    """
    if k < 1 or d.section(k).life == 'exhausted' or d.is_invulnerable(k):
        return [d]
    return _damage_with_block(d, k)


def _area_damage_in_order(d, places):
    """
    The decks after the cards at `places` suffer the area damage one after the other, "starting from the ones
    closest to the bottom of the deck" (book p. 6). Decks of d itself (nothing changed) are included.
    """
    decks = [d]
    for k in sorted(set(places), reverse=True):
        decks = get_unique_items([d_new for deck_j in decks for d_new in _area_damage(deck_j, k)])
    return decks


def _paid_places(d, actor):
    """The places in the deck of the cards that paid the cost of this row (Deck.paid holds their numbers)."""
    place = {card[0]: i for i, card in enumerate(d.cards)}
    return sorted(place[n] for n in d.paid if n in place and place[n] != actor)


def fireball_deck(d, a, actor=0):
    """
    Fireball (the pyromancer, p. 19).

    Game rules applicable:
        "Choose exactly one card with [fire] that was used to pay [the] cost and damage both cards adjacent to it.
        This effect doesn't damage the top card of the deck." Own cards are damaged too (p. 19 example).
        "Two fireballs can be grouped together ... choose two different cards that were used to pay the cost", and
        the second target is closer to the top than the first (Double actions p. 9, errata E24): after a fireball the
        paid cards that count for the next one are the ones above the card that was used.
        A targeted card with an active block: see _area_damage.
    One result for every paid card (and every choice of block or section); the cards at the places p+1 and p-1 are
    damaged, the closest to the bottom first. A paid card with nothing to damage gives no result.

    :param d: the current deck (d.paid: the numbers of the cards that paid)
    :param a: the action fireball
    :param actor: the index of the card that acts
    :return: the new decks
    """
    results = []
    place = {card[0]: i for i, card in enumerate(d.cards)}
    for p in _paid_places(d, actor):
        above = tuple(n for n in d.paid if n in place and place[n] < p)
        for d_new in _area_damage_in_order(d, [k for k in (p - 1, p + 1) if actor < k < len(d)]):
            if d_new is not d:
                d_new.paid = above
                results.append(d_new)
    return get_unique_items(results)


def backstab_deck(d, a, actor=0):
    """
    Backstab (the Assassin, p. 38; assassin-check.md R3, R5, R6).

    Game rules applicable:
        "Choose exactly one card with [dodge] that was used to pay [the] cost and damage the card that is in front of it
        (closer to the top of the deck). Remember this effect cannot damage active cards (usually the top card of the
        deck)." "This action ignores enemy [block] reaction. You deal damage without triggering it." A card is a valid
        choice when it paid the cost of this row, whatever it shows now (E44). The card in front may be an ally (white
        icon). An exhausted or invulnerable card in front cannot be damaged (pp. 6, 16).
        "Two backstabs can be grouped together ... choose two different cards that were used to pay the cost" and the
        second target is closer to the top than the first (Double actions p. 9, errata E24): after a backstab the paid
        cards that count for the next one are the ones above the card that was used.
    One result for every paid card (and every section the damaged card may rotate to); the damage is damage_card, so
    only the block is bypassed: the on-damage reaction of the damaged card still runs (R5).

    :param d: the current deck (d.paid: the numbers of the cards that paid)
    :param a: the action backstab
    :param actor: the index of the card that acts
    :return: the new decks
    """
    results = []
    place = {card[0]: i for i, card in enumerate(d.cards)}
    for p in _paid_places(d, actor):
        k = p - 1
        if k <= actor or d.section(k).life == 'exhausted' or d.is_invulnerable(k):
            continue
        above = tuple(n for n in d.paid if n in place and place[n] < p)
        for d_new in damage_card(d, k):
            if d_new is not d:
                d_new.paid = above
                results.append(d_new)
    return get_unique_items(results)


def poison_deck(d, a, actor=0):
    """
    Poison (the Assassin, p. 38; assassin-check.md R5, R7).

    Game rules applicable:
        "Damage any wounded card in the deck. This action ignores enemy [block] reaction. You deal damage without
        triggering it." White icon: a card of either side. No range. Never the active card (E47), never an invulnerable
        card (p. 16). The damage is damage_card: the on-damage reaction of the card still runs (R5).
    One result for every wounded card (and every section it may rotate to).

    :param d: the current deck
    :param a: the action poison
    :param actor: the index of the card that acts
    :return: the new decks
    """
    results = []
    for k in range(actor + 1, len(d)):
        if d.section(k).life == 'wounded' and not d.is_invulnerable(k):
            results.extend(d_new for d_new in damage_card(d, k) if d_new is not d)
    return get_unique_items(results)


def ablaze_deck(d, a, actor=0):
    """
    Ablaze (the pyromancer, p. 20).

    Game rules applicable:
        "Choose any two (different) cards with [fire] that were used to pay [the] cost and damage every card in
        between them." Also own cards (p. 20 example). The damage is resolved from the cards closest to the bottom
        (p. 6). A card with an active block, Invulnerability, an exhausted card: see _area_damage.
    One result for every pair of paid cards (the order of the two does not matter); a pair with nothing damaged
    between them gives no result.

    :param d: the current deck (d.paid: the numbers of the cards that paid)
    :param a: the action ablaze
    :param actor: the index of the card that acts
    :return: the new decks
    """
    results = []
    for p, q in itertools.combinations(_paid_places(d, actor), 2):
        results.extend(d_new for d_new in _area_damage_in_order(d, range(p + 1, q)) if d_new is not d)
    return get_unique_items(results)


def death_deck(d, a=None, actor=0):
    """
    The action Death (the blood demon, book p. 29).

    Game rules applicable:
        "When this action is activated, the player immediately loses the game. ... This action cannot be negated by any
        Reaction." (help card: "Don't continue with the other steps of the round.")
    The result is the same deck, dead: get_status gives the hero no life, so game.outcome_of says 'loss' at once, also
    when the action was played in a nested activation (inspire, swarm) and whatever blocks or dodges are in range.

    :param d: the current deck
    :param a: the action (not needed: Death has no amount or target to choose)
    :param actor: the index of the card that acts
    :return: one deck, dead
    """
    d_new = make_next(d)
    d_new.set_dead()
    d_new.add_action([Event('death')])
    return [d_new]


def void_deck(d, a=None, actor=0):
    """
    The action Void (the blood demon, book p. 29).

    Game rules applicable:
        "Choose the closest non-[exhausted] enemy card in the deck and exhaust it. This action cannot be negated by any
        Reaction." So the first enemy card below the acting card that is not exhausted, is turned to its exhausted
        section; no block and no dodge is asked. A card with Invulnerability cannot be targeted by an enemy action
        (p. 16): it is skipped. The cards above an inspired card do not exist (p. 7). A card with two exhausted sections
        (the pyromancer) gives one result for each (errata E26: the player chooses, as for damage).

    :param d: the current deck
    :param a: the action (not needed: no range, the target is always the closest enemy)
    :param actor: the index of the card that acts
    :return: the new decks, [] if there is no target
    """
    for i in range(actor + 1, len(d)):
        if d.same_faction(i, actor) or d.section(i).life == 'exhausted' or d.is_invulnerable(i):
            continue
        results = []
        for f in sections:
            if CARDS[d.cards[i][0]].sections[f].life == 'exhausted':
                d_new = make_next(d)
                d_new.set_face(i, f)
                d_new.add_action([Event('void', card=i)])
                results.append(d_new)
        return results
    return []


def _claws_damage(d, k):
    """
    The decks after the card k suffers the damage of one claws action (book p. 27, example p. 28): its block (and only
    the block of that card) is used; on a MONSTER card it is a must, on a HERO card the player may. An exhausted card
    cannot be damaged, but its block is still used (it rotates the card, p. 28 step 6). Decks of d itself (nothing
    changed) are included for a hero card that does not block or an exhausted card without a block.
    """
    blocked = reaction_results(d, k, 'shield')
    if blocked and d.side(k) == 'monster':
        return blocked   # the block is a must: no damage, no reaction
    damaged = damage_card(d, k) or [d]   # [] only for an exhausted card: it stays as it is
    return damaged + blocked


def claws_deck(d, r, t, actor=0):
    """
    Claws (the werewolf p. 27, the blood demon p. 28).

    Game rules applicable:
        "Damage all enemy cards in range X. Remember, when damaging multiple cards, resolve the damage starting with the
        most distant one." The range is counted from the card that acts (the top card, or an inspired card: the cards
        above it do not exist). Enemy = not of the faction of the acting card, so the moon sections of the werewolf and
        another monster set are enemies of a sun card and the other way round (p. 26). A card with Invulnerability
        cannot be targeted by an enemy (p. 16).
        A targeted card with a block: see _claws_damage. All the targets are attacked at the same time: the block of one
        card does not help the others (p. 28 step 3).
    One result for every choice of block and of wounded section (E3); decks without a change are not results.

    Claws I and II (the Sentient Verdancy, book p. 34, E29): instead of a range the amount is 'odd' or 'even', the
    action damages the enemy cards at odd (I) or even (II) places, "counted relatively to the position of the card
    performing the Claws action and not from the top of the deck". The place 1 is the card right behind the acting
    card (help card: "Start counting from the card following the card with claws"), the whole deck below is counted,
    the cards above the acting card never are. All the rest is as above.

    :param d: the current deck
    :param r: the range, an int or 'inf' (the whole deck behind the acting card); 'odd' or 'even' (Claws I, II)
    :param t: the target colour; only 'enemy' exists on the cards
    :param actor: the index of the card that acts
    :return: the new decks
    """
    if r in ('odd', 'even'):
        first = actor + 1 if r == 'odd' else actor + 2   # the place 1 is actor + 1, the place 2 is actor + 2
        places = range(first, len(d), 2)
    else:
        places = range(actor + 1, (len(d) if r == 'inf' else min(actor + r + 1, len(d))))
    targets = [k for k in places if not d.same_faction(k, actor) and not d.is_invulnerable(k)]
    decks = [d]
    for k in reversed(targets):   # the most distant one first
        decks = get_unique_items([d_new for deck_j in decks for d_new in _claws_damage(deck_j, k)])
    return [d_new for d_new in decks if d_new is not d]



# ---------------------------------------------------------------- the action table
# One small named function per action name: the deck, the action and the card that acts (registry.py).
# An action without a handler is refused with NotImplementedError (registry.play_action). Every action of cards 1-45
# has one.

@handler('hit')
def _play_hit(d, a, actor):
    return hit_deck(d, r=a.amount, t=a.target)  # range, target


@handler('push')
def _play_push(d, a, actor):
    return move_deck(d, r=_range_of(a.amount, d), t=a.target)  # range, target


@handler('pull')
def _play_pull(d, a, actor):
    return move_deck(d, r=-_range_of(a.amount, d), t=a.target)  # range, target


@handler('delay')
def _play_delay(d, a, actor):
    return adjust_deck(d, p=a.amount, t=a.target)  # by positions, target


@handler('quicken')
def _play_quicken(d, a, actor):
    return adjust_deck(d, p=-a.amount, t=a.target)  # by positions, target


@handler('rotate')
def _play_rotate(d, a, actor):
    return [rotate_card(d, i=actor)]


@handler('flip')
def _play_flip(d, a, actor):
    return [flip_card(d, i=actor)]


@handler('heal')
def _play_heal(d, a, actor):
    return revive_deck(d, a.name, t=a.target)


@handler('resurrect')
def _play_resurrect(d, a, actor):
    return revive_deck(d, a.name, t=a.target)  # white (any): any exhausted card; teal (ally): the closest ally


@handler('arrow')
def _play_arrow(d, a, actor):
    return arrow_deck(d, n=a.amount)  # number of targets


@handler('maneuver')
def _play_maneuver(d, a, actor):
    return maneuver_deck(d)


@handler('inspire')
def _play_inspire(d, a, actor):
    return inspire_deck(d, t=a.target)


@handler('summon')
def _play_summon(d, a, actor):
    return summon_deck(d, actor)  # the Rats card turns to its healthy section (p. 41)


@handler('hypnosis')
def _play_hypnosis(d, a, actor):
    return hypnosis_deck(d, actor)  # an exhausted enemy acts for the Piper (p. 41)


@handler('teleport')
def _play_teleport(d, a, actor):
    return teleport_deck(d, t=a.target)


@handler('exhausted')
def _play_exhausted(d, a, actor):
    return exhausted_condition_deck(d, a, actor)  # the condition Exhaustion: X or more other exhausted allies


@handler('pay fire')
def _play_pay_fire(d, a, actor):
    return pay_fire_deck(d, a, actor)  # the condition "pay the cost": X other cards with fire rotate (p. 17)


@handler('backstab')
def _play_backstab(d, a, actor):
    return backstab_deck(d, a, actor)  # the card in front of a card that paid, no block (p. 38)


@handler('poison')
def _play_poison(d, a, actor):
    return poison_deck(d, a, actor)  # any wounded card in the deck, no block (p. 38)


@handler('pay dodge')
def _play_pay_dodge(d, a, actor):
    return pay_dodge_deck(d, a, actor)  # the cost of the Assassin: X other cards with dodge rotate (p. 37)


@handler('fireball')
def _play_fireball(d, a, actor):
    return fireball_deck(d, a, actor)  # damage both cards next to a card that paid the cost (p. 19)


@handler('ablaze')
def _play_ablaze(d, a, actor):
    return ablaze_deck(d, a, actor)  # damage every card between two cards that paid the cost (p. 20)


@handler('swarm')
def _play_swarm(d, a, actor):
    return []  # the swarm row is played by play_swarm_rows; as the row of an actual top card it is never activated


@handler('slot action')
def _play_slot_action(d, a, actor):
    return slot_action_deck(d, a, actor)  # an action placeholder filled by an animal card (the Beastmaster, p. 32)


@handler('assist action')
def _play_assist_action(d, a, actor):
    return []  # an offer, played only through a placeholder (slot_action_deck); never as the row of a top card (D4)


@handler('assist reaction')
def _play_assist_reaction(d, a, actor):
    return []  # an offer of an animal card, used only through a reaction placeholder (slot_reaction_results)


@handler('symbol')
def _play_symbol(d, a, actor):
    return symbol_condition_deck(d, a, actor)  # the condition Stunt with a Partner: the suit of the next card (p. 43)


@handler('rage')
def _play_rage(d, a, actor):
    return rage_condition_deck(d, a, actor)  # the condition Rage: X or more rage counters on the other allies (p. 29)


@handler('death')
def _play_death(d, a, actor):
    return death_deck(d, a, actor)  # the player loses at once, no reaction can stop it (p. 29)


@handler('void')
def _play_void(d, a, actor):
    return void_deck(d, a, actor)  # exhaust the closest non-exhausted enemy, no reaction can stop it (p. 29)


@handler('claws')
def _play_claws(d, a, actor):
    # damage all enemies in range (Claws I and II: only those at odd or even places), the most distant first (p. 27)
    return claws_deck(d, r=a.amount, t=a.target, actor=actor)
