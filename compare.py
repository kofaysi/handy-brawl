"""
Compare two simulation result files written by simulate.py, or check the current code against the
recorded baseline.

    python compare.py tests/baseline/sim-seed2026-active.json results/new-active.json
    python compare.py --check                      # re-run every baseline in tests/baseline, compare;
                                                   # exit 1 if different
    python compare.py --check --only active        # a single policy
    python compare.py A.json B.json --game 12      # the details of one game
    python compare.py --replay                     # every recorded state through the current engine, any menu order

What is reported:
  1. The parameters (seed, decks, policy, ...) and the information (engine commit, Python) of both files.
  2. Game by game: identical, or the FIRST turn where the two games differ and the kind of the difference:
       menu-order     the same outcomes in a different order (menu numbers changed, a policy picking
                      by number follows another path from here on)
       menu-actions   the same outcome decks, the descriptions of the actions differ
       menu-outcomes  a different set of outcome decks: the rules of the engine changed
       choice         the same menu, another option was picked (another policy, or another seed)
       turn           the same choice led to another deck or another life status
       result         the turns are the same, the final result or the reported data differ
       start/length   other start deck, or one game is longer than the other
     Everything after the first difference of a game is not comparable and is not examined.
  3. States: every deck state (the deck before the top card is played) which both files visited is compared
     on its own, independent of the path which led to it. This tells whether a change altered what
     the engine generates for the same state, although the games drifted apart.

Exit code: 0 identical, 1 different, 2 unusable input.
"""

import argparse
import glob
import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BASELINE_DIR = os.path.join(HERE, 'tests', 'baseline')
PARAM_KEYS = ('seed', 'decks', 'explicit_hashes', 'policy', 'max_turns')
INFO_KEYS = ('engine_commit', 'python', 'format')
RESULT_KEYS = ('outcome', 'turns', 'final', 'hero', 'monster', 'reported', 'error')


# ---------------------------------------------------------------- reading

def canonical_json(obj):
    # the same serialisation as simulate.canonical_json(), the digest in the manifest depends on it
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def load(path):
    """Read a result file. Raises ValueError with a readable message, if it is not one."""
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        manifest, games = data['manifest'], data['games']
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ValueError(f'{path}: not a simulate.py result file ({type(e).__name__}: {e})') from e
    digest = hashlib.sha256(canonical_json(games).encode('utf-8')).hexdigest()
    return {'path': path, 'manifest': manifest, 'games': games,
            'consistent': digest == manifest.get('games_sha256')}


def describe(f):
    m = f['manifest']
    return (f"policy {m.get('policy')}, seed {m.get('seed')}, {len(f['games'])} games, "
            f"engine {m.get('engine_commit')}, python {m.get('python')}")


# ---------------------------------------------------------------- one game

def entry_key(entry):
    """A menu entry [deck hash, actions] as a sortable, hashable value."""
    return entry[0], json.dumps(entry[1], ensure_ascii=False)


def classify_turn(ta, tb):
    """The kind of the difference between two different turn records."""
    ma, mb = ta.get('menu'), tb.get('menu')
    if ta.get('before') != tb.get('before') or ta.get('actor') != tb.get('actor'):
        return 'turn'
    if ma != mb:
        if ma is None or mb is None:
            return 'menu-outcomes'
        if sorted(map(entry_key, ma)) == sorted(map(entry_key, mb)):
            return 'menu-order'
        if sorted(e[0] for e in ma) == sorted(e[0] for e in mb):
            return 'menu-actions'
        return 'menu-outcomes'
    if ta.get('picks') != tb.get('picks') or ta.get('auto') != tb.get('auto'):
        return 'choice'
    return 'turn'


def diff_game(a, b):
    """
    :return: None if the games are identical, else (kind, turn number or None, detail dict)
    """
    if a == b:
        return None
    if a.get('start') != b.get('start'):
        return 'start', None, {}
    log_a, log_b = a.get('log') or [], b.get('log') or []
    for k in range(max(len(log_a), len(log_b))):
        if k >= len(log_a) or k >= len(log_b):
            return 'length', k + 1, {'turns': (len(log_a), len(log_b))}
        if log_a[k] != log_b[k]:
            return classify_turn(log_a[k], log_b[k]), k + 1, {'a': log_a[k], 'b': log_b[k]}
    return 'result', None, {'fields': [key for key in RESULT_KEYS if a.get(key) != b.get(key)]}


# ---------------------------------------------------------------- states

