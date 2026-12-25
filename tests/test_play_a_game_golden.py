"""The exact stdout of play_a_game.py (ANSI codes included) for a few recorded inputs."""
import json
import os

import pytest

from golden.replay import run_play_a_game

GOLDEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'golden')
with open(os.path.join(GOLDEN, 'cases.json'), encoding='utf-8') as f:
    NAMES = [c['name'] for c in json.load(f)]


def read(name):
    with open(os.path.join(GOLDEN, name), 'rb') as f:  # bytes: no newline translation
        return f.read().decode('utf-8')


@pytest.mark.parametrize('case', NAMES)
def test_transcript_is_unchanged(case):
    code, out, err = run_play_a_game(read(case + '.in'))
    assert code == 0, err
    assert out == read(case + '.out')
