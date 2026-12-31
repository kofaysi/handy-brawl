"""Guards: simulate.py gives the same result for the same seed, whatever the process or the run size."""
import re

import pytest

import characters as characters_module
import game as game_module
import simulate


def test_verify_is_reproducible():
    # re-runs the simulation in sub-processes with different PYTHONHASHSEED values
    assert simulate.main(['--seed', '1', '--decks', '3', '--policy', 'random', '--verify']) == 0


def test_deck_does_not_depend_on_run_size():
    small = simulate.run(5, 3, 'random', 200, progress=False)
    large = simulate.run(5, 8, 'random', 200, progress=False)
    assert simulate.canonical_json(small) == simulate.canonical_json(large[:3])


def test_random_deck_hash_default_is_unchanged():
    import json
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, 'baseline', 'sim-seed2026-first.json'), encoding='utf-8') as f:
        recorded = json.load(f)['games'][0]['start']
    assert simulate.random_deck_hash(2026, 0) == recorded
    assert simulate.random_deck_hash(2026, 0, characters=('warrior', 'ogre')) == recorded


def test_random_deck_hash_with_characters():
    import deck
    for index in range(5):
        h = simulate.random_deck_hash(7, index, characters=('huntress', 'ogre'))
        numbers = sorted(c[0] for c in deck.hash2deck(h))
        assert numbers == list(range(6, 15))


def test_cards_per_character_takes_that_many_cards_of_every_character():
    import deck
    everyone = tuple(characters_module.CHARACTERS)
    for index in range(5):
        h = simulate.random_deck_hash(7, index, everyone, per_character=2)
        numbers = [c[0] for c in deck.hash2deck(h)]
        size = 2 * len(characters_module.CHARACTERS)
        assert len(numbers) == size and len(set(numbers)) == size
        for name, cards_of in characters_module.CHARACTERS.items():
            assert len(set(numbers) & set(cards_of)) == 2, name
        assert h == simulate.random_deck_hash(7, index, everyone, per_character=2)   # seeded


def test_cards_per_character_none_or_too_large_keeps_all_cards_in_the_old_order():
    everyone = tuple(characters_module.CHARACTERS)
    all_cards = simulate.random_deck_hash(7, 0, everyone)
    assert simulate.random_deck_hash(7, 0, everyone, per_character=None) == all_cards
    assert simulate.random_deck_hash(7, 0, everyone, per_character=99) == all_cards


def test_cli_cards_per_character_is_recorded_only_when_used(tmp_path):
    import json
    plain, small = tmp_path / 'plain.json', tmp_path / 'small.json'
    base = ['--seed', '3', '--decks', '1', '--policy', 'first', '--max-turns', '3', '--quiet']
    assert simulate.main(base + ['--out', str(plain)]) == 0
    assert simulate.main(base + ['--characters', 'warrior,ogre,demon', '--cards-per-character', '2',
                                 '--out', str(small)]) == 0
    assert 'cards_per_character' not in json.loads(plain.read_text(encoding='utf-8'))['manifest']
    assert json.loads(small.read_text(encoding='utf-8'))['manifest']['cards_per_character'] == 2


def test_cli_refuses_a_cards_per_character_below_one():
    with pytest.raises(SystemExit) as e:
        simulate.main(['--cards-per-character', '0', '--decks', '1', '--quiet'])
    assert e.value.code == 2


def test_cli_refuses_a_character_that_is_not_implemented(monkeypatch):
    import pytest
    import characters
    monkeypatch.setattr(characters, 'IMPLEMENTED', characters.IMPLEMENTED - {'demon'})  # all 36 cards can be played now
    with pytest.raises(SystemExit) as e:
        simulate.main(['--characters', 'demon,warrior', '--decks', '1', '--quiet'])
    assert e.value.code == 2
    with pytest.raises(SystemExit):
        simulate.main(['--characters', 'knight,ogre', '--decks', '1', '--quiet'])


def test_run_with_characters_uses_the_deck_of_those_characters():
    games = simulate.run(3, 2, 'first', 5, progress=False, characters=('warrior', 'ogre'))
    assert [g['start'] for g in games] == [simulate.random_deck_hash(3, i) for i in range(2)]


