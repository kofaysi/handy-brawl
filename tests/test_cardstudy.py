"""Guards: cardstudy.py replays a winning line and measures which cards and options are used."""
import autosolve
import cardstudy
import deck
import handybrawl as hb
import pairs
import simulate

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


# ---------------------------------------------------------------- the metrics: hand-built records, no engine

def rec(card, section, side, options, picked, real=True, hero_delta=0.0, monster_delta=0.0):
    """A turn record as replay() makes it, written by hand."""
    return {'n': 1, 'actor': f'{card}{section}', 'card': card, 'section': section, 'side': side,
            'real_choice': real, 'picked': picked, 'options': options, 'events': options[picked],
            'hero': 3.0, 'monster': 3.0, 'hero_delta': hero_delta, 'monster_delta': monster_delta}


OPTIONS_2D = [['none'], ['hit'], ['hit', 'move_up'], ['move_down'], ['hit', 'hit']]
RECORDS_2D = [
    rec(2, 'D', 'hero', OPTIONS_2D, 2),                  # picks hit+move_up
    rec(2, 'D', 'hero', OPTIONS_2D, 1),                  # picks hit
    rec(2, 'D', 'hero', [['hit']], 0, real=False),       # played automatically: no choice
]


def test_signature_counts_equal_kinds_and_sorts_them():
    assert cardstudy.signature(['move_up', 'hit']) == 'hit+move_up'
    assert cardstudy.signature(['hit', 'hit']) == 'hit*2'
    assert cardstudy.signature([]) == ''


def test_option_table_counts_offered_and_picked_at_real_choices_only():
    table = cardstudy.option_table(RECORDS_2D)
    entry = table[(2, 'D')]
    assert (entry['plays'], entry['choices']) == (3, 2)
    assert entry['options'] == {
        'none': {'offered': 2, 'picked': 0},
        'hit': {'offered': 2, 'picked': 1},
        'hit+move_up': {'offered': 2, 'picked': 1},
        'move_down': {'offered': 2, 'picked': 0},
        'hit*2': {'offered': 2, 'picked': 0},
    }


def test_family_of_event_codes():
    fam = cardstudy.family_of
    assert [fam(c) for c in ('hit', 'move_down', 'move_up', 'revive', 'rotate', 'flip', 'swap', 'none', 'stay',
                             'void', 'death')] == ['hit', 'delay', 'quicken', 'heal', 'rotate', 'rotate', 'swap',
                                                   'none', 'none', 'other', 'other']
    assert fam('rotate:block') == 'reaction' and fam('flip:assist') == 'reaction' and fam('hit:damage') == 'reaction'


def test_family_table_counts_a_family_once_per_play():
    table = cardstudy.family_table(RECORDS_2D)[(2, 'D')]
    assert table['hit'] == {'offered': 2, 'picked': 2}
    assert table['quicken'] == {'offered': 2, 'picked': 1}
    assert table['delay'] == {'offered': 2, 'picked': 0}
    assert table['none'] == {'offered': 2, 'picked': 0}


def test_dead_option_suspects_need_enough_offers_and_no_pick_and_skip_do_nothing():
    table = cardstudy.family_table(RECORDS_2D)
    assert cardstudy.dead_option_suspects(table, min_offered=2) == [((2, 'D'), 'delay', 2)]
    assert cardstudy.dead_option_suspects(table, min_offered=3) == []
    assert cardstudy.DEAD_OPTION_MIN_OFFERED == 20


EFFECT_RECORDS = [
    rec(6, 'A', 'monster', [['hit']], 0, real=False, hero_delta=-0.5),
    rec(6, 'A', 'monster', [['stay']], 0, real=False),
    rec(6, 'B', 'monster', [['none'], ['rotate']], 0),
    rec(6, 'B', 'monster', [['none'], ['rotate']], 1),
    rec(2, 'A', 'hero', [['none'], ['hit']], 1, monster_delta=-1.5),
    rec(2, 'B', 'hero', [['none'], ['hit']], 1, hero_delta=-1.0, monster_delta=-0.5),
]


def test_effect_table_counts_plays_without_effect_and_life_lost_per_card():
    table = cardstudy.effect_table(EFFECT_RECORDS)
    assert table[6] == {'side': 'monster', 'plays': 4, 'no_effect': 2, 'monster_lost': 0.0, 'hero_lost': 0.5}
    assert table[2] == {'side': 'hero', 'plays': 2, 'no_effect': 0, 'monster_lost': 2.0, 'hero_lost': 1.0}


