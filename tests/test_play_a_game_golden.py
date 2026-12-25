"""The exact stdout of play_a_game.py (ANSI codes included) for a few recorded inputs."""
import json
import os
import subprocess
import sys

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


def test_import_does_not_read_input():
    """Importing play_a_game must not start the dialogue: with stdin closed it still returns 0."""
    from golden.replay import ROOT
    code = f"import sys; sys.path.insert(0, {ROOT!r}); import play_a_game"
    proc = subprocess.run([sys.executable, '-I', '-c', code], stdin=subprocess.DEVNULL,
                          capture_output=True, cwd=ROOT, timeout=60)
    assert proc.returncode == 0, proc.stderr.decode('utf-8', 'replace')
    assert proc.stdout == b''
