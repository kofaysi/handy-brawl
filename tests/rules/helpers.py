"""Small helpers for the hand-built rules tests: play the top card of a short deck."""
import deck
import handybrawl as hb


def outcomes(hash_str: str) -> list[str]:
    """The sorted hash of every deck the engine offers after the top card of `hash_str` is played.

    The decks are shown before the top card goes to the bottom (that is step 2 of the turn).
    The deck of "do nothing" (the same hash as the start deck) is always among them."""
    return sorted(d.hash_str for d in hb.play_card(deck.Deck(hash_str)))


def status(hash_str: str) -> dict:
    """The life score of the deck: {'hero': float, 'monster': float}."""
    return hb.get_status(deck.Deck(hash_str))