def state_menus(games):
    """
    {deck state before a turn: the set of different menus generated for it}
    A menu is a sorted tuple of (outcome deck, actions) pairs: independent of the order of the menu.
    """
    states = {}
    for g in games:
        for t in g.get('log') or []:
            if t.get('menu') is not None:
                states.setdefault(t['before'], set()).add(tuple(sorted(map(entry_key, t['menu']))))
    return states


def compare_states(games_a, games_b):
    sa, sb = state_menus(games_a), state_menus(games_b)
    both = sorted(set(sa) & set(sb))
    result = {'both': len(both), 'only_a': len(set(sa) - set(sb)), 'only_b': len(set(sb) - set(sa)),
              'identical': 0, 'actions': 0, 'outcomes': 0, 'examples': []}
    for s in both:
        if sa[s] == sb[s]:
            result['identical'] += 1
        elif {tuple(e[0] for e in m) for m in sa[s]} == {tuple(e[0] for e in m) for m in sb[s]}:
            result['actions'] += 1
        else:
            result['outcomes'] += 1
            if len(result['examples']) < 3:
                only_a = {e for m in sa[s] for e in m} - {e for m in sb[s] for e in m}
                only_b = {e for m in sb[s] for e in m} - {e for m in sa[s] for e in m}
                result['examples'].append((s, sorted(only_a), sorted(only_b)))
    return result


# ---------------------------------------------------------------- report

def short(entry, width=70):
    text = f'{entry[0]} {entry[1]}'
    return text if len(text) <= width else text[:width - 3] + '...'


def print_game_detail(index, a, b, kind, turn, detail, out):
    head = f'  game {index} (start {a.get("start")})'
    if kind == 'start':
        print(f'{head}: different start decks: {a.get("start")} vs {b.get("start")}', file=out)
    elif kind == 'length':
        print(f'{head}: after turn {turn - 1} one game ends: '
              f'{detail["turns"][0]} vs {detail["turns"][1]} turns', file=out)
    elif kind == 'result':
        print(f'{head}: all turns equal, different: {", ".join(detail["fields"])}', file=out)
        for key in detail['fields']:
            print(f'      {key}: {a.get(key)!r} vs {b.get(key)!r}', file=out)
    else:
        ta, tb = detail['a'], detail['b']
        print(f'{head}: first difference at turn {turn} ({ta.get("actor")}, {ta.get("side")}): {kind}', file=out)
        ma, mb = ta.get('menu') or [], tb.get('menu') or []
        if kind == 'menu-order':
            i = next(i for i, (x, y) in enumerate(zip(ma, mb, strict=False)) if x != y)
            print(f'      menu has {len(ma)} entries, the first one in another place is #{i}:', file=out)
            print(f'      A: {short(ma[i])}\n      B: {short(mb[i])}', file=out)
        elif kind in ('menu-actions', 'menu-outcomes'):
            ka, kb = list(map(entry_key, ma)), list(map(entry_key, mb))
            only_a = [e for e in ma if entry_key(e) not in kb]
            only_b = [e for e in mb if entry_key(e) not in ka]
            print(f'      menu entries: A {len(ma)}, B {len(mb)}; '
                  f'only in A: {len(only_a)}, only in B: {len(only_b)}', file=out)
            for e in only_a[:3]:
                print(f'      only A: {short(e)}', file=out)
            for e in only_b[:3]:
                print(f'      only B: {short(e)}', file=out)
        elif kind == 'choice':
            pa, pb = ta.get('picks'), tb.get('picks')
            print(f'      picks A {pa}, B {pb} (menu of {len(ma)} entries)', file=out)
            if pa and pb:
                print(f'      A: {short(ma[pa[-1]])}\n      B: {short(mb[pb[-1]])}', file=out)
        else:
            for key in sorted(set(ta) | set(tb)):
                if ta.get(key) != tb.get(key) and key != 'menu':
                    print(f'      {key}: {ta.get(key)!r} vs {tb.get(key)!r}', file=out)


