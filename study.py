"""
Compare the menu policies of simulate.py over several seeds. The output is a Markdown table; the same arguments
give byte-identical text (no time stamps). The games are played by simulate.run(): no game logic is copied here.

Example:
    python study.py --seeds 2026 2027 2028 --decks 50 --out docs/study/2026-12-26-cards-1-9.md
"""

import argparse
import os
import sys

import simulate

OUTCOMES = ('win', 'loss', 'stuck', 'max_turns', 'error')


def study(seeds, decks, policies=simulate.POLICIES, max_turns=200, progress=False) -> dict:
    """
    Play `decks` random decks for every seed with every policy.

    :return: {policy: {'games': n, 'win': n, 'loss': n, 'stuck': n, 'max_turns': n, 'error': n,
                       'mean_turns_win': float | None}}
    """
    result = {}
    for policy in policies:
        counts = dict.fromkeys(OUTCOMES, 0)
        win_turns = []
        games_total = 0
        for seed in seeds:
            if progress:
                print(f'seed {seed}, policy {policy}', file=sys.stderr, flush=True)
            for g in simulate.run(seed, decks, policy, max_turns, progress=False):
                games_total += 1
                counts[g['outcome']] += 1
                if g['outcome'] == 'win':
                    win_turns.append(g['turns'])
        result[policy] = dict(games=games_total, **counts,
                              mean_turns_win=sum(win_turns) / len(win_turns) if win_turns else None)
    return result


def format_table(result: dict) -> str:
    """A Markdown table, one row per policy."""
    lines = ['| Policy | Games | Win | Loss | Stuck | Other | Mean turns of a win |',
             '|:--|--:|--:|--:|--:|--:|--:|']
    for policy, c in result.items():
        mean = '-' if c['mean_turns_win'] is None else f"{c['mean_turns_win']:.1f}"
        other = c['max_turns'] + c['error']
        lines.append(f"| {policy} | {c['games']} | {c['win']} | {c['loss']} | {c['stuck']} | {other} | {mean} |")
    return '\n'.join(lines)


def make_parser():
    p = argparse.ArgumentParser(description='Compare the menu policies over seeds.')
    p.add_argument('--seeds', type=int, nargs='+', required=True, help='the seeds, e.g. 2026 2027 2028')
    p.add_argument('--decks', type=int, default=50, help='random decks per seed (default 50)')
    p.add_argument('--policies', nargs='+', choices=simulate.POLICIES, default=list(simulate.POLICIES))
    p.add_argument('--max-turns', type=int, default=200)
    p.add_argument('--out', help='write the table to this file (Markdown); it is printed in any case')
    return p


def main(argv=None) -> int:
    parser = make_parser()
    args = parser.parse_args(argv)
    if args.decks < 1 or args.max_turns < 1:
        parser.error('--decks and --max-turns must be at least 1')
    result = study(args.seeds, args.decks, args.policies, args.max_turns, progress=True)
    seeds = ', '.join(str(s) for s in args.seeds)
    text = (f'Seeds {seeds}; {args.decks} decks per seed; at most {args.max_turns} turns per game.\n\n'
            + format_table(result) + '\n')
    print(text)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
