"""The actions of the played card are shown as text (approved mock-up docs/ui/card-actions-mockup.md, variant A)."""
import json
import os
import subprocess
import sys


import cards
import deck
import display
import handybrawl as hb
from cardmodel import ANY, Action, hit, pay_fire
from events import Event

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


def test_every_action_of_the_huntress_has_text():
    words = set()
    for number in range(10, 15):
        for letter in 'ABCD':
            section = cards.CARDS[number].sections[letter]
            for row in section.rows:
                for action in row:
                    text = display.action_text(action)
                    assert text.strip() and 'None' not in text, (number, letter, action)
                    words.add(action.name)
            assert 'None' not in display.describe_card([number, letter])
    assert {'arrow', 'maneuver'} <= words
    assert display.action_text(cards.CARDS[10].sections['A'].rows[0][0]) == 'arrow 1 enemy'
    assert display.describe_card([11, 'A']) == (
        "Playing 11A (huntress, healthy, dodge \u27f3):\n"
        "  row 1:  arrow 1 enemy    \u27f3 rotate\n"
        "  row 2:  -> quicken 2 enemy    maneuver any ally    \u27f3 rotate\n"
        "  row 3:  \u2731 hit 1 any    \u27f3 rotate")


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


def _legend(hash_str, capsys):
    import deck
    import play_a_game
    play_a_game.Printer().started(deck.Deck(hash_str))
    return capsys.readouterr().out


def test_legend_explains_the_huntress_words_only_for_a_deck_with_a_huntress(capsys):
    out = _legend('10A6A11A7A12A8A13A9A14A', capsys)
    for word in ('arrow', 'maneuver', 'dodge', 'trap'):
        assert word in out
    plain = _legend('1A6A2A7A3A8A4A9A5A', capsys)  # a deck of the cards 1-9 keeps its old legend
    for word in ('arrow', 'maneuver', 'trap'):
        assert word not in plain
    assert plain.count('\n') < out.count('\n')


def test_every_action_of_the_vampire_has_text():
    words = set()
    for number in range(15, 19):
        for letter in 'ABCD':
            section = cards.CARDS[number].sections[letter]
            for row in section.rows:
                for action in row:
                    text = display.action_text(action)
                    assert text.strip() and 'None' not in text, (number, letter, action)
                    words.add(action.name)
                    words.update(inner.name for inner in action.then)
            assert 'None' not in display.describe_card([number, letter])
    assert {'flip', 'inspire', 'resurrect', 'exhausted', 'pull', 'push'} <= words
    assert display.action_text(Action('resurrect', 'any', 'ally')) == '+ resurrect ally (any distance)'
    assert display.action_text(Action('inspire', 'any', 'ally')) == 'inspire any ally'
    assert display.action_text(Action('pull', 3, 'ally')) == '<< pull 3 ally'
    assert display.action_text(Action('push', 'inf', 'enemy')) == '>> push inf enemy'
    # the condition Exhaustion: said in words (the old text 'exhausted 2 -> ...' did not say what is counted)
    assert display.action_text(
        Action('exhausted', 2, None, (Action('resurrect', 'any', 'ally'), Action('rotate')))) == (
        'if 2+ other allies exhausted -> + resurrect ally (any distance), \u27f3 rotate')
    assert display.describe_card([18, 'A']) == (
        "Playing 18A (vampire, healthy, invulnerability, block (none)):\n"
        "  row 1:  if 2+ other allies exhausted -> + resurrect ally (any distance), + resurrect ally (any distance), "
        "+ resurrect ally (any distance), \u27f3 rotate\n"
        "  row 2:  \u2731 hit inf enemy    >> push 5 enemy")


def test_legend_explains_the_vampire_words_only_for_a_deck_with_a_vampire(capsys):
    out = _legend('1A15A2A16A3A17A4A18A5A', capsys)
    for word in ('vampire', 'flip', '\u21a9', 'inspire', 'resurrect', 'pull', 'push', 'Invulnerability',
                 'Exhaustion', 'block'):
        assert word in out, word
    for deck_hash in ('1A6A2A7A3A8A4A9A5A', '10A6A11A7A12A8A13A9A14A'):  # no vampire: no vampire legend
        plain = _legend(deck_hash, capsys)
        for word in ('vampire', 'inspire', 'resurrect', 'Invulnerability', 'Exhaustion'):
            assert word not in plain, (deck_hash, word)
    huntress = _legend('10A6A11A7A12A8A13A9A14A', capsys)
    assert 'arrow' in huntress and 'arrow' not in out  # the huntress legend stays with the huntress


