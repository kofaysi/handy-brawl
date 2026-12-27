"""Guards: every turn is recorded in the visited decks of the game, so the reported start and length are true."""
import simulate


def test_reported_start_and_length_are_true():
    games = simulate.run(2026, 50, 'active', 200, progress=False)
    # a stuck game: its last turn record has no new deck, so the reported length is one less
    wrong = [(g['index'], g['start'], g['turns'], g['reported'])
             for g in games
             if not g['reported']['cyclic']
             and (g['reported']['start'] != g['start']
                  or g['reported']['length'] != g['turns'] - (g['outcome'] == 'stuck'))]
    assert wrong == []
    assert any(not g['reported']['cyclic'] for g in games)


def test_report_game_status_stops_on_a_circle(capsys):
    # the game came back to a deck it had before: the walk stops at the first repeated deck, it does not loop
    import play_a_game
    play_a_game.report_game_status({'6A1A2A': '1A6A2A', '1A6A2A': '6A1A2A'}, '1A6A2A')
    out = capsys.readouterr().out
    assert out.startswith('2 : 1A6A2A : ')
    assert out.strip().endswith("start deck: 6A1A2A length of game: 1")


def test_walk_chain_cuts_a_circle():
    import handybrawl as hb
    assert hb.walk_chain({'A': 'B', 'B': 'A'}, 'A') == (['B', 'A'], True)
    assert hb.walk_chain({'C': 'B', 'B': 'A'}, 'C') == (['A', 'B', 'C'], False)
