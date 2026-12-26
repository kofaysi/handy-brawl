"""
Headless, seeded and reproducible simulation of Handy Brawl games.

The engine (handybrawl.py) is deterministic, so the only inputs that can differ between two runs are
    - the order of the cards in the start deck (shuffled here from a seed), and
    - the choices made at the menus (taken here by a policy; the "random" policy is seeded too).
Every deck gets its own random streams derived from "<seed>:<deck index>", therefore deck 17 is the same
deck, played the same way, no matter how many other decks are simulated in the same run.

The turn loop is game.play(), the loop play_a_game.py uses too; the input() prompt is replaced by a policy:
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

Outcomes of a game: win (monster exhausted), loss (hero exhausted, or all cards exhausted), max_turns, stuck, error.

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
import subprocess
import sys
import tempfile
import time

import deck as deck_module
import game
import characters as characters_module
import handybrawl as hb

HERE = os.path.dirname(os.path.abspath(__file__))
CARD_NUMBERS = list(range(1, 10))  # the warrior (1-5) and the ogre (6-9): the default characters
DEFAULT_CHARACTERS = ('warrior', 'ogre')
POLICIES = ('first', 'last', 'active', 'random')
FORMAT_VERSION = 1


# ---------------------------------------------------------------- decks

def random_deck_hash(seed, index, characters=DEFAULT_CHARACTERS):
    """
    The start deck number `index` of the run `seed`: a seeded shuffle of the cards of the characters (by default
    the warrior and the ogre: the cards 1-9), all in section A. The characters are not checked here.
    """
    numbers = sorted(n for name in characters for n in characters_module.CHARACTERS[name])
    random.Random(f'{seed}:{index}:deck').shuffle(numbers)
    return ''.join(f'{n}A' for n in numbers)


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
    Play one complete game from the deck `start_hash` with game.play(), the turn loop shared with play_a_game.py.
    The policy takes the place of the human at the menu.

    :return: a JSON serialisable dict describing the game, turn by turn
    """
    def choose(menu):
        return choose_option(policy, rng, menu.decks, menu.candidates)

    start = deck_module.Deck(start_hash)
    result = game.play(start, choose, max_turns=max_turns)
    turns = result.turns
    final = result.final
    status = hb.get_status(final)
    chain, cyclic = recreate_game(final.hash_str)
    return {
        'start': start_hash,
        'policy': policy,
        'outcome': result.outcome,
        'turns': len(turns),
        'final': final.hash_str,
        'hero': status['hero'],
        'monster': status['monster'],
        # pinned on purpose: the 'start deck' and the length reported by play_a_game.py
        'reported': {'start': chain[0], 'length': len(chain) - 1, 'cyclic': cyclic},
        'log': turns,
    }


# ---------------------------------------------------------------- a run

def run(seed, decks, policy, max_turns, hashes=None, progress=True, characters=DEFAULT_CHARACTERS):
    """Simulate a list of decks, return the list of games."""
    if hashes is None:
        hashes = [random_deck_hash(seed, i, characters) for i in range(decks)]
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


def manifest(seed, decks, policy, max_turns, hashes, games, characters=DEFAULT_CHARACTERS):
    man = {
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
    if tuple(characters) != DEFAULT_CHARACTERS:  # the baselines were recorded without this key
        man['characters'] = list(characters)
    return man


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
            '--policy', args.policy, '--max-turns', str(args.max_turns), '--characters', args.characters, '--quiet']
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

def make_parser():
    p = argparse.ArgumentParser(description='Seeded, reproducible simulation of Handy Brawl games.')
    p.add_argument('--seed', type=int, default=2026, help='seed of the run (default 2026)')
    p.add_argument('--decks', type=int, default=10, help='number of random decks (default 10)')
    p.add_argument('--characters', default=','.join(DEFAULT_CHARACTERS),
                   help='the characters of the random decks, comma separated (default warrior,ogre)')
    p.add_argument('--hash', action='append', metavar='HASH',
                   help='simulate this deck instead of random ones, may be repeated, e.g. 1A6A2A7A3A8A4A9A5A')
    p.add_argument('--policy', choices=POLICIES, default='active', help='menu policy (default active)')
    p.add_argument('--max-turns', type=int, default=200, help='stop a game after this number of turns (default 200)')
    p.add_argument('--out', help='result file (default results/sim-seed<seed>-<policy>.json)')
    p.add_argument('--quiet', action='store_true', help='no progress lines')
    p.add_argument('--verify', action='store_true',
                   help='run twice+ with different PYTHONHASHSEED values and check the results are byte-identical')
    return p


def main(argv=None):
    parser = make_parser()
    args = parser.parse_args(argv)
    try:
        hashes = [deck_module.validate_hash(h.strip().upper()) for h in args.hash] if args.hash else None
    except ValueError as e:
        parser.error(str(e))
    characters = tuple(c.strip() for c in args.characters.split(',') if c.strip())
    for name in characters:
        if name not in characters_module.CHARACTERS:
            parser.error(f'unknown character {name!r}; known: {", ".join(characters_module.CHARACTERS)}')
        if name not in characters_module.IMPLEMENTED:
            parser.error(f'the character {name!r} is not implemented yet; '
                         f'playable: {", ".join(sorted(characters_module.IMPLEMENTED))}')
    if args.verify:
        return verify(args)

    games = run(args.seed, args.decks, args.policy, args.max_turns, hashes, progress=not args.quiet,
                characters=characters)
    out = args.out or os.path.join(HERE, 'results', f'sim-seed{args.seed}-{args.policy}.json')
    man = manifest(args.seed, args.decks, args.policy, args.max_turns, hashes, games, characters)
    write_result(out, man, games)

    counts, mean = summary(games)
    print(f'{len(games)} games, policy {args.policy}, seed {args.seed}: '
          + ', '.join(f'{k} {v}' for k, v in sorted(counts.items())) + f'; mean turns {mean:.1f}')
    print(f'games sha256 {man["games_sha256"][:16]}  ->  {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
