"""Which competitions a skater may enter, and what results earn her."""
import random

import pytest

from skaterrpg import season_plan as sp
from skaterrpg.career import Career
from skaterrpg.data_loader import load_rules, load_calendar, load_events, skater_to_dict
from skaterrpg.schedule import standard_calendar
from skaterrpg.webapi import WebGame

from skater_fixtures import load_skater

CAL = standard_calendar(load_calendar())
EVENTS = {e.id: e for e in load_events()}
WEEK = {c["event"]: c["week"] for c in CAL["competitions"]}


def career(category="senior", *entries, season=1):
    c = Career(load_skater(), category=category, season=season, plan_ready=True)
    for event in entries:
        sp.set_entry(c, event, True, CAL, EVENTS)
    return c


def result(c, event, place):
    """Skate an event with a given place, then go to the next week."""
    c.week = WEEK[event]
    c.record(event, place, 12, 100.0)
    news = sp.after_competition(c, event, CAL, EVENTS)
    c.week += 1
    return news + sp.advance(c, CAL, EVENTS, random.Random(1))


def ids(category):
    return {e.id for _, e in sp.season_events(category, CAL, EVENTS)}


# ---------------------------------------------------------------- who may enter what


def test_events_by_category():
    assert ids("novice") == {"club_cup", "autumn_classic", "regional", "nationals", "winter_open"}
    assert {"jgp_qualifier", "jgp_1", "jgp_2", "jgp_final", "world_juniors"} <= ids("junior")
    assert {"grand_prix", "grand_prix_2", "gp_final", "worlds"} <= ids("senior")
    assert not {"worlds", "grand_prix", "gp_final"} & ids("junior")
    assert not {"world_juniors", "jgp_1", "jgp_qualifier"} & ids("senior")


@pytest.mark.parametrize("category", ["novice", "junior", "senior"])
def test_no_two_events_of_a_category_share_a_week(category):
    weeks = [w for w, _ in sp.season_events(category, CAL, EVENTS)]
    assert len(weeks) == len(set(weeks)) and max(weeks) <= CAL["season_weeks"] and min(weeks) > CAL["off_season_until"]


def test_nothing_is_entered_automatically_and_unentered_weeks_are_for_training():
    c = career()
    c.week = WEEK["club_cup"]
    assert c.competition_this_week(CAL) is None and c.can_train(CAL)


@pytest.mark.parametrize("category, event", [
    ("novice", "worlds"), ("junior", "worlds"), ("senior", "world_juniors"),  # wrong category
    ("senior", "grand_prix"), ("senior", "gp_final"), ("junior", "jgp_1"), ("junior", "jgp_final")])  # must be earned
def test_events_she_cannot_simply_enter(category, event):
    with pytest.raises(ValueError):
        career(category, event)


def test_a_goal_is_not_an_entry():
    c = career("senior", "nationals", "worlds")
    assert c.plan == {"nationals": "planned", "worlds": "planned"}
    c.week = WEEK["nationals"]
    assert c.competition_this_week(CAL) is None


def test_registration_closes_in_the_week_of_the_event():
    c = career("novice")
    c.week = WEEK["club_cup"] - 1
    sp.set_entry(c, "club_cup", True, CAL, EVENTS)
    sp.set_entry(c, "club_cup", False, CAL, EVENTS)
    c.week = WEEK["club_cup"]
    with pytest.raises(ValueError):
        sp.set_entry(c, "club_cup", True, CAL, EVENTS)


# ---------------------------------------------------------------- Regionals, Nationals, Worlds


def test_regionals_lead_to_nationals():
    c = career("novice", "regional", "nationals")
    result(c, "regional", 6)
    assert c.plan["nationals"] == "qualified"
    c = career("novice", "regional", "nationals")
    result(c, "regional", 7)
    assert c.plan["nationals"] == "missed"


def test_a_place_at_nationals_can_be_taken_up_later():
    c = career("novice", "regional")
    news = result(c, "regional", 2)
    assert "nationals" not in c.plan and "season plan" in news[0]
    sp.set_entry(c, "nationals", True, CAL, EVENTS)
    assert c.plan["nationals"] == "qualified"


