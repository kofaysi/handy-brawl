# Rule notes for features that are not implemented yet

These notes were comments at the end of `handybrawl.py`. The text is unchanged; the code in the `Fireball` and
`Set ablaze` notes is an old draft of the webs check (see "Out of scope" in the engine refactor plan).

## Pyromancer: Fire Cost

```text
pyromancer
Condition: Fire Cost
    Pay the cost by rotating X cards with Reaction: Fire Cost to activate the actions pointed by the arrow.
```

## Fireball

```text
Game rules applicable:
    Fireball: Choose 1 card that was used to pay the Condition: Fire Cost cost and damage both cards adjacent to it.
    Feature: Webs
        Prevents an enemy card directly in front of this card from performing actions
        that change cards rotation: HIT, ARROW, MANEUVER, HEAL, REVIVE, FIREBALL, ABLAZE.
    
    # the next card displays feature 'webs' and prevents from activating the top hero card
    is_webs = cards[d.cards[1][0]][d.cards[1][1]][0].get('feature') == 'webs'
    first_card_type = cards[d.cards[0][0]]['header']['type']

    # the next card displays feature 'venom' and prevents from activating the top hero card
    if first_card_type == 'hero' and is_webs:
        return []
```

## Set ablaze

```text
Game rules applicable:
    Set ablaze: Choose 2 different cards that was used to pay the cost and damage all cards in between them, 
    including ally/hero cards.
    Condition: Fire Cost
    Feature: Webs
        Prevents an enemy card directly in front of this card from performing actions
        that change cards rotation: HIT, ARROW, MANEUVER, HEAL, REVIVE, FIREBALL, ABLAZE.
        
    # the next card displays feature 'webs' and prevents from activating the top hero card
    is_webs = cards[d.cards[1][0]][d.cards[1][1]][0].get('feature') == 'webs'
    first_card_type = cards[d.cards[0][0]]['header']['type']

    # the next card displays feature 'venom' and prevents from activating the top hero card
    if first_card_type == 'hero' and is_webs:
        return []
```

## Reaction: Paying Fire Cost

```text
Reaction: Paying Fire Cost
    Used to pay [fire]. Is always followed by an action
```

## Venomous

```text
venomous:
Activate icons to the right of the arrow only if there is enough ally cards in the deck.
rewording: ...in the deck -> ...on the top of the deck
```

## Spider Swarm

```text
Condition: Spider Swarm
If the top card of the deck is a ally and a continuous group of 1+ Spider Swarm cards is positioned directly behind it
    Activate all SPIDER SWARM rows of cards in that group starting from the most distant one
    Continue towards the top of the deck, before you activate the top card of the deck in a normal manner.
    (Don't activate a SPIDER SWARM row of a top card of the deck).
```
