"""
The action log of a deck: one Event for each thing the engine did to the deck.

`Deck.actions` is a list of Event. The text of an event (`event.text`, also `str(event)`) is the text that the
engine wrote into the log before the events existed, so the menus, the transcripts and the JSON files of
simulate.py stay the same.

kinds:
    move_down   the card `card` moved to the place `to` below it         text '3<-1   '
    move_up     the card `card` moved to the place `to` above it         text '   3->1'
    rotate      the card `card` was rotated                              text ' ⟳ 2'
    flip        the card `card` was flipped (A<->C, B<->D)               text ' ↩ 2'
    hit         the card `card` was hit                                  text ' ✱ 2'
    revive      the card `card` was turned back to its start face        text ' + 2'
    swap        the cards `card` and `to` changed their places           text '1<->3'
    summon      the Rats card `card` was turned to their healthy face B  text ' summon 5'
    void        the card `card` was exhausted by Void (no reaction)      text ' void 2'
    death       the player lost by Death                                 text 'DEATH'
    none        "do nothing": the player used the option not to act      text 'None'
    stay        no action could be played, the deck stays as it is       text '(None,)'

`reaction` is 'block', 'dodge', 'fire' or 'skyfall' for the rotation that a block, a dodge (also one that pays a
dodge cost),
a fire cost or a Skyfall of a card made, and
'damage' for every event of an on-damage reaction row (the Verdancy, p. 35, handybrawl.damage_card), 'assist' for the
rotation or flip of an animal card that paid an assist or rotates after it (the Beastmaster, p. 32,
handybrawl.slot_action_deck and slot_reaction_results; the menu shows 'assist ⟳ 2'), else None.
An event never changes (it is frozen), so decks may share the same event.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    kind: str
    card: int | None = None
    to: int | None = None
    reaction: str | None = None

    @property
    def text(self) -> str:
        """The text of the event, exactly as the engine wrote it before the events existed."""
        kind = self.kind
        if kind == 'move_down':
            return f'{self.to}<-{self.card}   '
        if kind == 'move_up':
            return f'   {self.card}->{self.to}'
        if kind == 'rotate':
            return f' \u27f3 {self.card}'
        if kind == 'flip':
            return f' \u21a9 {self.card}'
        if kind == 'hit':
            return f' \u2731 {self.card}'
        if kind == 'revive':
            return f' + {self.card}'
        if kind == 'summon':
            return f' summon {self.card}'
        if kind == 'swap':
            return f'{self.card}<->{self.to}'
        if kind == 'void':
            return f' void {self.card}'
        if kind == 'death':
            return 'DEATH'
        if kind == 'none':
            return 'None'
        if kind == 'stay':
            return '(None,)'
        raise ValueError(f'Unknown kind of event: {kind!r}')

    @property
    def plain(self):
        """
        The plain value that the log had before the events existed: None for "do nothing", (None,) for "stay",
        else the text. The JSON files of simulate.py hold it (None is null).
        """
        if self.kind == 'none':
            return None
        if self.kind == 'stay':
            return (None,)
        return self.text

    def __str__(self) -> str:
        return self.text