def test_podium_at_a_recognized_event_replaces_regionals():
    c = career("junior", "autumn_classic", "nationals")
    result(c, "autumn_classic", 3)
    assert c.plan["nationals"] == "qualified"
    c = career("junior", "autumn_classic", "nationals")
    result(c, "autumn_classic", 4)
    assert c.plan["nationals"] == "planned"
    c = career("junior", "club_cup", "nationals")  # not a recognized event
    result(c, "club_cup", 1)
    assert c.plan["nationals"] == "planned"


def test_the_exemption_ends_with_the_season():
    c = career("novice", "autumn_classic", "nationals")
    result(c, "autumn_classic", 1)
    c.week = CAL["season_weeks"]
    from skaterrpg.data_loader import load_rules
    c.finish_week(CAL, load_rules(), random.Random(0))
    assert (c.plan, c.earned, c.plan_ready) == ({}, {}, False)


@pytest.mark.parametrize("category, worlds", [("senior", "worlds"), ("junior", "world_juniors")])
def test_nationals_decide_who_goes_to_worlds(category, worlds):
    quota = CAL["qualification"]["selection_quota"][worlds]
    for place, state in ((quota, "selected"), (quota + 1, "missed")):
        c = career(category, "regional", "nationals", worlds)
        result(c, "regional", 1)
        result(c, "nationals", place)
        assert c.plan[worlds] == state


def test_worlds_need_nationals():
    c = career("senior", "worlds")
    c.week = WEEK["nationals"] + 1
    sp.advance(c, CAL, EVENTS, random.Random(0))
    assert c.plan["worlds"] == "missed"
    assert not sp.can_change(c, WEEK["worlds"], EVENTS["worlds"])


# ---------------------------------------------------------------- Junior Grand Prix


@pytest.mark.parametrize("place, assigned", [(1, 2), (4, 2), (5, 1), (8, 1), (9, 0)])
def test_the_qualifier_gives_zero_one_or_two_events(place, assigned):
    c = career("junior", "jgp_qualifier")
    result(c, "jgp_qualifier", place)
    assert c.earned["jgp"] == assigned
    assert [s for s in c.plan.values()].count("assigned") == assigned


@pytest.mark.parametrize("season, place, category, earned", [
    (2, 3, "senior", True), (2, 4, "senior", False), (1, 1, "senior", False), (2, 1, "junior", False)])
def test_last_seasons_national_podium_is_a_place_at_nationals(season, place, category, earned):
    c = career(season=3)
    c.history = [{"season": season, "week": 22, "event": "nationals", "place": place, "of": 16, "total": 150.0, "category": category}]
    news = sp.open_season(c, CAL, EVENTS)
    assert any("last season's National" in line for line in news) == earned
    sp.set_entry(c, "nationals", True, CAL, EVENTS)
    assert c.plan["nationals"] == ("qualified" if earned else "planned")
    for week in range(2, WEEK["nationals"] + 1):  # without Regionals
        c.week = week
        assert not any("last season's National" in line for line in sp.advance(c, CAL, EVENTS, random.Random(0)))
    assert c.plan["nationals"] == ("qualified" if earned else "missed")


def test_a_bad_regionals_does_not_take_the_medalists_place():
    c = career(season=2)
    c.history = [{"season": 1, "week": 22, "event": "nationals", "place": 2, "of": 16, "total": 150.0, "category": "senior"}]
    sp.open_season(c, CAL, EVENTS)
    sp.set_entry(c, "nationals", True, CAL, EVENTS)
    c.week = WEEK["regional"]
    c.record("regional", 12, 12, 90.0)
    sp.after_competition(c, "regional", CAL, EVENTS)
    assert c.plan["nationals"] == "qualified"


# ---------------------------------------------------------------- Senior Grand Prix


def test_no_invitation_below_the_minimum():
    c = career()
    c.week = CAL["qualification"]["gp_invitations"]["week"]
    news = sp.advance(c, CAL, EVENTS, random.Random(0))
    assert "No Grand Prix invitation" in news[0] and "invited" not in c.plan.values()


