"""
An application running a Handy Brawl game in terminal according to the Handy Brawl game rules.
There are no means to manipulate the virtual deck of cards such as in the PCIO representation of the game.

The deck is visualised as a list of strings (cards) from right (top card) to left (bottom card).

The application may be a subject to rapid changes in the following weeks.
todo:
    - add missing characters
    - add missing actions and conditions
"""

# from cards import cards
import handybrawl as hb
import sys
import deck
import display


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

start = deck.Deck(start_hash)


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
                       "The cards design and available actions on sections are not displayed.\n" \
                       "Download the cards and the rules from the files section at " \
                       "https://boardgamegeek.com/boardgame/362692/handy-brawl." \

    app_description = "This application is a hobby type of project by Milan Žroutík <zroutik@e.email>."

    instructions = "The hash for a deck is a string consisting of alternating integers and characters [A, B, C, D].\n" \
                   "The physical cards in the physical deck are played from top to bottom. " \
                   "The virtual deck with cards (and their sections) are displayed from right to left.\n" \
                   "Card numbers are represented by integers and the sections of the cards by letters.\n" \
                   "Lower case letters are allowed. Spaces are allowed.\n" \
                   "Missing letters represent the section 'A' of the card.\n" \
                   "    (Spaces between numbers are required in such case.)\n" \
                   "Use card numbers for the warrior and the ogre characters, in the range from 1 to 9.\n" \
                   "The visualisation od the deck (5A◼  9A◼  4A◼  8A◼  3A◼  7A◼  2A◼  6A◼  1A◼)\n " \
                   "and the hash to the deck (1A6A2A7A3A8A4A9A5A) have reversed order of the cards.\n " \
                   "Some examples of a valid hash (top card of the deck first, bottom card of the deck last):\n" \
                   "    - 1A6A2A7A3A8A4A9A5A\n" \
                   "    - 1A 6A 2A 7A 3A 8A 4A 9A 5A\n" \
                   "    - 1 6 2 7 3 8 4 9 5"

    print(app_description)
    print()
    print(game_description)
    print()
    print(instructions)
    print()

    while True:
        input_hash = read_line('Enter a hash for the deck to play '
                               '(start entering the top card first, proceed to the bottom of the deck): ')

        input_hash_cor = deck.normalize_hash(input_hash)

        try:
            deck.validate_hash(input_hash_cor)
        except ValueError as e:
            print(e)
            continue

        print("The accepted hash: ", input_hash_cor)
        return deck.Deck(input_hash_cor)


if 'start_hash' not in locals():
    start_hash = ''

answer = read_line("Do you wish to start a game with your own deck? ([Y]es/no) "
                   "(In case of 'no', you will be served by the deck saved within the script): ") or 'Y'

# or not start_hash
if answer.lower() in {'', 'yes', 'y', 'yeah', 'ano', 'igen'}:
    start = request_deck()

decks_new = None
prev = deck.Deck()
rejected = set()  # menu indexes refused because their deck has been played already in this game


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
    return ''.join(' (' + str(action) + ')' for action in reversed(d.actions))


while True:
    # sort results by their decreasing her status, and increasing monster status

    if not decks_new:
        # initialise at start
        prev = hb.make_copy(start)
        decks_new = [prev]
        new = decks_new[0]
        print("Welcome to the new game with the following deck.")
        life_description = "Each colour represents one of the characters.\n" \
                           "The life status is represented by square symbols:"
        print(life_description)
        print(display.card_status_symbols)
        action_description = "The action is described by card indexes (0, 1,...) and symbols at the and of the line:"
        print(action_description)
        card_action_symbols = dict(
            damage='✱',
            rotate='⟳',
            delay='<-',
            quicken='->',
            flip='↩',
            shield="⛨",
            dodge='X',
            revive='+'
        )
        print(card_action_symbols)
    else:
        decks_new.sort(key=lambda dx: (hb.get_status(dx).get("hero"), -hb.get_status(dx).get("monster")), reverse=True)

        # place the "no change, no action, do nothing" deck first
        for i, deck_new_i in enumerate(decks_new):
            if deck_new_i.actions[0] is None:
                decks_new.insert(0, decks_new.pop(i))
                break

        # decide, if the
        if hb.cards[decks_new[0].cards[0][0]]['header']['type'] == 'monster':
            first_variant_index = min(1, len(decks_new)-1)
        else:
            first_variant_index = 0

        if all(k in rejected for k in range(first_variant_index, len(decks_new))):
            print("Every possible deck has been played already in this game. The game ends here.")
            hb.report_game_status(hb.recreate_game(prev.hash_str))
            break

        # global card_colours, card_status
        for k, deck_k in enumerate(decks_new):
            if k >= first_variant_index:
                s = build_graphical_representation_to_deck(deck_k, actions=True)
                print("{:3d}".format(k), ":", s)

        if (hb.cards[decks_new[0].cards[0][0]]['header']['type'] == 'monster' and len(decks_new) > 2) or \
                (hb.cards[decks_new[0].cards[0][0]]['header']['type'] == 'hero' and len(decks_new) > 1):
            option_number = request_number(minimum=first_variant_index, maximum=len(decks_new) - 1)
        else:
            option_number = first_variant_index
            print("A single outcome evaluated. Proceeding automatically to a new deck...")
            # input("Please confirm by enter...")

        # a copy: the menu stays untouched and the engine may return the played deck itself as an outcome
        new = hb.make_copy(decks_new[option_number])
        new.cards = hb.back_shift(new.cards)

        print('The new deck to play is:')

    s = build_graphical_representation_to_deck(new)
    print(' '*6 + s)

    status = hb.get_status(new)
    print(status)
    if new.hash_str not in hb.game_turns:
        if new != prev:
            hb.game_turns[new.hash_str] = prev.hash_str
        if status.get("hero") == 0 or status.get("monster") == 0:
            game_deck_new = hb.recreate_game(new.hash_str)
            hb.report_game_status(game_deck_new)
            break
        elif status.get("hero") != 0 \
                and status.get("monster") != 0:
            # no win or defeat, and deck changed
            decks_new = hb.play_card(new)
            prev = new
            rejected = set()
    else:
        rejected.add(option_number)
        print("This deck has been played already in this game.")
