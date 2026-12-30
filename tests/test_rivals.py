"""Rivals: independent of the player, back again, growing, and remembered."""
import copy
import random
from statistics import mean

import pytest

from skaterrpg.career import SAVE_VERSION, Career, migrate_save
from skaterrpg.competition import Competition
from skaterrpg.data_loader import load_calendar, load_catalog, load_events, load_names, load_rules, skater_to_dict
from skaterrpg.minigame import AutoExecutor
from skaterrpg.rivals import (ability, build_field, new_rival, new_season, quick_training, record_event,
                              rivals_view, to_skater)
from skaterrpg.models import Skater
from skaterrpg.competition_categories import eligible_categories, program_problems, segments_for_category

from skater_fixtures import load_skater

CATALOG, RULES, NAMES = load_catalog(), load_rules(), load_names()
EVENTS = {e.id: e for e in load_events()}


def field(event="nationals", category="senior", pool=(), seed=0):
    return build_field(list(pool), EVENTS[event], category, "You", NAMES, CATALOG, RULES, random.Random(seed))


def compete(skater, event, category="senior", seed=0):
    rng = random.Random(seed)
    return Competition(EVENTS[event], skater, CATALOG, RULES, AutoExecutor(rng), NAMES, rng, category)


def rival(**changes):
    r = new_rival(1, EVENTS["regional"], "junior", set(), NAMES, CATALOG, RULES, random.Random(3))
    for key, value in changes.items():
        setattr(r, key, value)
    return r


def test_the_field_does_not_depend_on_the_player():
    strong, weak = load_skater(), load_skater()
    weak.stats = {k: 20 for k in weak.stats}
    weak.consistency = {k: 5 for k in weak.consistency}
    a, b = (sorted(e.total for e in compete(s, "nationals").entries if not e.is_player) for s in (strong, weak))
    assert a == b


@pytest.mark.parametrize("category, order", [
    ("novice", ["club_cup", "nationals"]),
    ("junior", ["club_cup", "regional", "world_juniors"]),
    ("senior", ["club_cup", "regional", "nationals", "worlds"])])
def test_bigger_events_have_stronger_fields(category, order):
    medians = []
    for event in order:
        totals = [e.total for seed in range(4) for e in compete(load_skater(), event, category, seed).entries if not e.is_player]
        medians.append(mean(totals))
    assert medians == sorted(medians), dict(zip(order, medians))


def test_fields_are_full_unique_and_age_eligible():
    for event in EVENTS.values():
        for category in event.categories:
            rows = field(event.id, category)
            assert len(rows) == event.field_size - 1
            assert len({r.name for r in rows} | {"You"}) == event.field_size and len({r.id for r in rows}) == len(rows)
            assert all(category in eligible_categories(r.age) for r in rows)


def test_rivals_skate_legal_programs():
    for category in ("novice", "junior", "senior"):
        for r in field("regional", category):
            s = to_skater(r, CATALOG, RULES, category, "2026-27", 13, random.Random(0))
            for segment in segments_for_category(category):
                assert program_problems(s.programs[segment], CATALOG, RULES, category, "2026-27") == []


def test_quick_training_grows_with_weeks_and_repeats_exactly():
    def total(weeks):
        s = Skater(name="", age=15, club="", stats={k: 70 for k in load_skater().stats})
        quick_training(s, weeks, CATALOG, RULES)
        assert all(0 <= v <= 100 for v in s.consistency.values())
        return sum(s.consistency.values())
    totals = [total(w) for w in (10, 40, 80, 140, 200)]
    assert totals == sorted(totals) and total(80) == totals[2]


def test_known_rivals_come_back_and_leave_room_for_new_ones():
    pool = []
    for seed in range(12):
        rows = field("regional", "junior", pool, seed)
        record_event(pool, rows[:5] + [None] + rows[5:], EVENTS["regional"], 1)
    known = [sum(r.met > 0 for r in field("regional", "junior", pool, seed)) for seed in range(30)]
    assert 3 < mean(known) < 9 and len(set(known)) > 2


