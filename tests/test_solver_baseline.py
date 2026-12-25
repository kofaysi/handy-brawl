"""Slow tier: the solver reproduces its recorded results (tests/baseline/solver/).

Skipped by default (pytest.ini: addopts = -m "not slow"); run with `pytest -m slow`.
Re-run the search with the default max-turns and compare it with the file recorded by
`python find_shortest_by_recursion.py --hash <h> --out tests/baseline/solver/solver-<h>.json`.
"""
import glob
import json
import os

import pytest

import find_shortest_by_recursion as solver

BASELINE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'baseline', 'solver')
FILES = sorted(glob.glob(os.path.join(BASELINE_DIR, 'solver-*.json')))


@pytest.mark.slow
@pytest.mark.parametrize('path', FILES, ids=[os.path.basename(p) for p in FILES])
def test_solver_result_is_reproduced(path):
    with open(path, encoding='utf-8') as f:
        recorded = json.load(f)
    assert recorded['max_turns'] == solver.DEFAULT_MAX_TURNS  # the baseline pins the default run
    assert solver.solve(recorded['start'], recorded['max_turns']) == recorded


def test_baseline_files_are_present():
    # fast tier: an empty baseline directory would otherwise pass the slow tier with 0 tests
    assert [os.path.basename(p) for p in FILES] == [
        'solver-1A6A2A7A3A8A4A.json', 'solver-1A6A2A8A3A.json', 'solver-2A6A1A7A3A8A.json']
