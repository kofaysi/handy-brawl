# Extending the engine

The cards are data (`cards.py`), written with the short names of `cardmodel.py`.
`python -m pytest -q` checks every card against the table of known actions (`tests/test_cards_data.py`),
so a typo in a card shows up in a test, not in the middle of a game.
`tests/test_extension_path.py` shows each step below working.

## A new action (for example `shout`)

1. `cardmodel.py`: add a line to `ACTION_SPECS` with the amount kinds (`none`, `int`, `inf`, `any`, `all`,
   `compare`) and the targets the action may have.
2. `cardmodel.py`: add a one-line constructor, `def shout(n, target): return Action('shout', n, target)`.
3. `handybrawl.py`, section "the action table": add a handler.

        @handler('shout')
        def _play_shout(d, a, actor):
            return shout_deck(d, n=a.amount, t=a.target)   # returns a list of decks

   `actor` is the index of the card that acts (0 is the top card).
4. A test in `tests/rules/` with a small deck and the expected outcomes written by hand from the rulebook.

Without a handler the action is refused with `NotImplementedError: The action 'shout' is not implemented yet.`

## A new reaction (like shield, dodge, fire)

1. `cardmodel.py`: add the name to `REACTIONS`. Then `sec('A', HEALTHY, counter=[rotate()])` works.
2. `handybrawl.py`: write the code that offers the reaction. `play_reaction(d, actions, actor, kind)` plays the
   actions after the arrow; `kind` is the name that the menu shows (it goes to `Event.reaction`, see `events.py`).

## A new feature (like heavy, venom, webs, trap)

1. `cardmodel.py`: add the name to `FEATURES`. Write it on a section: `sec(..., features=('flying',))`.
2. `handybrawl.py`: read it with `d.section(i).features` (`'flying' in d.section(i).features`).
3. A feature that stops actions (like webs and venom): add it to `FEATURE_STOPS` in `cardmodel.py` with the
   names of the actions it stops. `registry.play_action` stops them in one place (`registry.is_stopped`);
   the action functions need no check of their own.
4. A feature that protects a card (Invulnerability): read it through `d.can_be_targeted(i)` in every function that
   picks a target (hit, arrow, delay, quicken, push, pull, teleport) and through `d.is_invulnerable(i)` where damage
   comes without a target (the trap).

## A new section property (like rage)

1. `cardmodel.py`: add the name to `PROPS`. Write it on a section: `sec('A', HEALTHY, mana=2)`.
2. Read it with `d.section(i).props['mana']`.

## A new character

1. `cards.py`: write the cards with `card(...)` and `sec(...)`. Run the tests: they name every wrong word.
2. Compare the cards and the rules with the rulebook, row by row, in `docs/rules/<name>-check.md`
   (see `docs/rules/warrior-ogre-check.md`).
3. Only after that check: add the character to `characters.IMPLEMENTED`.
   Until then `deck.validate_hash()` refuses its cards with a readable message.

## Reading a card in the engine

    d.side(i)        'hero' or 'monster' of card i of the deck d
    d.section(i)     the face-up section of card i: .life, .features, .reactions, .props, .rows
    d.is_ally(i)     card i has the side of the top card
    d.is_invulnerable(i)   card i shows the feature Invulnerability (p. 16)
    d.can_be_targeted(i)   False for an invulnerable enemy card: an enemy action must skip it (allies may target it)

## A condition (pay fire, count rage, wounded, swarm)

A condition is an action with the actions that follow it in `then`:

    pay_fire(2, hit(3, ANY), rotate())      # pay 2 fire, then hit 3 any and rotate

`validate_card()` checks the nested actions as well. The engine has no handler for the conditions yet.
The text for a player is `pay fire 2 -> ✱ hit 3 any, ⟳ rotate`.
