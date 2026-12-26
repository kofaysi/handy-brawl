"""Shared helpers: feed the menu choices recorded by simulate.py to the interactive play_a_game.py."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def picks(game):
    """The menu answers of a simulated game, one string per prompt that was not decided automatically."""
    return [str(p) for t in game['log'] if not t['auto'] for p in t['picks']]


def stdin_for(game, start_hash=None):
    """stdin for play_a_game.py: the saved deck ('n') or the given start deck ('y' + hash), then the picks."""
    head = 'n\n' if start_hash is None else f'y\n{start_hash}\n'
    return head + '\n'.join(picks(game)) + '\n'


def run_play_a_game(stdin):
    """Run play_a_game.py with the given stdin text. Returns (returncode, stdout, stderr) as text.

    The pipes are read as bytes and decoded by hand; line ends are normalised to \\n because the child
    process translates them to \\r\\n on Windows only. Nothing else is touched (ANSI codes are kept).
    """
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    proc = subprocess.run([sys.executable, os.path.join(ROOT, 'play_a_game.py')],
                          input=stdin.encode('utf-8'), capture_output=True, env=env, cwd=ROOT, timeout=120)

    def norm(b):
        return b.decode('utf-8').replace('\r\n', '\n')

    return proc.returncode, norm(proc.stdout), norm(proc.stderr)
