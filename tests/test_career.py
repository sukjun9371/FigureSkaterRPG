"""Tests for capabilities, training weeks, the career calendar and saving."""

import random

import pytest

from skaterrpg.capability import LEARNED, LOCKED, MASTERED, NEW, can_train, ceiling, prerequisite, status
from skaterrpg.career import Career, load_career, new_career, save_career
from skaterrpg.data_loader import load_calendar, load_catalog, load_rules, load_skater, load_skaters
from skaterrpg.minigame import hold_chance, landing_check
from skaterrpg.models import ElementType, Outcome, Program
from skaterrpg.programs import program_warnings, validate_program
from skaterrpg.training import add_fatigue, element_gain, rest, train_element, train_fitness

CATALOG = load_catalog()
RULES = load_rules()


def blank_skater(**changes):
    skater = load_skater()
    skater.consistency = {}
    skater.strengths, skater.weaknesses = [], []
    skater.fatigue, skater.condition = 0, "Normal"
    for name, value in changes.items():
        setattr(skater, name, value)
    return skater


# ---------------------------------------------------------------- capabilities


def test_every_starting_skater_has_legal_programs():
    for skater in load_skaters():
        for program in skater.programs.values():
            assert validate_program(program, CATALOG, RULES) == [], skater.name


def test_lower_rungs_are_filled_in():
    mira = load_skater()
    assert mira.consistency["2Lz"] >= mira.consistency["3Lz"]
    assert mira.consistency["FCSp3"] == mira.consistency["FCSp4"]


def test_ladders_and_prerequisites():
    assert prerequisite(CATALOG["3T"], CATALOG).code == "2T"
    assert prerequisite(CATALOG["2A"], CATALOG).code == "1A"
    assert prerequisite(CATALOG["LSp1"], CATALOG).code == "LSpB"
    assert prerequisite(CATALOG["1T"], CATALOG) is None
    assert prerequisite(CATALOG["StSqB"], CATALOG) is None


def test_status_and_locking():
    skater = blank_skater(consistency={"2T": 90, "3T": 40})
    assert status(skater, CATALOG["2T"], CATALOG, RULES) == MASTERED
    assert status(skater, CATALOG["4T"], CATALOG, RULES) == LOCKED  # 3T not learned yet
    assert status(skater, CATALOG["3S"], CATALOG, RULES) == LOCKED  # 2S never trained
    assert status(skater, CATALOG["1S"], CATALOG, RULES) == NEW
    skater.consistency["3T"] = 55
    assert status(skater, CATALOG["3T"], CATALOG, RULES) == LEARNED
    ok, why = can_train(skater, CATALOG["3S"], CATALOG, RULES)
    assert not ok and "2S" in why


def test_talent_sets_the_ceiling():
    jumper = blank_skater(stats={**load_skater().stats, "jumping": 90})
    weak = blank_skater(stats={**load_skater().stats, "jumping": 60})
    assert ceiling(jumper, CATALOG["3A"], RULES) > ceiling(weak, CATALOG["3A"], RULES)
    assert ceiling(jumper, CATALOG["2T"], RULES) == 100
    weak.weaknesses = ["A"]
    assert ceiling(weak, CATALOG["3A"], RULES) == RULES.capability["min_ceiling"]


# ---------------------------------------------------------------- landing beyond capability


def test_untrained_elements_rarely_hold_even_when_typed_right():
    learned = RULES.capability["learned"]
    assert hold_chance(5, RULES.luck_scale, learned, RULES.landing_floor) < 0.15
    assert hold_chance(80, RULES.luck_scale, learned, RULES.landing_floor) == pytest.approx(0.93)
    assert hold_chance(99, RULES.luck_scale, learned, RULES.landing_floor) < 1  # not fully trained: below 100%
    # no jump at the learned line
    just_below = hold_chance(49.999, RULES.luck_scale, learned, RULES.landing_floor)
    assert just_below == pytest.approx(hold_chance(50, RULES.luck_scale, learned, RULES.landing_floor), abs=1e-3)


def test_beyond_capability_slips_two_steps():
    rng = random.Random(0)
    outcome, note = landing_check(Outcome.CLEAN, 0, ElementType.JUMP, 1.0, rng, learned_at=50, floor=0.0)
    assert outcome is Outcome.UNDER_ROTATED and note


