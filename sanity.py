"""
The sanity pass: every check that says "the engine still does what it did", one command after the other.

    python sanity.py                 # all steps, stop at the first failure and show its output
    python sanity.py --keep-going    # run all steps even if one fails
    python sanity.py --list          # only print the steps
    python sanity.py --only 3 5      # only these steps (numbers as in --list)
    python sanity.py --timeout 900   # seconds per step (default 900)

The steps (see STEPS): the slow pytest tier, the 4 baselines (compare.py --check and --replay), the reproducibility of
a plain simulation, and a stress run with the cards of all the characters. The mixed decks of the stress run are for
stress only, they are not real decks (a real deck is one hero set against one monster set, 9 cards); they take 1 card
of every character (14 cards). All 63 cards in one deck make single menus with hundreds of thousands of outcomes, and
so do 2 cards of every character (20 cards): werewolf inspire chains in large mixed decks (a werewolf card inspires
allies which inspire or fill a slot in turn) made single menus of more than a million outcomes and 3 GB (measured on
2026-12-29; the cards 1-36 alone do the same on the engine before the Beastmaster), so the step did not finish in
900 s. The pairs of cards within a set are played by the real decks of the other steps.

A step that runs longer than the timeout is killed together with all its sub-processes (simulate.py --verify starts
some) and counts as failed. The output of a step is shown only when it fails.
Exit code: 0 if every step run was green, 1 if one failed or timed out, 2 for a wrong step number.
"""
import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
ALL_CHARACTERS = ('warrior,huntress,pyromancer,werewolf,beastmaster,ogre,vampire,spider,demon,verdancy,assassin,'
                  'tangled-hair,pied-piper,circus-troupe')

# (what it proves, the command without the interpreter)
STEPS = [
    ('slow tier of the tests (solver baseline, mixed decks of all characters)', ['-m', 'pytest', '-m', 'slow', '-q']),
    ('the 4 baselines are reproduced game by game', ['compare.py', '--check']),
    ('every recorded state is reproduced by the engine', ['compare.py', '--replay']),
    ('a plain simulation is byte-identical for every PYTHONHASHSEED',
     ['simulate.py', '--seed', '2026', '--decks', '20', '--policy', 'random', '--verify']),
    ('stress: mixed decks of all 14 characters (1 card each), byte-identical for every PYTHONHASHSEED',
     ['simulate.py', '--seed', '2026', '--decks', '20', '--policy', 'random', '--verify',
      '--characters', ALL_CHARACTERS, '--cards-per-character', '1']),
]


def kill_tree(proc):
    """Kill the process and every process it started (a plain proc.kill() leaves the grandchildren running)."""
    if os.name == 'nt':
        subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
    else:
        import signal
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    proc.kill()


def run_step(argv, timeout, cwd=HERE):
    """
    Run `argv` and return (exit code, output, seconds, timed_out). The exit code is None after a timeout.
    stdout and stderr are in one string, in the order they were written.
    """
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    t0 = time.perf_counter()
    proc = subprocess.Popen(argv, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding='utf-8', errors='replace',
                            start_new_session=(os.name != 'nt'))
    try:
        output, _ = proc.communicate(timeout=timeout)
        return proc.returncode, output, time.perf_counter() - t0, False
    except subprocess.TimeoutExpired:
        kill_tree(proc)
        output, _ = proc.communicate()
        return None, output or '', time.perf_counter() - t0, True


def run_steps(steps, timeout, keep_going=False, out=sys.stdout):
    """Run (number, what, argv) steps; return the list of numbers which failed."""
    failed = []
    for number, what, argv in steps:
        print(f'[{number}] {what}\n    {" ".join(argv[1:])}', file=out, flush=True)
        code, output, seconds, timed_out = run_step(argv, timeout)
        if timed_out:
            print(f'    TIMEOUT after {seconds:.0f}s (killed, with its sub-processes)', file=out, flush=True)
        elif code != 0:
            print(f'    FAILED with exit code {code} ({seconds:.0f}s)', file=out, flush=True)
        else:
            print(f'    ok ({seconds:.0f}s)', file=out, flush=True)
        if timed_out or code != 0:
            failed.append(number)
            print('    --- output ---', file=out)
            print(output.rstrip(), file=out, flush=True)
            if not keep_going:
                break
    return failed


def make_parser():
    p = argparse.ArgumentParser(description='The sanity pass: slow tests, baselines, reproducibility, stress run.')
    p.add_argument('--keep-going', action='store_true', help='run the remaining steps after a failure')
    p.add_argument('--list', action='store_true', help='print the steps and exit')
    p.add_argument('--only', type=int, nargs='+', metavar='N', help='run only these steps')
    p.add_argument('--timeout', type=int, default=900, help='seconds per step before it is killed (default 900)')
    return p


def main(argv=None):
    args = make_parser().parse_args(argv)
    numbered = [(i, what, [PY] + cmd) for i, (what, cmd) in enumerate(STEPS, 1)]
    if args.list:
        for number, what, cmd in numbered:
            print(f'{number}. {what}\n   {" ".join(cmd[1:])}')
        return 0
    if args.only:
        bad = [n for n in args.only if not 1 <= n <= len(numbered)]
        if bad:
            print(f'no such step: {bad}; there are {len(numbered)} steps', file=sys.stderr)
            return 2
        numbered = [s for s in numbered if s[0] in args.only]
    t0 = time.perf_counter()
    failed = run_steps(numbered, args.timeout, args.keep_going)
    total = time.perf_counter() - t0
    if failed:
        print(f'\nSANITY PASS FAILED: step {", ".join(map(str, failed))} ({total:.0f}s)')
        return 1
    print(f'\nSANITY PASS GREEN: {len(numbered)} steps ({total:.0f}s)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
