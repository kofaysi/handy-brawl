"""game.play is the one turn loop: it asks `choose` only for real choices and reports to a listener."""
import deck
import game
import simulate

HASH = '1A6A2A7A3A8A4A9A5A'
STUCK_HASH = '2A3A1A4A8A5A7A9A6A'


def first_candidate(menu):
    return menu.candidates[0]


def test_choose_is_called_only_for_real_choices():
    calls = []

    def choose(menu):
        calls.append(menu)
        assert menu.auto is False
        assert len(menu.candidates) >= 1
        return menu.candidates[0]

    result = game.play(deck.Deck(HASH), choose, max_turns=30)
    assert calls, 'the fixture game must have at least one real choice'
    assert all(m.auto is False and len(m.candidates) >= 1 for m in calls)
    assert result.outcome in ('win', 'loss', 'max_turns', 'stuck')


def test_menu_decks_are_never_mutated():
    seen = []

    def choose(menu):
        seen.append((menu, [d.hash_str for d in menu.decks]))
        return menu.candidates[-1]

    game.play(deck.Deck(HASH), choose, max_turns=30)
    assert seen
    for menu, hashes in seen:
        assert [d.hash_str for d in menu.decks] == hashes


def test_max_turns():
    result = game.play(deck.Deck(HASH), first_candidate, max_turns=3)
    assert result.outcome == 'max_turns'
    assert len(result.turns) == 3


def test_stuck_when_no_candidate_is_left():
    def active(menu):  # the 'active' policy of simulate.choose_option
        return simulate.choose_option('active', None, menu.decks, menu.candidates)

    result = game.play(deck.Deck(STUCK_HASH), active, max_turns=200)
    assert result.outcome == 'stuck'
    # the final deck is the deck the game is stuck on (the one play_a_game.py reports), not a refused outcome
    assert result.final.hash_str == result.turns[-1]['before']


def test_listener_order():
    events = []

    class Recorder(game.Listener):
        def started(self, start):
            events.append('started')

        def menu_shown(self, menu):
            events.append('menu_shown')

        def auto_played(self, menu):
            events.append('auto_played')

        def deck_played(self, new, status):
            events.append('deck_played')

        def already_played(self, index):
            events.append('already_played')

        def stuck(self, menu):
            events.append('stuck')

        def finished(self, result):
            events.append('finished')

    result = game.play(deck.Deck(HASH), first_candidate, Recorder(), max_turns=10)
    assert events[0] == 'started'
    assert events[-1] == 'finished'
    assert events.count('finished') == 1
    # one deck is played per turn (a deck that was played before is played again and reported as such)
    assert events.count('deck_played') == len(result.turns) + events.count('already_played')
    assert events.count('menu_shown') >= events.count('deck_played')


def test_every_menu_is_reported_before_its_deck_is_played():
    events = []

    class Recorder(game.Listener):
        def menu_shown(self, menu):
            events.append(('menu', menu.side, menu.lowest, list(menu.candidates), menu.auto))

        def auto_played(self, menu):
            events.append(('auto', menu.auto))

        def deck_played(self, new, status):
            events.append(('played', sorted(status)))

    game.play(deck.Deck(HASH), first_candidate, Recorder(), max_turns=6)
    kinds = [e[0] for e in events]
    assert kinds[0] == 'menu'
    # every deck played is preceded by a menu (and an auto notice for a single outcome)
    for i, kind in enumerate(kinds):
        if kind == 'played':
            assert kinds[i - 1] in ('menu', 'auto')
        if kind == 'auto':
            assert kinds[i - 1] == 'menu'


def test_order_menu_uses_the_engine_key():
    import handybrawl as hb
    outcomes = hb.play_card(deck.Deck('1A6A2A7A3A'))
    expected = sorted(outcomes, key=hb.menu_key, reverse=True)
    for i, d in enumerate(expected):
        if d.is_pass:
            expected.insert(0, expected.pop(i))
            break
    menu = list(outcomes)
    game.order_menu(menu)
    assert [d.hash_str for d in menu] == [d.hash_str for d in expected]
    assert menu[0].is_pass


def test_is_pass_marks_only_do_nothing():
    import handybrawl as hb
    outcomes = hb.play_card(deck.Deck('1A6A2A'))
    assert [d.is_pass for d in outcomes].count(True) == 1


def test_outcome_of():
    assert game.outcome_of({'hero': 2.0, 'monster': 0.0}) == 'win'
    # book p. 5: all cards exhausted at once is a loss
    assert game.outcome_of({'hero': 0.0, 'monster': 0.0}) == 'loss'
    assert game.outcome_of({'hero': 0.0, 'monster': 1.5}) == 'loss'
    assert game.outcome_of({'hero': 1.0, 'monster': 1.0}) is None


def test_autosolve_uses_the_game_rule():
    # the solver has no copy of the win/loss rule: it calls game.outcome_of
    import autosolve
    assert not hasattr(autosolve, 'outcome')
    assert autosolve.game is game


def test_two_games_do_not_share_visited_decks():
    r1 = game.play(deck.Deck(HASH), first_candidate, max_turns=8)
    before = dict(r1.visited)
    r2 = game.play(deck.Deck(STUCK_HASH), first_candidate, max_turns=8)
    assert r1.visited is not r2.visited
    assert r1.visited == before
    assert r1.visited and r2.visited


def test_a_game_inside_a_game_leaves_the_open_game_alone():
    import autosolve
    import handybrawl as hb
    seen = []

    def choose(menu):
        mine = dict(menu.visited)
        # a solver run and a menu build in the middle of an open game
        game.order_menu(hb.play_card(menu.played))
        if not seen:   # the solver is slow: once is enough
            autosolve.solve('1A6A2A8A3A')
        inner = game.play(deck.Deck(STUCK_HASH), first_candidate, max_turns=3)
        assert inner.visited is not menu.visited
        assert menu.visited == mine
        seen.append(len(mine))
        return menu.candidates[0]

    result = game.play(deck.Deck(HASH), choose, max_turns=8)
    assert seen, 'the fixture game must have a real choice'
    # the games inside did not touch it: the same game with a plain policy has the same visited decks
    assert result.visited == game.play(deck.Deck(HASH), first_candidate, max_turns=8).visited


def test_the_menu_and_the_result_share_the_visited_dict_of_the_game():
    menus = []

    def choose(menu):
        menus.append(menu)
        return menu.candidates[0]

    result = game.play(deck.Deck(HASH), choose, max_turns=10)
    assert menus
    assert all(m.visited is result.visited for m in menus)
    # the start deck is not recorded: a chain walked back from the final deck ends at it
    import handybrawl as hb
    chain, cyclic = hb.walk_chain(result.visited, result.final.hash_str)
    assert cyclic or chain[0] == HASH


def test_hb_has_no_module_level_game_state():
    import handybrawl as hb
    assert not hasattr(hb, 'game_turns')
    assert not hasattr(hb, 'recreate_game')
    assert not hasattr(hb, 'report_game_status')
