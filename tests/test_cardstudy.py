"""Guards: cardstudy.py replays a winning line and measures which cards and options are used."""
import autosolve
import cardstudy
import deck
import handybrawl as hb

# A hand-made game: three cards, a win in 5 turns with 2.0 hero life (see test_autosolve.py, checked there
# against a plain search that has no visited set).
TINY = '1A6A2A'


def test_replay_gives_one_record_per_turn_of_the_line():
    sol = autosolve.solve(TINY, 'shortest')
    records = cardstudy.replay(TINY, sol.chain)
    assert len(records) == sol.turns == 5
    assert [r['n'] for r in records] == [1, 2, 3, 4, 5]
    # the last turn wins: the monster has no life left, the hero keeps what the solution says
    assert records[-1]['monster'] == 0
    assert records[-1]['hero'] == sol.hero == 2.0
    # the first card played is the top card of the start deck
    assert records[0]['actor'] == '1A'
    assert (records[0]['card'], records[0]['section']) == (1, 'A')


def test_replay_record_keys_and_choices_are_consistent():
    sol = autosolve.solve(TINY, 'shortest')
    for r in cardstudy.replay(TINY, sol.chain):
        assert set(r) == {'n', 'actor', 'card', 'section', 'side', 'real_choice', 'picked', 'options', 'events',
                          'hero', 'monster', 'hero_delta', 'monster_delta'}
        assert r['side'] in ('hero', 'monster')
        assert 0 <= r['picked'] < len(r['options'])
        # an option is the list of the event kinds of one menu entry; `events` are those of the picked one
        assert r['events'] == r['options'][r['picked']]
        assert all(isinstance(kind, str) for option in r['options'] for kind in option)
        # a real choice needs more than one outcome to pick from (the monster may not "do nothing": 2 are not enough)
        if r['real_choice']:
            assert len(r['options']) > (2 if r['side'] == 'monster' else 1)
        assert isinstance(r['real_choice'], bool)


def test_replay_life_changes_add_up_from_the_start_status():
    sol = autosolve.solve(TINY, 'shortest')
    records = cardstudy.replay(TINY, sol.chain)
    start = hb.get_status(deck.Deck(TINY))
    assert start['hero'] + sum(r['hero_delta'] for r in records) == records[-1]['hero']
    assert start['monster'] + sum(r['monster_delta'] for r in records) == records[-1]['monster']


def test_replay_final_status_equals_the_solution():
    sol = autosolve.solve('1A6A2A8A3A', 'shortest')
    records = cardstudy.replay('1A6A2A8A3A', sol.chain)
    assert len(records) == sol.turns
    assert (records[-1]['hero'], records[-1]['monster']) == (sol.hero, sol.monster)
