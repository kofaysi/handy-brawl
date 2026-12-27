"""
Functions to manipulate the virtual deck of cards according to the Handy Brawl game rules.

The deck is represented as a list with lists (cards) from top (start=0) to bottom (end=len(deck)-1). 

This module turns a deck (a deck.Deck) into every deck that can follow it: play_card() plays the top card,
and play_action() runs one action of a card row. The actions (hit, push, delay, heal...) are the *_deck
functions of this file; the section "the action table" at the end connects an action name to its function
(the registry is in registry.py).
The cards themselves (their sides, lives, rows and reactions) are data in cards.py.

Variables:

- game_turns : dict
    Dictionary to store the hashes of the game turns, game_turns[result] = origin.
    There can be multiple origins, but only one result is counted, when executing or comparing multiple games.
    The deck hash with no existing key with the same name, is the starting/first deck.

The engine has no terminal display code and needs no colorama; colours and symbols live in display.py.
"""

from cards import CARDS
from registry import handler, play_action
import deck

game_turns = dict()


sections = ['A', 'B', 'C', 'D']


def _front_card_blocks(d, feature):
    """
    True if the card behind the top card has the feature (webs, venom) that stops the top hero card.
    rules pending: never fired before this refactor either. The old code compared the set of features with a
    string, which is always False. The characters plan decides the rule (then: `feature in features`).
    """
    if len(d) < 2:  # a one card deck (the tail of an inspire) has no card behind the top card
        return False
    return d.section(1).features == feature