def test_huntress_and_ogre_decks_play_to_the_end():
    """Smoke test: 20 seeded decks of the huntress and the ogre, two policies, no exception."""
    for policy in ('first', 'random'):
        games = simulate.run(2026, 20, policy, 200, progress=False, characters=('huntress', 'ogre'))
        assert len(games) == 20
        for g in games:
            assert g['outcome'] in ('win', 'loss', 'stuck'), (g['start'], g['outcome'])


def test_the_mixed_deck_of_2023_02_27_plays_to_the_end():
    games = simulate.run(1, 1, 'active', 200, hashes=['10A6A11A7A12A8A13A9A14A'], progress=False)
    assert games[0]['outcome'] in ('win', 'loss', 'stuck'), games[0]['outcome']


def test_vampire_decks_play_to_the_end():
    """Smoke test: 20 seeded decks of the vampire with the warrior and with the huntress, two policies, no exception."""
    for heroes in ('warrior', 'huntress'):
        for policy in ('first', 'random'):
            games = simulate.run(2026, 20, policy, 200, progress=False, characters=(heroes, 'vampire'))
            assert len(games) == 20
            for g in games:
                assert g['outcome'] in ('win', 'loss', 'stuck'), (heroes, policy, g['start'], g['outcome'])


def test_the_three_way_mix_of_warrior_huntress_vampire_plays_to_the_end():
    for policy in ('first', 'random'):
        games = simulate.run(2026, 10, policy, 200, progress=False, characters=('warrior', 'huntress', 'vampire'))
        for g in games:
            assert g['outcome'] in ('win', 'loss', 'stuck'), (policy, g['start'], g['outcome'])


def test_a_deck_with_all_four_vampire_cards_and_heroes_of_each_kind_plays_to_the_end():
    import deck
    import characters
    for h in ('1A15A2A16A3A17A4A18A5A', '10A15B11A16B12A17C13A18D14A', '6A15A10A16A1A17A7A18A11A'):
        assert deck.validate_hash(h) == h
        assert {15, 16, 17, 18} <= {c[0] for c in deck.hash2deck(h)}
        for policy in ('first', 'active', 'random'):
            games = simulate.run(5, 1, policy, 200, hashes=[h], progress=False)
            assert games[0]['outcome'] in ('win', 'loss', 'stuck'), (h, policy, games[0]['outcome'])
    assert characters.implemented_cards() == list(range(1, 64))


def test_pyromancer_decks_play_to_the_end():
    """Smoke test: 20 seeded decks of the pyromancer against the ogre and against the vampire, two policies."""
    for monsters in ('ogre', 'vampire'):
        for policy in ('first', 'random'):
            games = simulate.run(2026, 20, policy, 200, progress=False, characters=('pyromancer', monsters))
            assert len(games) == 20
            for g in games:
                assert g['outcome'] in ('win', 'loss', 'stuck'), (monsters, policy, g['start'], g['outcome'])


def test_a_deck_with_all_five_pyromancer_cards_plays_to_the_end():
    import deck
    for h in ('19A6A20A7A21A8A22A9A23A', '1A19A15A20A16A21A17A22A18A23A'):
        assert deck.validate_hash(h) == h
        for policy in ('first', 'active', 'random'):
            games = simulate.run(5, 1, policy, 200, hashes=[h], progress=False)
            assert games[0]['outcome'] in ('win', 'loss', 'stuck'), (h, policy, games[0]['outcome'])


def test_spider_decks_play_to_the_end():
    """Smoke test: 20 seeded decks of the spider with each hero set, two policies, no exception."""
    for heroes in ('warrior', 'huntress', 'pyromancer'):
        for policy in ('first', 'random'):
            games = simulate.run(2026, 20, policy, 200, progress=False, characters=(heroes, 'spider'))
            assert len(games) == 20
            for g in games:
                assert g['outcome'] in ('win', 'loss', 'stuck'), (heroes, policy, g['start'], g['outcome'])