def test_menu_labels_of_the_vampire_actions():
    # flip ' ↩ N', resurrect ' + N' (the same as a heal: the card is turned back to its start face), pull and push
    # are moves: pull 'card->place' (up), push 'place<-card' (down); a block of the vampire: 'block ⟳ N'
    import play_a_game
    assert [play_a_game.menu_action_text(Event('flip', card=0))] == [' \u21a9 0']
    assert play_a_game.menu_action_text(Event('revive', card=2)) == ' + 2'
    pulled = hb.play_action(deck.Deck('15A6A7A8A'), Action('pull', 3, 'ally'), 0)
    assert [[play_a_game.menu_action_text(a) for a in d.actions] for d in pulled] == [['   3->1']]
    pushed = hb.play_action(deck.Deck('15A1A2A3A4A'), Action('push', 3, 'enemy'), 0)
    assert [[play_a_game.menu_action_text(a) for a in d.actions] for d in pushed] == [['4<-1   ']]
    resurrected = hb.play_action(deck.Deck('18A1A2A15D16D'), Action('resurrect', 'any', 'ally'), 0)
    assert [[play_a_game.menu_action_text(a) for a in d.actions] for d in resurrected] == [[' + 3']]


def test_every_action_of_the_pyromancer_has_text():
    words = set()
    for number in range(19, 24):
        for letter in 'ABCD':
            section = cards.CARDS[number].sections[letter]
            for row in section.rows:
                for action in row:
                    text = display.action_text(action)
                    assert text.strip() and 'None' not in text, (number, letter, action)
                    words.add(action.name)
                    words.update(inner.name for inner in action.then)
            assert 'None' not in display.describe_card([number, letter])
    assert {'pay fire', 'fireball', 'ablaze', 'teleport', 'resurrect', 'maneuver', 'heal'} <= words
    assert display.action_text(Action('fireball', None, 'any')) == 'fireball'
    assert display.action_text(Action('teleport', 'any', 'both')) == 'teleport 1 ally + 1 enemy'
    assert display.describe_card([20, 'B']) == (
        "Playing 20B (pyromancer, wounded, fire \u27f3):\n"
        "  row 1:  pay fire 2 -> ablaze, \u27f3 rotate\n"
        "  row 2:  pay fire 1 -> fireball\n"
        "  row 3:  <- delay 1 any    -> quicken 1 any")


def test_legend_explains_the_pyromancer_words_only_for_a_deck_with_a_pyromancer(capsys):
    out = _legend('19A6A20A7A21A8A22A9A23A', capsys)
    for word in ('pyromancer', 'pay fire', 'fireball', 'ablaze', 'teleport', 'resurrect', 'fire \u27f3'):
        assert word in out, word
    for deck_hash in ('1A6A2A7A3A8A4A9A5A', '1A15A2A16A3A17A4A18A5A'):
        plain = _legend(deck_hash, capsys)
        for word in ('pyromancer', 'fireball', 'ablaze'):
            assert word not in plain, (deck_hash, word)


def test_menu_label_of_the_fire_reaction_and_of_a_payment():
    import play_a_game
    d = deck.Deck('20A21B1A')
    paid = hb.pay_fire_deck(d, Action('pay fire', 1, None, ()), 0)
    assert [[play_a_game.menu_action_text(a) for a in r.actions] for r in paid] == [['fire \u27f3 1']]


# ---------------------------------------------------------------- the menu label of a reaction

def _outcome_actions(hash_str):
    return [a for o in hb.play_card(deck.Deck(hash_str)) for a in o.actions]


def test_block_reaction_is_marked_by_the_engine_and_labelled_block():
    import play_a_game
    marked = [a for a in _outcome_actions('7D9A2A4A6A8A3A5A1A') if a.reaction]
    assert [(str(a), a.reaction) for a in marked] == [(' ⟳ 2', 'block')]
    assert play_a_game.menu_action_text(marked[0]) == 'block ⟳ 2'