def _trap_triggers(d, j):
    """
    True if the card j has the feature that hurts an enemy card moving over it.
    rules pending: never fired before this refactor either (the old code looked for 'traps', the feature is 'trap').
    """
    return 'traps' in d.section(j).features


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
    :return: bool True if decks are differing
    """
    return d1.cards[i:] != d2.cards[i:]


def adjust_deck(d, p, t):
    """
    move_card() any possible card by p (int) positions within the deck

    Game rules applicable:
    hero:
        Quicken: Move any card up to X spaces towards top of the deck.
        Delay: Move any card up to X spaces towards the bottom of the deck.
        Feature: Trap Master
            If an enemy card moves over a card with this feature, deal damage to it.
        Feature: Venom
            Prevents an enemy card directly in front of this card from performing actions that change cards position:
            DELAY, QUICKEN, TELEPORT.

    :param d: the current deck
    :param p: number of positions to take the action by: p > 0: delay (towards the bottom),
              p < 0: quicken (towards the front); the action table passes the amount for delay
              and minus the amount for quicken
    :param t: target side
    :return: new decks
    """
    is_venom = _front_card_blocks(d, 'venom')
    first_card_type = d.side(0)

    # the next card displays feature 'venom' and prevents from activating the top hero card
    if first_card_type == 'hero' and is_venom:
        return []

    ds_new = []
    if p < 0:
        adjust_range = range(p, 0)  # negative index changes: quicken (towards the front)
    else:
        adjust_range = range(1, p+1)  # positive index changes: delay (towards the bottom)

    for i in range(1, len(d.cards)):
        d_adjusted = make_next(d)
        i_adjusted = i
        for j_step in adjust_range:
            j = i + j_step
            if i != j and 0 < j < len(d.cards):
                if ((t == 'ally' or t == 'any')
                    and d.is_ally(i_adjusted)) \
                        or ((t == 'enemy' or t == 'any')
                            and not d.is_ally(i_adjusted)
                            and 'heavy' not in d.section(i_adjusted).features):
                    d_new = move_card(d_adjusted, i_adjusted, j)
                    trap_exists = _trap_triggers(d, j)
                    if not d.is_ally(j) and trap_exists:
                        d_new = hit_card(d_new, j)
                        i_adjusted = j
                        d_adjusted = make_next(d_new)
                    # A card may pass a heavy card (book p. 7 and 8 examples): no stop at a heavy card.
                    ds_new.append(d_new)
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
    return d_new


def _tail(d, i):
    """A new deck of copies of the cards from the i-th card down. The deck d does not change."""
    return deck.Deck([[card[0], card[1]] for card in d.cards[i:]])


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
                            # Heavy card cannot be moved by any enemy action.
                            and 'heavy' not in d.section(i).features
                    ) and
                    # for monster: do not pull exhausted enemies
                    not (d.side(0) == 'monster'
                         and r < 0
                         and d.section(i).life == 'exhausted')
        ):
            end_position = 1 if r < 0 else len(d) - 1
            ds_new.append(move_card(d, i, end_position))
            reactions = d.section(i).reactions.get('dodge')
            if reactions:
                ds_new.extend(play_reaction(d, reactions, actor=i, kind='dodge'))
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
        d_new.cards[i:j + 1] = back_shift(d_new.cards[i:j + 1])
        d_new.add_action([str(j) + "<-" + str(i) + '   '])
    else:
        d_new.cards[j:i + 1] = back_shift(d.cards[j:i + 1], len(d_new.cards[j:i + 1]) - 1)
        d_new.add_action(['   ' + str(i) + "->" + str(j)])
    return d_new


class ReactionText(str):
    """
    The text of an action that is the reaction of a card (a block or a dodge), e.g. ' ⟳ 2'.
    It is a plain str for everything else (==, json, str()), but the menu can tell it from a rotation that an
    action made (the huntress maneuver has the same text) by `kind`: 'block' or 'dodge'.
    """

    def __new__(cls, text, kind):
        obj = super().__new__(cls, text)
        obj.kind = kind
        return obj

    def __getnewargs__(self):
        # copy, deepcopy and pickle call __new__(cls, text, kind) again
        return str(self), self.kind


def _mark_reaction(decks, kind):
    """
    Mark the rotation texts in the actions of the decks made by a reaction (block or dodge) of a card.
    The decks come from a fresh play_action() (make_next() starts with `actions = []`), so their actions are only
    the ones of the reaction: a rotation that an earlier action made (the huntress maneuver) is never in the list.
    Keep it so when a reaction can start a chain of actions: then mark only the reaction's own rotation.
    """
    for d in decks:
        d.actions = [ReactionText(a, kind) if isinstance(a, str) and a.startswith(' ⟳ ') else a for a in d.actions]
    return decks


def play_reaction(d, actions, actor, kind):
    """
    The actions after the arrow of a block or a dodge of the card `actor`, one after the other: each action is
    played on every deck made so far. The rotations of the reaction are marked with `kind` ('block' or 'dodge',
    see ReactionText); with kind=None nothing is marked (the arrow of the huntress was never marked).

    :param d: the current deck
    :param actions: the actions after the arrow (cardmodel.Action)
    :param actor: the index of the card that reacts
    :param kind: 'block', 'dodge' or None
    :return: list of decks
    """
    decks = [d]
    for action in actions:
        decks = [d_new for deck_j in decks for d_new in play_action(deck_j, action, actor)]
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
    d_new.cards[i][1] = rotate(d_new.cards[i][1])
    d_new.add_action([' ⟳ ' + str(i)])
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
        Feature: Webs
            Prevents an enemy card directly in front of this card from performing actions
            that change cards rotation: HIT, ARROW, MANEUVER, HEAL, RESURRECT, FIREBALL, ABLAZE.

    :param d: the current deck
    :param r: the hit range, int or 'inf'
    :param t: the target colour of the hit icon: 'any', 'enemy' or 'ally'
    :return: the new decks
    """
    is_webs = _front_card_blocks(d, 'webs')
    first_card_type = d.side(0)

    # the next card displays feature 'venom' and prevents from activating the top hero card
    if first_card_type == 'hero' and is_webs:
        return []

    def block_results(i):
        # the block card i does the actions after the arrow (a block with no arrow gives no new deck)
        reactions = d.section(i).reactions.get('shield')
        if not reactions:
            return []
        return play_reaction(d, reactions, actor=i, kind='block')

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

    # the cards that the hit may target: not exhausted, of the colour t
    targets = [i for i in hit_list
               if d.section(i).life != 'exhausted'
               and (t == 'any'
                    or (t == 'enemy' and d.side(i) != first_card_type)
                    or (t == 'ally' and d.side(i) == first_card_type))]
    if first_card_type == 'monster':
        targets = targets[:1]  # the monster hits only the closest target
    hero_targets = [i for i in targets if d.side(i) == 'hero']
    monster_targets = [i for i in targets if d.side(i) == 'monster']

    # Block of a hero card: it answers a hit on a hero card. The hero MAY use any one block in range.
    if hero_targets:
        for i in hit_list:
            if d.side(i) == 'hero' and 'shield' in d.section(i).reactions:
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

    dodge_found = False
    found_hero = False
    for i in hit_list:
        # Reaction: Dodge: Don't target
        dodge_found = 'dodge' in d.section(i).reactions
        if not found_hero and not d.is_ally(i) \
                and dodge_found:
            reactions = d.section(i).reactions.get('dodge')
            if d.side(0) == 'monster':
                found_hero = True
            if reactions:
                ds_new.extend(play_reaction(d, reactions, actor=i, kind='dodge'))

    # Damage the targets. A hero card may take the damage instead of using a block (the block is optional).
    # A monster card is not damaged when a monster block was used (the block is a must).
    # Dodge (huntress, not cards 1-9) is kept as before: on a hero's turn it stops all hits.
    if first_card_type == 'monster' or not dodge_found:
        for i in targets:
            if d.side(i) == 'monster' and monster_blocked:
                continue
            d_new = hit_card(d, i)
            if d_new != d:
                ds_new.append(d_new)
    return get_unique_items(ds_new)


