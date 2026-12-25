"""A game that runs into a deck played before ends with a message and the usual summary line."""
import os
import re
import subprocess
import sys

import simulate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUCK_HASH = '2A4A5A6A1A9A7A3A8A'
SUMMARY = re.compile(r"start deck: \w+ length of game: \d+")


def test_stuck_game_ends_with_message_and_summary():
    g = simulate.run(2, 1, 'active', 200, hashes=[STUCK_HASH], progress=False)[0]
    assert g['outcome'] == 'stuck'  # guards the fixture

    answers = [str(p) for t in g['log'] if not t['auto'] for p in t['picks']]
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    proc = subprocess.run([sys.executable, os.path.join(ROOT, 'play_a_game.py')],
                          input='y\n' + STUCK_HASH + '\n' + '\n'.join(answers) + '\n', capture_output=True,
                          text=True, encoding='utf-8', env=env, cwd=ROOT, timeout=120)
    assert proc.returncode == 0, proc.stderr
    assert 'Every possible deck has been played already' in proc.stdout
    last = proc.stdout.strip().splitlines()[-1]
    assert SUMMARY.search(last), proc.stdout[-500:]
