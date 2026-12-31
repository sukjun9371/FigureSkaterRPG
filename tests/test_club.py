"""Club money: entry fees, prizes, the ledger and older saves (club.py)."""

import json

import pytest

from skater_fixtures import load_skater
from skaterrpg import season_plan
from skaterrpg.career import Career
from skaterrpg.club import Club, can_enter, club_view, entry_fee, prizes, settle
from skaterrpg.data_loader import load_calendar, load_club_rules, load_events
from skaterrpg.webapi import WebGame

EVENTS = {e.id: e for e in load_events()}


def test_every_event_has_a_fee_and_six_falling_prizes():
    assert set(load_club_rules()["events"]) == set(EVENTS)
    for event in EVENTS:
        table = prizes(event)
        assert len(table) == 6 and table == sorted(table, reverse=True) and table[-1] > 0, event


def test_regionals_nationals_and_the_club_cup_are_free():  # D27
    assert [entry_fee(e) for e in ("club_cup", "regional", "nationals", "jgp_qualifier")] == [0] * 4


def test_podiums_pay_more_at_bigger_events():
    third = [prizes(e)[2] - entry_fee(e) for e in ("autumn_classic", "nationals", "worlds")]
    assert third[0] >= 0 and third == sorted(third)
    assert prizes("grand_prix")[2] > entry_fee("grand_prix") and prizes("jgp_1")[2] > entry_fee("jgp_1")


def test_fee_and_prize_are_booked_with_the_result():
    career = Career(load_skater())
    start = career.club.funds
    news = career.record("autumn_classic", 1, 10, 180.0)
    assert career.club.funds == start - entry_fee("autumn_classic") + prizes("autumn_classic")[0]
    assert [r["amount"] > 0 for r in career.club.ledger] == [False, True] and "Prize money" in news[-1]
    career.record("autumn_classic", 7, 10, 100.0)  # seventh: the fee, no prize
    assert len(career.club.ledger) == 3
    career.record("club_cup", 8, 8, 90.0)
    assert len(career.club.ledger) == 3


def test_no_debt():
    club = Club("Club", 100)
    assert not can_enter(club, "worlds") and can_enter(club, "nationals")
    with pytest.raises(ValueError):
        settle(club, "worlds", "Worlds", 1, 1, 27)
    assert club.funds == 100 and club.ledger == []


def test_older_saves_get_starting_funds_and_the_club_is_saved():
    career = Career(load_skater())
    data = career.to_dict()
    data["version"] = 8
    del data["club"]
    old = Career.from_dict(data)
    assert old.club.funds == load_club_rules()["starting_funds"] and old.club.name == old.skater.club
    old.record("regional", 1, 12, 150.0)
    again = Career.from_dict(json.loads(json.dumps(old.to_dict())))
    assert again.club == old.club and again.club.ledger


def test_club_view_sums_each_season():
    career = Career(load_skater())
    career.record("autumn_classic", 2, 10, 150.0)
    career.season = 2
    career.record("nationals", 1, 16, 190.0)
    seasons = club_view(career.club)["seasons"]
    assert [s["season"] for s in seasons] == [2, 1]
    assert (seasons[1]["income"], seasons[1]["expenses"], seasons[1]["balance"]) == ("$250", "$150", "$100")


def test_the_plan_adds_up_the_fees_still_to_pay():
    career = Career(load_skater(), category="senior")
    career.plan = {"autumn_classic": "registered", "winter_open": "registered", "nationals": "planned"}
    fees = season_plan.planned_fees(career, career.calendar(load_calendar()), EVENTS)
    assert fees == entry_fee("autumn_classic") + entry_fee("winter_open")


def test_she_cannot_start_what_the_club_cannot_pay():
    game = WebGame(3)
    game.roll_recruit(18)
    game.take_recruit("career", "senior")
    game.career.week, game.career.plan, game.career.plan_ready = 12, {"autumn_classic": "registered"}, True
    game.career.club.funds = 10
    view = game.week()
    assert view["can_enter"] is False and view["entry_fee"] == "$150"
    with pytest.raises(ValueError):
        game.start_competition()
    game.withdraw()
    assert game.career.club.funds == 10
