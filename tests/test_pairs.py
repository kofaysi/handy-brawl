import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import characters
import deck
import pairs

REAL_PAIRS = pairs.all_pairs()


def test_all_pairs_are_forty_nine_and_hero_major():
    assert len(REAL_PAIRS) == 49
    assert REAL_PAIRS[0] == ('warrior', 'ogre')
    assert REAL_PAIRS[-1] == ('pied-piper', 'circus-troupe')
    assert len(set(REAL_PAIRS)) == 49


def test_the_sets_come_from_the_implemented_characters(monkeypatch):
    assert pairs.hero_sets() == ['warrior', 'huntress', 'pyromancer', 'werewolf', 'beastmaster',
                                    'assassin', 'pied-piper']
    assert pairs.monster_sets() == ['ogre', 'vampire', 'spider', 'demon', 'verdancy',
                                      'tangled-hair', 'circus-troupe']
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


def test_the_piper_is_a_hero_set_with_the_rats_and_the_circus_troupe_a_monster_set():
    # book p. 41: the Piper set is 4 hero cards and the Rats, a monster card. pairs.py classifies a set by its first
    # card
    # (55, a hero), and every card of both sets is in the deck, so the Rats are in every deck of the Piper (as the
    # werewolf's moon sections); the Piper pairs with every monster set, the Circus Troupe with every hero set.
    assert 'pied-piper' in pairs.hero_sets() and 'circus-troupe' in pairs.monster_sets()
    assert [pair for pair in REAL_PAIRS if 'pied-piper' in pair] == [('pied-piper', m) for m in pairs.monster_sets()]
    assert [pair for pair in REAL_PAIRS if 'circus-troupe' in pair] == [(h, 'circus-troupe') for h in pairs.hero_sets()]
    for pair in (('pied-piper', 'circus-troupe'), ('pied-piper', 'ogre')):
        numbers = sorted(n for n, _ in deck.hash2deck(pairs.order_hash(2026, pair, 0)))
        assert {55, 56, 57, 58, 59} <= set(numbers) and len(numbers) == 9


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


# ---------------------------------------------------------------- the table and the command line

WIN_RESULT = {'orders': 8, 'wins': 2, 'no_win': 6, 'errors': 0, 'turns': [20, 30], 'hero': [0.5, 1.5],
              'best': {'hash': '1A6A', 'turns': 20, 'hero': 1.5}}
NO_WIN_RESULT = {'orders': 8, 'wins': 0, 'no_win': 8, 'errors': 0, 'turns': [], 'hero': [], 'best': None}


def _table(result, orders=8):
    return pairs.format_table(result, orders, 1000, 60, 'shortest')


def test_table_row_for_a_pair_with_wins():
    text = _table({('warrior', 'ogre'): WIN_RESULT})
    assert '| warrior | ogre | 9 | 8 | 2 | 25.0% | 20 | 25.0 | 1.5 | `1A6A` |' in text
    assert text.startswith('Pairs of a hero set and a monster set. 8 random start orders per pair; '
                           'beam search, width 1000, at most 60 turns, objective shortest.')


def test_table_row_for_a_pair_without_a_win_never_says_unwinnable():
    text = _table({('warrior', 'ogre'): NO_WIN_RESULT})
    assert '| warrior | ogre | 9 | 8 | 0 | no win found in 8 orders | - | - | - | - |' in text
    assert 'unwinnable' not in text
    assert 'lower bound' in text and '60 turns' in text


def test_errors_column_only_when_there_are_errors():
    assert 'Errors' not in _table({('warrior', 'ogre'): WIN_RESULT})
    with_error = dict(WIN_RESULT, errors=1, no_win=5)
    text = _table({('warrior', 'ogre'): with_error, ('huntress', 'ogre'): WIN_RESULT})
    assert '| Errors |' in text
    assert text.splitlines()[2].count('|') == text.splitlines()[4].count('|')   # header and rows have the same columns
    assert '| 1 |' in text


def test_the_table_text_has_no_time_or_host():
    result = {('warrior', 'ogre'): WIN_RESULT, ('huntress', 'ogre'): NO_WIN_RESULT}
    text = _table(result)
    assert text == _table(result)
    assert not re.search(r'\b(time|seconds|ms)\b', text)
    assert str(datetime.date.today().year) not in text


def _run(tmp_path, name, workers):
    md, js = tmp_path / f'{name}.md', tmp_path / f'{name}.json'
    code = pairs.main(['--orders', '2', '--beam-width', '5', '--max-depth', '5', '--pairs', 'warrior,ogre',
                       'huntress,spider', '--workers', str(workers), '--out', str(md), '--json', str(js)])
    assert code == 0
    return md, js


