"""Guards: study.py compares the menu policies over seeds (reproducible, no time stamps)."""
import study


def test_study_is_deterministic():
    assert study.study([7], 4, ['first', 'active']) == study.study([7], 4, ['first', 'active'])


def test_counts_add_up():
    result = study.study([7], 4, ['first', 'active'])
    assert set(result) == {'first', 'active'}
    for counts in result.values():
        assert counts['games'] == 4
        assert counts['win'] + counts['loss'] + counts['stuck'] + counts['max_turns'] + counts['error'] == 4


def test_two_seeds_add_up_to_twice_the_games():
    result = study.study([7, 8], 3, ['first'])
    assert result['first']['games'] == 6


def test_mean_turns_is_none_without_a_win():
    result = {'first': dict(games=2, win=0, loss=2, stuck=0, max_turns=0, error=0, mean_turns_win=None)}
    assert '| first | 2 | 0 | 2 | 0 | 0 | - |' in study.format_table(result)


def test_format_table_has_one_row_per_policy():
    result = study.study([7], 2)
    lines = study.format_table(result).splitlines()
    assert lines[0].startswith('| Policy')
    assert set(lines[1].replace('|', '').replace('-', '').replace(' ', '')) <= {':'}
    assert [line.split('|')[1].strip() for line in lines[2:]] == ['first', 'last', 'active', 'random']
