"""Guards: the current engine must reproduce the recorded baseline in tests/baseline."""
import io

import compare


def test_replay_reproduces_recorded_states():
    out = io.StringIO()
    assert compare.replay(compare.BASELINE_DIR, None, 3, out) == 0, out.getvalue()


def test_check_reproduces_games():
    out = io.StringIO()
    assert compare.check(compare.BASELINE_DIR, None, 3, out) == 0, out.getvalue()