def test_a_deck_with_all_four_spider_cards_and_heroes_of_each_kind_plays_to_the_end():
    import deck
    for h in ('1A24A2A25A3A26A4A27A5A', '10A24B19A25C11A26D20A27A12A', '6A24A1A25A10A26A19A27A7A'):
        assert deck.validate_hash(h) == h
        for policy in ('first', 'active', 'random'):
            games = simulate.run(5, 1, policy, 200, hashes=[h], progress=False)
            assert games[0]['outcome'] in ('win', 'loss', 'stuck'), (h, policy, games[0]['outcome'])


def test_werewolf_decks_play_to_the_end():
    """Smoke test: 20 seeded decks of the werewolf with each other monster set, two policies, no exception."""
    for monsters in ('ogre', 'vampire', 'spider'):
        for policy in ('first', 'random'):
            games = simulate.run(2026, 20, policy, 200, progress=False, characters=('werewolf', monsters))
            assert len(games) == 20
            for g in games:
                assert g['outcome'] in ('win', 'loss', 'stuck', 'max_turns'), (
                    monsters, policy, g['start'], g['outcome'])


def test_demon_decks_play_to_the_end():
    """Smoke test: 20 seeded decks of the blood demon with each hero set, every policy, no exception."""
    for heroes in ('warrior', 'huntress', 'pyromancer'):
        for policy in simulate.POLICIES:
            games = simulate.run(2026, 20, policy, 200, progress=False, characters=(heroes, 'demon'))
            assert len(games) == 20
            for g in games:
                assert g['outcome'] in ('win', 'loss', 'stuck', 'max_turns'), (heroes, policy, g['start'], g['outcome'])


def test_a_deck_with_all_four_demon_cards_and_heroes_of_each_kind_plays_to_the_end():
    import deck
    for h in ('1A33A2A34A3A35A4A36A5A', '10A33B19A34C11A35D20A36A12A', '28A33A1A34A10A35A19A36A24A'):
        assert deck.validate_hash(h) == h
        for policy in ('first', 'active', 'random'):
            games = simulate.run(5, 1, policy, 200, hashes=[h], progress=False)
            assert games[0]['outcome'] in ('win', 'loss', 'stuck'), (h, policy, games[0]['outcome'])


def test_verdancy_decks_play_to_the_end():
    """Smoke test: 20 seeded decks of the Sentient Verdancy with each hero set, every policy, no exception."""
    for heroes in ('warrior', 'huntress', 'pyromancer', 'werewolf'):
        for policy in simulate.POLICIES:
            games = simulate.run(2026, 20, policy, 200, progress=False, characters=(heroes, 'verdancy'))
            assert len(games) == 20
            for g in games:
                assert g['outcome'] in ('win', 'loss', 'stuck'), (heroes, policy, g['start'], g['outcome'])


def test_a_deck_with_all_four_verdancy_cards_and_heroes_of_each_kind_plays_to_the_end():
    import deck
    for h in ('1A42A2A43A3A44A4A45A5A', '10A42B19A43C11A44D20A45A12A', '28A42A1A43A10A44A19A45A6A'):
        assert deck.validate_hash(h) == h
        for policy in ('first', 'active', 'random'):
            games = simulate.run(5, 1, policy, 200, hashes=[h], progress=False)
            assert games[0]['outcome'] in ('win', 'loss', 'stuck'), (h, policy, games[0]['outcome'])


def test_beastmaster_decks_play_to_the_end():
    """Smoke test: 20 seeded decks of the Beastmaster with each monster set, every policy, no exception."""
    for monsters in ('ogre', 'vampire', 'spider', 'demon', 'verdancy'):
        for policy in simulate.POLICIES:
            games = simulate.run(2026, 20, policy, 200, progress=False, characters=('beastmaster', monsters))
            assert len(games) == 20
            for g in games:
                assert g['outcome'] in ('win', 'loss', 'stuck'), (monsters, policy, g['start'], g['outcome'])


