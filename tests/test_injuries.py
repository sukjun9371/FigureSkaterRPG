"""Injuries from training a tired skater (athlete D50)."""

import json
import random

import pytest

from skater_fixtures import load_skater
from skaterrpg import spins
from skaterrpg.capability import combo_training, ladder, training
from skaterrpg.career import Career, migrate_save
from skaterrpg.data_loader import load_calendar, load_catalog, load_injury_rules, load_rules
from skaterrpg.injuries import attribute_kind, heal, maybe_injure, session_chance
from skaterrpg.webapi import WebGame

RULES, CATALOG, CALENDAR = load_rules(), load_catalog(), load_calendar()


class Unlucky(random.Random):
    """Every chance comes true."""

    def random(self):
        return 0.0


def hurt(severity, seed=0):
    """A skater injured this way, and how she was before."""
    for n in range(seed, 5000):
        s = load_skater()
        s.energy = 0
        before = json.loads(json.dumps([s.consistency, s.spins, s.combo]))
        maybe_injure(s, "jump", CATALOG, random.Random(n))
        if s.injury.get("severity") == severity:
            return s, before
    raise AssertionError(f"no {severity} injury")


def career_game(category="junior"):
    game = WebGame(3)
    game.roll_recruit(16)
    game.take_recruit("career", category)
    return game


def test_a_rested_skater_rarely_gets_hurt_and_a_tired_one_more_often():
    safe = load_injury_rules()["safe_energy"]
    assert session_chance(safe, "jump") == session_chance(100, "jump")
    assert 0 < session_chance(100, "jump") < 0.01 < session_chance(safe - 10, "jump")
    assert 0 < session_chance(safe - 10, "jump") < session_chance(10, "jump") < 0.2
    assert session_chance(20, "jump") > session_chance(20, "element") > session_chance(20, "attribute") > 0
    assert session_chance(0, "rest") == session_chance(0, attribute_kind("mentality", RULES)) == 0


def test_every_kind_of_session_has_a_risk():
    risks = load_injury_rules()["session_risk"]
    assert set(risks) == set(RULES.training["energy"]) - {"competition", "rest", "weekly_recovery"}
    for name in RULES.training["attributes"]:
        assert attribute_kind(name, RULES) in {*risks, "rest"}


def test_only_a_severe_injury_costs_training_and_harder_jumps_lose_more():
    for severity in ("minor", "moderate"):
        s, before = hurt(severity)
        assert [s.consistency, s.spins, s.combo] == before
    s, (elements, mastery, combos) = hurt("severe")
    lost = {c: elements[c] - v for c, v in s.consistency.items() if c in CATALOG and CATALOG[c].is_jump}
    assert lost["3T"] > lost["2T"] > 0 and lost["1T"] == 0
    assert all(0 < v < mastery[f] or v == mastery[f] == 0 or v == 1 for f, v in s.spins.items())
    assert any(v < combos[c] for c, v in s.combo.items())
    for e in CATALOG.values():
        if e.is_leveled_spin:
            assert training(s, e) == spins.level_training(s.spins.get(e.family, 0), e.rank)
        elif e.is_jump:
            values = [training(s, r) for r in ladder(e, CATALOG)]
            assert values == sorted(values, reverse=True)
            assert combo_training(s, e) <= training(s, e)
            assert training(s, e) > 0 or elements.get(e.code, 0) == 0  # nothing is forgotten


def test_she_is_out_for_the_weeks_it_says():
    for severity in load_injury_rules()["severities"]:
        if severity.get("ends_career"):
            continue
        s, _ = hurt(severity["name"])
        weeks = s.injury["weeks"]
        assert severity["weeks"][0] <= weeks - 1 <= severity["weeks"][1]
        news = [heal(s) for _ in range(weeks)]
        assert not any(news[:-1]) and "recovered" in news[-1][0] and not s.injury


def test_the_break_between_seasons_heals_everything():
    career = Career(load_skater(), week=CALENDAR["season_weeks"])
    career.skater.injury = {"name": "sprained ankle", "severity": "moderate", "weeks": 4}
    assert any("recovered" in line for line in career.finish_week(CALENDAR, RULES, random.Random(0)))
    assert not career.skater.injury


def test_a_hard_session_when_tired_can_injure_her_and_then_she_can_only_rest():
    game = career_game()
    s = game.skater
    s.energy = 20
    assert "%" in game.week()["injury_risk"]
    game.rng = Unlucky(1)
    view = game.train_attribute("jumping")
    assert view["injury"] and any("INJURY" in line for line in view["sessions"]["reports"]) and not view["injury_risk"]
    assert view["sessions"]["done"] == 1
    for call in (lambda: game.train("1T"), lambda: game.train_attribute("stamina"), lambda: game.run_through("free"), game.start_competition):
        with pytest.raises(ValueError, match="injured"):
            call()
    rows = {r["id"]: r for r in game.attributes()}
    assert rows["jumping"]["injured"] and not rows["jumping"]["trainable"] and not rows["mentality"]["injured"]
    assert len(game.career.sessions) == 1
    game.train_attribute("mentality")
    game.rest()


def test_now_and_then_an_injury_ends_her_career(monkeypatch):
    severities = load_injury_rules()["severities"]
    last = [s for s in severities if s.get("ends_career")]
    assert len(last) == 1 and 0 < last[0]["weight"] / sum(s["weight"] for s in severities) < 0.1
    game = career_game()
    game.career.week = 28  # the last session of the season: she still gets her farewell
    game.rest()
    game.skater.energy = 10
    monkeypatch.setitem(load_injury_rules(), "severities", last)
    game.rng = Unlucky(1)
    view = game.train_attribute("jumping")
    assert view["retired"] and view["season"] == 1 and "has to retire" in view["sessions"]["reports"][-1]
    assert game.load(game.save())["retired"] and game.farewell()["injury"] in last[0]["injuries"]
    game.candidates()
    week = game.sign(0)
    assert not week["retired"] and week["season"] == 2 and week["injury"] is None


def test_a_rested_skater_gets_no_warning_but_can_be_unlucky():
    game = career_game()
    game.rng = Unlucky(1)
    game.skater.energy = 100
    assert not game.week()["injury_risk"]
    view = game.train_attribute("jumping")
    assert view["injury"] and "bad fall" in view["sessions"]["reports"][-1]


def test_injuries_are_saved_and_older_saves_have_none():
    career = Career(load_skater())
    career.skater.injury = {"name": "sore knee", "severity": "minor", "weeks": 2}
    data = json.loads(json.dumps(career.to_dict()))
    assert Career.from_dict(data).skater.injury == career.skater.injury
    data["version"] = 11
    del data["skater"]["injury"]
    assert migrate_save(data)["skater"]["injury"] == {}


def test_the_terminal_blocks_training_while_injured(monkeypatch, capsys):
    from skaterrpg import career_menu

    career = Career(load_skater())
    career.skater.injury = {"name": "sore knee", "severity": "minor", "weeks": 2}
    monkeypatch.setattr("builtins.input", lambda *_: "1")
    screens = career_menu.CareerScreens(career, random.Random(1))
    screens.header()
    assert screens.training_week() is False and not career.sessions
    assert "sore knee" in capsys.readouterr().out
