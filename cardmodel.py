"""
What a card is made of: the words used in the card data, the small typed objects, and the check of the data.

A card (Card) has four sections A-D (Section). A section has a face (A-D), a life (healthy, wounded, exhausted),
features (heavy, venom...), reactions (shield, dodge, fire, damage, slot, assist), properties (rage, type) and rows of
actions.
An action (Action) is a name, an amount (a range, a number of positions...), a target and, for a condition
like "pay fire", the actions that follow (`then`).

ACTION_SPECS lists which actions exist, which amounts and which targets each one may have. validate_card() checks a
card against it, so a typo in the card data shows up in a test and not in the middle of a game.
The constructors (hit(), rotate(), sec(), card()...) are short names to write the card data in cards.py.
How to add an action, a reaction, a feature or a property: docs/extending-the-engine.md.

This module imports nothing from the project (cards.py imports it, the engine imports cards.py).
"""
from dataclasses import dataclass
from typing import NamedTuple

# sides of a card
HERO = 'hero'
MONSTER = 'monster'
SIDES = (HERO, MONSTER)

# lives of a section
HEALTHY = 'healthy'
WOUNDED = 'wounded'
EXHAUSTED = 'exhausted'
LIVES = (HEALTHY, WOUNDED, EXHAUSTED)

FACES = ('A', 'B', 'C', 'D')

# targets
ANY = 'any'
ENEMY = 'enemy'
ALLY = 'ally'
SELF = 'self'
BOTH = 'both'
ALL = 'all'

# amounts
INF = 'inf'
ODD = 'odd'      # the amount of Claws I: the cards at odd places behind the acting card
EVEN = 'even'    # the amount of Claws II
ANYWHERE = 'any'  # the range of heal, maneuver, inspire...
# the cost of an assist (the Beastmaster, p. 32), paid by the animal card first; the amount of 'assist action'
FREE = 'free'
ASSIST_COSTS = (FREE, 'rotate', 'flip')

FEATURES = ('heavy', 'venom', 'webs', 'trap', 'invulnerability', 'wall')

# The actions that a feature on the card behind a hero top card stops (see registry.is_stopped).
# Rulebook 2.5, pp. 23-24 (errata E2): Webs stops the actions that change the POSITION of other cards, Venom those
# that change their side or rotation ("blocks attacking and healing", the eight icons of the list on p. 24).
ROTATION_ACTIONS = frozenset({'hit', 'arrow', 'maneuver', 'heal', 'resurrect', 'fireball', 'ablaze', 'claws'})
POSITION_ACTIONS = frozenset({'delay', 'quicken', 'teleport'})
FEATURE_STOPS = {'webs': POSITION_ACTIONS, 'venom': ROTATION_ACTIONS}
# 'skyfall': the reaction of the Assassin (p. 37) that stops a move of the card over another card and damages that card.
# 'damage': the on-damage reaction of the Verdancy (p. 35). The Beastmaster (pp. 31-33, beastmaster-check.md "The data
# shape of the assists"): 'slot' is the reaction placeholder of a Beastmaster section (its row: the actions after the
# arrow), 'assist' the reaction assist of an animal section (one assist_reaction: the block or dodge it may become)
REACTIONS = ('shield', 'dodge', 'fire', 'damage', 'slot', 'assist', 'skyfall', 'modifier')
ASSIST_REACTIONS = ('shield', 'dodge')   # what a reaction placeholder may become (p. 32): a block or a dodge
# 'mod': the signed number of the reaction 'modifier' of the Pied Piper (p. 42): +1, -2. The reaction holds the actions
# after the arrow (the rotate; none on the exhausted section C: a bare modifier), the number stands in the property.
PROPS = ('rage', 'mod', 'symbol')
# the suits of the Circus Troupe (p. 43): the 'symbol' of a card (the same on all its sections) and the amount of the
# condition `stunt`
SUITS = ('hearts', 'diamonds', 'clubs', 'spades')
# The actions whose number a modifier may change (p. 42: "range of actions such as Hit X or power of actions such as
# Delay X"); not the arrow, the heal, the resurrect..., not the conditions
MODIFIABLE_ACTIONS = frozenset({'hit', 'delay', 'quicken', 'push', 'pull', 'claws'})
# The conditional rows (red background): a hypnotized card never plays them (the Pied Piper, p. 41). The costs (pay
# fire, pay dodge) and the assists are not conditions in this sense.
CONDITIONS = frozenset({'exhausted', 'rage', 'swarm', 'symbol'})


class Action(NamedTuple):
    """One action of a row. `then` holds the actions of a condition (pay fire, rage, exhausted, swarm)."""
    name: str
    amount: 'int | str | None' = None
    target: 'str | None' = None
    then: tuple = ()