def test_a_deck_with_all_five_beastmaster_cards_and_monsters_of_each_kind_plays_to_the_end():
    import deck
    # the real pair, the p. 33 deck with the vampire, the animal cards on top and on other sections
    for h in ('37A42A38A43A39A44A40A45A41A', '17C41A37A38A40A16A', '40D41C37A6A38B7A39A8A9A',
              '41D24A37C25A40C26A38A27A39B'):
        assert deck.validate_hash(h) == h
        for policy in ('first', 'active', 'random'):
            games = simulate.run(5, 1, policy, 200, hashes=[h], progress=False)
            assert games[0]['outcome'] in ('win', 'loss', 'stuck'), (h, policy, games[0]['outcome'])



REAL_PAIR = '37A38A39A40A41A42A43A44A45A'   # the real pair of the plan: all Beastmaster cards, all Verdancy cards


def _real_pair_orders(n):
    """The real pair in its printed order, then n - 1 seeded orders of it (the decks of simulate.py, seed 2026)."""
    return [REAL_PAIR] + [simulate.random_deck_hash(2026, i, ('beastmaster', 'verdancy')) for i in range(n - 1)]


def _play_real_pair(n):
    import deck
    for h in _real_pair_orders(n):
        assert sorted(deck.Deck(h).cards) == sorted(deck.Deck(REAL_PAIR).cards), h
        for policy in simulate.POLICIES:
            game = simulate.run(2026, 1, policy, 200, hashes=[h], progress=False)[0]
            assert game['outcome'] in ('win', 'loss', 'stuck'), (policy, h, game)


def test_the_real_pair_plays_to_the_end_in_three_orders():
    """The Beastmaster against the Sentient Verdancy, four policies, no exception and no max_turns.
    The longest single menu of these games (and of the 20 orders of the slow test) is 0.035 s
    (39D37D38B45A44A43A42B41D40D, 1963 outcomes): the branching of assist_offers is not capped."""
    _play_real_pair(3)


def test_the_beam_solver_runs_on_the_real_pair(capsys):
    import autosolve
    assert autosolve.main(['--hash', REAL_PAIR, '--method', 'beam', '--beam-width', '200']) == 0
    assert 'not proven: beam search' in capsys.readouterr().out


@pytest.mark.slow
def test_twenty_orders_of_the_real_pair_play_to_the_end():
    _play_real_pair(20)


def test_assassin_and_tangled_hair_decks_play_to_the_end():
    """Smoke test: 20 seeded decks of every applicable pairing (the Assassin against each monster set, each hero set
    against the Tangled Hair), every policy, no exception and no stuck game."""
    import pairs
    pairings = [('assassin', m) for m in pairs.monster_sets()]
    pairings += [(h, 'tangled-hair') for h in pairs.hero_sets() if h != 'assassin']
    for pairing in pairings:
        for policy in simulate.POLICIES:
            games = simulate.run(2026, 20, policy, 200, progress=False, characters=pairing)
            assert len(games) == 20
            for g in games:
                assert g['outcome'] in ('win', 'loss'), (pairing, policy, g['start'], g['outcome'])


def test_a_deck_with_all_the_assassin_and_tangled_hair_cards_plays_to_the_end():
    import deck
    for h in ('47A52A46A53A49A54A48A50A51A', '46A52A47B53A48A54B49A50A51B', '50C51A46A52D47A53B48A54A49A'):
        assert deck.validate_hash(h) == h
        for policy in ('first', 'active', 'random'):
            games = simulate.run(5, 1, policy, 200, hashes=[h], progress=False)
            assert games[0]['outcome'] in ('win', 'loss', 'stuck'), (h, policy, games[0]['outcome'])


def _piper_and_circus_troupe_pairings():
    """The Piper against every monster set, every other hero set against the Circus Troupe."""
    import pairs
    pairings = [('pied-piper', m) for m in pairs.monster_sets()]
    return pairings + [(h, 'circus-troupe') for h in pairs.hero_sets() if h != 'pied-piper']


