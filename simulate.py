"""
Headless, seeded and reproducible simulation of Handy Brawl games.

The engine (handybrawl.py) is deterministic, so the only inputs that can differ between two runs are
    - the order of the cards in the start deck (shuffled here from a seed), and
    - the choices made at the menus (taken here by a policy; the "random" policy is seeded too).
Every deck gets its own random streams derived from "<seed>:<deck index>", therefore deck 17 is the same
deck, played the same way, no matter how many other decks are simulated in the same run.

The turn loop copies the loop of play_a_game.py, the input() prompt is replaced by a policy:
    - the hero's menu starts at index 0 ("do nothing"), the monster's menu starts at index 1
    - a single possible outcome is taken automatically
    - when a chosen outcome has already been visited in this game, the game re-prompts the same menu;
      the policy then chooses among the not yet rejected options (no options left -> outcome 'stuck')

Examples:
    python simulate.py --seed 2026 --decks 50 --policy active
    python simulate.py --seed 2026 --decks 5 --policy random --verify
    python simulate.py --hash 1A6A2A7A3A8A4A9A5A --policy first --out results/one.json

Policies:
    first   the lowest available menu index (for the hero this is "do nothing")
    last    the highest available menu index
    active  the lowest available index that is not "do nothing"
    random  a seeded random choice among the available indexes

Outcomes of a game: win (monster exhausted), loss (hero exhausted), draw, max_turns, stuck, error.

Results are written as JSON: {"manifest": {...}, "games": [...]}. The file is a pure function of
(seed, decks, policy, max_turns, engine code): no time stamps, no machine paths.
--verify runs the same simulation in sub-processes with different PYTHONHASHSEED values
and checks that the results are byte-identical.
"""

import argparse
import hashlib
import json
import os
import platform
import random
import re
import subprocess
import sys
import tempfile
import time

import deck as deck_module
import handybrawl as hb

HERE = os.path.dirname(os.path.abspath(__file__))
CARD_NUMBERS = list(range(1, 10))  # the warrior (1-5) and the ogre (6-9), the only fully implemented characters
POLICIES = ('first', 'last', 'active', 'random')
FORMAT_VERSION = 1


# ---------------------------------------------------------------- decks

def random_deck_hash(seed, index):
    """The start deck number `index` of the run `seed`: a seeded shuffle of the cards 1-9, all in section A."""
    numbers = CARD_NUMBERS[:]
    random.Random(f'{seed}:{index}:deck').shuffle(numbers)
    return ''.join(f'{n}A' for n in numbers)


def check_hash(d_hash):
    if not re.fullmatch(r'(\d+[ABCD])+', d_hash):
        raise ValueError(f'not a canonical deck hash (e.g. 1A6A2A7A3A8A4A9A5A): {d_hash!r}')
    numbers = [card[0] for card in deck_module.hash2deck(d_hash)]
    if len(set(numbers)) != len(numbers) or not all(n in CARD_NUMBERS for n in numbers):
        raise ValueError(f'card numbers must be unique and within 1-9: {d_hash!r}')
    return d_hash


# ---------------------------------------------------------------- policies

def choose_option(policy, rng, decks, candidates):
    """Pick one index out of `candidates` (a non-empty list of menu indexes in increasing order)."""
    if policy == 'first':
        return candidates[0]
    if policy == 'last':
        return candidates[-1]
    if policy == 'active':
        for i in candidates:
            if decks[i].actions[0] is not None:  # not the "do nothing" outcome
                return i
        return candidates[0]
    if policy == 'random':
        return rng.choice(candidates)
    raise ValueError(f'unknown policy {policy!r}')


# ---------------------------------------------------------------- one game

def card_str(card):
    return f'{card[0]}{card[1]}'


def recreate_game(final_hash):
    """
    The same walk as hb.recreate_game() (what play_a_game.py reports at the end of a game),
    but it stops, if the chain of decks runs in a circle (revisiting the start deck makes one),
    where hb.recreate_game() would never return.

    :return: (list of hashes from the first to the last, True if a circle has been cut)
    """
    chain, seen, d_hash = [], set(), final_hash
    while d_hash:
        if d_hash in seen:
            return chain[::-1], True
        seen.add(d_hash)
        chain.append(d_hash)
        d_hash = hb.game_turns.get(d_hash)
    return chain[::-1], False