class ActionSpec(NamedTuple):
    """What an action may look like. amounts: kinds 'none', 'int', 'inf', 'any', 'all', 'parity'."""
    name: str
    amounts: frozenset
    targets: frozenset
    nested: bool


@dataclass(frozen=True)
class Section:
    face: str
    life: str
    features: frozenset
    reactions: dict  # 'shield' | 'dodge' | 'fire' | 'damage' | 'slot' | 'skyfall' -> tuple of the actions after the
    #                  arrow; () is a
    #                  block with no action; 'assist' -> (one assist_reaction,)
    props: dict      # card specific values: 'rage'
    rows: tuple      # tuple of rows, a row is a tuple of actions
    side: 'str | None' = None  # the side of THIS section when it differs from the card's (werewolf, p. 25)


@dataclass(frozen=True)
class Card:
    number: int
    name: str
    side: str
    sections: dict  # 'A'..'D' -> Section

    @property
    def is_animal(self) -> bool:
        """True for an animal card (Beastmaster, p. 31): all four sections are exhausted, so it starts exhausted and
        never changes that state. It is never damaged, healed or resurrected (a maneuver may still rotate it)."""
        return bool(self.sections) and all(s.life == EXHAUSTED for s in self.sections.values())


def _spec(name, amounts, targets=(), nested=False):
    return ActionSpec(name, frozenset(amounts.split()), frozenset(targets), nested)


ACTION_SPECS = {s.name: s for s in (
    _spec('hit', 'int inf', (ALLY, ANY, ENEMY)),
    _spec('delay', 'int', (ALLY, ANY, ENEMY)),
    _spec('quicken', 'int', (ALLY, ANY, ENEMY)),
    _spec('push', 'int inf', (ALLY, ENEMY)),
    _spec('pull', 'int inf', (ALLY, ENEMY)),
    _spec('heal', 'any', (ALLY, ANY, ENEMY, SELF)),
    _spec('resurrect', 'any', (ALLY, ANY)),
    _spec('maneuver', 'any', (ALLY,)),
    _spec('rotate', 'none', (SELF,)),
    _spec('flip', 'none', (SELF,)),
    _spec('arrow', 'int', (ENEMY,)),
    _spec('inspire', 'any', (ALLY, ENEMY)),
    _spec('teleport', 'any', (ALLY, BOTH, ENEMY)),
    _spec('ablaze', 'none', (ALL,)),
    _spec('backstab', 'none', (ANY,)),
    _spec('poison', 'none', (ANY,)),
    _spec('fireball', 'none', (ANY,)),
    _spec('claws', 'int inf parity', (ENEMY,)),
    _spec('void', 'any', (ENEMY,)),
    _spec('death', 'all', (ENEMY,)),
    _spec('summon', 'none', (ENEMY,)),    # the Pied Piper (p. 41): turn the Rats card to its healthy section B
    _spec('hypnosis', 'any', (ENEMY,)),   # the Pied Piper (p. 41): like inspire, but an exhausted enemy of any distance
    _spec('pay fire', 'int', nested=True),
    _spec('pay dodge', 'int', nested=True),
    _spec('rage', 'int', nested=True),
    _spec('exhausted', 'int', nested=True),
    _spec('swarm', 'none', nested=True),
    _spec('symbol', 'suit', nested=True),   # the condition of the Circus Troupe (p. 43): written with stunt()
    # the Beastmaster (pp. 31-32, beastmaster-check.md "The data shape of the assists"): the action placeholder of a
    # Beastmaster row, and the action assist that an animal card offers to fill it (cost, then the offered action)
    _spec('slot action', 'none', nested=True),
    _spec('assist action', 'cost', nested=True),
    # the reaction assist of an animal card (the reaction `assist` of its section): its cost, and as the target the
    # reaction that the placeholder becomes ('shield' or 'dodge'); the actions after the arrow are the placeholder's
    _spec('assist reaction', 'cost', ASSIST_REACTIONS),
)}


# ---------------------------------------------------------------- constructors (one line each)

