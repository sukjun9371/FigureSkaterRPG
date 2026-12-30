"""Three skaters to choose from at the start (club D35)."""

import json
import random
from types import SimpleNamespace

from skaterrpg import __main__ as start
from skaterrpg.data_loader import load_rules
from skaterrpg.models import clean_name
from skaterrpg.recruitment import first_candidates
from skaterrpg.webapi import WebGame


def test_three_random_skaters_of_different_ages():
    for seed in range(8):
        found = first_candidates(random.Random(seed))
        assert len({s.age for s in found}) == len({s.name for s in found}) == 3
        assert len({tuple(s.potential.values()) for s in found}) == 3


def test_the_web_game_takes_the_one_she_chose():
    game = WebGame(3)
    rows = json.loads(json.dumps(game.roll_recruits()))
    assert len(rows) == 3
    game.show_recruit(0)
    shown = game.show_recruit(2)
    assert shown["name"] == rows[2]["name"] and shown["category_options"]["eligible"]
    assert game.take_recruit("career")["skater"]["name"] == rows[2]["name"]


def test_the_terminal_offers_three_and_three_others(monkeypatch, capsys):
    answers = iter(["4", "2", "2", "1"])  # three others, the second one, her capabilities, take her
    monkeypatch.setattr("builtins.input", lambda *_: next(answers))
    skater = start.pick_skater(load_rules(), random.Random(1))
    assert next(answers, None) is None
    assert capsys.readouterr().out.count(skater.name) >= 2


def test_names_are_tidied_and_never_empty():
    assert clean_name("  Mina \n  Seo ", "X") == "Mina Seo" and clean_name("김하늘", "X") == "김하늘"
    assert clean_name("   ", "X") == clean_name(None, "X") == "X" and len(clean_name("a" * 99, "X")) == 24


def test_the_player_names_her_skaters_and_the_club():
    game = WebGame(3)
    game.roll_recruits()
    game.show_recruit(1)
    week = game.take_recruit("career", None, "Mina Seo", "Han River SC")
    assert week["skater"]["name"] == "Mina Seo" and game.club()["name"] == week["skater"]["club"] == "Han River SC"
    game.career.club.funds = 9000
    game.candidates()
    news = game.sign(0, "Hana Test")["news"]
    assert game.skater.name == "Hana Test" and game.skater.club == "Han River SC" and "Hana Test joins Han River SC" in news[0]
    assert any("Hana Test" in row["text"] for row in game.career.club.ledger)


def test_an_empty_name_keeps_hers():
    game = WebGame(3)
    game.roll_recruits()
    hers = game.show_recruit(1)["name"]
    assert game.take_recruit("career", None, "  ")["skater"]["name"] == hers


def test_first_ages_center_on_10_to_14(monkeypatch):
    seen = []
    monkeypatch.setattr("skaterrpg.recruitment.generate_skater",
                        lambda age, *a, **k: seen.append(age) or SimpleNamespace(name=str(len(seen)), age=age))
    for seed in range(300):
        found = [s.age for s in first_candidates(random.Random(seed))]
        assert found == sorted(set(found)) and len(found) == 3
    assert sum(10 <= a <= 14 for a in seen) > 0.75 * len(seen) and min(seen) >= 6 and max(seen) <= 19 and set(seen) - set(range(10, 15))
