"""
An application running a Handy Brawl game in terminal according to the Handy Brawl game rules.
There are no means to manipulate the virtual deck of cards such as in the PCIO representation of the game.

The deck is visualised as a list of strings (cards) from right (top card) to left (bottom card).

The application may be a subject to rapid changes in the following weeks.
todo:
    - add missing characters
    - add missing actions and conditions
"""

import handybrawl as hb
from cards import CARDS
import sys
import deck
import display
import game


# start_hash = '1A6A2A7A3A8A4A9A5A'
# start_hash = '6A7A8A9A1A2A3A4A5A'
# start_hash = '1A2A3A4A5A6A7A8A9A'
# start_hash = '1A2A3A5A4A6A9A7A8A'
# start_hash = '1A2A3A4A6A9A8A5A7A'
start_hash = '1A6A2A7A3A8A4A9A5A'
# start_hash = '1A2B3C4D6A9A8B5C7D'
# start_hash = '1A2A10A15A6A17A8A20A24A'
# start_hash = '1C6C2D7A8A3C5D4D9C'
# start_hash = '1A6A2A8A3A'
# start_hash = '9b2b6d5c'


def read_line(prompt: str) -> str:
    """
    Reads one line from the user. When the input has ended, says so and ends the application.

    :param prompt: the text shown to the user (str)
    :return: the line entered (str)
    """
    try:
        return input(prompt)
    except EOFError:
        print("\nNo more input. Ending the game.")
        sys.exit(1)


def request_number(minimum=1, maximum=1):
    """
    A routine to obtain a choice among the served options/deck variants.

    :param minimum: the minimum for the input (int)
    :param maximum: the maximum for the input (int)
    :return: int
    """
    number = None
    while True:
        try:
            number = int(read_line('Choose deck variant to play: '))
        except ValueError:
            print("An integer number has been expected, please.")
            # better try again... Return to the start of the loop
            continue

        if minimum <= number <= maximum:
            # options was successfully selected!
            # we're ready to exit the loop.
            break
        else:
            print("The supplied number is not in the range of the suggested options.")
            continue
    return number


def request_deck():
    game_description = "This application is simulating the Handy Brawl game designed by Igor Zuber.\n" \
                       "A card overview is required to play the game properly.\n" \
                       "The actions of the card that is played are shown before every menu (one line per row).\n" \
                       "Download the cards and the rules from the files section at " \
                       "https://boardgamegeek.com/boardgame/362692/handy-brawl." \

    app_description = "This application is a hobby type of project by Milan Žroutík <zroutik@e.email>."

    instructions = "The hash for a deck is a string consisting of alternating integers and characters [A, B, C, D].\n" \
                   "The hash is written from the top card to the bottom card.\n" \
                   "The screen shows the deck the other way: the top card is on the right.\n" \
                   "Card numbers are represented by integers and the sections of the cards by letters.\n" \
                   "Lower case letters are allowed. Spaces are allowed.\n" \
                   "Missing letters represent the section 'A' of the card.\n" \
                   "    (Spaces between numbers are required in such case.)\n" \
                   "Use card numbers from 1 to 63, each card once: the warrior 1-5, the ogre 6-9, " \
                   "the huntress 10-14, the vampire 15-18,\n" \
                   "the pyromancer 19-23, the spider 24-27, the werewolf 28-32, the blood demon 33-36,\n" \
                   "the Beastmaster 37-41 (40 and 41 are her animal cards), the Sentient Verdancy 42-45,\n" \
                   "the Assassin 46-50 and the Tangled Hair 51-54 (a real game starts with card 51 at the bottom),\n" \
                   "the Pied Piper 55-59 (59 are the Rats, a monster card) and the Circus Troupe 60-63.\n" \
                   "Some examples of a valid hash (top card of the deck first, bottom card of the deck last):\n" \
                   "    - 1A6A2A7A3A8A4A9A5A\n" \
                   "    - 1A 6A 2A 7A 3A 8A 4A 9A 5A\n" \
                   "    - 1 6 2 7 3 8 4 9 5\n" \
                   "    - 10A6A11A7A12A8A13A9A14A (the huntress and the ogre)\n" \
                   "    - 37A42A38A43A39A44A40A45A41A (the Beastmaster and the Sentient Verdancy)\n" \
                   "    - 46A52A47A53A48A54A49A50A51A (the Assassin and the Tangled Hair)\n" \
                   "    - 55A60A56A61A57A62A58A63A59A (the Pied Piper and the Circus Troupe)\n" \
                   "To type a deck as the screen shows it, start the line with < and write the top card last:\n" \
                   "    - < 5 9 4 8 3 7 2 6 1\n" \
                   "A deck line copied from the screen (the line with the symbols ◼ ⬓ ◻) can be pasted as it is. " \
                   "No < is needed.\n" \
                   "Paste the line after \"The new deck to play is:\" to continue from that point.\n" \
                   "A menu line shows the deck before the top card goes to the bottom."

    print(app_description)
    print()
    print(game_description)
    print()
    print(instructions)
    print()

    while True:
        input_hash = read_line('Enter a hash for the deck to play '
                               '(top card first, or start with < for the order of the screen): ')

        input_hash_cor, screen_order = deck.parse_typed_hash(input_hash)

        try:
            deck.validate_hash(input_hash_cor)
        except ValueError as e:
            print(e)
            continue

        if screen_order:
            print('The deck was read in the screen order (the top card is on the right).')
        print("The accepted hash: ", input_hash_cor)
        return deck.Deck(input_hash_cor)