def hit(range, target): return Action('hit', range, target)
def delay(n, target): return Action('delay', n, target)
def quicken(n, target): return Action('quicken', n, target)
def push(n, target): return Action('push', n, target)
def pull(n, target): return Action('pull', n, target)
def heal(target): return Action('heal', ANYWHERE, target)
def resurrect(target): return Action('resurrect', ANYWHERE, target)
def maneuver(): return Action('maneuver', ANYWHERE, ALLY)
def rotate(): return Action('rotate', None, SELF)
def flip(): return Action('flip', None, SELF)
def arrow(n): return Action('arrow', n, ENEMY)
def inspire(target): return Action('inspire', ANYWHERE, target)
def teleport(target): return Action('teleport', ANYWHERE, target)
def ablaze(): return Action('ablaze', None, ALL)
def fireball(): return Action('fireball', None, ANY)
def backstab(): return Action('backstab', None, ANY)   # the Assassin (p. 38): the card in front of a card that paid
def poison(): return Action('poison', None, ANY)       # the Assassin (p. 38): any wounded card in the deck
def claws(n, target): return Action('claws', n, target)
def claws_odd(): return Action('claws', ODD, ENEMY)     # Claws I (Verdancy, p. 34): the odd places behind the card
def claws_even(): return Action('claws', EVEN, ENEMY)   # Claws II: the even places behind the card
def void(): return Action('void', ANYWHERE, ENEMY)
def death(): return Action('death', ALL, ENEMY)
def hypnosis(): return Action('hypnosis', ANYWHERE, ENEMY)  # the Pied Piper (p. 41): an exhausted enemy acts
def summon(): return Action('summon', None, ENEMY)         # the Pied Piper (p. 41): the Rats card turns to B


# the conditions: an amount and the actions that follow
def pay_fire(cost, *then): return Action('pay fire', cost, None, tuple(then))
# the cost of the Assassin (p. 37): paid in the same way, but with the cards that show the reaction dodge
def pay_dodge(cost, *then): return Action('pay dodge', cost, None, tuple(then))
def rage_count(threshold, *then): return Action('rage', threshold, None, tuple(then))  # p. 29: X or more rage counters
def exhausted_count(at_least, *then): return Action('exhausted', at_least, None, tuple(then))  # p. 16: X or more
def swarm(*then): return Action('swarm', None, None, tuple(then))
# the condition of the Circus Troupe (p. 43, Stunt with a Partner): the row is activated if the next closest Circus
# Troupe card shows this suit (its `symbol`)
def stunt(suit, *then): return Action('symbol', suit, None, tuple(then))


# the assists of the Beastmaster (pp. 31-32)
def slot_action(): return Action('slot action')   # the action placeholder (white ring, red paw)


def assist_action(cost, action, then=None):
    """
    An action assist of an animal card (red ring, black paw, arrow): the placeholder may become `action`, after the
    animal card has paid `cost` ('free', 'rotate' or 'flip'; the second arrow). `then='rotate'` is the mandatory rotate
    of the animal card after the filled action, done whenever the assist is used (40 D row 1, 41 D row 3, user D1).
    `then` of the Action: the offered action first, the actions of the animal card itself after it.
    """
    return Action('assist action', cost, None, (action,) if then is None else (action, rotate()))


def assist_reaction(cost, kind):
    """
    A reaction assist of an animal card (red ring, gold centre, black paw, arrow; the yellow strip of the section,
    written `assist=[assist_reaction(...)]`): the reaction placeholder (`slot`) of a Beastmaster card may become the
    reaction `kind` ('shield' = block on card 40, 'dodge' on card 41) after the animal card has paid `cost` ('free',
    'rotate' or 'flip'). It has no actions of its own: the row after the arrow is the one of the placeholder (p. 33).
    """
    return Action('assist reaction', cost, kind)


def is_rats(card):
    """True for the Rats (card 59, book p. 41): a monster card of the Pied Piper set. Its starting section A is
    exhausted, not healthy, and it is a set of its own (deck.faction_of)."""
    return card.name == 'pied-piper' and card.side == MONSTER


def sec(face, life, *rows, features=(), **named):
    """
    A section. A row is a list of actions. A named argument is a reaction when its name is in REACTIONS
    (shield=[rotate()]: the actions after the arrow, [] for none) and a property of the section otherwise
    (rage=2), except side='monster' (the section is of another side than its card: the moon sections of the werewolf,
    book p. 25). An unknown name is found by validate_card().
    """
    side = named.pop('side', None)
    reactions = {name: tuple(actions) for name, actions in named.items() if name in REACTIONS and actions is not None}
    props = {name: value for name, value in named.items() if name not in REACTIONS}
    return Section(face, life, frozenset(features), reactions, props, tuple(tuple(row) for row in rows), side)


def card(number, name, side, A, B, C, D):
    return Card(number, name, side, {'A': A, 'B': B, 'C': C, 'D': D})


# ---------------------------------------------------------------- validation

def amount_kind(amount):
    """'none', 'int', 'inf', 'any', 'all', 'parity' ('odd', 'even'), 'cost' ('free', 'rotate', 'flip'), or 'other'."""
    if amount is None:
        return 'none'
    if isinstance(amount, int) and not isinstance(amount, bool):
        return 'int'
    if amount in (INF, ANYWHERE, ALL):
        return amount
    if amount in (ODD, EVEN):
        return 'parity'
    if amount in ASSIST_COSTS:
        return 'cost'
    if amount in SUITS:
        return 'suit'
    return 'other'


