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


def first_deck_line(out):
    """The line before the first line that starts with {'hero'."""
    lines = out.splitlines()
    first = next(i for i, line in enumerate(lines) if line.startswith("{'hero'"))
    return lines[first - 1]


def test_screen_order_with_the_mark_is_accepted():
    proc, out = run_game('y\n< 5 9 4 8 3 7 2 6 1\n')
    assert 'The accepted hash:  1A6A2A7A3A8A4A9A5A' in out
    extra = [line for line in out.splitlines() if 'screen' in line and 'was read' in line]
    assert len(extra) == 1
    assert out.count('Enter a hash') == 1
    assert 'Welcome to the new game' in out
    assert 'Traceback' not in proc.stderr
    _, reference = run_game('y\n1 6 2 7 3 8 4 9 5\n')
    assert first_deck_line(out) == first_deck_line(reference)


def test_a_pasted_deck_line_gives_the_same_game():
    _, out = run_game('n\n')
    line = first_deck_line(out)
    proc, pasted = run_game('y\n' + line + '\n')
    assert pasted.count('Enter a hash') == 1
    assert first_deck_line(pasted) == line
    assert 'Traceback' not in proc.stderr


def test_a_pasted_menu_line_is_accepted():
    line = '  1 : 5A◼  9A◼  4A◼  8A◼  2A◼  3A◼  7A◼  6A◼  1B◼  (4<-2   ) ( ⟳ 0)'
    proc, out = run_game('y\n' + line + '\n')
    assert 'The accepted hash:  1B6A7A3A2A8A4A9A5A' in out
    assert 'Traceback' not in proc.stderr


def test_bad_screen_input_is_asked_again():
    proc, out = run_game('y\n<\n< 1 1\n1 6 2\n')
    assert out.count('Enter a hash') == 3
    assert 'Each card number can be used only once.' in out
    assert 'Welcome to the new game' in out
    assert 'Traceback' not in proc.stderr
