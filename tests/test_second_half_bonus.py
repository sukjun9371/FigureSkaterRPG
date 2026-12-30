"""Second-half bonus (ISU Rule 353): which jumps get it, and what it multiplies."""
import random

import pytest

from skaterrpg.competition_categories import get_segment_rules
from skaterrpg.data_loader import load_catalog, load_rules
from skaterrpg.engine import perform_program
from skaterrpg.minigame import Attempt
from skaterrpg.models import Outcome, Program
from skaterrpg.scoring import bonus_positions, element_score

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


@pytest.mark.parametrize("category", ["junior", "senior"])
def test_last_one_in_the_short_and_last_three_in_the_free(category):
    elements = ["2A", "3F", "FCSp4", "3Lz+3T", "3Lo", "3S", "StSq4"]
    assert bonus_positions(elements, CATALOG, spec(category, "short")) == {5}
    assert bonus_positions(elements, CATALOG, spec(category, "free")) == {3, 4, 5}  # a combination is one element


def test_position_in_the_program_does_not_matter():
    assert bonus_positions(["2A", "3F", "3Lo", "3S", "FCSp4", "LSp4", "CCoSp4", "StSq4"], CATALOG,
                           spec("senior", "free")) == {1, 2, 3}


def test_fewer_jumps_than_the_limit():
    assert bonus_positions(["FCSp4", "2A"], CATALOG, spec("senior", "free")) == {1}
    assert bonus_positions(["FCSp4"], CATALOG, spec("senior", "free")) == set()


def test_novice_has_no_bonus():
    assert bonus_positions(["2A"], CATALOG, spec("novice", "free")) == set()


def test_factor_multiplies_base_value_only_and_rounds():
    assert element_score([5.9, 4.2], 2, 0.1, 1.1) == (11.11, 1.18, 12.29)
    assert element_score([5.9], 2, 0.1, 1.1) == (6.49, 1.18, 7.67)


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
