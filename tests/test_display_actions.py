"""The actions of the played card are shown as text (approved mock-up docs/ui/card-actions-mockup.md, variant A)."""
import json
import os
import subprocess
import sys


import cards
import display
from cardmodel import ANY, Action, hit, pay_fire

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_describe_card_1A():
    assert display.describe_card([1, 'A']) == (
        "Playing 1A (warrior, healthy):\n"
        "  row 1:  ✱ hit 2 any\n"
        "  row 2:  <- delay 2 any    ⟳ rotate")


def test_describe_card_with_shield_and_heavy():
    # a warrior with a block (shield)
    assert display.describe_card([1, 'B']) == (
        "Playing 1B (warrior, healthy, block ⟳):\n"
        "  row 1:  <- delay 1 any    ✱ hit 2 any\n"
        "  row 2:  <- delay 2 any")
    # an ogre with the heavy feature
    assert display.describe_card([7, 'A']) == (
        "Playing 7A (ogre, healthy, heavy):\n"
        "  row 1:  ✱ hit 4 enemy    ⟳ rotate")
    # an ogre with a block and a heal of any distance
    assert display.describe_card([7, 'B']) == (
        "Playing 7B (ogre, healthy, block ⟳):\n"
        "  row 1:  + heal ally (any distance)    ⟳ rotate\n"
        "  row 2:  ✱ hit 7 enemy    ⟳ rotate")
    # heavy and a block that has no arrow
    assert display.describe_card([6, 'D']) == (
        "Playing 6D (ogre, wounded, heavy, block (none)):\n"
        "  row 1:  ✱ hit inf enemy    ✱ hit inf enemy    ⟳ rotate")


def test_describe_card_other_actions():
    assert display.describe_card([1, 'D']) == (
        "Playing 1D (warrior, wounded):\n"
        "  row 1:  <- delay 3 any    ✱ hit 2 any    ✱ hit 2 any    ⟳ rotate\n"
        "  row 2:  -> quicken 2 any")
    assert display.describe_card([7, 'C']) == (
        "Playing 7C (ogre, exhausted):\n"
        "  row 1:  ✱ hit 5 enemy    << pull 4 ally")
    assert display.describe_card([7, 'D']) == (
        "Playing 7D (ogre, wounded):\n"
        "  row 1:  >> push 3 enemy    ✱ hit 5 enemy")


def test_every_action_of_cards_1_to_9_has_text():
    for number in range(1, 10):
        for letter in 'ABCD':
            section = cards.CARDS[number].sections[letter]
            assert len(section.rows) >= 1, (number, letter)
            for row in section.rows:
                assert row, (number, letter)
                for action in row:
                    text = display.action_text(action)
                    assert isinstance(text, str) and text.strip(), (number, letter, action)
                    assert 'None' not in text, (number, letter, action)
            described = display.describe_card([number, letter])
            assert described.startswith(f'Playing {number}{letter} (')
            assert 'None' not in described


def test_unknown_action_does_not_raise():
    assert display.action_text(('frobnicate', 3, 'enemy')) == 'frobnicate 3 enemy'
    assert display.action_text(('frobnicate', None, 'enemy')) == 'frobnicate enemy'
    for odd in [None, (), ('hit',), ('hit', None, None), ('delay ally', 2, 'ally'), 'hit', 42,
                ('condition', [('hit', 2, 'enemy')], None), (None, None, None), ['hit', 2, 'enemy']]:
        text = display.action_text(odd)
        assert isinstance(text, str) and text


def test_unknown_card_or_section_does_not_raise():
    assert isinstance(display.describe_card([99, 'A']), str)
    assert isinstance(display.describe_card(None), str)


def test_output_to_cp1252_pipe_does_not_crash():
    """`python play_a_game.py > game.txt` on Windows: the symbols are not in the code page, they become `?`."""
    with open(os.path.join(ROOT, 'tests', 'golden', 'cases.json'), encoding='utf-8') as f:
        stdin = next(c['stdin'] for c in json.load(f) if c['name'] == 'win')
    env = dict(os.environ, PYTHONIOENCODING='cp1252')
    proc = subprocess.run([sys.executable, os.path.join(ROOT, 'play_a_game.py')], input=stdin.encode('utf-8'),
                          capture_output=True, env=env, cwd=ROOT, timeout=120)
    err = proc.stderr.decode('cp1252', 'replace')
    assert 'UnicodeEncodeError' not in err, err
    assert proc.returncode == 0, err
    out = proc.stdout.decode('cp1252')
    assert 'Playing ' in out and '?' in out  # the symbols are replaced by `?`


