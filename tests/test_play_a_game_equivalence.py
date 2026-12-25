"""
The only automated link between play_a_game.py and simulate.py: feed the menu choices recorded by
simulate.py to the real interactive script and require the very same game.
"""
import os
import re
import subprocess
import sys

import pytest

import simulate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START_HASH = '1A6A2A7A3A8A4A9A5A'  # the deck saved within play_a_game.py
REPORT = re.compile(r": (\w+) : \{.*\} start deck: (\w+) length of game: (\d+)")
STATUS = re.compile(r"\{'hero': ([\d.]+), 'monster': ([\d.]+)\}")


@pytest.mark.parametrize('policy', ['active', 'random', 'first'])
def test_replayed_choices_give_the_same_game(policy):
    g = simulate.run(7, 1, policy, 200, hashes=[START_HASH], progress=False)[0]
    answers = [str(p) for t in g['log'] if not t['auto'] for p in t['picks']]

    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    proc = subprocess.run([sys.executable, os.path.join(ROOT, 'play_a_game.py')],
                          input='n\n' + '\n'.join(answers) + '\n', capture_output=True,
                          text=True, encoding='utf-8', env=env, cwd=ROOT, timeout=120)
    assert proc.returncode == 0, proc.stderr

    lines = proc.stdout.splitlines()
    reports = [m for m in map(REPORT.search, (l for l in lines if 'length of game' in l)) if m]
    assert reports, proc.stdout[-500:]
    report = reports[-1]
    assert report.group(1) == g['final']
    assert report.group(2) == g['reported']['start']
    assert int(report.group(3)) == g['reported']['length']

    # the status line printed after every deck; the first one belongs to the start deck
    statuses = [(float(m.group(1)), float(m.group(2))) for m in map(STATUS.fullmatch, lines) if m]
    assert statuses[1:] == [(t['hero'], t['monster']) for t in g['log'] if 'hero' in t]
