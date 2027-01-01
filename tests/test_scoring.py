"""Tests for the pure scoring math in skaterrpg/scoring.py."""

import pytest

from skaterrpg import scoring
from skaterrpg.data_loader import load_rules
from skaterrpg.models import Program, Skater

SENIOR_FALLS = [1.0, 1.0, 2.0, 2.0, 3.0]


def test_round2_rounds_halves_up():
    assert scoring.round2(1.005) == 1.01
    assert scoring.round2(-1.005) == -1.01
    assert scoring.round2(2.344) == 2.34


def test_goe_value_is_ten_percent_of_base_per_point():
    assert scoring.goe_value(2, 5.90) == 1.18  # +2 on 3Lz
    assert scoring.goe_value(-5, 4.20) == -2.10  # fall on 3T
    assert scoring.goe_value(0, 8.00) == 0.0


def test_single_element_score():
    assert scoring.element_score([3.30], 3) == (3.30, 0.99, 4.29)  # 2A +3


def test_combination_goe_uses_highest_jump():
    # 3Lz+3T, +2: GOE from 3Lz (5.90), not from the 10.10 total
    assert scoring.element_score([5.90, 4.20], 2) == (10.10, 1.18, 11.28)


def test_under_rotated_base_value():
    assert scoring.reduced_base_value(5.90, 0.80) == 4.72
    assert scoring.reduced_base_value(4.20, 0.80) == 3.36


def test_under_rotated_combo_reference_is_highest_executed_value():
    # 3T+3T< : 4.20 + 3.36, GOE -3 on 4.20
    assert scoring.element_score([4.20, 3.36], -3) == (7.56, -1.26, 6.30)


@pytest.mark.parametrize(
    "falls, expected",
    [(0, 0.0), (1, 1.0), (2, 2.0), (3, 4.0), (4, 6.0), (5, 9.0), (6, 12.0)],
)
def test_fall_deductions_escalate(falls, expected):
    assert scoring.fall_deduction(falls, SENIOR_FALLS) == expected


@pytest.mark.parametrize("raw, mark", [(6.4, 6.5), (6.1, 6.0), (6.125, 6.25), (-1, 0.25), (12, 10.0)])
def test_component_marks_are_quarter_steps_between_025_and_10(raw, mark):
    assert scoring.component_mark(raw) == mark


def test_pcs_uses_segment_factor():
    components = {"Composition": 7.0, "Presentation": 7.25, "Skating Skills": 7.5}
    assert scoring.program_component_score(components, 1.33) == 28.93  # 21.75 x 1.33 = 28.9275
    assert scoring.program_component_score(components, 2.67) == 58.07  # 21.75 x 2.67


def test_program_components_from_stats_and_falls():
    skater = Skater("Test", 20, "Club", {"skating_skills": 70, "artistry": 60, "musicality": 60}, composure=50)
    program = Program("short", [], choreo_quality=60, familiarity=70)
    clean = scoring.program_components(skater, program, falls=0, rules=load_rules())
    assert clean == {"Composition": 6.0, "Presentation": 6.0, "Skating Skills": 7.0}
    one_fall = scoring.program_components(skater, program, falls=1, rules=load_rules())
    assert one_fall["Presentation"] < clean["Presentation"]
    assert one_fall["Composition"] == clean["Composition"]


def test_reputation_raises_every_component():
    rules = load_rules()
    program = Program("free", [], choreo_quality=50, familiarity=50)
    unknown = Skater("Test", 20, "Club", {"skating_skills": 60, "artistry": 60, "musicality": 60})
    star = Skater("Test", 20, "Club", dict(unknown.stats), reputation=100)
    a, b = (scoring.program_components(s, program, 0, rules) for s in (unknown, star))
    assert all(b[k] - a[k] == pytest.approx(rules.reputation["component_bonus"]) for k in a)


def test_segment_score():
    tes = scoring.total_element_score([4.29, 11.28, 3.84])
    assert tes == 19.41
    assert scoring.segment_score(tes, 28.93, 1.0) == 47.34


def test_a_bad_short_program_lowers_the_free_skates_components():
    from types import SimpleNamespace as NS

    from skater_fixtures import load_skater
    from skaterrpg.models import Outcome
    from skaterrpg.scoring import short_to_free

    rules, skater = load_rules(), load_skater()
    clean, shaky, fall = Outcome.CLEAN, Outcome.SHAKY, Outcome.FALL
    for outcomes, lost in (([clean] * 7, 0), ([shaky, shaky], 0), ([fall], 0.25), ([shaky] * 3, 0.25), ([fall, fall], 0.5), ([fall, shaky, shaky], 0.5)):
        assert short_to_free(NS(elements=[NS(outcome=o) for o in outcomes]), rules) == lost, outcomes
    assert short_to_free(None, rules) == 0  # Novice
    program = skater.programs["free"]
    usual, after = (scoring.program_components(skater, program, 0, rules, c) for c in (0, 0.5))
    assert all(usual[k] - after[k] == 0.5 for k in usual)