def play_game(start_hash, policy, rng, max_turns):
    """
    Play one complete game from the deck `start_hash`. Mirrors the loop in play_a_game.py.

    :return: a JSON serialisable dict describing the game, turn by turn
    """
    hb.game_turns.clear()  # the engine keeps the visited decks in a module level dict

    start = deck_module.Deck(start_hash)
    prev = hb.make_copy(start)
    decks_new = None
    new = prev
    turns = []
    turn = None          # the record of the turn which is currently being decided
    rejected = set()     # menu indexes refused because their outcome had been visited already
    outcome = None

    while True:
        if decks_new is not None:
            # sort results by their decreasing hero status and increasing monster status (stable sort)
            decks_new.sort(key=lambda dx: (hb.get_status(dx).get('hero'), -hb.get_status(dx).get('monster')),
                           reverse=True)
            # place the "no change, no action, do nothing" deck first
            for i, deck_new_i in enumerate(decks_new):
                if deck_new_i.actions[0] is None:
                    decks_new.insert(0, decks_new.pop(i))
                    break

            side = hb.cards[decks_new[0].cards[0][0]]['header']['type']
            lowest = min(1, len(decks_new) - 1) if side == 'monster' else 0

            if turn is None or turn['menu'] is None:
                turn = turn or {}
                # copy the actions: the engine keeps appending to the very same list objects later
                turn['menu'] = [[d.hash_str, list(d.actions)] for d in decks_new]
                turn['lowest'] = lowest
                turn['picks'] = []
            if (side == 'monster' and len(decks_new) > 2) or (side == 'hero' and len(decks_new) > 1):
                candidates = [i for i in range(lowest, len(decks_new)) if i not in rejected]
                if not candidates:
                    outcome = 'stuck'
                    turns.append(turn)
                    break
                option = choose_option(policy, rng, decks_new, candidates)
                turn['auto'] = False
            else:
                option = lowest
                turn['auto'] = True
                if option in rejected:
                    # play_a_game.py would ask the same automatic question for ever
                    outcome = 'stuck'
                    turns.append(turn)
                    break
            turn['picks'].append(option)

            new = decks_new[option]
            new.cards = hb.back_shift(new.cards)  # as play_a_game.py does: the chosen deck object is mutated

        status = hb.get_status(new)
        if new.hash_str not in hb.game_turns:
            if new != prev:
                hb.game_turns[new.hash_str] = prev.hash_str
            if turn is not None:
                turn['after'] = new.hash_str
                turn['hero'] = status['hero']
                turn['monster'] = status['monster']
                turns.append(turn)
                turn = None
            if status.get('hero') == 0 or status.get('monster') == 0:
                if status['monster'] == 0 and status['hero'] == 0:
                    outcome = 'draw'
                else:
                    outcome = 'win' if status['monster'] == 0 else 'loss'
                break
            if len(turns) >= max_turns:
                outcome = 'max_turns'
                break
            # no win or defeat: play the top card
            turn = {'n': len(turns) + 1, 'before': new.hash_str, 'actor': card_str(new.cards[0]),
                    'side': hb.cards[new.cards[0][0]]['header']['type'], 'menu': None}
            rejected = set()
            decks_new = hb.play_card(new)
            prev = new
        else:
            # the outcome has been visited: the game would ask again, the menu stays the same
            rejected.add(option)

    final = new
    status = hb.get_status(final)
    chain, cyclic = recreate_game(final.hash_str)
    return {
        'start': start_hash,
        'policy': policy,
        'outcome': outcome,
        'turns': len(turns),
        'final': final.hash_str,
        'hero': status['hero'],
        'monster': status['monster'],
        # pinned on purpose: the 'start deck' and the length reported by play_a_game.py
        'reported': {'start': chain[0], 'length': len(chain) - 1, 'cyclic': cyclic},
        'log': turns,
    }


# ---------------------------------------------------------------- a run

def run(seed, decks, policy, max_turns, hashes=None, progress=True):
    """Simulate a list of decks, return the list of games."""
    if hashes is None:
        hashes = [random_deck_hash(seed, i) for i in range(decks)]
    games = []
    for index, start_hash in enumerate(hashes):
        rng = random.Random(f'{seed}:{index}:{policy}:policy')
        t0 = time.perf_counter()
        try:
            game = play_game(start_hash, policy, rng, max_turns)
        except Exception as e:  # a crash of the engine is a result as well, it is part of the baseline
            game = {'start': start_hash, 'policy': policy, 'outcome': 'error',
                    'error': f'{type(e).__name__}: {e}', 'turns': None}
        game['index'] = index
        games.append(game)
        if progress:
            print(f'[{index + 1:>{len(str(len(hashes)))}}/{len(hashes)}] {start_hash} -> {game["outcome"]}'
                  f' in {game["turns"]} turns ({time.perf_counter() - t0:.1f}s)', file=sys.stderr, flush=True)
    return games


