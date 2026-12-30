"""Grand Prix hosts that change every season."""

from skater_fixtures import load_skater
from skaterrpg.career import Career
from skaterrpg.data_loader import load_events, load_hosts
from skaterrpg.hosts import season_events
from skaterrpg.records import career_record
from skaterrpg.webapi import WebGame


def test_a_season_has_two_different_hosts_per_series():
    for season in range(1, 30):
        events = season_events("Ana", season)
        for entry, ids in (("gp", ("grand_prix", "grand_prix_2")), ("jgp", ("jgp_1", "jgp_2"))):
            names = [events[i].name for i in ids]
            assert len(set(names)) == 2 and set(names) <= set(load_hosts()[entry])


def test_hosts_change_between_seasons_but_not_within_one():
    assert season_events("Ana", 3) == season_events("Ana", 3)
    seen = {season_events("Ana", n)["grand_prix"].name for n in range(1, 40)}
    assert seen == set(load_hosts()["gp"])


def test_only_the_names_change():
    for event in load_events():
        now = season_events("Ana", 1)[event.id]
        assert (now.tier, now.strength, now.entry, now.field_size) == (event.tier, event.strength, event.entry, event.field_size)
        if event.entry not in load_hosts():
            assert now == event


def test_the_record_keeps_the_host_of_its_season():
    career = Career(load_skater())
    names = []
    for season in range(1, 7):
        career.season = season
        names.append(career.events()["grand_prix"].name)
        career.record("grand_prix", 5, 12, 180.0)
    career.history.append({"season": 7, "week": 16, "event": "grand_prix", "place": 4, "of": 12, "total": 170.0})  # from an older save
    career.season = 7
    shown = [s["results"][0]["event"] for s in career_record(career.history, str, career.events())["seasons"]]
    assert shown[1:] == names[::-1] and len(set(names)) > 1 and shown[0]


def test_the_plan_and_the_quick_competition_show_the_hosts():
    game = WebGame(4)
    game.roll_recruit(18)
    game.take_recruit("career", "senior")
    plan = {r["id"]: r["name"] for r in game.plan_view()["events"]}
    assert plan["grand_prix"] == game.career.events()["grand_prix"].name
    quick = game.take_recruit("quick", "senior")["events"]
    assert next(e["name"] for e in quick if e["id"] == "grand_prix") in load_hosts()["gp"]
