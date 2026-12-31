# Extending the engine

The cards are data (`cards.py`), written with the short names of `cardmodel.py`.
`python -m pytest -q` checks every card against the table of known actions (`tests/test_cards_data.py`),
so a typo in a card shows up in a test, not in the middle of a game.
`tests/test_extension_path.py` shows each step below working.

## A new action (for example `shout`)

1. `cardmodel.py`: add a line to `ACTION_SPECS` with the amount kinds (`none`, `int`, `inf`, `any`, `all`,
   `compare`, `parity`) and the targets the action may have. `parity` is the amount `'odd'` or `'even'` of Claws I/II
   (`claws_odd()`, `claws_even()`: the enemy cards at the odd or even places behind the acting card, book p. 34).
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
   With `skip_empty=True` the actions are played as in a monster row: an action without a result is skipped.

The on-damage reaction (`damage`, the Verdancy, book p. 35) is offered in one place, `handybrawl.damage_card`: every
damage of the engine (hit, arrow, claws, fireball, ablaze, trap) goes through it. Write it as
`sec('A', HEALTHY, [...], damage=[heal(ALLY), claws(3, ENEMY)])`. If the damaged card shows it, `_damage_row_decks`
plays the row first on `_tail(d, i)`: the reacting card is the top card of its row (p. 6 Nested activations), so the
cards above it cannot be targeted and the actions follow the rules of the reacting card; every action is a must, an
action without a target has no effect. Then the damage hits the card with the same number, wherever the row has put
it, one level below its life at that moment (nothing if it is exhausted by then). `Deck.reacting` holds the numbers
of the cards whose row is running (no second reaction during its own row); `make_copy` keeps it, the decks after the
row have the value from before it, it is not part of the hash or of `==`. A block or a dodge is a result of its own
that never calls `damage_card`, so a negated damage runs no reaction. The events of the row carry
`reaction='damage'` (the menu shows `damage + 4`). The rulings: `docs/rules/verdancy-check.md` R10-R16.

Skyfall (`skyfall`, the Assassin, book p. 37) is the reaction to a **move**, not to damage, so it is offered in the one
function that moves a card step by step, `handybrawl._move_over_traps` (delay, quicken, push and pull of any set go
through it; `teleport_deck` swaps two cards at once and never reaches it, and the end-of-turn move of the top card is
not an action). Write it as `sec('A', WOUNDED, [...], skyfall=[rotate()])`. After every step of a card that shows
Skyfall, `_skyfall_stops` adds the result "the move stops here": the card moved over is damaged (its own block
negates it, E43; an exhausted or invulnerable card is not damaged but the stop is allowed), then the actions after the
arrow are played (`REACTION_MARKS['skyfall']`, the menu shows `skyfall ⟳ 2`), then the trap of the card moved over, if
any. The rest of the move is lost, and a card whose Skyfall row is running does not stop again (`Deck.reacting`, as for
the on-damage row). The rulings: `docs/rules/assassin-check.md` R9, R13-R19.

The cost of the Assassin is the same code as the cost of the Pyromancer: `_pay_deck(d, a, actor, reaction)` pays with
the cards that show `reaction` (`fire` for `pay_fire`, `dodge` for `pay_dodge`); `Deck.paid` holds the numbers of the cards
that paid, for `fireball`, `ablaze` and `backstab`.

## A new feature (like heavy, venom, webs, trap)

1. `cardmodel.py`: add the name to `FEATURES`. Write it on a section: `sec(..., features=('flying',))`.
2. `handybrawl.py`: read it with `d.section(i).features` (`'flying' in d.section(i).features`).
3. A feature that stops actions (like webs and venom): add it to `FEATURE_STOPS` in `cardmodel.py` with the
   names of the actions it stops. `registry.play_action` stops them in one place (`registry.is_stopped`);
   the action functions need no check of their own.
4. A feature that protects a card (Invulnerability): read it through `d.can_be_targeted(i)` in every function that
   picks a target (hit, arrow, delay, quicken, push, pull, teleport) and through `d.is_invulnerable(i)` where damage
   comes without a target (the trap). Area damage (Ablaze, Fireball) must skip invulnerable cards (book p. 16).
5. A feature that limits a move (the Wall of the Tangled Hair, book p. 39): the check is in `_move_over_traps`, the one place
   where delay, quicken, push and pull move a card step by step (the enemy of the Wall card is the one that is not an ally of
   the top card). A swap (teleport) and the end-of-turn move never go through it, which is the exemption that the book
   asks for.

