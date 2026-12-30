"""What elements count for: ISU 2026-27 rules (judging.py)."""
import random

import pytest

from skaterrpg.competition_categories import get_segment_rules
from skaterrpg.data_loader import load_catalog, load_rules
from skaterrpg.engine import perform_program
from skaterrpg.judging import judge_program
from skaterrpg.minigame import Attempt
from skaterrpg.models import Outcome, Program
from skaterrpg.scoring import element_score

from skater_fixtures import load_skater

CATALOG, RULES = load_catalog(), load_rules()


def judge(category, segment, *elements):
    return judge_program([e.split("+") for e in elements], CATALOG, get_segment_rules(category, "2026-27", segment), segment)


def values(category, segment, *elements):
    return [c.values for c in judge(category, segment, *elements)]


def test_a_second_solo_triple_counts_80_percent():
    calls = judge("senior", "free", "2A", "3Lz", "3F", "3Lz")
    assert [c.values for c in calls] == [[1], [1], [1], [0.8]]
    assert calls[3].mark == "+REP" and "second solo 3Lz" in calls[3].notes[0]


def test_a_repeat_with_one_of_them_in_a_combination_counts_in_full():
    assert values("senior", "free", "2A", "3Lz", "3Lz+3T") == [[1], [1], [1, 1]]
    assert values("senior", "free", "2A", "3Lz+3T", "3Lz") == [[1], [1, 1], [1]]


def test_a_second_solo_double_counts_in_full_but_a_third_not_at_all():
    assert values("senior", "free", "2A", "2A", "2A") == [[1], [1], [0]]


def test_only_two_triples_may_be_repeated_and_one_quad():
    assert values("senior", "free", "2A", "3Lz", "3F", "3Lz+3T", "3F+3T", "3T")[-1] == [0]
    assert values("senior", "free", "2A", "3Lz", "3F", "3Lo", "3Lz+3F", "3Lo+3T")[-1] == [0, 1]  # only that jump is lost
    assert values("senior", "free", "2A", "4T", "4S", "4T+2T", "4S+2Lo")[-1] == [0, 1]


def test_one_type_of_jump_at_most_three_times():
    assert values("senior", "free", "2A", "3Lz+3T", "3F+2T", "3T", "1T")[-1] == [0]


def test_too_many_combinations_and_jump_elements():
    calls = judge("senior", "free", "2A", "3Lz+3T", "3F+2T", "3Lo+2Lo", "3S", "2Lz", "2F")
    assert calls[3].values == [0.8, 0] and calls[3].mark == "+REP"
    assert calls[6].values == [0]
    assert values("senior", "free", "2A", "3Lz+2T+2Lo", "3F+2T+2Lo")[-1] == [1, 1, 0]


def test_without_an_axel_the_last_jump_element_is_lost():
    assert values("junior", "free", "3Lz", "3F", "3Lo", "3S", "3T", "2Lz") == [[1]] * 5 + [[0]]


def test_free_skate_spins():
    assert all(c.full for c in judge("senior", "free", "CCoSp4", "FCSp4", "ChSp1"))
    third = judge("senior", "free", "CCoSp4", "LSp4", "FCSp4")[1]  # fits nowhere else
    assert third.codes == ["ChSp1"] and third.full
    assert values("senior", "free", "CCoSp4", "CCoSp3", "FCSp4", "ChSp1")[1] == [0]
    assert values("senior", "free", "CCoSp4", "LSp4", "FCSp4", "ChSp1")[1] == [0]


def test_senior_short_program():
    spins = ["FCSp4", "LSp4", "CCoSp4", "StSq4"]
    assert all(c.full for c in judge("senior", "short", "3A", "3Lz+3T", "3F", *spins))
    assert values("senior", "short", "1A", "3Lz+3T", "3F")[0] == [0]  # popped Axel
    assert values("senior", "short", "2A", "3Lz+3T", "2F")[2] == [0]  # popped solo jump
    assert values("senior", "short", "2A", "2Lz+2T", "3F")[1] == [1, 0]  # a triple is needed
    assert values("senior", "short", "2A", "3Lz+3T", "3Lz")[1] == [0, 1]
    assert values("senior", "short", "2A", "FCSp4", "CSp4", "CCoSp4")[2] == [0]  # same position twice


