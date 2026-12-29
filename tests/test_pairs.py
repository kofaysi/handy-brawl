import characters
import deck
import pairs

REAL_PAIRS = pairs.all_pairs()


def test_all_pairs_are_twenty_five_and_hero_major():
    assert len(REAL_PAIRS) == 25
    assert REAL_PAIRS[0] == ('warrior', 'ogre')
    assert REAL_PAIRS[-1] == ('beastmaster', 'verdancy')
    assert len(set(REAL_PAIRS)) == 25


def test_the_sets_come_from_the_implemented_characters(monkeypatch):
    assert pairs.hero_sets() == ['warrior', 'huntress', 'pyromancer', 'werewolf', 'beastmaster']
    assert pairs.monster_sets() == ['ogre', 'vampire', 'spider', 'demon', 'verdancy']
    used = {name for pair in REAL_PAIRS for name in pair}
    assert used == characters.IMPLEMENTED
    monkeypatch.setattr(characters, 'IMPLEMENTED', {'warrior', 'ogre', 'huntress'})
    assert pairs.hero_sets() == ['warrior', 'huntress']
    assert pairs.monster_sets() == ['ogre']
    assert len(pairs.all_pairs()) == 2


def test_every_pair_is_a_full_nine_card_deck_that_validates():
    for pair in REAL_PAIRS:
        h = pairs.order_hash(2026, pair, 0)
        deck.validate_hash(h)
        cards = deck.hash2deck(h)
        assert len(cards) == 9
        assert {face for _, face in cards} == {'A'}
        expected = sorted(characters.CHARACTERS[pair[0]] + characters.CHARACTERS[pair[1]])
        assert sorted(n for n, _ in cards) == expected


def test_orders_are_seeded_and_a_longer_run_extends_a_shorter_one():
    p = ('warrior', 'ogre')
    assert pairs.order_hash(7, p, 3) == pairs.order_hash(7, p, 3)
    assert pairs.order_hash(7, p, 3) != pairs.order_hash(8, p, 3)
    assert pairs.order_hash(7, p, 3) != pairs.order_hash(7, ('huntress', 'vampire'), 3)
    first_five = [pairs.order_hash(7, p, i) for i in range(5)]
    assert len(set(first_five)) == 5
    assert first_five[:3] == [pairs.order_hash(7, p, i) for i in range(3)]


def test_solve_order_reports_a_win_a_miss_and_an_error():
    won = pairs.solve_order(('1A6C', 'shortest', 5, 10))
    assert won['outcome'] == 'win' and won['turns'] == 0 and won['hash'] == '1A6C'
    miss = pairs.solve_order((pairs.order_hash(1, ('warrior', 'ogre'), 0), 'shortest', 1, 3))
    assert miss['outcome'] == 'no_win' and miss['turns'] is None and miss['hero'] is None
    bad = pairs.solve_order(('99A', 'shortest', 5, 10))
    assert bad['outcome'] == 'error' and bad['error']


def test_analyse_counts_add_up_and_is_deterministic():
    args = ([('warrior', 'ogre')], 3, 7, 5, 5, 'shortest', 1, False)
    a = pairs.analyse(*args)
    assert a == pairs.analyse(*args)
    r = a[('warrior', 'ogre')]
    assert r['orders'] == 3 == r['wins'] + r['no_win'] + r['errors']
    assert len(r['turns']) == r['wins'] == len(r['hero'])


def test_workers_do_not_change_the_result():
    two = [('warrior', 'ogre'), ('huntress', 'spider')]
    one_worker = pairs.analyse(two, 2, 7, 5, 5, 'shortest', 1, False)
    two_workers = pairs.analyse(two, 2, 7, 5, 5, 'shortest', 2, False)
    assert one_worker == two_workers


def _fake(results):
    """A stand-in for solve_order that hands out the results in call order (workers=1 calls it in order)."""
    it = iter(results)

    def solve_order(task):
        r = dict(next(it))
        r['hash'] = task[0]
        return r
    return solve_order


def _win(turns, hero):
    return {'outcome': 'win', 'turns': turns, 'hero': hero, 'states': 1}


NO_WIN = {'outcome': 'no_win', 'turns': None, 'hero': None, 'states': 1}


def test_analyse_summarises_wins_with_synthetic_results(monkeypatch):
    monkeypatch.setattr(pairs, 'solve_order', _fake([_win(9, 1.0), _win(7, 0.5), _win(7, 1.5), NO_WIN]))
    r = pairs.analyse([('warrior', 'ogre')], 4, 7, 5, 5, 'shortest', 1, False)[('warrior', 'ogre')]
    assert (r['orders'], r['wins'], r['no_win'], r['errors']) == (4, 3, 1, 0)
    assert r['turns'] == [7, 7, 9]
    assert r['hero'] == sorted(r['hero']) == [0.5, 1.0, 1.5]
    assert r['best']['turns'] == 7 and r['best']['hero'] == 1.5
    assert r['best']['hash'] == pairs.order_hash(7, ('warrior', 'ogre'), 2)


def test_the_best_win_is_the_lowest_index_among_ties(monkeypatch):
    monkeypatch.setattr(pairs, 'solve_order', _fake([_win(7, 1.5), _win(7, 1.5)]))
    r = pairs.analyse([('warrior', 'ogre')], 2, 7, 5, 5, 'shortest', 1, False)[('warrior', 'ogre')]
    assert r['best']['hash'] == pairs.order_hash(7, ('warrior', 'ogre'), 0)


def test_an_error_is_counted_and_the_run_goes_on(monkeypatch):
    err = {'outcome': 'error', 'turns': None, 'hero': None, 'states': None, 'error': 'boom'}
    monkeypatch.setattr(pairs, 'solve_order', _fake([err, _win(5, 1.0)]))
    r = pairs.analyse([('warrior', 'ogre')], 2, 7, 5, 5, 'shortest', 1, False)[('warrior', 'ogre')]
    assert (r['wins'], r['errors'], r['no_win']) == (1, 1, 0)
    assert r['best']['turns'] == 5


def test_a_pair_without_a_win_has_no_best(monkeypatch):
    monkeypatch.setattr(pairs, 'solve_order', _fake([NO_WIN, NO_WIN]))
    r = pairs.analyse([('warrior', 'ogre')], 2, 7, 5, 5, 'shortest', 1, False)[('warrior', 'ogre')]
    assert r['best'] is None and r['turns'] == [] and r['hero'] == []