def test_cli_writes_markdown_and_json_and_is_byte_identical_for_two_worker_counts(tmp_path):
    a_md, a_json = _run(tmp_path, 'a', 1)
    b_md, b_json = _run(tmp_path, 'b', 2)
    assert a_md.read_bytes() == b_md.read_bytes()
    assert a_json.read_bytes() == b_json.read_bytes()
    lines = a_md.read_text(encoding='utf-8').splitlines()
    assert len([line for line in lines if line.startswith(('| warrior', '| huntress'))]) == 2
    data = json.loads(a_json.read_text(encoding='utf-8'))
    assert set(data['pairs']) == {'warrior,ogre', 'huntress,spider'}
    assert len(data['pairs']['warrior,ogre']) == 2 and data['parameters']['orders'] == 2


@pytest.mark.parametrize('argv', [
    ['--pairs', 'warrior,knight'],
    ['--pairs', 'ogre,warrior'],
    ['--pairs', 'warrior,ogre', 'warrior,ogre'],
    ['--pairs', 'warrior'],
    ['--orders', '0'],
    ['--beam-width', '0'],
    ['--max-depth', '0'],
    ['--workers', '0'],
])
def test_the_cli_refuses_bad_arguments(argv, capsys):
    with pytest.raises(SystemExit) as exc:
        pairs.main(argv)
    assert exc.value.code == 2
    err = capsys.readouterr().err
    assert 'error' in err and 'Traceback' not in err


def test_the_text_is_the_same_under_another_hash_seed(tmp_path):
    root = Path(__file__).resolve().parent.parent
    texts = []
    for hash_seed in ('0', '4242'):
        out = tmp_path / f'out-{hash_seed}.md'
        subprocess.run([sys.executable, str(root / 'pairs.py'), '--orders', '2', '--beam-width', '5',
                        '--max-depth', '5', '--pairs', 'warrior,ogre', '--workers', '1', '--out', str(out)],
                       env=dict(os.environ, PYTHONHASHSEED=hash_seed), check=True, cwd=root,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        texts.append(out.read_bytes())
    assert texts[0] == texts[1]


# ---------------------------------------------------------------- the state cap is not a "no win"

def test_a_search_stopped_by_the_state_cap_is_marked_capped(monkeypatch):
    h = pairs.order_hash(1, ('warrior', 'ogre'), 0)
    monkeypatch.setattr(pairs, 'MAX_STATES', 50)
    capped = pairs.solve_order((h, 'shortest', 1000, 60))
    assert capped['outcome'] == 'no_win' and capped['capped'] is True
    monkeypatch.setattr(pairs, 'MAX_STATES', 1_000_000)
    assert pairs.solve_order((h, 'shortest', 1, 3))['capped'] is False


def test_the_summary_counts_capped_searches(monkeypatch):
    capped = dict(NO_WIN, capped=True)
    monkeypatch.setattr(pairs, 'solve_order', _fake([capped, dict(NO_WIN, capped=False), _win(5, 1.0)]))
    r = pairs.analyse([('warrior', 'ogre')], 3, 7, 5, 5, 'shortest', 1, False)[('warrior', 'ogre')]
    assert r['capped'] == 1


def test_the_note_names_the_state_cap_only_when_a_search_hit_it():
    assert 'cap' not in _table({('warrior', 'ogre'): NO_WIN_RESULT})
    text = _table({('warrior', 'ogre'): dict(NO_WIN_RESULT, capped=3)})
    assert 'cap' in text and '3 searches' in text


# ---------------------------------------------------------------- the deferred minors of the final review

def test_more_workers_than_the_platform_allows_are_clamped():
    # ProcessPoolExecutor refuses more than 61 workers on Windows: a big machine must not crash
    r = pairs.analyse([('warrior', 'ogre')], 1, 7, 5, 5, 'shortest', 100, False)
    assert r[('warrior', 'ogre')]['orders'] == 1


def test_a_pair_where_every_order_failed_does_not_claim_a_search():
    all_failed = dict(NO_WIN_RESULT, no_win=0, errors=8)
    text = _table({('warrior', 'ogre'): all_failed})
    assert 'no order could be searched' in text and 'no win found in 8 orders' not in text
    some_failed = dict(NO_WIN_RESULT, no_win=6, errors=2)
    assert 'no win found in 6 orders' in _table({('warrior', 'ogre'): some_failed})


def test_best_follows_the_objective(monkeypatch):
    two_wins = [_win(7, 0.5), _win(9, 1.5)]
    for objective, turns in (('shortest', 7), ('safest', 9)):
        monkeypatch.setattr(pairs, 'solve_order', _fake(two_wins))
        r = pairs.analyse([('warrior', 'ogre')], 2, 7, 5, 5, objective, 1, False)[('warrior', 'ogre')]
        assert r['best']['turns'] == turns


def test_the_text_is_grammatical_for_a_count_of_one():
    text = pairs.format_table({('warrior', 'ogre'): dict(NO_WIN_RESULT, orders=1, no_win=1)}, 1, 1000, 1, 'shortest')
    assert 'no win found in 1 order |' in text
    assert '1 random start order per pair' in text and 'at most 1 turn,' in text
    assert 'longer than 1 turn are' in text
