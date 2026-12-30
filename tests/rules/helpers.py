"""Small helpers for the hand-built rules tests: play the top card of a short deck."""
import cards
import deck
import handybrawl as hb
from cardmodel import EXHAUSTED, HEALTHY, HERO, MONSTER, WOUNDED, card, sec


def outcomes(hash_str: str) -> list[str]:
    """The sorted hash of every deck the engine offers after the top card of `hash_str` is played.

    The decks are shown before the top card goes to the bottom (that is step 2 of the turn).
    The deck of "do nothing" (the same hash as the start deck) is always among them."""
    return sorted(d.hash_str for d in hb.play_card(deck.Deck(hash_str)))


def status(hash_str: str) -> dict:
    """The life score of the deck: {'hero': float, 'monster': float}."""
    return hb.get_status(deck.Deck(hash_str))


def piper(monkeypatch, number, A=None, B=None, C=None, D=None):
    """A made-up Piper hero card (pied-piper-check.md): A and B healthy, C exhausted, D wounded, no rows by default."""
    sections = {
        'A': A or sec('A', HEALTHY),
        'B': B or sec('B', HEALTHY),
        'C': C or sec('C', EXHAUSTED),
        'D': D or sec('D', WOUNDED),
    }
    monkeypatch.setitem(cards.CARDS, number, card(number, 'pied-piper', HERO, **sections))


def monster(monkeypatch, number, A=None, B=None, C=None, D=None):
    """A made-up monster card: A healthy, B wounded, C and D exhausted, no rows by default."""
    sections = {
        'A': A or sec('A', HEALTHY),
        'B': B or sec('B', WOUNDED),
        'C': C or sec('C', EXHAUSTED),
        'D': D or sec('D', EXHAUSTED),
    }
    monkeypatch.setitem(cards.CARDS, number, card(number, 'test-monster', MONSTER, **sections))