def compare_files(fa, fb, show=3, only_game=None, out=sys.stdout):
    """Print the report, return True if the games are identical."""
    ma, mb = fa['manifest'], fb['manifest']
    print(f'A: {fa["path"]}\n   {describe(fa)}', file=out)
    print(f'B: {fb["path"]}\n   {describe(fb)}', file=out)
    for f, name in ((fa, 'A'), (fb, 'B')):
        if not f['consistent']:
            print(f'   WARNING: the games in {name} do not match its games_sha256: the file has been edited?', file=out)
    changed = [f'{k}: {ma.get(k)!r} vs {mb.get(k)!r}' for k in PARAM_KEYS if ma.get(k) != mb.get(k)]
    if changed:
        print('   WARNING, different parameters, the games are not expected to be equal: ' + '; '.join(changed),
              file=out)
    if ma.get('format') != mb.get('format'):
        print('   WARNING: different file formats, the comparison may be meaningless', file=out)

    ga, gb = fa['games'], fb['games']
    if only_game is not None:
        ga = [g for g in ga if g.get('index') == only_game]
        gb = [g for g in gb if g.get('index') == only_game]
        if not ga or not gb:
            print(f'   game {only_game} is not in both files', file=out)
            return False
        show = 1

    if len(ga) != len(gb):
        print(f'   the number of games differs: {len(ga)} vs {len(gb)}; '
              f'comparing the first {min(len(ga), len(gb))}', file=out)
    pairs = list(zip(ga, gb, strict=False))
    diffs = [(a, b, diff_game(a, b)) for a, b in pairs]
    diffs = [(a, b, d) for a, b, d in diffs if d is not None]
    identical = len(pairs) - len(diffs)
    games_equal = not diffs and len(ga) == len(gb)

    if games_equal:
        print(f'\nIDENTICAL: all {len(pairs)} games are equal '
              f'(games_sha256 {ma.get("games_sha256", "")[:16]})', file=out)
        return True

    kinds = {}
    for _, _, (kind, _, _) in diffs:
        kinds[kind] = kinds.get(kind, 0) + 1
    print(f'\nDIFFERENT: {identical} of {len(pairs)} games identical, {len(diffs)} different '
          f'({", ".join(f"{k} {v}" for k, v in sorted(kinds.items()))})', file=out)
    for a, b, (kind, turn, detail) in diffs[:show]:
        print_game_detail(a.get('index'), a, b, kind, turn, detail, out)
    if len(diffs) > show:
        print(f'  ... {len(diffs) - show} more different games (--show N, or --game INDEX)', file=out)

    if only_game is None:
        st = compare_states(ga, gb)
        print(f'\nStates visited by both files: {st["both"]} '
              f'(only in A: {st["only_a"]}, only in B: {st["only_b"]})', file=out)
        print(f'  same outcomes and action text: {st["identical"]}', file=out)
        print(f'  same outcome decks, other action text: {st["actions"]}', file=out)
        print(f'  DIFFERENT outcome decks: {st["outcomes"]}', file=out)
        for state, only_a, only_b in st['examples']:
            print(f'    state {state}: {len(only_a)} outcome(s) only in A, {len(only_b)} only in B', file=out)
            for e in only_a[:2]:
                print(f'      only A: {short(e)}', file=out)
            for e in only_b[:2]:
                print(f'      only B: {short(e)}', file=out)
        if st['outcomes'] == 0 and st['actions'] == 0 and st['both']:
            print('  -> the engine generates the same outcomes and actions for every common state.', file=out)
            if set(kinds) <= {'menu-order', 'choice'}:
                print('     The games differ only by the order of the menus or by the picks.', file=out)
    return False


# ---------------------------------------------------------------- check against the baseline

def check(directory, only, show, out=sys.stdout):
    """Re-run every baseline file of the directory with the current code and compare."""
    import simulate  # imports the engine, needed only here

    files = sorted(glob.glob(os.path.join(directory, 'sim-seed*-*.json')))
    if only:
        files = [f for f in files if f.endswith(f'-{only}.json')]
    if not files:
        print(f'no baseline files found in {directory}' + (f' for the policy {only}' if only else ''), file=sys.stderr)
        return 2
    all_equal = True
    with tempfile.TemporaryDirectory() as tmp:
        for path in files:
            base = load(path)
            m = base['manifest']
            hashes = [g['start'] for g in base['games']] if m.get('explicit_hashes') else None
            games = simulate.run(m['seed'], m['decks'], m['policy'], m['max_turns'], hashes, progress=False)
            candidate = os.path.join(tmp, os.path.basename(path))
            simulate.write_result(candidate, simulate.manifest(m['seed'], m['decks'], m['policy'], m['max_turns'],
                                                               hashes, games), games)
            cand = load(candidate)
            cand['path'] = f'(current code) {os.path.basename(path)}'
            equal = compare_files(base, cand, show=show, out=out)
            all_equal &= equal
            print(file=out)
    print('ALL BASELINES REPRODUCED' if all_equal else 'DIFFERENCES FOUND', file=out)
    return 0 if all_equal else 1