def hit_card(d, i):
    """
    Changes the life status of the i-th card in the deck to 'wounded' if it is 'healthy'
    and 'exhausted' if it is 'wounded'

    Game rules applicable:
    hero:
        Hit: Damage any non-[empty heart] (unexhausted) card in range X
    monster:
        Hit: Damage closest non-[empty heart] (unexhausted) enemy card in range X.

    :param d: the current deck
    :param i: the i-th card in the deck [0, 1...]
    :return: new deck (single)
    """
    expected_life = 'wounded' if d.section(i).life == 'healthy' else 'exhausted'

    d_new = make_next(d)
    d_new.cards[i][1] = sections[[CARDS[d.cards[i][0]].sections[f].life for f in sections].index(expected_life)]
    d_new.add_action([' ✱ ' + str(i)])
    return d_new


# noinspection PyShadowingNames
def revive_deck(d, a, t='ally'):
    """
    Heal or resurrect a card in the deck.
    Collect every possible optional result (new deck).

    Game rules applicable:
        Heal: Return any [half leaf] (wounded) to its starting position.
        Target colour (rulebook 2.5, p. 5): white = any card, brown/black = a card of the own side.
        So a heal with the target 'any' (the warrior) may also take a wounded card of the other side,
        a heal with another target (the ogre) takes only the cards of the type of the active card.
        Resurrect: Return closest ally card to its starting position.
        Feature: Webs
            Prevents an enemy card directly in front of this card from performing actions
            that change cards rotation: HIT, ARROW, MANEUVER, HEAL, RESURRECT, FIREBALL, ABLAZE.

    :param d: the current deck
    :param a: action 'resurrect' or 'heal'
    :param t: the target of the heal icon; only a heal with 'any' reaches the cards of both sides
    :return: new decks
    """
    is_webs = _front_card_blocks(d, 'webs')
    first_card_type = d.side(0)

    # the next card displays feature 'venom' and prevents from activating the top hero card
    if first_card_type == 'hero' and is_webs:
        return []

    ds_new = []
    any_side = a == 'heal' and t == 'any'
    for i in range(1, len(d.cards)):
        if any_side or d.is_ally(i):
            if (a == 'heal' and d.section(i).life == 'wounded') \
                    or (a == 'resurrect' and d.section(i).life == 'exhausted'):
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
    d_new.cards[i][1] = 'A'
    d_new.add_action([' + ' + str(i)])
    return d_new