def _check_action(action, where, problems):
    spec = ACTION_SPECS.get(getattr(action, 'name', None))
    if not isinstance(action, Action):
        problems.append(f'{where}: {action!r} is not an Action')
        return
    if spec is None:
        problems.append(f'{where}: unknown action {action.name!r}')
        return
    kind = amount_kind(action.amount)
    if kind not in spec.amounts:
        problems.append(f'{where}: action {action.name!r} may not have the amount {action.amount!r}')
    if spec.nested:
        if action.target is not None:
            problems.append(f'{where}: action {action.name!r} has no target, found {action.target!r}')
    elif action.target not in spec.targets:
        problems.append(f'{where}: action {action.name!r} may not have the target {action.target!r}')
    if action.then and not spec.nested:
        problems.append(f'{where}: action {action.name!r} may not have nested actions')
    if action.name == 'assist action' and not (len(action.then) == 1
                                               or (len(action.then) == 2 and action.then[1] == rotate())):
        problems.append(f'{where}: an assist offers one action (and may rotate the animal card after it)')
    for i, inner in enumerate(action.then):
        _check_action(inner, f'{where} > {action.name} #{i}', problems)


def validate_card(card):
    """The problems found in a card (a list of strings), [] if the card is fine."""
    problems = []
    who = f'card {card.number}'
    if card.side not in SIDES:
        problems.append(f'{who}: unknown side {card.side!r}')
    if sorted(card.sections) != list(FACES):
        problems.append(f'{who}: the sections must be A, B, C, D, found {sorted(card.sections)}')
    # an animal card (the Beastmaster, p. 31) shows the empty paw on all four sections: it starts exhausted and never
    # changes that state, so face A need not be healthy and not every life appears; every other check stays
    if not card.is_animal and not is_rats(card):
        start = card.sections.get('A')
        lives = {section.life for section in card.sections.values()}
        # a hero of the Assassin (assassin-check.md R10) has no healthy section: A and B wounded, C and D exhausted
        no_healthy = lives == {WOUNDED, EXHAUSTED}
        if start is not None and start.life != (WOUNDED if no_healthy else HEALTHY):
            problems.append(f'{who}: face A must be healthy (a revive returns the card to A)')
        if lives != set(LIVES) and not no_healthy:
            problems.append(f'{who}: the faces must show every life (healthy, wounded, exhausted)')
    elif is_rats(card):   # the Rats (p. 41): they start exhausted on A, and every life appears
        if card.sections['A'].life != EXHAUSTED:
            problems.append(f'{who}: the Rats start on an exhausted face A (their starting section is not healthy)')
        if {section.life for section in card.sections.values()} != set(LIVES):
            problems.append(f'{who}: the faces must show every life (healthy, wounded, exhausted)')
    for face, section in card.sections.items():
        where = f'{who} {face}'
        if section.face != face:
            problems.append(f'{where}: the section says it is face {section.face!r}')
        if section.life not in LIVES:
            problems.append(f'{where}: unknown life {section.life!r}')
        for feature in sorted(section.features):
            if feature not in FEATURES:
                problems.append(f'{where}: unknown feature {feature!r}')
        if section.side is not None and section.side not in SIDES:
            problems.append(f'{where}: unknown side {section.side!r}')
        for prop in section.props:
            if prop not in PROPS:
                problems.append(f'{where}: unknown property {prop!r}')
        if ('modifier' in section.reactions) != ('mod' in section.props):
            problems.append(f'{where}: a modifier needs the property mod (its number), and mod a modifier')
        elif 'mod' in section.props and not isinstance(section.props['mod'], int):
            problems.append(f'{where}: the property mod must be a number, found {section.props["mod"]!r}')
        if 'symbol' in section.props and section.props['symbol'] not in SUITS:
            problems.append(f'{where}: the property symbol must be one of {SUITS}, found {section.props["symbol"]!r}')
        for name, actions in section.reactions.items():
            if name not in REACTIONS:
                problems.append(f'{where}: unknown reaction {name!r}')
            if name == 'assist' and not (len(actions) == 1 and getattr(actions[0], 'name', None) == 'assist reaction'):
                problems.append(f'{where} assist: the reaction assist holds one assist_reaction (a reaction assist)')
            for i, action in enumerate(actions):
                _check_action(action, f'{where} {name} #{i}', problems)
        for r, row in enumerate(section.rows):
            for i, action in enumerate(row):
                if getattr(action, 'name', None) == 'assist reaction':
                    problems.append(f'{where} row {r} #{i}: a reaction assist is written as assist=[...], not in a row')
                _check_action(action, f'{where} row {r} #{i}', problems)
    return problems