def test_legend_uses_the_card_text_words(capsys):
    # the start legend names the actions with the words of the card text, not with older words
    import deck
    import play_a_game
    play_a_game.Printer().started(deck.Deck('1A6A2A7A'))
    out = capsys.readouterr().out
    for word in ('hit', 'block', 'heal'):
        assert word in out
    for old in ('damage', 'shield', 'revive'):
        assert old not in out


# ---------------------------------------------------------------- the menu label of a reaction

def _outcome_actions(hash_str):
    import deck
    import handybrawl as hb
    return [a for o in hb.play_card(deck.Deck(hash_str)) for a in o.actions]


def test_block_reaction_is_marked_by_the_engine_and_labelled_block():
    import handybrawl as hb
    import play_a_game
    marked = [a for a in _outcome_actions('7D9A2A4A6A8A3A5A1A') if isinstance(a, hb.ReactionText)]
    assert [(str(a), a.kind) for a in marked] == [(' ⟳ 2', 'block')]
    assert play_a_game.menu_action_text(marked[0]) == 'block ⟳ 2'


def test_dodge_reaction_is_marked_by_the_engine_and_labelled_dodge():
    import handybrawl as hb
    import play_a_game
    marked = [a for a in _outcome_actions('6A11A12A14A') if isinstance(a, hb.ReactionText)]
    assert marked and all(a.kind == 'dodge' for a in marked)
    assert play_a_game.menu_action_text(marked[0]) == 'dodge ⟳ 1'


def test_maneuver_rotation_is_not_labelled_block():
    # the huntress maneuver rotates an ally card: the same text ' ⟳ 1' as a block reaction of card 1 would have
    import handybrawl as hb
    import play_a_game
    actions = _outcome_actions('13A11A6A')
    assert ' ⟳ 1' in actions
    assert not any(isinstance(a, hb.ReactionText) for a in actions)
    assert play_a_game.menu_action_text(' ⟳ 1') == ' ⟳ 1'
    assert play_a_game.menu_action_text(' ⟳ 0') == ' ⟳ 0'


def test_the_marker_does_not_change_the_text_or_the_json():
    import json
    import handybrawl as hb
    marked = hb.ReactionText(' ⟳ 2', 'block')
    assert marked == ' ⟳ 2' and str(marked) == ' ⟳ 2'
    assert json.dumps([marked]) == json.dumps([' ⟳ 2'])


def test_reaction_text_survives_copy_deepcopy_and_pickle():
    # review finding: a str subclass whose __new__ needs `kind` broke copy, deepcopy and pickle
    import copy
    import pickle
    import handybrawl as hb
    original = hb.ReactionText(' ⟳ 2', 'block')
    for clone in (copy.copy(original), copy.deepcopy(original), pickle.loads(pickle.dumps(original))):
        assert clone == original and isinstance(clone, hb.ReactionText) and clone.kind == 'block'


def test_action_text_shows_nested_actions():
    assert display.action_text(pay_fire(2, hit(3, ANY))) == 'pay fire 2 -> \u2731 hit 3 any'
    text = display.action_text(pay_fire(2, hit(3, ANY), hit(1, ANY)))
    assert text == 'pay fire 2 -> \u2731 hit 3 any, \u2731 hit 1 any'


def test_action_text_never_raises_for_an_unknown_action():
    assert isinstance(display.action_text(Action('nope', 'x', 'y', then=(1,))), str)
    assert isinstance(display.action_text(Action('nope', then=(Action('deeper', then=(None,)),))), str)


def test_describe_card_uses_typed_cards():
    assert display.describe_card([7, 'A']) == (
        "Playing 7A (ogre, healthy, heavy):\n"
        "  row 1:  \u2731 hit 4 enemy    \u27f3 rotate")
