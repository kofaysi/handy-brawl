"""Record the golden transcripts of play_a_game.py: tests/golden/<case>.in and <case>.out.

    .venv/Scripts/python tests/golden/record_golden.py [--rebuild-cases]

cases.json (name, stdin) is the input. --rebuild-cases first regenerates it from simulate.py and the
baseline. Re-recording on purpose is only for a deliberate change of the output (Task 9).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.dirname(HERE)]  # simulate, golden.replay

import simulate  # noqa: E402
from golden.replay import run_play_a_game, stdin_for  # noqa: E402

START_HASH = '1A6A2A7A3A8A4A9A5A'  # the deck saved within play_a_game.py
STUCK_HASH = '2A3A1A4A8A5A7A9A6A'  # see tests/test_play_a_game_stuck.py
HUNTRESS_HASH = '10A6A11A7A12A8A13A9A14A'  # the mixed deck of 2023-02-27: the huntress, the ogre
VAMPIRE_HASH = '1A15A6A16A10A17A2A18A7A11A'  # all four vampire cards, the warrior, the ogre, the huntress
# all five pyromancer cards, the warrior, the ogre, the huntress, the vampire
PYROMANCER_HASH = '1A19A6A20A10A21A7A22A15A23A'
# all four spider cards, the warrior, the ogre, the huntress, the pyromancer, the vampire
SPIDER_HASH = '1A24A6A25A10A26A19A27A15A'
WEREWOLF_HASH = '28A6A29A7A30A24A31A15A32A'  # all five werewolf cards, the ogre, the spider, the vampire
# all four demon cards, the warrior, the ogre, the huntress, the pyromancer, the werewolf
DEMON_HASH = '1A33A6A34A10A35A19A36A28A'
VERDANCY_HASH = '10A42A11A43A12A44A13A45A14A'  # a real deck: the huntress against all four Verdancy cards
# the real pair of the plan: all five Beastmaster cards against all four Verdancy cards
BEASTMASTER_HASH = '37A42A38A43A39A44A40A45A41A'
# the real pair: all five Assassin cards against all four Tangled Hair cards, card 51 at the bottom (book p. 40)
ASSASSIN_HASH = '47A52A46A53A49A54A48A50A51A'
# the real pair: all five Pied Piper cards (with the Rats 59) against the four Circus Troupe cards
PIPER_HASH = '55A60A56A61A57A62A58A63A59A'
BASELINE = os.path.join(ROOT, 'tests', 'baseline', 'sim-seed2026-active.json')
CASES = os.path.join(HERE, 'cases.json')


def build_cases():
    loss = simulate.run(7, 1, 'first', 200, hashes=[START_HASH], progress=False)[0]
    with open(BASELINE, encoding='utf-8') as f:
        win = next(g for g in json.load(f)['games'] if g['outcome'] == 'win')
    stuck = simulate.run(2, 1, 'active', 200, hashes=[STUCK_HASH], progress=False)[0]
    assert stuck['outcome'] == 'stuck'
    bad = simulate.run(7, 1, 'active', 200, hashes=['1A6A2A7A3A8A4A9A5A'], progress=False)[0]
    bad_stdin = 'y\n1A1A\nxyz\n1 6 2 7 3 8 4 9 5\n' + stdin_for(bad).split('\n', 1)[1]
    huntress = simulate.run(7, 1, 'active', 200, hashes=[HUNTRESS_HASH], progress=False)[0]
    assert huntress['outcome'] == 'loss'
    vampire = simulate.run(7, 1, 'active', 200, hashes=[VAMPIRE_HASH], progress=False)[0]
    assert vampire['outcome'] == 'loss'
    pyromancer = simulate.run(14, 1, 'random', 200, hashes=[PYROMANCER_HASH], progress=False)[0]
    assert pyromancer['outcome'] in ('win', 'loss')
    spider = simulate.run(7, 1, 'active', 200, hashes=[SPIDER_HASH], progress=False)[0]
    assert spider['outcome'] in ('win', 'loss')
    werewolf = simulate.run(15, 1, 'random', 200, hashes=[WEREWOLF_HASH], progress=False)[0]
    assert werewolf['outcome'] in ('win', 'loss')
    demon = simulate.run(11, 1, 'random', 200, hashes=[DEMON_HASH], progress=False)[0]
    assert demon['outcome'] in ('win', 'loss')
    verdancy = simulate.run(13, 1, 'random', 200, hashes=[VERDANCY_HASH], progress=False)[0]
    assert verdancy['outcome'] in ('win', 'loss')
    beastmaster = simulate.run(2, 1, 'random', 200, hashes=[BEASTMASTER_HASH], progress=False)[0]
    assert beastmaster['outcome'] in ('win', 'loss')
    assassin = simulate.run(10, 1, 'random', 200, hashes=[ASSASSIN_HASH], progress=False)[0]
    assert assassin['outcome'] in ('win', 'loss')
    piper = simulate.run(8, 1, 'random', 200, hashes=[PIPER_HASH], progress=False)[0]
    assert piper['outcome'] in ('win', 'loss')
    return [
        {'name': 'loss', 'stdin': stdin_for(loss)},
        {'name': 'win', 'stdin': stdin_for(win, win['start'])},
        {'name': 'stuck', 'stdin': stdin_for(stuck, STUCK_HASH)},
        {'name': 'bad_input', 'stdin': bad_stdin},
        {'name': 'huntress', 'stdin': stdin_for(huntress, HUNTRESS_HASH)},
        {'name': 'vampire', 'stdin': stdin_for(vampire, VAMPIRE_HASH)},
        {'name': 'pyromancer', 'stdin': stdin_for(pyromancer, PYROMANCER_HASH)},
        {'name': 'spider', 'stdin': stdin_for(spider, SPIDER_HASH)},
        {'name': 'werewolf', 'stdin': stdin_for(werewolf, WEREWOLF_HASH)},
        {'name': 'demon', 'stdin': stdin_for(demon, DEMON_HASH)},
        {'name': 'verdancy', 'stdin': stdin_for(verdancy, VERDANCY_HASH)},
        {'name': 'beastmaster', 'stdin': stdin_for(beastmaster, BEASTMASTER_HASH)},
        {'name': 'assassin', 'stdin': stdin_for(assassin, ASSASSIN_HASH)},
        {'name': 'piper', 'stdin': stdin_for(piper, PIPER_HASH)},
    ]


def write_bytes(path, text):
    with open(path, 'wb') as f:  # binary: no newline translation
        f.write(text.encode('utf-8'))


def main():
    if '--rebuild-cases' in sys.argv or not os.path.exists(CASES):
        write_bytes(CASES, json.dumps(build_cases(), indent=2, ensure_ascii=False) + '\n')
    with open(CASES, encoding='utf-8', newline='') as f:
        cases = json.load(f)
    for case in cases:
        code, out, err = run_play_a_game(case['stdin'])
        assert code == 0, f"{case['name']}: exit {code}\n{err}"
        write_bytes(os.path.join(HERE, case['name'] + '.in'), case['stdin'])
        write_bytes(os.path.join(HERE, case['name'] + '.out'), out)
        print(f"{case['name']}: {len(out)} chars")


if __name__ == '__main__':
    main()
