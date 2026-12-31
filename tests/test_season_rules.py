"""2026-27 Junior and Senior layout rules, and what happens in later seasons."""
import json
import random

import pytest

from skaterrpg.career import Career
from skaterrpg.competition_categories import (eligible_categories, get_segment_rules, program_problems,
                                              programs_for_category, season_id)
from skaterrpg.data_loader import load_catalog, load_rules
from skaterrpg.models import Program
from skaterrpg.recruitment import generate_skater
from skaterrpg.webapi import WebGame

CATALOG, RULES = load_catalog(), load_rules()
SPINS = ["FCSp4", "LSp4", "CCoSp4"]


def problems(segment, elements, category="junior", season="2026-27"):
    return " ".join(program_problems(Program(segment, elements), CATALOG, RULES, category, season))


def test_every_generated_program_is_legal_at_every_age_category_and_season():
    for age in range(6, 20):
        for seed in range(4):
            skater = generate_skater(age, random.Random(seed))
            for category in eligible_categories(age):
                for year in (2026, 2027, 2028, 2029, 2033):
                    programs = programs_for_category(skater, CATALOG, RULES, category, season_id(year))
                    for segment, program in programs.items():
                        if category == "novice" and segment == "short":
                            continue
                        found = program_problems(program, CATALOG, RULES, category, season_id(year))
                        assert found == [], (age, seed, category, year, program.elements)


def test_junior_short_program_accepts_the_prescribed_layout():
    assert problems("short", ["2A", "3F+3T", "3Lz", *SPINS, "StSq4"]) == ""


@pytest.mark.parametrize("elements, message", [
    (["2A", "3Lz+3T", "3F", *SPINS, "StSq4"], "requires a solo Lz"),  # a Lutz inside the combination is not enough
    (["2A", "3Lz+3T", "3Lz", *SPINS, "StSq4"], "may not be repeated"),
    (["3F", "3F+3T", "3Lz", *SPINS, "StSq4"], "solo Axel"),
    (["1A", "3F+3T", "3Lz", *SPINS, "StSq4"], "Axel has to be a double"),
    (["2A", "3S", "3Lz", *SPINS, "StSq4"], "one combination"),
    (["2A", "3F+3T", "3Lz", "FSSp4", "LSp4", "CCoSp4", "StSq4"], "flying spin (FCSp)"),
    (["2A", "3F+3T", "3Lz", "FCSp4", "CSp4", "CCoSp4", "StSq4"], "spin in one position"),
    (["2A", "3F+3T", "3Lz", "FCSp4", "LSp4", "FCCoSp4", "StSq4"], "combination spin (CCoSp)"),
    (["2A", "3F+3T", "3Lz", *SPINS], "room for a step sequence"),
])
def test_junior_short_program_problems(elements, message):
    assert message in problems("short", elements)


@pytest.mark.parametrize("category", ["junior", "senior"])
@pytest.mark.parametrize("jumps, message", [
    (["2A", "3Lz+3T", "3F+2T", "3Lo", "3S", "3F"], ""),
    (["3Lz+3T", "3F+2T+2Lo", "3Lo", "2A", "3S", "3F"], ""),
    (["3Lz+3T", "3F+2A", "3Lo", "2A", "3S", "3F"], ""),  # one combination and one sequence
    (["2A", "3Lz", "3F", "3Lo", "3S", "3T", "2Lz"], "at most 6 jump elements"),
    (["3Lz+3T", "3F+2T", "2A+2Lo", "3Lo", "3S", "3T"], "at most 2 combinations"),
    (["3Lz+2A", "3F+2A", "3Lo"], "one combination and one sequence"),
    (["3Lz+2T+2Lo", "2A+2T+2Lo", "3Lo"], "at most 2 jumps in this combination"),
    (["3Lz+2T+2Lo+2S", "2A"], "at most 3 jumps"),
    (["3Lz", "3F", "3Lo"], "requires an Axel"),
    (["2A", "3Lz", "3Lz", "3F", "3F", "3Lo+3Lo"], "only 2 different"),
    (["2A+2T", "3Lz+2T+2Lo", "2T"], "2T: at most twice"),
])
def test_free_skate_jump_rules(category, jumps, message):
    steps = ["StSq4"] if category == "senior" else []
    found = problems("free", [*jumps, "FCSp4", "CCoSp4", "ChSp1", *steps, "ChSq1"], category)
    assert message in found if message else found == ""


def test_later_seasons_keep_rules_and_say_they_are_carried_over():
    rules = get_segment_rules("senior", "2031-32", "free")
    assert rules["max_jump_elements"] == 6 and rules["second_half_bonus"]["factor"] == 1.1
    assert "carried over" in rules["validation_status"]
    junior = get_segment_rules("junior", "2027-28", "short")
    assert (junior["solo_jump"], junior["flying_spin"]) == ("F", "FSSp")
    assert junior["second_half_bonus"]["jump_elements"] == 1
    assert "second_half_bonus" not in get_segment_rules("junior", "2024-25", "short")


def test_a_junior_season_saved_with_the_stuck_rotation_gets_a_legal_short_program():
    game = WebGame(seed=2)
    game.roll_recruit(14)
    game.take_recruit("career", "junior")
    game.career.season_start_year = 2029
    skater = game.skater
    skater.programs = programs_for_category(skater, CATALOG, RULES, "junior", "2029-30")
    skater.programs["short"].familiarity = 44
    data = json.loads(game.save())
    data.update(version=10, season_start_year=2030)
    again = Career.from_dict(data)
    short = again.skater.programs["short"]
    assert program_problems(short, CATALOG, RULES, "junior", "2030-31") == []
    assert short.familiarity > 0 and again.skater.programs["free"].elements == skater.programs["free"].elements
    data["season_start_year"] = 2029  # a season that was right stays as it is
    assert Career.from_dict(data).skater.programs["short"].elements == skater.programs["short"].elements


def test_a_stale_junior_short_program_is_reported_and_kept_after_loading():
    game = WebGame(seed=2)
    game.roll_recruit(14)
    game.take_recruit("career", "junior")
    assert game.week()["rule_problems"] == []
    game.career.season_start_year += 1  # 2027-28 asks for a flip and a flying sit spin
    before = list(game.skater.programs["short"].elements)
    loaded = WebGame()
    view = loaded.load(game.save())
    assert any("requires a solo F jump" in p for p in view["rule_problems"])
    assert loaded.skater.programs["short"].elements == before
    assert isinstance(loaded.career, Career)