def test_a_missed_short_program_combination():
    calls = judge("senior", "short", "2A", "3Lz", "3F")
    assert [c.values for c in calls] == [[1], [1], [1]] and calls[2].mark == "+COMBO"
    assert values("senior", "short", "2A", "3Lz", "3Lz")[2] == [0]


def test_junior_short_program_allows_two_doubles_and_wants_the_lutz():
    assert all(c.full for c in judge("junior", "short", "2A", "2F+2T", "2Lz"))
    assert values("junior", "short", "2A", "3F+3T", "3Lo")[2] == [0]
    assert values("junior", "short", "3A", "3F+3T", "3Lz")[0] == [0]


def test_novice_limits():
    assert values("novice", "free", "2A", "3T", "2Lz") == [[1], [0], [1]]
    assert values("novice", "free", "2A", "2Lz", "2Lz+2T", "2F", "2F") == [[1], [1], [1, 1], [1], [0]]  # one double repeated
    calls = judge("novice", "free", "CCoSp4", "FCSp3", "StSq4")
    assert [c.codes for c in calls] == [["CCoSp2"], ["FCSp2"], ["StSq2"]] and all(c.full for c in calls)


def test_scores_with_reduced_values():
    assert element_score([5.9], 2, values=[0.8]) == (4.72, 1.18, 5.9)  # GOE on the jump's full value
    assert element_score([5.9], 3, values=[0.0]) == (0, 0, 0)
    assert element_score([5.9, 4.2], 1, values=[0.0, 1.0]) == (4.2, 0.42, 4.62)
    assert element_score([5.9], 0, factor=1.1, values=[0.8])[0] == 5.19
    assert element_score([3.5], 3, goe_points=0.5) == (3.5, 1.5, 5.0)


class Always:
    """Every element ends the same way."""

    def __init__(self, outcome=Outcome.CLEAN):
        self.outcome = outcome

    def attempt(self, task):
        return Attempt(self.outcome, 0.5, "")


def skate(category, segment, elements, outcome=Outcome.CLEAN):
    skater = load_skater()
    skater.consistency = {code: 100 for code in CATALOG}
    return perform_program(skater, Program(segment, elements), CATALOG, RULES, Always(outcome), random.Random(1),
                           segment_rules=get_segment_rules(category, "2026-27", segment))


def test_the_score_sheet_shows_what_was_lost():
    result = skate("senior", "free", ["2A", "3Lz", "3Lz", "CCoSp4", "CCoSp4", "3F", "3Lo", "3S"])
    rep, lost = result.elements[2], result.elements[4]
    assert (rep.executed, rep.marks, rep.base_value) == ("3Lz", "+REP", 4.72)
    assert (lost.executed, lost.base_value, lost.goe, lost.score) == ("CCoSp4*", 0, 0, 0)
    assert result.tes == pytest.approx(sum(e.score for e in result.elements))


def test_falls_and_components_depend_on_the_category():
    program = ["2A", "2Lz", "2F", "2Lo", "2S"]
    novice, junior, senior = (skate(c, "free", program, Outcome.FALL) for c in ("novice", "junior", "senior"))
    assert (sum(novice.deductions.values()), sum(junior.deductions.values()), sum(senior.deductions.values())) == (0, 5, 9)
    assert (novice.pcs_factor, junior.pcs_factor) == (1.7, 2.67)


def test_novice_bonus_for_all_six_jump_types():
    assert skate("novice", "free", ["2A", "2Lz+2T", "2F", "2Lo", "2S"]).bonuses == {"All six jump types": 2.0}
    assert skate("novice", "free", ["2A", "2Lz+2T", "2F", "2Lo", "2F"]).bonuses == {}