def build_graphical_representation_to_deck(d, actions=False):
    """
    Builds a graphical representation of the deck.

    :param actions: bool to add actions
    :param d: A deck object
    :return: A string representing the graphical representation of the deck
    """
    return ''.join([display.colour_card_hash(card) for card in reversed(d.cards)]) \
           + (build_actions_to_deck(d) if actions else '')


def build_actions_to_deck(d):
    """
    Builds a string representation of the actions in a deck.

    :param d: A deck object
    :return: A string representing the actions in the deck
    """
    return ''.join(' (' + menu_action_text(action) + ')' for action in reversed(d.actions))


def menu_action_text(action):
    """
    The text of one action of a menu line. The engine marks the rotation that is the reaction of a card
    (Event.reaction): ' ⟳ 2' of a block is shown as 'block ⟳ 2', of a dodge as 'dodge ⟳ 2'. Every event of an
    on-damage row (the Verdancy, p. 35) is marked 'damage': ' + 4' of its heal is shown as 'damage + 4'.
    Any other rotation (the top card ' ⟳ 0', the huntress maneuver ' ⟳ 1') stays as it is.
    """
    reaction = action.reaction
    text = action.text
    return reaction + text if reaction else text


def ask(menu: game.Menu) -> int:
    """The choice of a human: a menu index from the keyboard (game.play() calls it for a real choice only)."""
    return request_number(minimum=menu.lowest, maximum=len(menu.decks) - 1)


def report_game_status(visited, last):
    """Print the chain of a finished game: the visited decks, the last deck, its status, the start deck, the length."""
    chain = hb.walk_chain(visited, last)[0]
    print(len(visited), ':',
          chain[-1], ':',
          hb.get_status(deck.Deck(chain[-1])),
          'start deck:', chain[0],
          'length of game:', len(chain) - 1)


# printed at the start of a game that has a huntress card (a game of the cards 1-9 keeps its legend as it was)
HUNTRESS_LEGEND = (
    "The huntress actions:\n"
    "  arrow N: hit one card of the bottom 3 cards (N = 2: two different cards), shown as ' ✱ card'.\n"
    "  maneuver: rotate another card of the deck (its health does not rise), shown as ' ⟳ card'.\n"
    "  dodge: a card with dodge turns away a hit on itself, shown as 'dodge ⟳ card'.\n"
    "  block: a card with a block turns away a hit on itself, shown as 'block ⟳ card'.\n"
    "  trap: an enemy card that is moved over a card with trap is hit, shown as ' ✱ card'."
)

