"""One mastery per spin (athlete spec D48), and the energy a season starts with."""

import random

import pytest

from skater_fixtures import load_skater
from skaterrpg import spins
from skaterrpg.capability import can_practise, can_train, spin_ceiling
from skaterrpg.career import SAVE_VERSION, Career
from skaterrpg.data_loader import load_calendar, load_catalog, load_rules
from skaterrpg.recruitment import generate_skater
from skaterrpg.training import train_element
from skaterrpg.webapi import WebGame

CATALOG, RULES = load_catalog(), load_rules()


def skater(**masteries):
    s = load_skater()
    s.stats["spinning"] = s.potential["spinning"] = 100
    for family in spins.families(CATALOG):
        spins.set_mastery(s, family, masteries.get(family, 0), CATALOG)
    return s


@pytest.mark.parametrize("value, level", [(0, 0), (19, 0), (20, 1), (40, 2), (79, 3), (80, 4), (100, 4)])
def test_every_twenty_percent_is_a_level(value, level):
    s = skater(CSp=value)
    assert spins.level_of(value) == level
    learned = [n for n in range(1, 5) if s.consistency[f"CSp{n}"] >= RULES.capability["learned"]]
    assert learned == list(range(1, level + 1))


def test_flying_spins_need_their_position_at_level_2():
    s = skater(CSp=40, SSp=39, LSp=60)
    assert can_train(s, CATALOG["FCSpB"], CATALOG, RULES)[0]
    assert can_train(s, CATALOG["FSSpB"], CATALOG, RULES) == (False, "needs the SSp at Level 2 first")
    assert not can_practise(s, CATALOG["FCCoSpB"], CATALOG, RULES)[0]
    spins.set_mastery(s, "SSp", 40, CATALOG)
    assert can_train(s, CATALOG["FSSpB"], CATALOG, RULES)[0] and can_train(s, CATALOG["FCCoSpB"], CATALOG, RULES)[0]


def test_a_combination_spin_stops_at_her_weakest_basic_spin():
    s, rng = skater(CSp=70, SSp=33, LSp=90, CCoSp=30), random.Random(1)
    s.stats["spinning"] = 80  # room to grow, so the session itself is always possible
    for _ in range(6):
        s.energy = 100
        train_element(s, CATALOG["CCoSpB"], CATALOG, RULES, rng)
    assert spins.mastery(s, "CCoSp") == 33
    ok, why = can_train(s, CATALOG["CCoSp1"], CATALOG, RULES)
    assert not ok and "SSp" in why
    spins.set_mastery(s, "SSp", 60, CATALOG)
    assert can_train(s, CATALOG["CCoSp1"], CATALOG, RULES)[0]


def test_what_she_already_has_is_never_taken_away():
    s = skater(CSp=10, SSp=10, LSp=10, CCoSp=80)
    assert spin_ceiling(s, CATALOG["CCoSpB"], RULES) == 80
    s.stats["spinning"] = 80
    train_element(s, CATALOG["CCoSp4"], CATALOG, RULES, random.Random(1))
    assert spins.mastery(s, "CCoSp") == 80


def test_a_session_moves_a_spin_far_less_than_a_level():
    s, rng = skater(), random.Random(3)
    s.stats["spinning"] = s.potential["spinning"] = 70
    s.strengths, s.weaknesses, sessions = [], [], 0
    while spins.mastery(s, "LSp") < 80:
        s.energy = 100
        train_element(s, CATALOG["LSpB"], CATALOG, RULES, rng)
        sessions += 1
    assert 15 <= sessions <= 45


def test_planned_spins_follow_her_level():
    career = Career(skater(CSp=45, SSp=45, LSp=39, CCoSp=45, FCSp=20))
    career.skater.programs["short"].elements = ["2A", "LSp4", "CCoSpB"]
    career.finish_session("", RULES)
    assert career.skater.programs["short"].elements == ["2A", "LSp1", "CCoSp2"]


def test_the_category_limits_the_planned_level():
    s = skater(LSp=100)
    assert spins.at_her_level(s, CATALOG["LSpB"], CATALOG, 2).code == "LSp2"


@pytest.mark.parametrize("row, low, high", [([100, 100, 100, 100, 100], 100, 100), ([100, 100, 60, 0, 0], 40, 59),
                                            ([30, 0, 0, 0, 0], 1, 19), ([100, 100, 100, 100, 50], 80, 80)])
def test_older_saves_keep_the_level_she_had(row, low, high):
    data = Career(load_skater(), category="senior").to_dict()
    data["version"] = 10
    data["skater"].pop("spins")
    for level, value in zip("B1234", row):
        data["skater"]["consistency"]["LSp" + level] = value
    career = Career.from_dict(data)
    assert SAVE_VERSION == 11 and low <= spins.mastery(career.skater, "LSp") <= high


def test_recruits_follow_the_rules_for_spins():
    for seed in range(8):
        s = generate_skater(15, random.Random(seed), catalog=CATALOG, rules=RULES)
        basics = [spins.mastery(s, b) for b in RULES.spins["basic"]]
        assert spins.mastery(s, "CCoSp") <= min(basics)
        assert not spins.mastery(s, "FCSp") or spins.mastery(s, "CSp") >= 40


def test_the_screens_show_each_spin_once():
    game = WebGame(seed=4)
    game.roll_recruit(13)
    game.take_recruit("career", "junior")
    rows = game.elements("spin")
    assert sorted(r["label"] for r in rows if r["code"] != "ChSp1") == sorted(spins.families(CATALOG))
    csp = next(r for r in rows if r["code"].startswith("CSp"))
    before = spins.mastery(game.career.skater, "CSp")
    assert csp["training"] == before
    game.train(csp["code"])
    assert f"CSp training: {before}%" in game.career.sessions[0]
    assert [r["label"] for r in game.capabilities()["spins"]] == [r["label"] for r in rows if r["code"] != "ChSp1"]


def test_a_new_season_starts_with_full_energy():
    career = Career(load_skater())
    career.skater.energy, career.week = 12, load_calendar()["season_weeks"]
    career.finish_week(load_calendar(), RULES, random.Random(0))
    assert career.week == 1 and career.skater.energy == 100
    assert career.skater.condition == "Great"
