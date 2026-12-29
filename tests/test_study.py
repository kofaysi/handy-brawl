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


def test_study_with_characters_is_deterministic():
    sets = ('huntress', 'vampire')
    first = study.study([7], 3, ['first', 'active'], characters=sets)
    assert first == study.study([7], 3, ['first', 'active'], characters=sets)
    assert first['first']['games'] == 3


def test_study_of_the_beastmaster_and_the_verdancy_is_deterministic():
    # the study of 2026-12-29: the new sets, with each other and with an old set, every policy
    for sets in (('beastmaster', 'verdancy'), ('beastmaster', 'ogre'), ('huntress', 'verdancy')):
        first = study.study([7], 2, characters=sets)
        assert first == study.study([7], 2, characters=sets), sets
        assert all(c['games'] == 2 and c['error'] == 0 for c in first.values()), sets


def test_the_default_characters_are_the_cards_1_to_9():
    # the study of 2026-12-26 was made with the warrior and the ogre: the default must not change
    assert study.study([7], 3, ['first']) == study.study([7], 3, ['first'], characters=('warrior', 'ogre'))


def test_the_cli_takes_character_sets_and_writes_one_table_for_each(tmp_path):
    out = tmp_path / 'report.md'
    assert study.main(['--seeds', '3', '--decks', '2', '--policies', 'first', '--characters', 'warrior,ogre',
                       'huntress,spider', '--out', str(out)]) == 0
    text = out.read_text(encoding='utf-8')
    assert '### warrior, ogre' in text and '### huntress, spider' in text
    assert text.count('| Policy |') == 2


def test_the_cli_refuses_an_unknown_character_set():
    import pytest
    with pytest.raises(SystemExit) as e:
        study.main(['--seeds', '3', '--decks', '1', '--characters', 'warrior,knight'])
    assert e.value.code == 2
