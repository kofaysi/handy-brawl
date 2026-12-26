"""
What a card is made of: the words used in the card data, the small typed objects, and the check of the data.

A card (Card) has four sections A-D (Section). A section has a face (A-D), a life (healthy, wounded, exhausted),
features (heavy, venom...), reactions (shield, dodge, fire), properties (rage, type) and rows of actions.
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
HERO_TARGET = 'hero'

# amounts
INF = 'inf'
ANYWHERE = 'any'  # the range of heal, maneuver, inspire...

FEATURES = ('heavy', 'venom', 'webs', 'trap')
REACTIONS = ('shield', 'dodge', 'fire')
PROPS = ('rage', 'type')


class Action(NamedTuple):
    """One action of a row. `then` holds the actions of a condition (pay fire, count rage, wounded, swarm)."""
    name: str
    amount: 'int | str | None' = None
    target: 'str | None' = None
    then: tuple = ()


class ActionSpec(NamedTuple):
    """What an action may look like. amounts: kinds 'none', 'int', 'inf', 'any', 'all', 'compare' (like '>3')."""
    name: str
    amounts: frozenset
    targets: frozenset
    nested: bool


@dataclass(frozen=True)
class Section:
    face: str
    life: str
    features: frozenset
    reactions: dict  # 'shield' | 'dodge' | 'fire' -> tuple of actions after the arrow; () is a block with no action
    props: dict      # card specific values: 'rage', 'type'
    rows: tuple      # tuple of rows, a row is a tuple of actions


@dataclass(frozen=True)
class Card:
    number: int
    name: str
    side: str
    sections: dict  # 'A'..'D' -> Section


def _spec(name, amounts, targets=(), nested=False):
    return ActionSpec(name, frozenset(amounts.split()), frozenset(targets), nested)


ACTION_SPECS = {s.name: s for s in (
    _spec('hit', 'int inf', (ALLY, ANY, ENEMY)),
    _spec('delay', 'int', (ALLY, ANY, ENEMY, HERO_TARGET)),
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
    _spec('fireball', 'none', (ANY,)),
    _spec('claws', 'int inf', (ENEMY,)),
    _spec('void', 'any', (ENEMY,)),
    _spec('death', 'all', (ENEMY,)),
    _spec('pay fire', 'int', nested=True),
    _spec('count rage', 'compare', nested=True),
    _spec('wounded', 'compare', nested=True),
    _spec('swarm', 'none', nested=True),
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
def claws(n, target): return Action('claws', n, target)
def void(): return Action('void', ANYWHERE, ENEMY)
def death(): return Action('death', ALL, ENEMY)


# the conditions: an amount and the actions that follow
def pay_fire(cost, *then): return Action('pay fire', cost, None, tuple(then))
def count_rage(threshold, *then): return Action('count rage', f'>{threshold}', None, tuple(then))
def wounded_count(threshold, *then): return Action('wounded', f'>{threshold}', None, tuple(then))
def swarm(*then): return Action('swarm', None, None, tuple(then))


def sec(face, life, *rows, features=(), shield=None, dodge=None, fire=None, **props):
    """A section. A row is a list of actions. A reaction is a list of the actions after the arrow ([] for none)."""
    reactions = {name: tuple(actions) for name, actions in (('shield', shield), ('dodge', dodge), ('fire', fire))
                 if actions is not None}
    return Section(face, life, frozenset(features), reactions, props, tuple(tuple(row) for row in rows))


def card(number, name, side, A, B, C, D):
    return Card(number, name, side, {'A': A, 'B': B, 'C': C, 'D': D})


# ---------------------------------------------------------------- validation

def amount_kind(amount):
    """'none', 'int', 'inf', 'any', 'all', 'compare' (like '>3'), or 'other'."""
    if amount is None:
        return 'none'
    if isinstance(amount, int) and not isinstance(amount, bool):
        return 'int'
    if amount in (INF, ANYWHERE, ALL):
        return amount
    if isinstance(amount, str) and amount[:1] in ('<', '>') and amount[1:].isdigit():
        return 'compare'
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
    for face, section in card.sections.items():
        where = f'{who} {face}'
        if section.face != face:
            problems.append(f'{where}: the section says it is face {section.face!r}')
        if section.life not in LIVES:
            problems.append(f'{where}: unknown life {section.life!r}')
        for feature in sorted(section.features):
            if feature not in FEATURES:
                problems.append(f'{where}: unknown feature {feature!r}')
        for prop in section.props:
            if prop not in PROPS:
                problems.append(f'{where}: unknown property {prop!r}')
        for name, actions in section.reactions.items():
            if name not in REACTIONS:
                problems.append(f'{where}: unknown reaction {name!r}')
            for i, action in enumerate(actions):
                _check_action(action, f'{where} {name} #{i}', problems)
        for r, row in enumerate(section.rows):
            for i, action in enumerate(row):
                _check_action(action, f'{where} row {r} #{i}', problems)
    return problems


# ---------------------------------------------------------------- transition only (removed in Task 4)

def _legacy_action(action, where):
    if action.then or ACTION_SPECS[action.name].nested:
        return (action.name, action.amount, tuple(_legacy_action(a, 'then') for a in action.then))
    amount = action.amount
    if action.name in ('rotate', 'flip'):  # the self actions
        amount = None if where in ('shield', 'dodge') else 0
    return (action.name, amount, action.target)


def legacy_view(card):
    """The card in the shape of the old dict. Transition only: it keeps the engine and the tests running."""
    old = {'header': dict(name=card.name, type=card.side)}
    for face, section in card.sections.items():
        header = dict(life=section.life)
        if section.features:
            header['feature'] = set(section.features)
        for name, actions in section.reactions.items():
            header[name] = tuple(_legacy_action(a, name) for a in actions)
        header.update(section.props)
        old[face] = (header,) + tuple(tuple(_legacy_action(a, 'row') for a in row) for row in section.rows)
    return old