# printed at the start of a game that has a vampire card (after the huntress legend, if there is one)
VAMPIRE_LEGEND = (
    "The vampire actions:\n"
    "  flip: the card turns over (A <-> C, B <-> D), shown as ' ↩ card'.\n"
    "  inspire: an ally card of your choice plays its own actions; the menu shows what that card did.\n"
    "  resurrect: the closest exhausted ally card turns back to its healthy side, shown as ' + card'.\n"
    "  pull: a card is moved up, towards the top, shown as 'card->place'.\n"
    "  push: a card is moved down, away from the top, shown as 'place<-card'.\n"
    "  Invulnerability: a card with it cannot be targeted or hurt by enemy cards.\n"
    "  Exhaustion: 'if 2+ other allies exhausted -> ...' acts only when 2 or more of the other cards of the "
    "same side are exhausted.\n"
    "  block: a card with a block turns away a hit on itself, shown as 'block ⟳ card'."
)


# printed at the start of a game that has a pyromancer card (after the legends above)
PYROMANCER_LEGEND = (
    "The pyromancer actions:\n"
    "  pay fire N -> ...: a row with a cost. N other cards that show a fire reaction turn over "
    "(shown as 'fire ⟳ card') and then the actions after the arrow can be played. The top card cannot pay for itself.\n"
    "  fireball: damages the two cards next to a card that paid (never the top card), shown as ' ✱ card'.\n"
    "  ablaze: damages every card between two cards that paid (own cards too), shown as ' ✱ card'.\n"
    "  teleport: two cards swap places ('card<->card'): 2 allies, 2 enemies, or 1 ally + 1 enemy.\n"
    "  resurrect: any exhausted card turns back to its healthy side, shown as ' + card'.\n"
    "  A damaged pyromancer card can turn to either of its two exhausted sides: the menu shows both."
)


SPIDER_LEGEND = (
    "The spider actions:\n"
    "  swarm -> ...: when a monster is the top card and spider cards sit directly behind it, the swarm row of each "
    "of them is played before the monster acts, the most distant first. "
    "A spider card that is the top card skips its swarm row.\n"
    "  webs: a hero on top cannot use delay, quicken or teleport while a card with webs is directly behind it.\n"
    "  venom: a hero on top cannot hit, push, pull, maneuver, heal, resurrect or use "
    "fireball/ablaze while a card with venom is directly behind it."
)


WEREWOLF_LEGEND = (
    "The werewolf actions:\n"
    "  A werewolf card shows a sun (a hero) or a moon (a monster) in its active section. The sun sections and the moon "
    "sections are enemies, and the moon sections are enemies of every other monster set.\n"
    "  claws N: damages every enemy card in range N, the most distant first "
    "(a block of a card protects only that card).\n"
    "  The colour of an icon is its target: black = an enemy card, yellow = an own (sun) card, white = any card.\n"
    "  A damaged healthy card may turn to either of its two wounded sections: the menu shows both."
)


DEMON_LEGEND = (
    "The blood demon actions:\n"
    "  if N+ rage on other allies -> ...: the row is played only when the other demon cards show N or more "
    "rage counters (the dots in their health icons; the top card's own dots do not count). "
    "Otherwise the next row is looked at.\n"
    "  void: the closest enemy card that is not exhausted turns to its exhausted side "
    "(shown as ' void card'). No block or dodge can stop it.\n"
    "  death: you lose the game at once (shown as 'DEATH'). No block or dodge can stop it.\n"
    "  claws N: damages every enemy card in range N, the most distant first "
    "(a block of a card protects only that card).\n"
    "  A damaged wounded demon card can turn to either of its two exhausted sections: the menu shows both."
)


VERDANCY_LEGEND = (
    "The Sentient Verdancy actions:\n"
    "  on damage ...: a Verdancy card that is damaged (but not the top card) first plays the actions written after "
    "'on damage', all of them, as if it were the top card (the cards above it are left out); then the damage is done. "
    "The menu shows these actions as 'damage ...'. A block or a dodge that stops the damage stops them too.\n"
    "  claws I / claws II: damages every enemy card at the odd (I) or the even (II) places, counted from the card "
    "after the acting card (place 1), down to the bottom.\n"
    "  claws N: damages every enemy card in range N, the most distant first.\n"
    "  heavy (Weight): an enemy card cannot move it; its own allies can.\n"
    "  A damaged healthy Verdancy card may turn to either of its two wounded sections: the menu shows both."
)