def test_rivals_only_enter_events_that_suit_them():
    local = rival(level=0, potential={k: 60 for k in load_skater().stats})
    star = rival(level=3)
    for seed in range(40):
        assert local not in field("world_juniors", "junior", [local], seed)
        assert star not in field("club_cup", "junior", [star], seed)
        assert star not in field("worlds", "senior", [star], seed)  # she is a Junior


def test_meetings_are_remembered():
    pool, rows = [], field("club_cup", "junior")
    record_event(pool, rows[:2] + [None] + rows[2:], EVENTS["club_cup"], 1)
    assert len(pool) == len(rows)
    assert [(r.wins, r.losses) for r in rows[:3]] == [(1, 0), (1, 0), (0, 1)]
    assert rivals_view(pool, [], EVENTS) == []  # met once
    record_event(pool, [None, rows[0]], EVENTS["regional"], 1)
    view = rivals_view(pool, [], EVENTS)
    assert [(v["name"], v["met"], v["ahead"], v["behind"]) for v in view] == [(rows[0].name, 2, 1, 1)]
    assert view[0]["best"]["place"] == 1 and view[0]["last"]["place"] == 2


def test_a_year_makes_rivals_older_and_better():
    before = rival(age=14, weeks=80.0)
    after = copy.deepcopy(before)
    active, retired = new_season([after], EVENTS, 1, random.Random(1))
    assert after.age == 15 and ability(after) > ability(before) and len(active + retired) == 1


def test_moving_up_needs_results_and_ability():
    podium = [{"season": 1, "event": "regional", "place": 2}]
    ready, not_ready = {k: 80 for k in load_skater().stats}, {k: 55 for k in load_skater().stats}
    good = rival(age=14, level=1, weeks=200, potential=ready, results=podium)
    weak = rival(age=14, level=1, weeks=200, potential=not_ready, results=podium)
    new_season([good, weak], EVENTS, 1, random.Random(0))
    assert (good.level, weak.level) == (2, 1)
    stays = 0
    for seed in range(60):  # able, but without a result it is not automatic
        r = rival(age=14, level=1, weeks=200, potential={k: 69 for k in load_skater().stats})
        new_season([r], EVENTS, 1, random.Random(seed))
        stays += r.level == 1
    assert 0 < stays < 60


def test_rivals_change_category_and_retire_with_age():
    for seed in range(20):
        r = rival(age=18, category="junior", level=2)
        new_season([r], EVENTS, 1, random.Random(seed))
        assert r.category == "senior"  # 19 is too old for Junior
    young = [new_season([rival(age=15, wins=5)], EVENTS, 1, random.Random(s))[1] for s in range(60)]
    old = [new_season([rival(age=27, category="senior", wins=5)], EVENTS, 1, random.Random(s))[1] for s in range(60)]
    assert sum(map(len, old)) > 5 * sum(map(len, young))


def test_rivals_survive_saving_and_old_saves_start_without_any():
    career = Career(load_skater(), rivals=field("club_cup"), retired_rivals=[rival()])
    loaded = Career.from_dict(career.to_dict())
    assert loaded.rivals == career.rivals and loaded.retired_rivals == career.retired_rivals
    old = {"version": 5, "season": 2, "week": 9, "history": [], "category": "senior", "season_start_year": 2027,
           "category_locked": True, "plan": {"club_cup": "registered"}, "earned": {}, "plan_ready": True,
           "skater": skater_to_dict(load_skater())}
    new = migrate_save(old)
    assert new["version"] == SAVE_VERSION and new["rivals"] == [] and new["plan"] == {"club_cup": "registered"}


def test_the_pool_stays_small_over_a_whole_career():
    rng, pool = random.Random(5), []
    calendar = load_calendar()
    for season in range(1, 13):
        for comp in calendar["competitions"]:
            event = EVENTS[comp["event"]]
            if "senior" in event.categories:
                rows = build_field(pool, event, "senior", "You", NAMES, CATALOG, RULES, rng)
                record_event(pool, [None, *rows], event, season)
        pool, _ = new_season(pool, EVENTS, season, rng)
        assert 20 < len(pool) < 250, season
