"""Input handling of the interactive script play_a_game.py, run as a sub-process."""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def run_game(stdin):
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    proc = subprocess.run([sys.executable, os.path.join(ROOT, 'play_a_game.py')], input=stdin,
                          capture_output=True, text=True, encoding='utf-8', env=env, cwd=ROOT, timeout=120)
    return proc, ANSI.sub('', proc.stdout)


def test_own_deck_is_accepted():
    proc, out = run_game('y\n5 9 4 8 3 7 2 6 1\n')
    assert 'Welcome to the new game' in out
    assert 'start the application over' not in out
    assert 'Traceback' not in proc.stderr


def test_invalid_hash_is_asked_again():
    proc, out = run_game('y\n1A1A\nxyz\n1 6 2 7 3 8 4 9 5\n')
    assert out.count('Enter a hash') == 3
    assert 'Welcome to the new game' in out
    assert 'Traceback' not in proc.stderr


def test_end_of_input_at_menu_is_clean():
    proc, out = run_game('n\n')
    assert proc.returncode == 1
    assert 'Traceback' not in proc.stderr
    assert 'No more input' in out


def test_end_of_input_at_first_prompt_is_clean():
    proc, out = run_game('')
    assert proc.returncode == 1
    assert 'Traceback' not in proc.stderr
    assert 'No more input' in out


def test_menu_number_equal_to_menu_size_is_rejected():
    proc, out = run_game('n\n')
    indexes = [int(m.group(1)) for m in re.finditer(r'^\s*(\d+) :', out, re.MULTILINE)]
    assert indexes
    proc, out = run_game(f'n\n{max(indexes) + 1}\n')
    assert 'not in the range' in out
    assert 'IndexError' not in proc.stderr