def canonical_json(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def git_state():
    try:
        def git(*args):
            return subprocess.run(['git', *args], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip()
        dirty = bool(git('status', '--porcelain', '--untracked-files=no', '--', '*.py'))
        return git('rev-parse', '--short', 'HEAD') + ('+modified' if dirty else '')
    except (OSError, subprocess.CalledProcessError):
        return None


def manifest(seed, decks, policy, max_turns, hashes, games):
    return {
        'format': FORMAT_VERSION,
        'seed': seed,
        'decks': len(games),
        'explicit_hashes': hashes is not None,
        'policy': policy,
        'max_turns': max_turns,
        'engine_commit': git_state(),
        'python': platform.python_version(),
        'games_sha256': hashlib.sha256(canonical_json(games).encode('utf-8')).hexdigest(),
    }


def write_result(path, man, games):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('{"manifest":' + canonical_json(man) + ',\n"games":[\n')
        f.write(',\n'.join(canonical_json(g) for g in games))
        f.write('\n]}\n')


def summary(games):
    counts = {}
    for g in games:
        counts[g['outcome']] = counts.get(g['outcome'], 0) + 1
    played = [g['turns'] for g in games if g['turns'] is not None]
    mean = sum(played) / len(played) if played else 0.
    return counts, mean


# ---------------------------------------------------------------- verification

def verify(args):
    """Run the same simulation in sub-processes with different hash seeds, compare the bytes of the results."""
    base = [sys.executable, os.path.abspath(__file__), '--seed', str(args.seed), '--decks', str(args.decks),
            '--policy', args.policy, '--max-turns', str(args.max_turns), '--quiet']
    for h in args.hash or []:
        base += ['--hash', h]
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for hash_seed in ('0', '1', '4242', 'random'):
            out = os.path.join(tmp, f'run-{hash_seed}.json')
            env = dict(os.environ, PYTHONHASHSEED=hash_seed)
            subprocess.run(base + ['--out', out], env=env, check=True, stdout=subprocess.DEVNULL)
            with open(out, 'rb') as f:
                results[hash_seed] = hashlib.sha256(f.read()).hexdigest()
    ok = len(set(results.values())) == 1
    for hash_seed, digest in results.items():
        print(f'PYTHONHASHSEED={hash_seed:<7} sha256 {digest[:16]}')
    print('REPRODUCIBLE: identical bytes in all runs' if ok else 'NOT REPRODUCIBLE: results differ between runs')
    return 0 if ok else 1


# ---------------------------------------------------------------- command line

def parse_args(argv=None):
    p = argparse.ArgumentParser(description='Seeded, reproducible simulation of Handy Brawl games.')
    p.add_argument('--seed', type=int, default=2026, help='seed of the run (default 2026)')
    p.add_argument('--decks', type=int, default=10, help='number of random decks (default 10)')
    p.add_argument('--hash', action='append', metavar='HASH',
                   help='simulate this deck instead of random ones, may be repeated, e.g. 1A6A2A7A3A8A4A9A5A')
    p.add_argument('--policy', choices=POLICIES, default='active', help='menu policy (default active)')
    p.add_argument('--max-turns', type=int, default=200, help='stop a game after this number of turns (default 200)')
    p.add_argument('--out', help='result file (default results/sim-seed<seed>-<policy>.json)')
    p.add_argument('--quiet', action='store_true', help='no progress lines')
    p.add_argument('--verify', action='store_true',
                   help='run twice+ with different PYTHONHASHSEED values and check the results are byte-identical')
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    hashes = [check_hash(h.strip().upper()) for h in args.hash] if args.hash else None
    if args.verify:
        return verify(args)

    games = run(args.seed, args.decks, args.policy, args.max_turns, hashes, progress=not args.quiet)
    out = args.out or os.path.join(HERE, 'results', f'sim-seed{args.seed}-{args.policy}.json')
    man = manifest(args.seed, args.decks, args.policy, args.max_turns, hashes, games)
    write_result(out, man, games)

    counts, mean = summary(games)
    print(f'{len(games)} games, policy {args.policy}, seed {args.seed}: '
          + ', '.join(f'{k} {v}' for k, v in sorted(counts.items())) + f'; mean turns {mean:.1f}')
    print(f'games sha256 {man["games_sha256"][:16]}  ->  {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
