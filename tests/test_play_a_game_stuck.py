"""A game that runs into a deck played before ends with a message and the usual summary line."""
import re

import simulate
from golden.replay import run_play_a_game, stdin_for

STUCK_HASH = '2A4A5A6A1A9A7A3A8A'
SUMMARY = re.compile(r"start deck: \w+ length of game: \d+")


def test_stuck_game_ends_with_message_and_summary():
    g = simulate.run(2, 1, 'active', 200, hashes=[STUCK_HASH], progress=False)[0]
    assert g['outcome'] == 'stuck'  # guards the fixture

    code, stdout, stderr = run_play_a_game(stdin_for(g, STUCK_HASH))
    assert code == 0, stderr
    assert 'Every possible deck has been played already' in stdout
    last = stdout.strip().splitlines()[-1]
    assert SUMMARY.search(last), stdout[-500:]