def test_invitations_can_be_accepted_or_declined_without_touching_other_entries():
    c = career("senior", "winter_open", season=2)
    c.history = [{"season": 1, "week": 27, "event": "worlds", "place": 1, "of": 24, "total": 220.0}] * 3
    c.week = CAL["qualification"]["gp_invitations"]["week"]
    sp.advance(c, CAL, EVENTS, random.Random(0))
    assert [e for e, s in c.plan.items() if s == "invited"] == ["grand_prix", "grand_prix_2"]  # never more than two
    c.week += 1
    sp.answer_invitation(c, "grand_prix", True, CAL, EVENTS)
    sp.answer_invitation(c, "grand_prix_2", False, CAL, EVENTS)
    assert c.plan == {"winter_open": "registered", "grand_prix": "accepted", "grand_prix_2": "declined"}


def test_an_unanswered_invitation_expires():
    c = career()
    c.plan["grand_prix"] = "invited"
    c.week = WEEK["grand_prix"]
    assert "expired" in sp.advance(c, CAL, EVENTS, random.Random(0))[0]
    assert c.competition_this_week(CAL) is None


@pytest.mark.parametrize("season, event, place, total, invited", [
    (3, "challenger_1", 8, 180.0, True),  # the score alone is enough, at any international event
    (2, "junior_open_1", 9, 180.0, True),
    (3, "challenger_1", 1, 179.99, False),
    (3, "club_cup", 1, 210.0, False),  # domestic scores don't count
    (2, "nationals", 1, 210.0, False),
    (1, "worlds", 1, 220.0, False),  # two seasons ago
    (2, "worlds", 12, 150.0, True),  # the place alone is enough
    (2, "worlds", 13, 150.0, False),
    (2, "world_juniors", 1, 170.0, False),  # Senior Worlds only
])
def test_who_gets_grand_prix_invitations(season, event, place, total, invited):
    c = career(season=3)
    c.history = [{"season": season, "week": 10, "event": event, "place": place, "of": 24, "total": total}]
    c.week = CAL["qualification"]["gp_invitations"]["week"]
    sp.advance(c, CAL, EVENTS, random.Random(0))
    assert list(c.plan.values()).count("invited") == (2 if invited else 0)


def new_season_after(total, category="senior"):
    c = career(season=2)
    c.history = [{"season": 2, "week": 22, "event": "world_juniors", "place": 4, "of": 24, "total": total}]
    c.week = CAL["season_weeks"]
    c.finish_week(CAL, load_rules(), random.Random(0))
    assert sp.advance(c, CAL, EVENTS, random.Random(0)) == []  # not before she has a category
    c.skater.age = 18
    c.choose_category(category)
    return c, sp.open_season(c, CAL, EVENTS)


def test_last_season_brings_the_invitation_before_the_plan():
    c, news = new_season_after(185.0)
    assert c.week == 1 and c.plan == {"grand_prix": "invited", "grand_prix_2": "invited"} and "invitations" in news[0]
    sp.answer_invitation(c, "grand_prix", True, CAL, EVENTS)
    sp.answer_invitation(c, "grand_prix_2", False, CAL, EVENTS)
    for week in range(2, 16):  # an answer stands, and nothing is sent twice
        c.week = week
        assert not any("invitation" in line for line in sp.advance(c, CAL, EVENTS, random.Random(0)))
    assert (c.plan["grand_prix"], c.plan["grand_prix_2"]) == ("accepted", "declined")


def test_no_early_invitation_without_the_result_or_in_junior():
    assert new_season_after(150.0)[0].plan == {} and new_season_after(185.0, "junior")[0].plan == {}


def test_qualifying_during_the_season_brings_it_the_next_week():
    c, news = new_season_after(150.0)
    assert news == []
    c.history.append({"season": 3, "week": 10, "event": "challenger_1", "place": 1, "of": 12, "total": 190.0})
    c.week = 11
    assert "190.00" in sp.advance(c, CAL, EVENTS, random.Random(0))[0]
    assert c.plan["grand_prix"] == "invited"


def test_the_refusal_comes_once_in_the_last_week():
    c, _ = new_season_after(150.0)
    lines = []
    for week in range(2, 20):
        c.week = week
        lines += [(week, x) for x in sp.advance(c, CAL, EVENTS, random.Random(0)) if "No Grand Prix invitation" in x]
    assert [w for w, _ in lines] == [CAL["qualification"]["gp_invitations"]["week"]]


