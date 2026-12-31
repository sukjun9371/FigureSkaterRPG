"""The Olympics every four years, and a calendar that differs from season to season."""
import random

import pytest

from skater_fixtures import load_skater
from skaterrpg import season_plan as sp
from skaterrpg.career import Career
from skaterrpg.club import entry_fee, prizes
from skaterrpg.data_loader import load_calendar, load_events, load_hosts
from skaterrpg.hosts import season_events
from skaterrpg.schedule import season_calendar, seasons_until, standard_calendar
from skaterrpg.webapi import WebGame

CAL = load_calendar()
EVENTS = {e.id: e for e in load_events()}
SEASONS = [(name, n) for name in ("Ana", "Bea", "Cleo") for n in range(1, 41)]


def weeks(name, season):
    return {c["event"]: c["week"] for c in season_calendar(CAL, name, season, 2025 + season)["competitions"]}


def test_the_olympics_come_every_four_seasons():
    assert [n for n in range(1, 14) if "olympics" in weeks("Ana", n)] == [4, 8, 12]
    assert 2025 + 4 == 2029  # the season 2029-30, with the Games of 2030
    assert [seasons_until("olympics", {"all_competitions": CAL["competitions"]}, 2025 + n) for n in (1, 2, 3, 4, 5)] == [3, 2, 1, 0, 3]


def test_no_season_has_two_events_of_a_category_in_one_week():
    for name, n in SEASONS:
        held = weeks(name, n)
        for category in ("novice", "junior", "senior"):
            hers = [w for e, w in held.items() if category in EVENTS[e].categories]
            assert len(hers) == len(set(hers)) and min(hers) > CAL["off_season_until"] and max(hers) <= CAL["season_weeks"], (name, n)


def test_every_series_is_held_in_order_and_championships_never_move():
    fixed = {c["event"]: c["week"] for c in CAL["competitions"] if "week" in c}
    for name, n in SEASONS:
        held = weeks(name, n)
        assert all(held[e] == fixed[e] for e in held if e in fixed)
        assert {"jgp_1", "jgp_2", "grand_prix", "grand_prix_2", "winter_open", "challenger_1", "junior_open_2"} <= set(held)
        assert CAL["qualification"]["gp_invitations"]["week"] < held["grand_prix"] < held["grand_prix_2"] < held["gp_final"]
        for series in ("challenger", "junior_open"):
            order = [held[e] for e in sorted(held) if e.startswith(series)]
            assert order == sorted(order)


def test_the_schedule_changes_between_seasons_but_not_within_one():
    assert weeks("Ana", 3) == weeks("Ana", 3)
    plans = [tuple(sorted(weeks("Ana", n).items())) for n in range(1, 13)]
    assert len(set(plans)) == len(plans)
    assert {sum(e.startswith("challenger") for e in weeks("Ana", n)) for n in range(1, 41)} >= {2, 3, 4}


def test_the_names_of_the_new_series_follow_the_season():
    for season in range(1, 20):
        events = season_events("Ana", season)
        for series, names in ((s, load_hosts()[s]) for s in ("challenger", "junior_open")):
            drawn = [names.index(e.name) for e in events.values() if e.entry == series]
            assert drawn == sorted(set(drawn))


def test_every_event_has_money_and_a_way_in():
    calendar = season_calendar(CAL, "Ana", 4, 2029)
    for event in EVENTS.values():
        assert len(prizes(event.id)) == 6 and sp.how_to_enter(event, calendar)
    assert entry_fee("olympics") == 0 and prizes("olympics")[0] > prizes("worlds")[0]


def olympic_career(category="senior"):
    c = Career(load_skater(), category=category, season=4, season_start_year=2029, plan_ready=True)
    return c, c.calendar(CAL), c.events()


@pytest.mark.parametrize("place, olympics, continental", [(1, "selected", "selected"), (2, "selected", "selected"),
                                                          (3, "missed", "selected"), (4, "missed", "missed")])
def test_nationals_decide_who_goes_to_the_olympics(place, olympics, continental):
    c, cal, events = olympic_career()
    for event in ("olympics", "continental", "worlds"):
        sp.set_entry(c, event, True, cal, events)
    c.week = 22
    c.record("nationals", place, 16, 190.0)
    sp.after_competition(c, "nationals", cal, events)
    assert (c.plan["olympics"], c.plan["continental"]) == (olympics, continental)
    c.week = 23
    sp.advance(c, cal, events, random.Random(0))
    c.week = 25
    assert c.competition_this_week(cal) == ("olympics" if olympics == "selected" else None)


def test_only_seniors_go_and_only_in_an_olympic_season():
    c, cal, events = olympic_career("junior")
    with pytest.raises(ValueError):
        sp.set_entry(c, "olympics", True, cal, events)
    assert "Only Seniors" in sp.olympic_note(c, cal)
    c = Career(load_skater(), season=3, season_start_year=2028)
    assert "olympics" not in {r["id"] for r in sp.season_view(c, c.calendar(CAL), c.events())}
    assert sp.olympic_note(c, c.calendar(CAL)) == "The next Olympics are next season."


def test_an_olympic_place_is_worth_more_than_worlds_and_a_challenger_less():
    def gain(event):
        return Career(load_skater()).record(event, 1, 12, 200.0)[0]

    points = {e: int(gain(e).split("+")[1].split(",")[0]) for e in ("olympics", "worlds", "challenger_1", "nationals")}
    assert points["olympics"] > points["worlds"] > points["challenger_1"] >= points["nationals"]


def test_a_season_under_way_in_an_older_save_keeps_its_weeks():
    game = WebGame(3)
    game.roll_recruit(18)
    game.take_recruit("career", "senior")
    data = game.career.to_dict()
    data.update(version=9, season=4, season_start_year=2029, week=15, plan_ready=True, plan={"grand_prix": "accepted"})
    del data["standard_season"], data["programs_ready"]
    c = Career.from_dict(data)
    assert c.calendar(CAL)["competitions"] == standard_calendar(CAL)["competitions"]
    assert c.next_competition(c.calendar(CAL)) == (16, "grand_prix")
    assert Career.from_dict(c.to_dict()).standard_season == 4
    c.season += 1
    assert any(x["event"] == "continental" for x in c.calendar(CAL)["competitions"])