def test_dead_card_suspects_need_enough_plays_and_a_high_share_without_effect():
    table = cardstudy.effect_table(EFFECT_RECORDS)
    assert cardstudy.dead_card_suspects(table, min_share=0.5, min_plays=4) == [(6, 0.5)]
    assert cardstudy.dead_card_suspects(table, min_share=0.5, min_plays=5) == []
    assert cardstudy.dead_card_suspects(table, min_share=0.6, min_plays=4) == []
    assert (cardstudy.DEAD_CARD_MIN_SHARE, cardstudy.DEAD_CARD_MIN_PLAYS) == (0.9, 20)


def test_effect_share_marks_the_card_that_carries_its_set():
    table = {
        2: {'side': 'hero', 'plays': 9, 'no_effect': 0, 'monster_lost': 5.0, 'hero_lost': 0.0},
        4: {'side': 'hero', 'plays': 9, 'no_effect': 0, 'monster_lost': 1.0, 'hero_lost': 0.0},
        5: {'side': 'hero', 'plays': 9, 'no_effect': 9, 'monster_lost': 0.0, 'hero_lost': 0.0},
        6: {'side': 'monster', 'plays': 9, 'no_effect': 0, 'monster_lost': 0.0, 'hero_lost': 2.0},
    }
    share = cardstudy.effect_share(table, {'warrior': [2, 4, 5], 'ogre': [6, 7]})
    assert share[2]['set'] == 'warrior' and share[2]['dealt'] == 5.0
    assert share[2]['share'] == 5.0 / 6.0 and share[4]['share'] == 1.0 / 6.0 and share[5]['share'] == 0.0
    # 5 of 6 is more than twice the average share (1 of 3)
    assert [c for c in (2, 4, 5) if share[c]['carrying']] == [2]
    # card 7 of the ogre set was never played, so it is absent; the one monster card dealt all the damage of its set
    assert share[6]['share'] == 1.0 and 7 not in share
    assert cardstudy.CARRY_FACTOR == 2.0


def test_action_profile_counts_the_share_of_hero_turns_with_each_family():
    records = {'warrior': [
        rec(2, 'A', 'hero', [['none'], ['hit', 'rotate']], 1),
        rec(4, 'A', 'hero', [['none'], ['move_down']], 1),
        rec(4, 'B', 'hero', [['none'], ['hit']], 1),
        rec(6, 'A', 'monster', [['hit']], 0, real=False),        # a monster turn is not counted
    ]}
    p = cardstudy.action_profile(records)['warrior']
    assert p['turns'] == 3
    assert p['share']['hit'] == 2 / 3 and p['share']['delay'] == 1 / 3 and p['share']['rotate'] == 1 / 3
    assert p['share']['quicken'] == 0.0
    assert p['hit_only'] == 2 / 3   # hit+rotate and hit: nothing but hits and the rotation of the card itself
    assert p['timing'] == 1 / 3     # a delay or a quicken


# ---------------------------------------------------------------- the runner

PAIR_A = ('warrior', 'ogre')
PAIR_B = ('huntress', 'vampire')


def test_study_order_agrees_with_pairs_solve_order_and_keeps_the_line():
    start = pairs.order_hash(2026, PAIR_A, 0)
    task = (start, 'shortest', 1000, 60)
    plain = pairs.solve_order(task)
    studied = cardstudy.study_order(task)
    assert plain['outcome'] == studied['outcome'] == 'win'
    for key in ('hash', 'turns', 'hero', 'states'):
        assert studied[key] == plain[key]
    assert studied['chain'][0] == start and len(studied['chain']) == studied['turns'] + 1
    assert len(studied['records']) == studied['turns']
    assert studied['records'][-1]['hero'] == studied['hero']


def test_study_order_reports_a_miss_without_records_and_an_error():
    missed = cardstudy.study_order((pairs.order_hash(2026, PAIR_A, 0), 'shortest', 5, 3))   # 3 turns: no win
    assert missed['outcome'] == 'no_win' and missed['records'] == [] and missed['chain'] == []
    broken = cardstudy.study_order(('not a deck', 'shortest', 5, 3))
    assert broken['outcome'] == 'error' and broken['records'] == [] and 'error' in broken


def test_analyse_gives_the_same_json_for_one_and_two_workers():
    one = cardstudy.analyse([PAIR_A, PAIR_B], 2, 2026, 1000, 60, 'shortest', 1, progress=False)
    two = cardstudy.analyse([PAIR_A, PAIR_B], 2, 2026, 1000, 60, 'shortest', 2, progress=False)
    assert list(one) == [PAIR_A, PAIR_B] and all(len(v) == 2 for v in one.values())
    assert simulate.canonical_json(cardstudy.to_json_data(one, 2, 2026, 1000, 60, 'shortest')) == \
        simulate.canonical_json(cardstudy.to_json_data(two, 2, 2026, 1000, 60, 'shortest'))
    assert one[PAIR_A][0]['hash'] == pairs.order_hash(2026, PAIR_A, 0)
