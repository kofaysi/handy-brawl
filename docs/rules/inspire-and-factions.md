# Inspire and the three factions of the cursed

Decided with the user on 2026-12-27. Not coded yet. The characters plan (Task 9 vampire, Task 13 cursed) uses this note.

Sources: Reference Cards v2.5 p.1 (Jiro, Marius), Rulebook v2.5 p.5 ("Allies and Enemies", "Nested activations"), and the Werewolf picture of the rulebook (three factions).

## Who is an ally

- Allies are cards of the same set. Enemies are cards of different sets (Rulebook p.5).
- With the cursed there are three factions: day Jiro, night Jiro (the werewolf) and the monster set.
- Each faction is an enemy of the other two. The werewolf section is on a cursed card, but it is its own faction.
- Since Task 10 of the characters plan the engine has `Deck.side(i)` (the side of the face that is up: the moon sections of the werewolf are `monster`) and `Deck.faction(i)` (`hero`, `monster`, `werewolf-hero`, `werewolf-monster`). `is_ally(i)` compares factions. Every other character has one faction per side, as before, so two hero sets (or two monster sets) in one test deck are still allies.

## Inspire, the closest and the any

The card text decides:

| Card | Text | Meaning |
|------|------|---------|
| Vampire (Marius), Verdancy, Circus Troupe | "other closest ally" | exactly one candidate: the first ally card behind the active card |
| Jiro | "any enemy" | the player may choose any enemy card |

- The engine decides this today by the side of the top card (a monster stops after the first card). That is only a stand-in.
- Plan: one new amount kind `closest` for `inspire`. The check tasks set it in the card data, and then the stand-in goes away.

## What an inspired card does

- The inspired card is treated as the top card. The cards above it cannot be targeted and cannot use reactions or features (Rulebook p.5).
- The inspired card acts with its own faction. Its enemies are all cards outside its faction.
- An inspired monster follows the normal monster rules (Rulebook p.3, p.6-7): it plays the first row that changes something, and it hits the closest enemy in range. The player has no extra choice there.
- The player's choice is which enemy card to inspire ("any enemy" on Jiro).
- Its enemies are all cards outside its own faction. That is a day card (Jiro's own side) or a night card, whichever is closest. Hitting a day card is not a choice: it happens only when that card is the closest enemy.
- Hypnosis (Pied Piper) says it works exactly like Inspire, but the enemy becomes an ally. This also suggests that plain Inspire keeps the normal rules of the inspired card.
- The inspire row must start from the card that acts, not always from the top card. A reaction in the middle of the deck can be followed by an inspire. Today `_play_inspire` ignores `actor`.

## Open

- Nothing is open. The monster rules apply by default, because the rulebook gives no exception. The user was not sure, so check it again with the printed cursed card in Task 13. If the card says otherwise, change this note first.
- The engine already plays an inspired monster this way. The only change is that "enemy" must mean "another faction", not only "hero".