# ---------------------------------------------------------------- replay of the recorded states

def replay(directory, only, show, out=sys.stdout):
    """
    Feed every deck state recorded in the baseline files to the current engine and compare the outcome decks
    with the recorded menu. Independent of the order of the menus and of the paths of the games, so it still
    works after a change which made the games drift apart.
    Only the outcome decks are compared: the action text of an outcome may depend on the history of the game.
    """
    import deck as deck_module  # import the engine, needed only here
    import handybrawl as hb

    files = sorted(glob.glob(os.path.join(directory, 'sim-seed*-*.json')))
    if only:
        files = [f for f in files if f.endswith(f'-{only}.json')]
    if not files:
        print(f'no baseline files found in {directory}' + (f' for the policy {only}' if only else ''), file=sys.stderr)
        return 2

    current = {}  # state -> sorted tuple of the outcome decks of the current engine, or an error text

    def outcomes_now(state):
        if state not in current:
            try:
                current[state] = tuple(sorted(d.hash_str for d in hb.play_card(deck_module.Deck(state))))
            except Exception as e:  # a crash is a difference as well
                current[state] = f'{type(e).__name__}: {e}'
        return current[state]

    total = bad = 0
    for path in files:
        base = load(path)
        recorded = {}
        for g in base['games']:
            for t in g.get('log') or []:
                if t.get('menu') is not None:
                    recorded.setdefault(t['before'], set()).add(tuple(sorted(e[0] for e in t['menu'])))
        different = []
        for state in sorted(recorded):
            now = outcomes_now(state)
            if now not in recorded[state]:
                different.append((state, recorded[state], now))
        total += len(recorded)
        bad += len(different)
        print(f'{os.path.basename(path)}: {len(recorded)} recorded states, '
              f'{len(recorded) - len(different)} reproduced, {len(different)} DIFFERENT', file=out)
        for state, rec, now in different[:show]:
            rec = sorted(rec)[0]
            if isinstance(now, str):
                print(f'    state {state}: the engine fails: {now}', file=out)
            else:
                print(f'    state {state}: recorded {len(rec)} outcomes, now {len(now)}; '
                      f'only recorded: {len(set(rec) - set(now))}, only now: {len(set(now) - set(rec))}', file=out)
                for h in sorted(set(rec) - set(now))[:2]:
                    print(f'      only recorded: {h}', file=out)
                for h in sorted(set(now) - set(rec))[:2]:
                    print(f'      only now:      {h}', file=out)
        if len(different) > show:
            print(f'    ... {len(different) - show} more (--show N)', file=out)
    print(f'\n{len(current)} different states replayed in total.', file=out)
    print('ALL RECORDED STATES REPRODUCED' if not bad else f'DIFFERENCES FOUND in {bad} state records', file=out)
    return 0 if not bad else 1


# ---------------------------------------------------------------- command line

def main(argv=None):
    p = argparse.ArgumentParser(description='Compare simulate.py result files or check the code against the baseline.')
    p.add_argument('files', nargs='*', metavar='FILE', help='two result files: A (reference) and B')
    p.add_argument('--check', nargs='?', const=BASELINE_DIR, metavar='DIR',
                   help='re-run the baseline files of DIR (default tests/baseline) with the current code and compare')
    p.add_argument('--replay', nargs='?', const=BASELINE_DIR, metavar='DIR',
                   help='feed every state recorded in the baseline files of DIR to the current engine and compare '
                        'the outcome decks (independent of menu order and game paths)')
    p.add_argument('--only', metavar='POLICY', help='with --check or --replay: only this policy')
    p.add_argument('--show', type=int, default=3, help='how many different games to describe (default 3)')
    p.add_argument('--game', type=int, metavar='INDEX', help='describe only the game with this index')
    args = p.parse_args(argv)

    # the action symbols are not in the legacy Windows code pages
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')

    try:
        if args.check is not None and args.replay is not None:
            p.error('use --check or --replay, not both')
        if args.check is not None or args.replay is not None:
            if args.files:
                p.error('--check and --replay take no files')
            if args.replay is not None:
                return replay(args.replay, args.only, args.show)
            return check(args.check, args.only, args.show)
        if len(args.files) != 2:
            p.error('give two result files, or use --check')
        fa, fb = load(args.files[0]), load(args.files[1])
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    return 0 if compare_files(fa, fb, show=args.show, only_game=args.game) else 1


if __name__ == '__main__':
    sys.exit(main())