def test_the_web_plan_shows_the_early_invitation():
    game = WebGame(6)
    game.roll_recruit(18)
    game.take_recruit("career", "senior")
    c = game.career
    c.history = [{"season": 1, "week": 27, "event": "worlds", "place": 10, "of": 24, "total": 170.0}]
    c.season, c.category_locked, c.plan, c.plan_ready = 2, False, {}, False
    game.set_category("senior")
    assert [r["state"] for r in game.plan_view()["events"] if r["id"].startswith("grand_prix")] == ["invited"] * 2
    assert game.plan_answer("grand_prix", True)["message"] == ""


def test_series_standings():
    q = CAL["qualification"]
    reached = {}
    for places in ((1, 1), (3, 3), (12, 12)):
        ranks = []
        for seed in range(60):
            rows = sp.series_standings(dict(enumerate(places)), CAL, random.Random(seed))
            assert [r[0] for r in rows] == sorted((r[0] for r in rows), reverse=True)
            mine = next(r for r in rows if r[2])
            assert mine[0] == sum(q["series_points"][p - 1] for p in places)
            ranks.append(rows.index(mine) + 1)
        reached[places] = sum(r <= q["final_size"] for r in ranks) / len(ranks)
    assert reached[(1, 1)] == 1 and reached[(12, 12)] == 0
    assert 0 < reached[(3, 3)] < 1, reached


@pytest.mark.parametrize("category, legs, final", [
    ("junior", ("jgp_1", "jgp_2"), "jgp_final"), ("senior", ("grand_prix", "grand_prix_2"), "gp_final")])
def test_winning_both_events_reaches_the_final(category, legs, final):
    c = career(category)
    for leg in legs:
        c.plan[leg] = "assigned"
        result(c, leg, 1)
    assert c.plan[final] == "qualified"
    c.week = WEEK[final]
    assert c.competition_this_week(CAL) == final


def test_one_finished_event_still_counts():
    c = career("senior")
    result(c, "grand_prix_2", 1)
    assert c.plan.get("gp_final") in (None, "qualified")


# ---------------------------------------------------------------- saves and whole seasons


def test_a_version_4_save_under_way_gets_a_plan_and_keeps_nationals_open():
    data = {"version": 4, "season": 2, "week": 17, "history": [], "category": "junior", "season_start_year": 2027,
            "category_locked": True, "skater": skater_to_dict(load_skater())}
    c = Career.from_dict(data)
    assert not c.plan_ready
    sp.set_entry(c, "nationals", True, CAL, EVENTS)
    assert c.plan["nationals"] == "qualified"


@pytest.mark.parametrize("category, age", [("novice", 13), ("junior", 15), ("senior", 18)])
def test_two_whole_seasons_through_the_web_api(category, age):
    """Enter everything on offer and play on: never stuck, never in a wrong event."""
    game = WebGame(seed=age)
    game.roll_recruit(age)
    week = game.take_recruit("career", category)
    game.career.club.funds += 20000  # she never trains, so prizes alone may not pay for every event
    skated = []
    for _ in range(2 * CAL["season_weeks"]):
        if not week["category_locked"]:
            week = game.set_category(category if category in [c["id"] for c in week["category_options"]] else
                                     week["category_options"][0]["id"])
        for row in game.plan_view()["events"]:
            if row["can_change"] and not row["chosen"]:
                assert game.plan_set(row["id"], True)["message"] == ""
            if row["state"] == "invited" and not row["now"]:
                game.plan_answer(row["id"], True)
        week = game.plan_confirm()
        if not week["competition"]:
            game.rest()
            week = game.rest()
            continue
        view = game.start_competition()
        assert game.career.category in game.events[game.event_id].categories
        skated.append(game.event_id)
        while view["type"] != "competition_done":
            if view["type"] == "segment_done":
                view = game.next_segment()
            else:
                view = game.answer({"errors": 0, "elapsed": 0.5, "timed_out": False} if view["type"] == "attempt" else {})
        week = view["week"]
        game.load(game.save())
    assert game.career.season == 3
    assert {"club_cup", "regional"} <= set(skated)
    if category == "junior":
        assert "jgp_qualifier" in skated