## A new section property (like rage)

1. `cardmodel.py`: add the name to `PROPS`. Write it on a section: `sec('A', HEALTHY, mana=2)`.
2. Read it with `d.section(i).props['mana']`.

## A new character

1. `cards.py`: write the cards with `card(...)` and `sec(...)`. Run the tests: they name every wrong word.
2. Compare the cards and the rules with the rulebook, row by row, in `docs/rules/<name>-check.md`
   (see `docs/rules/warrior-ogre-check.md`).
3. `display.py`: give the character its own colour in `card_colours` (the deck line of `play_a_game.py` needs it).
4. Only after that check: add the character to `characters.IMPLEMENTED`.
   Until then `deck.validate_hash()` refuses its cards with a readable message. A number below the last card that has
   no data yet (a character written later; none today, the Beastmaster 37-41 was one until it was written) is refused
   with "Card N is not implemented yet.".

## Reading a card in the engine

    d.side(i)        'hero' or 'monster' of card i of the deck d
    d.section(i)     the face-up section of card i: .life, .features, .reactions, .props, .rows
    d.is_ally(i)     card i has the side of the top card
    d.is_invulnerable(i)   card i shows the feature Invulnerability (p. 16)
    d.can_be_targeted(i)   False for an invulnerable enemy card: an enemy action must skip it (allies may target it)
    d.above          the cards above an inspired card ([number, face]); they count only for conditions (p. 5)

## A condition (pay fire, rage, exhausted, swarm)

A condition is an action with the actions that follow it in `then`:

    pay_fire(2, hit(3, ANY), rotate())      # pay 2 fire, then hit 3 any and rotate

`validate_card()` checks the nested actions as well.
The condition Exhaustion of card 18 has a handler: `exhausted_count(2, resurrect(ALLY), ..., rotate())` is the
action `exhausted` with the amount 2 ("2 or more OTHER exhausted ally cards in the deck", book p. 16). The handler
(`handybrawl.exhausted_condition_deck`) counts with `exhausted_allies(d, actor)`; if the count is enough it plays the
actions of `then` one after the other like a monster row (an action without a result is skipped), else it gives no
deck, so the monster goes on with its next row. An inspired card is played on a tail of the deck: the cards above it
are kept in `Deck.above` (set by `handybrawl._tail`, copied by `make_copy`) and still count for a condition (p. 5).
The condition Rage of the blood demon is the same shape: `rage_count(3, void(), rotate())` is the action `rage` with
the amount 3 ("3 or more", never "more than", book p. 29); `handybrawl.rage_condition_deck` compares it with
`rage_total(d, actor)`, the dots (`rage=N` on a section) of the other cards of the same set, the cards above an inspired
card included. All four conditions (pay fire, rage, exhausted, swarm) have a handler now.

Two actions end a game or ignore reactions: `death_deck` gives one deck with `Deck.dead` set (`'34A1A!'` is its hash,
different from the living deck; `get_status` gives the hero no life, so the game is a loss at once, also when Death is
played in an inspired card or a swarm row, which carry it out of their tail); `void_deck` exhausts the closest
non-exhausted, targetable enemy and asks no block or dodge. A new action of this kind (no reaction may stop it) is
written the same way: no `play_reaction`, a result deck for each choice of section.
The text for a player is `pay fire 2 -> ✱ hit 3 any, ⟳ rotate`.

The action assists of the Beastmaster (book pp. 31-32, `docs/rules/beastmaster-check.md`) are the same shape: an animal
card offers `assist_action('rotate', claws(2, ENEMY))` as a row (the cost `free`, `rotate` or `flip`, then the one
offered action; `then='rotate'` adds the mandatory rotate of the animal card after it, 40 D and 41 D). A Beastmaster
row holds the placeholder `slot_action()`. `handybrawl.slot_action_deck` fills it: one result per offer of
`assist_offers(d, actor, 'action')` (the other ally cards of the deck that have not assisted in this turn); the animal
card pays first (event marked `assist`), then the action is played as an action of the Beastmaster card (optional).
`Deck.assisted` holds the numbers of the animal cards used in this turn: `make_copy` and `_tail` keep it,
`inspire_deck` gives it back, `game.play` clears it when the top card goes to the bottom; not part of the hash or of
`==`. An assist row is never played as the row of a top card (`_play_top_card` filters it, like the swarm row).
Inside a turn two decks with the same cards but other animal cards used are two decks (`get_unique_items` keys on
the hash and `assisted`); only the menu of a turn merges them (`_unique_cards`).

