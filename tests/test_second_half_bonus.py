"""Second-half bonus (ISU Rule 353): which jumps get it, and what it multiplies."""
import random

import pytest

from skaterrpg.competition_categories import get_segment_rules, programs_for_category
from skaterrpg.data_loader import load_catalog, load_rules
from skaterrpg.engine import perform_program
from skaterrpg.minigame import Attempt
from skaterrpg.models import Outcome, Program
from skaterrpg.program_clock import bonus_positions, element_starts, program_clock
from skaterrpg.recruitment import generate_skater
from skaterrpg.scoring import element_score

from skater_fixtures import load_skater

CATALOG, RULES = load_catalog(), load_rules()
SEASON = "2026-27"


class Always:
    def __init__(self, outcome):
        self.outcome = outcome

    def attempt(self, task):
        return Attempt(self.outcome, 0.5, "")


def spec(category, segment):
    return get_segment_rules(category, SEASON, segment)


@pytest.mark.parametrize("category, segment, midpoint", [
    ("junior", "short", 80), ("senior", "short", 80), ("junior", "free", 105), ("senior", "free", 120)])
def test_midpoint_boundary(category, segment, midpoint):
    rules = spec(category, segment)
    jump = ["3Lz"]
    assert bonus_positions(jump, [midpoint - 0.01], CATALOG, rules) == set()  # may well finish after it: still no
    assert bonus_positions(jump, [midpoint], CATALOG, rules) == {0}
    assert bonus_positions(jump, [midpoint + 0.01], CATALOG, rules) == {0}


def test_last_one_in_the_short_and_last_three_in_the_free():
    elements = ["2A", "3F", "FCSp4", "3Lz+3T", "3Lo", "3S"]
    late = [130, 140, 150, 160, 170, 180]
    assert bonus_positions(elements, late, CATALOG, spec("senior", "short")) == {5}
    assert bonus_positions(elements, late, CATALOG, spec("senior", "free")) == {3, 4, 5}  # a combination is one element


def test_only_jumps_started_late_count_even_if_fewer_than_three():
    elements = ["2A", "3F", "3Lz+3T"]
    assert bonus_positions(elements, [10, 119.9, 121], CATALOG, spec("senior", "free")) == {2}


def test_novice_has_no_bonus():
    assert bonus_positions(["2A"], [149], CATALOG, spec("novice", "free")) == set()


def test_factor_multiplies_base_value_only_and_rounds():
    assert element_score([5.9, 4.2], 2, 0.1, 1.1) == (11.11, 1.18, 12.29)
    assert element_score([5.9], 2, 0.1, 1.1) == (6.49, 1.18, 7.67)


def test_starts_run_in_order_inside_the_program():
    elements = load_skater().programs["free"].elements
    starts = element_starts(elements, CATALOG, 240, RULES)
    assert starts == sorted(starts) and starts[0] > 0 and starts[-1] < 240


@pytest.mark.parametrize("outcome", list(Outcome))
def test_bonus_applies_to_the_value_of_what_was_skated(outcome):
    """Pops, calls and falls keep the bonus, on their own (lower) base value."""
    skater = load_skater()
    elements = ["FCSp4", "StSq3", "CCoSp4", "ChSq1", "3Lz+3T", "3F", "3Lo"]
    for seed in range(40):
        plain, bonus = (perform_program(skater, Program("free", elements), CATALOG, RULES, Always(outcome),
                                        random.Random(seed), segment_rules=r).elements
                        for r in (None, spec("senior", "free")))
        for a, b in zip(plain, bonus):
            assert (a.executed, a.goe, a.goe_value) == (b.executed, b.goe, b.goe_value)
            assert b.bonus == a.planned.startswith("3")
            assert b.base_value == pytest.approx(a.base_value * (1.1 if b.bonus else 1), abs=0.0051)


@pytest.mark.parametrize("category, segment, count", [
    ("junior", "short", 1), ("junior", "free", 3), ("senior", "short", 1), ("senior", "free", 3)])
def test_generated_programs_earn_the_full_bonus(category, segment, count):
    for seed in range(10):
        skater = generate_skater(17, random.Random(seed))
        elements = programs_for_category(skater, CATALOG, RULES, category, SEASON)[segment].elements
        assert len(program_clock(elements, CATALOG, RULES, spec(category, segment))[1]) == count, elements
