import random

from skaterrpg.data_loader import load_catalog
from skaterrpg.jump_execution import effective_jump_mastery, resolve_jump_execution
from skaterrpg.models import Outcome
from skater_fixtures import load_skater


def test_q_and_underrotation_calls_are_distinct():
    catalog = load_catalog()
    skater = load_skater()
    skater.consistency["3Lz"] = 100
    q = resolve_jump_execution("3Lz", "3Lz", Outcome.SHAKY, skater, catalog, random.Random(0))
    under = resolve_jump_execution("3Lz", "3Lz", Outcome.UNDER_ROTATED, skater, catalog, random.Random(0))
    assert q.rotation_call == "q"
    assert under.rotation_call == "<"


def test_pop_is_a_lower_jump_without_a_rotation_call():
    catalog = load_catalog()
    skater = load_skater()
    skater.consistency["3Lz"] = 0
    result = resolve_jump_execution("3Lz", "3Lz", Outcome.CLEAN, skater, catalog, random.Random(31))
    assert result.popped
    assert result.performed == "2Lz"
    assert result.rotation_call is None


def test_fall_is_independent_of_rotation_call():
    catalog = load_catalog()
    skater = load_skater()
    skater.consistency["3Lz"] = 100
    result = resolve_jump_execution("3Lz", "3Lz", Outcome.FALL, skater, catalog, random.Random(0))
    assert result.fell
    assert result.rotation_call is None


def test_jump_mastery_is_the_primary_execution_input():
    skater = load_skater()
    skater.consistency["3Lz"] = 95
    high = effective_jump_mastery(skater, load_catalog()["3Lz"])
    skater.consistency["3Lz"] = 30
    low = effective_jump_mastery(skater, load_catalog()["3Lz"])
    assert high > low
    assert high - low > 40


def test_low_mastery_has_more_pops_than_high_mastery():
    catalog = load_catalog()
    high_skater, low_skater = load_skater(), load_skater()
    high_skater.consistency["3Lz"] = 95
    low_skater.consistency["3Lz"] = 15
    high_pops = low_pops = 0
    for seed in range(1000):
        high_pops += resolve_jump_execution("3Lz", "3Lz", Outcome.CLEAN, high_skater, catalog, random.Random(seed)).popped
        low_pops += resolve_jump_execution("3Lz", "3Lz", Outcome.CLEAN, low_skater, catalog, random.Random(seed)).popped
    assert low_pops > high_pops
