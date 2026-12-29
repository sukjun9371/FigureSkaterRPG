"""Programs built for a category follow its rules and use her best elements."""
import random

from skaterrpg.competition_categories import (ONE_POSITION_SPIN_FAMILIES, _best_code, adapt_programs_for_category,
                                              validate_category_program)
from skaterrpg.data_loader import load_catalog, load_rules
from skaterrpg.models import ElementType
from skaterrpg.programs import build_programs
from skaterrpg.webapi import WebGame

from skater_fixtures import load_skater


def rule_problems(game):
    return [x for x in game.program_check() if "trained" not in x]  # "not trained yet" is advice, not a rule


def test_every_generated_junior_short_program_is_legal():
    for seed in range(25):
        game = WebGame()
        game.rng = random.Random(seed)
        game.roll_recruit(14)
        game.take_recruit("quick", "junior")
        assert rule_problems(game) == [], (seed, game.skater.programs["short"].elements)


def test_junior_short_has_one_spin_of_each_role_in_every_season():
    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    for season in ("2026-27", "2027-28", "2028-29", "2029-30"):
        short = adapt_programs_for_category(build_programs(skater, catalog, rules), skater, catalog, "junior", season)["short"]
        spins = [catalog[c].family for c in short.elements if catalog[c.split("+")[0]].type is ElementType.SPIN]
        assert len(spins) == 3, (season, short.elements)
        assert any(f in ("CCoSp", "FCCoSp") for f in spins), (season, spins)
        assert any(f in ONE_POSITION_SPIN_FAMILIES for f in spins), (season, spins)
        assert validate_category_program(short, catalog, "junior", season) == [], (season, short.elements)


def test_best_version_is_the_hardest_one_she_has_learned():
    catalog, skater = load_catalog(), load_skater()
    skater.consistency.update({"2Lz": 100, "3Lz": 79, "LSpB": 100, "LSp4": 94})
    assert _best_code(catalog, skater, "Lz", ElementType.JUMP) == "3Lz"
    assert _best_code(catalog, skater, "LSp", ElementType.SPIN) == "LSp4"


def test_a_spin_she_has_never_trained_starts_at_base_level():
    catalog, skater = load_catalog(), load_skater()
    for code in [c for c in catalog if catalog[c].family == "FSSp"]:
        skater.consistency[code] = 0
    assert _best_code(catalog, skater, "FSSp", ElementType.SPIN) == "FSSpB"


def test_moving_up_from_novice_rebuilds_the_full_free_skate():
    game = WebGame()
    game.rng = random.Random(3)
    game.roll_recruit(12)
    week = game.take_recruit("career", "novice")
    novice_free = list(game.skater.programs["free"].elements)
    while week["category_locked"]:
        week = game.rest()
    game.set_category("junior")
    free = game.skater.programs["free"].elements
    catalog = game.catalog
    jumps = [c for c in free if catalog[c.split("+")[0]].type is ElementType.JUMP]
    assert len(jumps) == 6, free  # Novice allows 5
    assert any(catalog[c.split("+")[0]].type is ElementType.CHOREO for c in free), free
    assert free != novice_free
    assert rule_problems(game) == []


def test_recruit_view_previews_programs_for_each_category():
    game = WebGame()
    game.rng = random.Random(1)
    view = game.roll_recruit(13)
    assert view["competitive_judgment"] == game.recruit.competitive_judgment
    eligible = [c["id"] for c in view["category_options"]["eligible"]]
    assert set(view["programs_by_category"]) == set(eligible)
    assert "novice" in eligible
    novice_jumps = [p for c in view["programs_by_category"]["novice"]["free"] for p in c.split("+")
                    if game.catalog[p].is_jump]
    assert novice_jumps and all(game.catalog[p].rank <= 2 for p in novice_jumps)  # no triples in Novice