BEASTMASTER_LEGEND = (
    "The Beastmaster actions:\n"
    "  Cards 37-39 are the Beastmaster, cards 40 and 41 her animal cards. An animal card is always exhausted: it is "
    "never damaged, healed or resurrected (a maneuver may rotate it).\n"
    "  slot (an action assist): a placeholder. It may become the action of one 'assist -> ...' row of an animal card "
    "that is not the top card; the action is done by the card with the slot (ranges count from it). It may stay "
    "empty.\n"
    "  assist (cost ⟳ rotate) / assist (cost ↩ flip) -> ...: the animal card pays first: it rotates or flips, shown "
    "as 'assist ⟳ card' / 'assist ↩ card'. 'then ⟳ rotate': the animal card rotates after the action, also when the "
    "action is skipped.\n"
    "  slot (a block or dodge assist) -> ...: the reaction placeholder. It may become the block (card 40) or the "
    "dodge (card 41) of an 'assist -> block' / 'assist -> dodge' of an animal card, then the actions after it are "
    "played. The block protects any own card in range of a hit, the dodge only the card with the slot; the rotate of "
    "the card is shown as 'block ⟳ card' / 'dodge ⟳ card'.\n"
    "  Each animal card assists at most once in a turn. An animal card on top plays only its last row (or none), "
    "never an assist."
)


ASSASSIN_LEGEND = (
    "The assassin actions:\n"
    "  pay dodge N -> ...: a row with a cost. N other cards that show a dodge reaction turn over (shown as "
    "'dodge ⟳ card') and then the actions after the arrow can be played. The top card cannot pay for itself. A dodge "
    "can still turn away a hit on its own card.\n"
    "  backstab: damages the card in front of a card that paid (closer to the top; never the top card), shown as "
    "' ✱ card'. The block of the card does not stop it. Two backstabs need two different cards that paid.\n"
    "  poison: damages any wounded card in the deck (never the top card). The block of the card does not stop it.\n"
    "  skyfall: a card with it that is moved over another card may stop there and damage that card (the block of "
    "that card can stop the damage), then it turns over, shown as 'skyfall ⟳ card'. The rest of the move is lost.\n"
    "  An assassin card has no healthy side: A and B are wounded, C and D exhausted.\n"
    "  A card on its starting side A is not healed again."
)

TANGLED_HAIR_LEGEND = (
    "The tangled hair:\n"
    "  Card 51 is the timer: it is Invulnerable and never changes except by its own rows. In a real game it starts on "
    "the bottom of the deck on side A (the book, p. 40); each turn it is on top it turns A -> B -> D -> C, and on C it "
    "is Death: you lose at once. It counts as exhausted, so you win when 52, 53 and 54 are exhausted.\n"
    "  Wall: an enemy card (a hero) cannot move any card over a card with a Wall (delay, quicken, push, pull). "
    "Teleport can.\n"
    "  A row with the red '!' (mandatory) is played even if it changes nothing but the card itself, shown as "
    "' ⟳ card' or ' ↩ card'.\n"
    "  block: a block that flips the card is shown as 'block ↩ card'."
)

PIPER_LEGEND = (
    "The Pied Piper:\n"
    "  modifier +N / -N (a reaction): before an action with a number (hit, delay, quicken, push, pull, claws) of any "
    "card is resolved you may use the modifier of a Piper card: the number changes by N (never below 0, infinity "
    "stays) and the card rotates, shown as ' ⟳ card' (the modifier of an exhausted side does not rotate). Each card "
    "modifies an action once; each action of a row is modified on its own. An enemy chooses its row before the "
    "modifiers.\n"
    "  hit 0: a hit with the range 0 reaches no card until a modifier raises the number.\n"
    "  hypnosis: an exhausted enemy card of your choice acts for you as an inspired card; your cards are its allies, "
    "and its conditional rows are skipped.\n"
    "  summon the Rats: the Rats card (59) turns to its healthy side B (shown as ' summon card'). The Rats are a "
    "monster card of their own: they start exhausted on side A, you win only when they are exhausted too, and on "
    "side B they are Death."
)

CIRCUS_TROUPE_LEGEND = (
    "The circus troupe:\n"
    "  Every card has a suit (♥ ♦ ♣ ♠). A row starts with a suit: 'if the next Circus card is ♥ -> ...'. The row is "
    "played only if the next closest Circus Troupe card behind the active card shows that suit; with no other Circus "
    "Troupe card behind it no row is played.\n"
    "  block: the block on side A is not followed by a rotate: it stops the damage and nothing more."
)