def test_the_real_pair_of_the_piper_and_the_circus_troupe_plays_to_the_end():
    """The real pair (all five Piper cards with the Rats against the four Circus Troupe cards): 20 seeded decks, every
    policy, no exception. The policies `last`, `active` and `random` end every game. The policy `first` (the hero does
    nothing, the monster takes the first option of its menu: every modifier of the Piper used against the hit) may go
    on without an end: the modifiers are a free defence, so some games reach the turn limit."""
    for policy in simulate.POLICIES:
        games = simulate.run(2026, 20, policy, 200, progress=False, characters=('pied-piper', 'circus-troupe'))
        assert len(games) == 20
        allowed = ('win', 'loss', 'max_turns', 'stuck') if policy == 'first' else ('win', 'loss')
        for g in games:
            assert g['outcome'] in allowed, (policy, g['start'], g['outcome'])


def test_piper_and_circus_troupe_decks_of_every_pairing_play_to_the_end():
    """Smoke test: 3 seeded decks of every applicable pairing (the Piper against each monster set, each hero set against
    the Circus Troupe) with the policies `last` and `random`. The policies `first` and `active` of the whole set are in
    the slow tier: the modifiers of the Piper make single turns of some decks take seconds (measured on 2026-12-31,
    docs/study/2026-12-31-pied-piper-circus-troupe.md)."""
    for pairing in _piper_and_circus_troupe_pairings():
        for policy in ('last', 'random'):
            games = simulate.run(2026, 3, policy, 200, progress=False, characters=pairing)
            assert len(games) == 3
            for g in games:
                assert g['outcome'] in ('win', 'loss'), (pairing, policy, g['start'], g['outcome'])


def mixed_hash(seed, index, per_character=2, beastmaster_pair=False):
    """
    A seeded deck with `per_character` cards of every character (all in section A), shuffled.

    `beastmaster_pair` (default False) takes exactly one Beastmaster hand card (37-39) and one animal card (40 or
    41) instead of `per_character` Beastmaster cards, so that an assist can be offered in every deck.
    """
    import random
    rng = random.Random(f'{seed}:{index}:mixed')
    numbers = []
    for name, cards_of in characters_module.CHARACTERS.items():
        if name not in characters_module.IMPLEMENTED:
            continue
        if beastmaster_pair and name == 'beastmaster':
            numbers += [rng.choice([n for n in cards_of if n <= 39]), rng.choice([n for n in cards_of if n >= 40])]
        else:
            numbers += rng.sample(cards_of, min(per_character, len(cards_of)))
    rng.shuffle(numbers)
    return ''.join(f'{n}A' for n in numbers)


class _AssistCounter(game_module.Listener):
    """Counts the menus that offer an animal card assist (an outcome with a used animal card, Deck.assisted)."""

    def __init__(self):
        self.menus_with_an_assist = 0

    def menu_shown(self, menu):
        if any(d.assisted for d in menu.decks):
            self.menus_with_an_assist += 1


def _assist_menus(h, policy):
    """The number of menus with an assist in the game of the deck `h` (the same moves as simulate.run, index 0)."""
    import random
    import deck
    rng = random.Random(f'2026:0:{policy}:policy')
    counter = _AssistCounter()
    game_module.play(deck.Deck(h), lambda menu: simulate.choose_option(policy, rng, menu.decks, menu.candidates),
                     counter, max_turns=200)
    return counter.menus_with_an_assist


def _play_mixed(decks, policies, per_character=2, beastmaster_pair=False, first=0, count_assists=True, skip=()):
    """Play the seeded mixed decks `first` .. `first + decks - 1`; return how many menus offered an assist (counted
    only with beastmaster_pair and count_assists: a second pass over every game). The decks of `skip` are left out."""
    import deck
    assist_menus = 0
    n_characters = len(characters_module.IMPLEMENTED)
    for index in range(first, first + decks):
        if index in skip:
            continue
        h = mixed_hash(2026, index, per_character, beastmaster_pair)
        assert deck.validate_hash(h) == h
        numbers = {c[0] for c in deck.Deck(h).cards}
        if beastmaster_pair:
            assert len(numbers) == per_character * (n_characters - 1) + 2
            assert numbers & {37, 38, 39} and numbers & {40, 41}, h   # a hand card and an animal card in every deck
        else:
            assert len(numbers) == per_character * n_characters
        for policy in policies:
            game = simulate.run(2026, 1, policy, 200, hashes=[h], progress=False)[0]
            assert game['outcome'] in ('win', 'loss', 'stuck', 'max_turns'), (policy, h, game)
            if beastmaster_pair and count_assists:
                assist_menus += _assist_menus(h, policy)
    return assist_menus