def test_dodge_reaction_is_marked_by_the_engine_and_labelled_dodge():
    import play_a_game
    marked = [a for a in _outcome_actions('6A11A12A14A') if a.reaction]
    assert marked and all(a.reaction == 'dodge' for a in marked)
    assert play_a_game.menu_action_text(marked[0]) == 'dodge ⟳ 1'


def test_maneuver_rotation_is_not_labelled_block():
    # the huntress maneuver rotates an ally card: the same text ' ⟳ 1' as a block reaction of card 1 would have
    import play_a_game
    actions = _outcome_actions('13A11A6A')
    assert ' ⟳ 1' in [a.text for a in actions]
    assert not any(a.reaction for a in actions)
    assert play_a_game.menu_action_text(Event('rotate', card=1)) == ' ⟳ 1'
    assert play_a_game.menu_action_text(Event('rotate', card=0)) == ' ⟳ 0'


def test_a_maneuver_and_an_arrow_block_in_one_menu_have_different_labels():
    # 13B (arrow 1, maneuver, ...) against the ogre 7B with a block: the menu holds the block of the target
    # ('block ' + the rotation, made by the arrow) and the maneuver (the plain rotation of an ally card)
    import play_a_game
    outcomes = hb.play_card(deck.Deck('13B1A7B8A'))
    block = [o for o in outcomes if any(a.reaction == 'block' for a in o.actions)]
    # the arrow on 7B (place 2) and on 8A (place 3): both have a block
    assert sorted([play_a_game.menu_action_text(a) for a in o.actions] for o in block) == [
        [' \u27f3 0', 'block \u27f3 2'], [' \u27f3 0', 'block \u27f3 3']]
    maneuver = [o for o in outcomes if [a.text for a in o.actions] == [' \u27f3 0', ' \u27f3 1']]
    assert maneuver and not any(a.reaction for a in maneuver[0].actions)
    actions = [a for o in outcomes for a in o.actions]
    for a in actions:
        assert play_a_game.menu_action_text(a).startswith('block') == (a.reaction == 'block')


def test_the_marker_does_not_change_the_text_or_the_json():
    import json
    marked = Event('rotate', card=2, reaction='block')
    assert str(marked) == ' ⟳ 2' and marked.text == ' ⟳ 2'
    assert json.dumps([marked.plain]) == json.dumps([' ⟳ 2'])


def test_reaction_event_survives_copy_deepcopy_and_pickle():
    import copy
    import pickle
    original = Event('rotate', card=2, reaction='block')
    for clone in (copy.copy(original), copy.deepcopy(original), pickle.loads(pickle.dumps(original))):
        assert clone == original and isinstance(clone, Event) and clone.reaction == 'block'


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


def test_flip_action_text_and_menu_text():
    # the flip acts on its own card, like the rotate: '↩ flip' (no target), the menu text of its event ' ↩ N'
    import play_a_game
    from cardmodel import flip
    assert display.action_text(flip()) == '\u21a9 flip'
    assert display.describe_card([15, 'A']) == (
        "Playing 15A (vampire, healthy):\n"
        "  row 1:  \u2731 hit 1 enemy    \u2731 hit 1 enemy    \u21a9 flip\n"
        "  row 2:  \u2731 hit 6 enemy    \u27f3 rotate")
    assert play_a_game.menu_action_text(Event('flip', card=0)) == ' \u21a9 0'
    # the flip of a played turn shows in the menu line of the result
    outs = [d for d in hb.play_card(deck.Deck('15A1A2A6A')) if d.hash_str == '15C1C2A6A']
    assert [a.text for a in reversed(outs[0].actions)] == [' \u2731 1', ' \u2731 1', ' \u21a9 0']


def test_the_rage_condition_void_and_death_have_a_readable_text():
    from cardmodel import death, hit, rage_count, void
    assert display.action_text(rage_count(3, void(), hit(1, 'enemy'))) == (
        'if 3+ rage on other allies -> void, ✱ hit 1 enemy')
    assert display.action_text(death()) == 'death'


def test_every_character_has_a_colour_and_every_card_can_be_drawn():
    # a character without a colour crashed the first deck line of play_a_game.py (KeyError 'verdancy')
    import characters
    assert set(characters.CHARACTERS) <= set(display.card_colours)
    assert len(set(display.card_colours.values())) == len(display.card_colours)   # each character its own colour
    for number, card in cards.CARDS.items():
        for face in card.sections:
            assert f'{number}{face}' in display.colour_card_hash([number, face])
