"""
The only automated link between play_a_game.py and simulate.py: feed the menu choices recorded by
simulate.py to the real interactive script and require the very same game.
"""
import re

import pytest

import simulate
from golden.replay import picks, run_play_a_game

START_HASH = '1A6A2A7A3A8A4A9A5A'  # the deck saved within play_a_game.py
REPORT = re.compile(r": (\w+) : \{.*\} start deck: (\w+) length of game: (\d+)")
STATUS = re.compile(r"\{'hero': ([\d.]+), 'monster': ([\d.]+)\}")


@pytest.mark.parametrize('policy', ['active', 'random', 'first'])
def test_replayed_choices_give_the_same_game(policy):
    g = simulate.run(7, 1, policy, 200, hashes=[START_HASH], progress=False)[0]
    code, stdout, stderr = run_play_a_game('n\n' + '\n'.join(picks(g)) + '\n')
    assert code == 0, stderr

    lines = stdout.splitlines()
    reports = [m for m in map(REPORT.search, (line for line in lines if 'length of game' in line)) if m]
    assert reports, stdout[-500:]
    report = reports[-1]
    assert report.group(1) == g['final']
    assert report.group(2) == g['reported']['start']
    assert int(report.group(3)) == g['reported']['length']

    # the status line printed after every deck; the first one belongs to the start deck
    statuses = [(float(m.group(1)), float(m.group(2))) for m in map(STATUS.fullmatch, lines) if m]
    assert statuses[1:] == [(t['hero'], t['monster']) for t in g['log'] if 'hero' in t]