class Printer(game.Listener):
    """Prints the game to the terminal. The texts and their order are pinned by tests/golden/*.out."""

    def started(self, start):
        print("Welcome to the new game with the following deck.")
        life_description = "Each colour represents one of the characters.\n" \
                           "The life status is represented by square symbols:"
        print(life_description)
        print(display.card_status_symbols)
        action_description = "The action is described by card indexes (0, 1,...) and symbols at the and of the line:"
        print(action_description)
        # the words of the card text (display.action_text); the symbols come from display where they exist there
        card_action_symbols = {name: display.action_symbols.get(name, symbol) for name, symbol in dict(
            hit='✱',
            block='⛨',
            heal='+',
            rotate='⟳',
            delay='<-',
            quicken='->',
            flip='↩',
            dodge='X',
            push='>>',
            pull='<<',
        ).items()}
        print(card_action_symbols)
        if any(CARDS[card[0]].name == 'huntress' for card in start.cards):
            print(HUNTRESS_LEGEND)
        if any(CARDS[card[0]].name == 'vampire' for card in start.cards):
            print(VAMPIRE_LEGEND)
        if any(CARDS[card[0]].name == 'pyromancer' for card in start.cards):
            print(PYROMANCER_LEGEND)
        if any(CARDS[card[0]].name == 'spider' for card in start.cards):
            print(SPIDER_LEGEND)
        if any(CARDS[card[0]].name == 'werewolf' for card in start.cards):
            print(WEREWOLF_LEGEND)
        if any(CARDS[card[0]].name == 'demon' for card in start.cards):
            print(DEMON_LEGEND)
        if any(CARDS[card[0]].name == 'beastmaster' for card in start.cards):
            print(BEASTMASTER_LEGEND)
        if any(CARDS[card[0]].name == 'verdancy' for card in start.cards):
            print(VERDANCY_LEGEND)
        if any(CARDS[card[0]].name == 'assassin' for card in start.cards):
            print(ASSASSIN_LEGEND)
        if any(CARDS[card[0]].name == 'tangled-hair' for card in start.cards):
            print(TANGLED_HAIR_LEGEND)
        if any(CARDS[card[0]].name == 'pied-piper' for card in start.cards):
            print(PIPER_LEGEND)
        if any(CARDS[card[0]].name == 'circus-troupe' for card in start.cards):
            print(CIRCUS_TROUPE_LEGEND)
        self._print_deck(start, hb.get_status(start))

    @staticmethod
    def _print_deck(d, status):
        print(' ' * 6 + build_graphical_representation_to_deck(d))
        print(status)

    def menu_shown(self, menu):
        print(display.describe_card(menu.played.cards[0]))
        print("Menu:")
        for k, deck_k in enumerate(menu.decks):
            if k >= menu.lowest:
                print("{:3d}".format(k), ":", build_graphical_representation_to_deck(deck_k, actions=True))

    def auto_played(self, menu):
        print("A single outcome evaluated. Proceeding automatically to a new deck...")

    def deck_played(self, new, status):
        print('The new deck to play is:')
        self._print_deck(new, status)

    def already_played(self, index):
        print("This deck has been played already in this game.")

    def stuck(self, menu):
        print("Every possible deck has been played already in this game. The game ends here.")
        report_game_status(menu.visited, menu.played.hash_str)

    def finished(self, result):
        if result.outcome in ('win', 'loss'):
            report_game_status(result.visited, result.final.hash_str)


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        # a pipe or a file in a code page without the symbols of the game: print `?` instead of a crash
        sys.stdout.reconfigure(errors='replace')
    start = deck.Deck(start_hash)

    answer = read_line("Do you wish to start a game with your own deck? ([Y]es/no) "
                       "(In case of 'no', you will be served by the deck saved within the script): ") or 'Y'

    # or not start_hash
    if answer.lower() in {'', 'yes', 'y', 'yeah', 'ano', 'igen'}:
        start = request_deck()

    game.play(start, ask, Printer())


if __name__ == '__main__':
    main()