def get_unique_items(lst) -> 'list':
    """
    Get unique deck items out of the lst (list).
    The items must be Decks (they have `hash_str`): two decks are the same when their hash_str is the same.
    The first occurrence of each item is kept and the original order is preserved,
    so the result does not depend on PYTHONHASHSEED (a set() would order the decks by their randomised hash).

    :param lst: a list of decks possibly containing duplicates
    :return: a list of unique decks
    """
    unique = {}
    for item in lst:
        unique.setdefault(item.hash_str, item)  # equal cards <=> equal hash_str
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
            card_type = CARDS[card[0]].side
            card_score = score.get(CARDS[card[0]].sections[card[1]].life)
            _card_status[key] = (card_type, card_score)
        status[card_type] += card_score

    return status


lives = ['exhausted', 'wounded', 'healthy']


# noinspection PyShadowingNames
def maneuver_deck(d):
    """
    Rotate an ally card in the deck, without increasing its life level.
    Collect every possible optional result (new deck).

    Game rules applicable:
        Maneuver: Rotate other ally card in a way that its health level doesn't increase.
        Feature: Webs
            Prevents an enemy card directly in front of this card from performing actions
            that change cards rotation: HIT, ARROW, MANEUVER, HEAL, RESURRECT, FIREBALL, ABLAZE.

    :param d: the current deck
    :return: list of new decks
    """
    is_webs = _front_card_blocks(d, 'webs')
    first_card_type = d.side(0)

    # the next card displays feature 'venom' and prevents from activating the top hero card
    if first_card_type == 'hero' and is_webs:
        return []

    ds_new = []
    for i in range(1, len(d.cards) - 1):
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
        Feature: Webs
            Prevents an enemy card directly in front of this card from performing actions
            that change cards rotation: HIT, ARROW, MANEUVER, HEAL, RESURRECT, FIREBALL, ABLAZE.

    :param d: the current deck
    :param n: the number of targets, different cards targets are targeted
    :param e: number (int) of the cards att the end of the deck to be targeted possibly
    :return: new decks
    """
    # the next card displays feature 'webs' and prevents from activating the top hero card
    is_webs = _front_card_blocks(d, 'webs')
    first_card_type = d.side(0)

    # the next card displays feature 'venom' and prevents from activating the top hero card
    if first_card_type == 'hero' and is_webs:
        return []

    ds_new = []
    if e < 0:
        # targeting positions at the end of the deck
        # start resolving damages from the targets closest to the bottom of the deck
        target_list = reversed(range(len(d) + e, len(d)))
    else:
        # target positions at the beginning of the deck (possible future actions)
        target_list = reversed(list(range(1, e + 1)))

    for i in target_list:
        d_new = make_next(d)
        shield_found = 'shield' in d.section(i).reactions
        if d.side(i) == 'monster':
            if shield_found:
                reactions = d.section(i).reactions.get('shield')
                if reactions:
                    d_new = play_reaction(d, reactions, actor=i, kind=None)[0]
            else:
                d_new = hit_card(d_new, i)
            ds_new.append(d_new)
            if n == 2:  # double arrow
                for j in target_list:
                    if i < j \
                            and d.side(j) == 'monster':
                        shield_found = 'shield' in d.section(j).reactions
                        if shield_found:
                            reactions = d.section(j).reactions.get('shield')
                            if reactions:
                                # rules pending: the inner loop acts with the card i, not j (as before the refactor)
                                d_new = play_reaction(d, reactions, actor=i, kind=None)[0]
                        else:
                            d_new = hit_card(d_new, j)
                        ds_new.append(d_new)
    return ds_new


def teleport_deck(d, t):
    """
    Swap any of two cards (of corresponding sides, target).
    Collect every possible optional result (new deck).

    Game rules applicable:
        Teleport: Swap places of 2 cards (of corresponding sides)
        Feature: Venom
            Prevents an enemy card directly in front of this card from performing actions that change cards position:
            DELAY, QUICKEN, TELEPORT.

    :param d: the current deck
    # todo change 'any' to 'both' for teleporting one enemy and one ally, correct the code accordingly
    :param t: the target of teleport ('ally', 'enemy', 'any')
    :return: the new decks
    """
    ds_new = []
    is_venom = _front_card_blocks(d, 'venom')
    first_card_type = d.side(0)

    # the next card displays feature 'venom' and prevents from activating the top hero card
    if first_card_type == 'hero' and is_venom:
        return []

    for i in range(len(d)):
        for j in range(i+1, len(d)):
            if ((t == 'both' and d.side(i) != d.side(j))
                    or (t == 'ally' and first_card_type == d.side(i) == d.side(j))
                    or (t == 'enemy' and first_card_type != d.side(i) == d.side(j))):
                d_new = make_next(d)
                d_new.cards[i], d_new.cards[j] = d_new.cards[j], d_new.cards[i]
                d_new.add_action([f'{i}<->{j}'])
                ds_new.append(d_new)
    return ds_new


def inspire_deck(d, t='enemy'):
    """
    Play the card i of the deck as if the cards above it did not exist.
    Collect every possible optional result (new deck).

    Game rules applicable:
        Inspire: Activate other closest ally card from the middle of the deck.
            Treat all the cards above it as if they didn't exist.
    The text says "other" card: the top card does not inspire itself, so i starts at 1.
    rules pending: the characters plan confirms this with the user.

    :param d: the current deck
    :param t: target
    :return: the new decks
    """
    ds_new = []
    is_monster_turn = d.side(0) == 'monster'
    for i in range(1, len(d)):
        if (t == 'ally' and d.is_ally(i)) or \
                (t == 'enemy' and not d.is_ally(i)) or \
                t == 'any':
            for d_new_i in play_card(_tail(d, i)):
                d_new = make_next(d)
                d_new.cards = [[card[0], card[1]] for card in d.cards[:i]] + d_new_i.cards
                d_new.actions = list(d_new_i.actions)
                if deck_changed(d, d_new, 0):
                    ds_new.append(d_new)
            if is_monster_turn:
                return ds_new
    return ds_new


def recreate_game(d_hash):
    """
    Recreate the game sequence of the given deck hash.
    The global dict game_turns is used to collect the deck chain.
    The deck hash with no existing key with the same name, is the starting/first deck.

    :param d_hash: a hash of the deck
    If the chain runs in a circle (the game returned to the start deck), the walk stops at the first repeated deck.

    :return: list of hashes of decks starting by the hash of the start deck and ending by d_hash.
    """
    return walk_chain(game_turns, d_hash)[0]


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


def report_game_status(game):
    temp_deck = deck.Deck(game[-1])
    print(len(game_turns), ':',
          game[-1], ':',
          get_status(temp_deck),
          'start deck:', game[0],
          'length of game:', len(game) - 1)


def play_hero_row(d, row):
    """
    All the results of one row of a hero card.

    Game rules applicable (book p. 3):
        "Performing an action as the HERO is optional, unless an icon has an additional (!)".
        The rotate is mandatory. For cards 1-9 the rotate is the only mandatory action.
    So every choice of the other actions (done or skipped, always from left to right) is a result,
    followed by the rotate if the row has one. The row with all actions skipped and no rotate is
    "do nothing": it is not returned here (play_card adds it).

    :param d: input deck
    :param row: the actions of the row
    :return: list of decks, without duplicates, in a fixed order (fewer actions done come first)
    """
    decks = [d]
    for action in row:
        decks_new = [d_new for deck_j in decks for d_new in play_action(deck_j, action)]
        if action[0] == 'rotate':
            decks = decks_new                 # mandatory: every result is rotated
        else:
            decks = decks + decks_new         # optional: the action is skipped or done
        decks = get_unique_items(decks)
    return [deck_j for deck_j in decks if deck_j is not d]


def play_card(d):
    """
    Activate all icons/action on the top card of the deck.
    Manipulate all the possible cards and collect every possible optional result (new decks).

    :param d: input deck
    :return: list of decks
    """
    decks_new_i = []
    decks_new_i_prev_unchanged_rows = []
    is_hero = d.side() == 'hero'

    rows = d.section().rows
    for i, row in enumerate(rows):
        if is_hero:
            # the hero may skip any action of the row, but not the rotate (book p. 3)
            decks_new_i.extend(play_hero_row(d, row))
            decks_new_i = get_unique_items(decks_new_i)
            continue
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
        # if no valid result has been generated, use the input as the outcome and set the empty actions to [(None,)]
        if not decks_new_j:
            decks_new_j = decks
            [d.add_action([(None,)]) for d in decks_new_j if d.actions == []]
        # collect deck_changed bools
        decks_new_j_changed = [deck_changed(d_j, d) for d_j in decks_new_j]

        # if any deck changed
        if any(decks_new_j_changed):
            if not all(decks_new_j_changed):
                decks_new_j = [deck_new_j for m, deck_new_j in enumerate(decks_new_j) if decks_new_j_changed[m]]
            decks_new_i.extend(decks_new_j)
            decks_new_i = get_unique_items(decks_new_i[:])
            if d.side() == 'monster':
                break
        # all the decks stale, no new deck show new configuration
        else:
            decks_new_i_prev_unchanged_rows.extend(decks_new_j)
        # if the last row has been reached
        if not decks_new_i and i == len(rows) - 1:
            if decks_new_i_prev_unchanged_rows:
                decks_new_i = get_unique_items(decks_new_i_prev_unchanged_rows[:])
            else:
                # when no row generated a valid results, turn back to the original deck, the input
                # todo: check on the algo
                decks_new_i = [d]

    # the hero can do nothing in any row: the input is the outcome, as for the monster above
    if is_hero and not decks_new_i:
        if d.actions == []:
            d.add_action([(None,)])
        decks_new_i = [d]

    # sort results by their decreasing her status, and increasing monster status
    decks_new_i.sort(key=menu_key, reverse=True)

    # the hero has an option not to apply any action and do nothing
    # if cards[deck.cards[0][0]]['header']['type'] == 'hero':
    d_new = make_next(d)
    d_new.add_action([None])
    decks_new_i.append(d_new)

    decks_new_i = get_unique_items(decks_new_i[:])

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


def death_deck(d, t):
    """The action 'death': rules pending, so it is refused."""
    raise NotImplementedError("The action 'death' is not implemented yet.")


def void_deck(d, t):
    """The action 'void': rules pending, so it is refused."""
    raise NotImplementedError("The action 'void' is not implemented yet.")


def claws_deck(d, r, t):
    """The action 'claws': rules pending, so it is refused."""
    raise NotImplementedError("The action 'claws' is not implemented yet.")



# ---------------------------------------------------------------- the action table
# One small named function per action name: the deck, the action and the card that acts (registry.py).
# Without a handler (flip, the conditions pay fire / count rage / wounded / swarm, ablaze, fireball) the action is
# refused with NotImplementedError. The functions of claws, void and death refuse it the same way (rules pending).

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


@handler('heal')
def _play_heal(d, a, actor):
    return revive_deck(d, a.name, t=a.target)


@handler('resurrect')
def _play_resurrect(d, a, actor):
    return revive_deck(d, a.name)  # rules pending: the target of the action is ignored (as before the refactor)


@handler('arrow')
def _play_arrow(d, a, actor):
    return arrow_deck(d, n=a.amount)  # number of targets


@handler('maneuver')
def _play_maneuver(d, a, actor):
    return maneuver_deck(d)


@handler('inspire')
def _play_inspire(d, a, actor):
    return inspire_deck(d, t=a.target)


@handler('teleport')
def _play_teleport(d, a, actor):
    return teleport_deck(d, t=a.target)


@handler('death')
def _play_death(d, a, actor):
    return death_deck(d, t=a.target)  # rules pending: the function says it is not implemented


@handler('void')
def _play_void(d, a, actor):
    return void_deck(d, t=a.target)  # rules pending: the function says it is not implemented


@handler('claws')
def _play_claws(d, a, actor):
    return claws_deck(d, r=a.amount, t=a.target)  # rules pending: the function says it is not implemented