def test_a_few_mixed_decks_of_every_character_play_to_the_end():
    """One card of each implemented character plus a second Beastmaster card, so that every deck has a Beastmaster
    hand card (37-39) and an animal card (40/41): assists are offered next to the mechanics of the other characters
    (inspire, webs, push/pull, teleport). No exception, four policies, and at least one menu offers an assist.
    The slow test below plays 20 more decks of this shape."""
    assert _play_mixed(10, simulate.POLICIES, per_character=1, beastmaster_pair=True) > 0


# mixed decks (with the Pied Piper cards: their modifiers multiply the outcomes of a monster turn) that took more than
# 25 s in one game of one policy (measured on 2026-12-31): deck 15 with `first`, 16 and 20 with `active`, 21 with
# `first`
SLOW_MIXED_DECKS = (15, 16, 20, 21)


@pytest.mark.slow
def test_twenty_mixed_decks_of_every_character_play_to_the_end():
    """The decks 10-29 of the shape of the fast test (one card of each character, a Beastmaster hand card and an
    animal card: 11 cards), four policies, to the end (about 15 s; the whole slow tier takes about 53 s).
    Two cards of every character (20 cards) do not fit: measured on 2026-12-29, single menus of 0.3-1.4 million
    outcomes (30-150 s, more than 3 GB) when werewolf inspire chains meet a large mixed deck (this also happens
    with the cards 1-36 on the engine before the Beastmaster);
    5 of 80 games of mixed_hash(2026, 0-19, 2) did not end in 60 s; a cap of 10 turns does not avoid it (2 of the 20
    decks of sanity.py still grew past 3 GB in the first 10 turns), and neither does a single werewolf card (1 of 20
    decks). Real decks (9 cards) have menus below 0.05 s: this is a cost of the mixed shape, not of a rule, so the
    engine is not capped."""
    _play_mixed(20, simulate.POLICIES, per_character=1, beastmaster_pair=True, first=10, count_assists=False,
                skip=SLOW_MIXED_DECKS)


@pytest.mark.slow
def test_the_whole_card_set_in_one_deck_plays_its_first_turns():
    """All 63 cards at once: a full game takes minutes (single menus have thousands of outcomes), so only 3 turns.
    The decks are chosen by their time: with the Pied Piper and the Circus Troupe (63 cards, the shuffle changed) only
    the decks 2 and 4 of 0-16 finished the 3 turns of the four policies in 30 s (measured on 2026-12-31; 2 takes 1.5 s,
    4 takes 12 s; with 54 cards the decks 2, 3 and 4 took under a second): a cost of the mixed shape (the werewolf
    inspire chains, the modifiers of the Piper), not of a rule."""
    for index in (2, 4):
        h = simulate.random_deck_hash(2026, index, tuple(characters_module.CHARACTERS))
        for policy in simulate.POLICIES:
            game = simulate.run(2026, 1, policy, 3, hashes=[h], progress=False)[0]
            assert game['outcome'] in ('win', 'loss', 'stuck', 'max_turns'), (policy, h, game)


def test_a_random_deck_with_the_tangled_hair_has_card_51_at_the_bottom():
    # Tangled Hair, p. 40 (Additional setup step): "move the card 51 to the bottom of the deck", section A. The other
    # cards keep a seeded order (a deck without card 51 is not touched: the baselines and
    # test_random_deck_hash_default_is_unchanged pin it).
    for index in range(10):
        h = simulate.random_deck_hash(2026, index, ('assassin', 'tangled-hair'))
        assert h.endswith('51A')
        assert sorted(int(n) for n in re.findall(r'(\d+)A', h)) == [46, 47, 48, 49, 50, 51, 52, 53, 54]
    assert len({simulate.random_deck_hash(2026, i, ('assassin', 'tangled-hair')) for i in range(10)}) > 1
