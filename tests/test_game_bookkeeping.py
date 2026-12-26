"""Guards: every turn is recorded in game_turns, so the reported start deck and length are the real ones."""
import os
import subprocess
import sys

import simulate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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


def test_recreate_game_stops_on_a_circle():
    code = ("import handybrawl as hb\n"
            "hb.game_turns = {'A': 'B', 'B': 'A'}\n"
            "print(hb.recreate_game('A'))\n")
    proc = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True, timeout=5)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "['B', 'A']"


def test_walk_chain_cuts_a_circle():
    import handybrawl as hb
    assert hb.walk_chain({'A': 'B', 'B': 'A'}, 'A') == (['B', 'A'], True)
    assert hb.walk_chain({'C': 'B', 'B': 'A'}, 'C') == (['A', 'B', 'C'], False)
