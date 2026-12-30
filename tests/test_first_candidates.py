"""Three skaters to choose from at the start (club D35)."""

import json
import random

from skaterrpg import __main__ as start
from skaterrpg.data_loader import load_rules
from skaterrpg.recruitment import first_candidates
from skaterrpg.webapi import WebGame


def test_three_of_one_age_or_of_different_ages():
    for seed in range(4):
        same = first_candidates(13, random.Random(seed))
        mixed = first_candidates(None, random.Random(seed))
        assert [s.age for s in same] == [13] * 3 and len({s.age for s in mixed}) == 3
        assert len({s.name for s in same}) == len({s.name for s in mixed}) == 3


def test_the_web_game_takes_the_one_she_chose():
    game = WebGame(3)
    rows = json.loads(json.dumps(game.roll_recruits(15)))
    assert len(rows) == 3
    game.show_recruit(0)
    shown = game.show_recruit(2)
    assert shown["name"] == rows[2]["name"] and shown["category_options"]["eligible"]
    assert game.take_recruit("career", "junior")["skater"]["name"] == rows[2]["name"]


def test_the_terminal_offers_three_and_three_others(monkeypatch, capsys):
    answers = iter(["13", "4", "2", "2", "1"])  # age, three others, the second one, her capabilities, take her
    monkeypatch.setattr("builtins.input", lambda *_: next(answers))
    skater = start.pick_skater(load_rules(), random.Random(1))
    assert skater.age == 13 and next(answers, None) is None
    assert capsys.readouterr().out.count(skater.name) >= 2
