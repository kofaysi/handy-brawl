"""
A stopwatch for the engine, with a check that the behaviour did not change.

Three fixed workloads are timed (best of N runs). For each one a digest of the result is stored as well:
if the digest differs from an earlier label, the engine does not give the same results any more, and the
speed numbers mean nothing.

Examples:
    python bench.py --label start --repeat 3
    python bench.py --label after-task-1 --repeat 3 --against start
    python bench.py --table start after-task-1 after-task-2

Results go to results/bench-<label>.json (git ignores them: the numbers belong to one PC).
Exit code: 0, except 2 for an unknown label.
"""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time

import autosolve
import simulate

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT_DIR = 'results'
SAME_LIMIT = 0.03  # a change smaller than 3 % is "same"


def _simulate20():
    return simulate.run(2026, 20, 'random', 200, progress=False)


def _solve5(objective):
    return lambda: autosolve.solve('1A6A2A7A3A', objective)


WORKLOADS = {
    'simulate20': _simulate20,
    'solve5_shortest': _solve5('shortest'),
    'solve5_safest': _solve5('safest'),
}


def best_of(repeat, fn):
    """The smallest wall-clock time (seconds) of `repeat` calls of `fn`."""
    best = None
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        elapsed = time.perf_counter() - t0
        if best is None or elapsed < best:
            best = elapsed
    return best


def _plain(result):
    if hasattr(result, 'to_dict'):
        return result.to_dict()
    return result


def digest(result):
    """SHA-256 of the canonical JSON of a result (a Solution, or a list of game dicts)."""
    text = json.dumps(_plain(result), ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def factor_text(new, old):
    """How the speed changed from `old` seconds to `new` seconds, in words."""
    if old <= 0 or new <= 0 or abs(old / new - 1) < SAME_LIMIT:
        return 'same (within 3 %)'
    ratio = old / new
    if ratio > 1:
        return f'{ratio:.2f}x faster'
    return f'{1 / ratio:.2f}x slower'


def git_commit():
    try:
        out = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=HERE, capture_output=True, text=True)
        return out.stdout.strip() or None
    except OSError:
        return None


def result_path(out_dir, label):
    return os.path.join(out_dir, f'bench-{label}.json')


def load(out_dir, label):
    """The saved result of a label, or None."""
    path = result_path(out_dir, label)
    if not os.path.exists(path):
        return None
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def measure(repeat, only=None):
    results = {}
    for name, fn in WORKLOADS.items():
        if only and name != only:
            continue
        last = []
        seconds = best_of(repeat, lambda last=last, fn=fn: last.append(fn()))
        results[name] = {'seconds': seconds, 'digest': digest(last[-1])}
    return results


def print_report(label, results, reference, against):
    print(f'{"workload":<18}| {"seconds":>8} | {"factor against " + str(against):<32}| digest same?')
    for name, r in results.items():
        factor, same = '-', '-'
        old = reference['workloads'].get(name) if reference else None
        if old:
            factor = factor_text(r['seconds'], old['seconds'])
            same = 'yes' if r['digest'] == old['digest'] else 'NO: BEHAVIOUR CHANGED'
        print(f'{name:<18}| {r["seconds"]:>8.2f} | {factor:<32}| {same}')


def print_table(out_dir, labels):
    data = [load(out_dir, label) for label in labels]
    missing = [label for label, d in zip(labels, data, strict=True) if d is None]
    if missing:
        print(f'Unknown label: {", ".join(missing)}', file=sys.stderr)
        return 2
    print('| workload | ' + ' | '.join(labels) + ' |')
    print('|---|' + '---|' * len(labels))
    for name in WORKLOADS:
        cells = []
        ref = data[0]['workloads'].get(name)
        for i, d in enumerate(data):
            r = d['workloads'].get(name)
            if r is None:
                cells.append('-')
            elif i == 0:
                cells.append(f'{r["seconds"]:.2f} s')
            else:
                text = f'{r["seconds"]:.2f} s, {factor_text(r["seconds"], ref["seconds"])}'
                if r['digest'] != ref['digest']:
                    text += ' (BEHAVIOUR CHANGED)'
                cells.append(text)
        print(f'| {name} | ' + ' | '.join(cells) + ' |')
    first = data[0]
    print(f'\nMachine: {first.get("platform")}, Python {first.get("python")}.')
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description='Time the engine and check that its results did not change.')
    parser.add_argument('--label', help='name of this measurement, saved as bench-<label>.json')
    parser.add_argument('--repeat', type=int, default=3, help='runs per workload; the best time counts')
    parser.add_argument('--against', help='label of an earlier measurement to compare with')
    parser.add_argument('--only', choices=sorted(WORKLOADS), help='run one workload only')
    parser.add_argument('--out-dir', default=DEFAULT_OUT_DIR, help='where the results are stored')
    parser.add_argument('--table', nargs='+', metavar='LABEL', help='print a markdown table of saved labels')
    args = parser.parse_args(argv)

    if args.table:
        return print_table(args.out_dir, args.table)
    if not args.label:
        parser.error('--label is required (or use --table)')
    reference = None
    if args.against:
        reference = load(args.out_dir, args.against)
        if reference is None:
            print(f'Unknown label: {args.against}', file=sys.stderr)
            return 2

    results = measure(args.repeat, args.only)
    os.makedirs(args.out_dir, exist_ok=True)
    with open(result_path(args.out_dir, args.label), 'w', encoding='utf-8') as f:
        json.dump({'label': args.label, 'repeat': args.repeat, 'commit': git_commit(),
                   'python': platform.python_version(), 'platform': platform.platform(),
                   'workloads': results}, f, indent=1, sort_keys=True)
    print_report(args.label, results, reference, args.against)
    return 0


if __name__ == '__main__':
    sys.exit(main())
