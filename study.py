"""
Compare the menu policies of simulate.py over several seeds. The output is a Markdown table; the same arguments
give byte-identical text (no time stamps). The games are played by simulate.run(): no game logic is copied here.

Example:
    python study.py --seeds 2026 2027 2028 --decks 50 --out docs/study/2026-12-26-cards-1-9.md
    python study.py --seeds 2026 2027 --decks 25 --characters warrior,ogre huntress,vampire --out report.md
"""

import argparse
import os
import sys

import characters as characters_module
import simulate

OUTCOMES = ('win', 'loss', 'stuck', 'max_turns', 'error')


def study(seeds, decks, policies=simulate.POLICIES, max_turns=200, progress=False,
          characters=simulate.DEFAULT_CHARACTERS) -> dict:
    """
    Play `decks` random decks for every seed with every policy. The decks are made of the cards of `characters`
    (by default the warrior and the ogre: the cards 1-9).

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
            for g in simulate.run(seed, decks, policy, max_turns, progress=False, characters=characters):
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
    p.add_argument('--characters', nargs='+', default=[','.join(simulate.DEFAULT_CHARACTERS)], metavar='SET',
                   help='character sets, each written like warrior,ogre (default warrior,ogre); one table for each')
    p.add_argument('--out', help='write the table to this file (Markdown); it is printed in any case')
    return p


def main(argv=None) -> int:
    parser = make_parser()
    args = parser.parse_args(argv)
    if args.decks < 1 or args.max_turns < 1:
        parser.error('--decks and --max-turns must be at least 1')
    sets = []
    for text_set in args.characters:
        names = tuple(c.strip() for c in text_set.split(',') if c.strip())
        for name in names:
            if name not in characters_module.CHARACTERS:
                parser.error(f'unknown character {name!r}; known: {", ".join(characters_module.CHARACTERS)}')
            if name not in characters_module.IMPLEMENTED:
                parser.error(f'the character {name!r} is not implemented yet')
        sets.append(names)
    seeds = ', '.join(str(s) for s in args.seeds)
    text = f'Seeds {seeds}; {args.decks} decks per seed; at most {args.max_turns} turns per game.\n\n'
    for names in sets:
        result = study(args.seeds, args.decks, args.policies, args.max_turns, progress=True, characters=names)
        if len(sets) > 1 or names != simulate.DEFAULT_CHARACTERS:   # one default set keeps the old text exactly
            text += f'### {", ".join(names)}\n\n'
        text += format_table(result) + '\n\n'
    text = text.rstrip('\n') + '\n'
    print(text)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