def test_program_warnings_flag_unlearned_elements():
    mira = load_skater()
    program = Program("short", ["3A", "3Lz+3T", "LSp4"])
    warnings = program_warnings(program, mira, CATALOG, RULES)
    assert len(warnings) == 1 and warnings[0].startswith("3A")


# ---------------------------------------------------------------- training


def test_training_raises_an_element_and_adds_fatigue():
    skater = blank_skater(consistency={"2A": 80})
    line = train_element(skater, CATALOG["2A"], CATALOG, RULES, random.Random(0))
    assert skater.consistency["2A"] > 80
    assert skater.consistency["1A"] == skater.consistency["2A"]  # ladder kept in order
    assert skater.fatigue > 0
    assert "2A training" in line


def test_training_slows_near_the_ceiling():
    low = element_gain(blank_skater(consistency={"2T": 10}), CATALOG["2T"], RULES, random.Random(1))
    high = element_gain(blank_skater(consistency={"2T": 90}), CATALOG["2T"], RULES, random.Random(1))
    assert low > high >= 1


def test_more_talent_learns_faster():
    def gain(jumping):
        stats = {**load_skater().stats, "jumping": jumping}
        return element_gain(blank_skater(stats=stats, consistency={"2A": 60, "3T": 20}), CATALOG["3T"], RULES, random.Random(2))

    assert gain(90) > gain(55)


def test_training_never_passes_the_ceiling():
    skater = blank_skater(consistency={"2A": 90})
    top = ceiling(skater, CATALOG["3A"], RULES)
    rng = random.Random(3)
    for _ in range(80):
        skater.fatigue = 0
        if not can_train(skater, CATALOG["3A"], CATALOG, RULES)[0]:
            break
        train_element(skater, CATALOG["3A"], CATALOG, RULES, rng)
    assert skater.consistency["3A"] == top


def test_locked_elements_cannot_be_trained():
    with pytest.raises(ValueError):
        train_element(blank_skater(), CATALOG["3T"], CATALOG, RULES, random.Random(0))


def test_stamina_means_less_fatigue_and_rest_recovers():
    fit = blank_skater(stats={**load_skater().stats, "stamina": 95})
    unfit = blank_skater(stats={**load_skater().stats, "stamina": 40})
    add_fatigue(fit, 20)
    add_fatigue(unfit, 20)
    assert fit.fatigue < unfit.fatigue
    before = unfit.fatigue
    rest(unfit, RULES)
    assert unfit.fatigue < before
    train_fitness(unfit, RULES)
    assert unfit.stat("stamina") == 40 + RULES.training["fitness_stamina_gain"]


# ---------------------------------------------------------------- career


def test_calendar_and_competition_weeks():
    calendar = load_calendar()
    career = Career(load_skater())
    assert career.is_off_season(calendar) and career.can_train(calendar)
    week, event = career.next_competition(calendar)
    assert week > calendar["off_season_until"]
    career.week = week
    assert career.competition_this_week(calendar) == event
    assert not career.can_train(calendar)


def test_season_rolls_over():
    calendar = load_calendar()
    career = new_career(load_skater(), RULES, random.Random(0))
    age = career.skater.age
    career.week = calendar["season_weeks"]
    news = career.finish_week(calendar, RULES, random.Random(0))
    assert (career.season, career.week, career.skater.age) == (2, 1, age + 1)
    assert news


def test_save_and_load_round_trip(tmp_path):
    career = new_career(load_skaters()[2], RULES, random.Random(0))
    career.week = 7
    career.skater.programs["short"].elements.append("3A")
    career.record("club_cup", 2, 8, 101.5)
    path = tmp_path / "career.json"
    save_career(career, path)
    loaded = load_career(path)
    assert loaded.week == 7 and loaded.history == career.history
    assert loaded.skater == career.skater
    assert load_career(tmp_path / "missing.json") is None


def test_auto_mode_is_harsh_on_unlearned_elements():
    from skaterrpg.minigame import AutoExecutor, ElementTask

    def falls(consistency):
        executor = AutoExecutor(random.Random(4), learned_at=50)
        task = ElementTask(1, "3A", ElementType.JUMP, "jump_hard", 5, 6.0, consistency)
        return sum(executor.attempt(task).outcome is Outcome.FALL for _ in range(1000))

    assert falls(5) > 600  # an untrained 3A mostly ends on the ice
    assert falls(80) < 100
