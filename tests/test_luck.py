"""Tests for the skater's luck: condition, strengths and
weaknesses, the landing roll, and the surprise key."""

import random

import pytest

from skaterrpg.career import Career
from skaterrpg.condition import update_condition
from skaterrpg.data_loader import load_calendar, load_catalog, load_rules
from skater_fixtures import load_skater
from skaterrpg.engine import effective_consistency
from skaterrpg.minigame import (
    ElementTask,
    LiveKeyExecutor,
    landing_check,
    make_sequence,
    render_timer_line,
    surprise_key,
)
from skaterrpg.models import ElementType, Outcome

from test_minigame import FakeReader


def consistency_of(code, **changes):
    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    for name, value in changes.items():
        setattr(skater, name, value)
    program = skater.programs["short"]
    return effective_consistency(skater, [catalog[code]], program, 0, 7, rules)


# ---------------------------------------------------------------- condition


def test_condition_changes_consistency():
    great = consistency_of("3T", condition="Great")
    normal = consistency_of("3T", condition="Normal")
    bad = consistency_of("3T", condition="Bad")
    assert great > normal > bad


@pytest.mark.parametrize("energy, name", [(100, "Great"), (90, "Great"), (89, "Good"), (75, "Good"), (74, "Normal"), (50, "Normal"),
                                          (49, "Off"), (30, "Off"), (29, "Bad"), (0, "Bad")])
def test_condition_follows_energy_and_nothing_else(energy, name):
    rules = load_rules()
    for composure in (10, 90):
        skater = load_skater()
        skater.energy, skater.composure = energy, composure
        assert update_condition(skater, rules) == skater.condition == name
    modifiers = [t["modifier"] for t in rules.conditions]
    assert modifiers == sorted(modifiers, reverse=True)


def test_condition_is_up_to_date_after_a_session_a_week_and_loading():
    career, rules = Career(load_skater()), load_rules()
    career.skater.energy = 95
    career.finish_session("", rules)
    assert career.skater.condition == "Great"
    career.skater.energy = 20
    assert Career.from_dict(career.to_dict()).skater.condition == "Bad"
    career.skater.energy = 60
    career.finish_week(load_calendar(), rules, random.Random(0))
    assert career.skater.condition == next(t["name"] for t in rules.conditions if career.skater.energy >= t["min_energy"])


# ---------------------------------------------------------------- strengths


def test_strengths_and_weaknesses_shift_consistency():
    # Same practised consistency (80) for both, only the strength/weakness lists differ.
    neutral = consistency_of("3F", consistency={"3F": 80}, strengths=[], weaknesses=[])
    strong = consistency_of("3F", consistency={"3F": 80}, strengths=["F"], weaknesses=[])
    weak = consistency_of("3F", consistency={"3F": 80}, strengths=[], weaknesses=["F"])
    assert strong > neutral > weak


# ---------------------------------------------------------------- landing roll


def test_perfect_consistency_never_slips():
    rng = random.Random(0)
    for _ in range(200):
        assert landing_check(Outcome.CLEAN, 100, ElementType.JUMP, 1.0, rng) == (Outcome.CLEAN, "")


def test_zero_consistency_always_slips_one_step():
    rng = random.Random(0)
    outcome, note = landing_check(Outcome.CLEAN, 0, ElementType.JUMP, 1.0, rng)
    assert outcome is Outcome.SHAKY and note
    assert landing_check(Outcome.UNDER_ROTATED, 0, ElementType.SPIN, 1.0, rng)[0] is Outcome.FALL


def test_a_fall_cannot_get_worse():
    assert landing_check(Outcome.FALL, 0, ElementType.JUMP, 1.0, random.Random(0)) == (Outcome.FALL, "")


def test_better_trained_elements_slip_less():
    def slips(consistency):
        rng = random.Random(5)
        return sum(landing_check(Outcome.CLEAN, consistency, ElementType.JUMP, 0.35, rng)[1] != "" for _ in range(2000))

    assert slips(90) < slips(50)


# ---------------------------------------------------------------- surprise key


def test_surprise_key_stays_in_its_group_and_changes():
    groups = [["Q", "W", "Z", "X"], ["P", "O", ".", ","]]
    seq = ["Q", "P", "W", "O"]
    for seed in range(30):
        new = surprise_key(seq, 2, groups, random.Random(seed))
        assert new in groups[0] and new not in ("W", "P", "O")


def test_live_surprise_changes_a_key_ahead():
    keys = {"jump": [["Q", "W", "Z", "X"], ["P", "O", ".", ","]]}
    original = make_sequence(5, keys["jump"], random.Random(0))
    clock, out = [0.0], []
    reader = FakeReader([" "] + original, clock, 0.3)  # type the keys as first shown
    executor = LiveKeyExecutor(keys, random.Random(0), reader, out.append, lambda: clock[0], surprise_chance={"jump": 1.0})
    attempt = executor.attempt(ElementTask(1, "3Lz", ElementType.JUMP, "jump", 5, 9.0, 70))
    screen = "".join(out)
    assert "change!" in screen
    assert attempt.outcome is Outcome.SHAKY  # the old key is now one mistake


def test_render_marks_the_changed_key():
    line = render_timer_line(["Q", "P", "W"], ["Q"], 3.0, 4.0, changed=2)
    assert "W!" in line and "change!" in line


def test_low_energy_lowers_competition_consistency():  # D4
    assert consistency_of("3T", energy=100) > consistency_of("3T", energy=20)
