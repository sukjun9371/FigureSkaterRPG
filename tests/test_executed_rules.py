from types import SimpleNamespace

from skaterrpg.competition_categories import validate_executed_program
from skaterrpg.data_loader import load_catalog


def rows(*codes):
    return [SimpleNamespace(executed=code) for code in codes]


def test_novice_post_performance_rule_evaluation_uses_performed_elements():
    catalog = load_catalog()
    result = rows(
        "2Aq", "2Lz", "2F", "2Lo", "2S", "2T",
        "CCoSp3", "SSp3", "FCSp3", "StSq1",
    )
    issues = validate_executed_program(result, catalog, "novice", "2026-27", "free")
    assert any("at most 5 jump elements" in issue for issue in issues)
    assert any("requires 2 spins" in issue for issue in issues)


def test_post_performance_evaluator_strips_rotation_call_suffixes():
    catalog = load_catalog()
    result = rows("2Aq", "2Lz<", "2F<<", "2Lo", "2S", "CCoSp3", "SSp3", "StSq1")
    issues = validate_executed_program(result, catalog, "novice", "2026-27", "free")
    assert not any("requires an Axel-type jump" in issue for issue in issues)


def test_post_performance_rule_evaluation_is_category_segment_aware():
    catalog = load_catalog()
    issues = validate_executed_program(rows("2A"), catalog, "novice", "2026-27", "short")
    assert issues == ["Novice does not contest the short segment."]


def test_step_sequence_counts_in_the_review():
    """The q in StSq4 is part of the code, not a quarter call."""
    catalog = load_catalog()
    legal = rows("2A", "3Fq+3T<", "3Lz<<", "FCSp4", "LSp4", "CCoSp4", "StSq4")
    assert validate_executed_program(legal, catalog, "junior", "2026-27", "short") == []
    two = rows("2A", "StSq4", "StSq3", "FCSp4")
    assert any("step sequence" in i for i in validate_executed_program(two, catalog, "senior", "2026-27", "free"))