Hypnosis of the Pied Piper (book p. 41, `docs/rules/pied-piper-check.md` R6-R8) is Inspire with an enemy: the action
`hypnosis_deck` lets the player choose any exhausted, targetable enemy card; `_activate_tail` (shared with
`inspire_deck`) plays it as the top card of a tail. For that activation the tail **lends** the card the faction of the
Piper: `Deck.lent` (read by `Deck.faction(0)`, so by `is_ally` and `same_faction`; copied by `make_copy`, never kept in the
decks that come back), so the Piper cards are its allies and every other card its enemy. While `Deck.lent` is set
`_play_top_card` skips the conditional rows (`cardmodel.CONDITIONS`: exhausted, rage, swarm). A new condition must be
added to that set.

The modifier of the Pied Piper (book p. 42, `pied-piper-check.md` R9-R11) is a reaction that changes a number before an
action is played: write it as `sec('A', HEALTHY, ..., modifier=[rotate()], mod=-2)` (`modifier=[]` for the bare modifier of
the exhausted section C). `registry.play_action` asks `handybrawl.modifier_options(d, action, actor)` for every action in
`cardmodel.MODIFIABLE_ACTIONS` (hit, delay, quicken, push, pull, claws with a number): it gives the unmodified way and every
way to use the modifier cards (a search over the faces, a number above the deck size is cut, so it ends). A monster chooses
its row first by the printed numbers (`registry.modifiers_off()` around `_monster_row`) and plays the chosen row again with
the modifiers; a monster action that the modifiers leave with no result gives the deck with the modifiers used as a result.
Only the cards of the deck count (the cards above an inspired or hypnotized card do not exist). A new action that has a
number a modifier may change must be added to `MODIFIABLE_ACTIONS`.

The Circus Troupe (book p. 43, `docs/rules/circus-troupe-check.md`) has a condition by a suit: `stunt('diamonds', hit(INF,
ENEMY), rotate())` is the action `symbol` with the suit as its amount, and every section of the card carries the property
`symbol='hearts'` (`cardmodel.SUITS`). `handybrawl.symbol_condition_deck` compares the amount with `partner_suit(d, actor)`,
the symbol of the first card below the actor that shows one (a hero, the Rats or a monster of another set has none), and
plays the actions after it like the other conditions (`_play_after_condition`); no partner gives no result, so no row is
activated. `symbol` is in `cardmodel.CONDITIONS`, so a hypnotized card skips such rows.

The Rats of the Pied Piper (card 59, book p. 41, `pied-piper-check.md` R1-R5) are a monster card of the Piper set: the
same name `pied-piper`, side monster (`cardmodel.is_rats`). `deck.faction_of` gives them a faction of their own,
`pied-piper-rats`, so they are enemies of the Piper hero cards and of every other monster; the win rule counts them as a
monster (`get_status` reads the side). Their face A is exhausted, not healthy (`validate_card` checks that for the Rats
instead of the usual face A healthy), a deck starts them on A. The action `summon` (`summon_deck`, event `summon`) turns
the Rats card to face B. A heal or a resurrect never reaches the Rats (`revive_deck` skips them: a heal would send them to the
exhausted face A, errata E56).

The reactions of a card are offered by one function, `handybrawl.reaction_results(d, i, kind)` (`kind` `shield`,
`dodge` or `fire`): every call site (hit, push and pull, arrow, claws, trap, fireball and ablaze, the fire cost) asks it
and decides itself when the reaction may be used and whether it is a must. A new reaction source goes there. The
reaction assists of the Beastmaster are one: a Beastmaster section has the reaction placeholder as its reaction
`slot` (`sec(..., slot=[slot_action(), rotate()])`, the row after the arrow), an animal section offers
`assist=[assist_reaction('rotate', 'shield')]` (cost, then the reaction it becomes: `shield` or `dodge`).
`slot_reaction_results` gives one result per offer of `assist_offers(d, i, 'reaction')`: the animal card pays, then the
row of the placeholder is played by the hero rules; an action placeholder in it is filled from another animal card and
played with the reacting card as the top card (`_play_as_top`: the cards above it cannot be reached, user D3), but an
animal card above it may assist.
