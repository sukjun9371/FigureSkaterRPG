"""Changing the free skate between the segments of a competition."""

import json
import random

import pytest

from skater_fixtures import load_skater
from skaterrpg import career_menu
from skaterrpg.career import Career
from skaterrpg.competition import Competition
from skaterrpg.competition_categories import planned_base
from skaterrpg.data_loader import load_catalog, load_events, load_names, load_rules
from skaterrpg.minigame import AutoExecutor
from skaterrpg.webapi import WebGame

CATALOG, RULES = load_catalog(), load_rules()


def skate(game, view):
    while view["type"] not in ("segment_done", "competition_done"):
        view = game.answer({})
    return view


@pytest.fixture
def game():
    g = WebGame(5)
    g.roll_recruit(17)
    g.take_recruit("career", "senior")
    g.career.plan, g.career.week = {"club_cup": "registered"}, next(w for e, w in weeks(g) if e == "club_cup")
    return g


def weeks(g):
    from skaterrpg import season_plan
    return [(r["id"], r["week"]) for r in season_plan.season_view(g.career, g.calendar, g.events)]


def test_the_free_can_change_after_the_short_and_comes_back_afterwards(game):
    free = game.skater.programs["free"]
    before, familiarity = list(free.elements), free.familiarity
    assert skate(game, game.start_competition())["segment"] == "short"
    plan = game.free_plan()
    json.dumps(plan)
    assert plan["situation"].startswith("Place ") and plan["base"] > 0
    row = next(i for i, e in enumerate(plan["elements"]) if e["code"] and "+" not in e["code"] and e["training"][0] and "ump" in e["place"])
    simpler = next(c["code"] for c in game.program_choices("free", row)["rows"] if c["code"] not in before)
    changed = game.program_edit("free", "set", row, simpler)
    assert changed["familiarity"] < familiarity
    done = skate(game, game.next_segment())
    assert done["segment"] == "free" and game.comp.results["free"]
    final = game.next_segment()
    assert free.elements == before and free.familiarity >= familiarity  # competing still adds some
    assert any("back to the program" in line for line in final["earned"])


def test_nothing_is_said_when_nothing_changed(game):
    skate(game, game.start_competition())
    skate(game, game.next_segment())
    assert not any("back to the program" in line for line in game.next_segment()["earned"])


def test_a_quick_competition_can_change_it_too():
    g = WebGame(2)
    g.roll_recruit(18)
    g.take_recruit("quick", "senior")
    skate(g, g.start_competition("nationals"))
    before = list(g.skater.programs["free"].elements)
    g.free_plan()
    g.program_edit("free", "clear", 0)
    assert g.skater.programs["free"].elements != before
    skate(g, g.next_segment())
    assert g.next_segment()["type"] == "competition_done" and g.skater.programs["free"].elements == before


def test_the_situation_names_the_gaps():
    event = next(e for e in load_events() if e.id == "nationals")
    comp = Competition(event, load_skater(), CATALOG, RULES, AutoExecutor(random.Random(1)), load_names(), random.Random(1))
    for i, e in enumerate(x for x in comp.entries if not x.is_player):
        e.short = 70.0 - i
    comp.player.short = 65.5
    assert comp.situation() == "Place 6 after the short: 4.50 behind the leader, 2.50 behind third place, 0.50 ahead of place 7."
    comp.player.short = 75.0
    assert comp.situation() == "Place 1 after the short: 5.00 ahead of place 2."


def test_planned_base_counts_the_second_half_bonus_and_drops_what_does_not_count():
    from skaterrpg.models import Program
    one = planned_base(Program("free", ["2A"]), CATALOG, "senior", "2026-27")
    assert one == round(CATALOG["2A"].base_value * 1.1, 2)
    many = planned_base(Program("free", ["2A"] * 4), CATALOG, "senior", "2026-27")
    assert many < 4 * one


def test_the_terminal_offers_it(monkeypatch):
    career = Career(load_skater())
    screens = career_menu.CareerScreens(career, random.Random(1), auto=True)
    before = list(career.skater.programs["free"].elements)
    seen = []

    def edit(segment):
        seen.append(segment)
        career.skater.programs[segment].elements.pop()

    monkeypatch.setattr(screens, "edit_program", edit)
    monkeypatch.setattr(career_menu, "choose", lambda prompt, options: 1 if "Change it for this competition" in options else 0)
    monkeypatch.setattr("builtins.input", lambda *_: "")
    assert screens.competition_week("club_cup")
    assert seen == ["free"] and career.skater.programs["free"].elements == before


def test_fourth_place_sees_the_gap_to_the_podium():
    event = next(e for e in load_events() if e.id == "nationals")
    comp = Competition(event, load_skater(), CATALOG, RULES, AutoExecutor(random.Random(1)), load_names(), random.Random(1))
    for i, e in enumerate(x for x in comp.entries if not x.is_player):
        e.short = 70.0 - i
    comp.player.short = 67.5
    assert "0.50 behind third place" in comp.situation()
