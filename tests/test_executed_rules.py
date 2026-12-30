"""After skating: what was missing, judged on the elements actually performed."""
from types import SimpleNamespace

from skaterrpg.competition_categories import missing_elements
from skaterrpg.data_loader import load_catalog

CATALOG = load_catalog()


def missing(category, segment, *codes):
    return " ".join(missing_elements([SimpleNamespace(executed=c) for c in codes], CATALOG, category, "2026-27", segment))


def test_missing_elements_use_the_performed_elements():
    found = missing("novice", "free", "2Aq", "2Lz<", "2F<<", "2Lo", "CCoSp3")
    assert "room for 5 jump elements, has 4" in found and "spin in one position" in found
    assert "Axel" not in found  # calls behind a code don't hide it


def test_novice_has_no_short_program():
    assert missing("novice", "short", "2A") == "Novice does not contest the short segment."


def test_step_sequence_counts_in_the_review():
    """The q in StSq4 is part of the code, not a quarter call."""
    assert missing("junior", "short", "2A", "3Fq+3T<", "3Lz<<", "FCSp4", "LSp4", "CCoSp4", "StSq4") == ""
