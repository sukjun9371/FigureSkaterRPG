import random

from skaterrpg.career import Career, SAVE_VERSION, migrate_save, new_career
from skaterrpg.competition_categories import eligible_categories
from skaterrpg.data_loader import load_rules
from skaterrpg.webapi import WebGame
from skater_fixtures import load_skater


def test_new_career_persists_selected_category():
    skater = load_skater()
    skater.age = 14
    career = new_career(skater, load_rules(), random.Random(1), "junior")
    saved = career.to_dict()
    restored = Career.from_dict(saved)
    assert restored.category == "junior"
    assert restored.category_locked
    assert restored.season_start_year == 2026
    assert saved["version"] == SAVE_VERSION


def test_old_save_migration_adds_age_eligible_category():
    skater = load_skater()
    skater.age = 14
    data = {
        "version": 2, "season": 1, "week": 1, "history": [],
        "skater": __import__("skaterrpg.data_loader", fromlist=["skater_to_dict"]).skater_to_dict(skater),
    }
    migrated = migrate_save(data)
    assert migrated["category"] in eligible_categories(14)
    assert migrated["category_locked"] is True
    assert migrated["version"] == SAVE_VERSION


def test_category_reselection_is_required_after_season_rollover():
    skater = load_skater()
    skater.age = 15
    career = new_career(skater, load_rules(), random.Random(2), "novice")
    calendar = {"season_weeks": 1, "off_season_until": 0, "competitions": []}
    career.finish_week(calendar, load_rules(), random.Random(2))
    assert career.season == 2
    assert career.season_start_year == 2027
    assert career.category_locked is False
    career.choose_category("junior")
    assert career.category == "junior"
    assert career.category_locked is True


def test_novice_competition_starts_with_free_skate_only():
    game = WebGame(seed=4)
    game.roll_recruit(14)
    game.take_recruit("quick", "novice")
    event = next(iter(game.events))
    view = game.start_competition(event)
    assert view["type"] in {"element", "attempt"}
    assert view["segment_start"]["segment"] == "free"
    assert view["segment_start"]["category"] == "novice"


def test_junior_competition_starts_with_short_program():
    game = WebGame(seed=5)
    game.roll_recruit(14)
    game.take_recruit("quick", "junior")
    event = next(iter(game.events))
    view = game.start_competition(event)
    assert view["segment_start"]["segment"] == "short"
    assert view["segment_start"]["category"] == "junior"
