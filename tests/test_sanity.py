"""sanity.py: the runner reports exit codes faithfully and kills a step (and its children) that runs too long."""
import io
import sys

import pytest

import sanity


def _py(code):
    return [sys.executable, '-c', code]


def test_the_steps_are_the_five_commands_of_the_sanity_pass():
    commands = [' '.join(cmd) for _, cmd in sanity.STEPS]
    assert len(commands) == 5
    assert commands[0] == '-m pytest -m slow -q'
    assert commands[1] == 'compare.py --check' and commands[2] == 'compare.py --replay'
    assert commands[3].endswith('--policy random --verify')
    assert '--cards-per-character 1' in commands[4]
    assert all(name in commands[4] for name in sanity.ALL_CHARACTERS.split(','))


def test_run_step_returns_exit_code_and_both_streams():
    code, output, _, timed_out = sanity.run_step(
        _py('import sys; print("out"); print("err", file=sys.stderr); sys.exit(3)'), 30)
    assert (code, timed_out) == (3, False)
    assert 'out' in output and 'err' in output


def test_run_step_kills_a_step_that_takes_too_long():
    code, _, seconds, timed_out = sanity.run_step(_py('import time; time.sleep(60)'), 1)
    assert timed_out and code is None
    assert seconds < 30


def test_run_step_kills_the_children_of_the_step_too(tmp_path):
    marker = tmp_path / 'child-alive.txt'
    child = f'import time; time.sleep(4); open({str(marker)!r}, "w").write("alive")'
    parent = ('import subprocess, sys, time; '
              f'subprocess.Popen([sys.executable, "-c", {child!r}]); time.sleep(60)')
    _, _, _, timed_out = sanity.run_step(_py(parent), 1)
    assert timed_out
    import time
    time.sleep(6)   # the child would have written its marker by now if it had survived
    assert not marker.exists()


def test_run_steps_stops_at_the_first_failure_unless_keep_going():
    steps = [(1, 'green', _py('pass')), (2, 'red', _py('import sys; print("boom"); sys.exit(1)')),
             (3, 'never', _py('pass'))]
    out = io.StringIO()
    assert sanity.run_steps(steps, 30, out=out) == [2]
    assert 'boom' in out.getvalue() and '[3]' not in out.getvalue()
    out = io.StringIO()
    assert sanity.run_steps(steps, 30, keep_going=True, out=out) == [2]
    assert '[3]' in out.getvalue()


def test_main_list_and_wrong_step_number(capsys):
    assert sanity.main(['--list']) == 0
    assert '--cards-per-character 1' in capsys.readouterr().out
    assert sanity.main(['--only', '9']) == 2


def test_main_exit_code_follows_the_steps(monkeypatch):
    monkeypatch.setattr(sanity, 'STEPS', [('green', ['-c', 'pass'])])
    assert sanity.main([]) == 0
    monkeypatch.setattr(sanity, 'STEPS', [('red', ['-c', 'import sys; sys.exit(1)'])])
    assert sanity.main([]) == 1
    monkeypatch.setattr(sanity, 'STEPS', [('slow', ['-c', 'import time; time.sleep(60)'])])
    assert sanity.main(['--timeout', '1']) == 1


@pytest.mark.parametrize('flag', ['--keep-going'])
def test_main_accepts_keep_going(flag, monkeypatch):
    monkeypatch.setattr(sanity, 'STEPS', [('green', ['-c', 'pass'])])
    assert sanity.main([flag]) == 0
