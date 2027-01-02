"""Reputation, the career record, how sessions vary, and events between weeks."""

import json
import random

import pytest

from skater_fixtures import load_skater
from skaterrpg.career import SAVE_VERSION, Career, migrate_save
from skaterrpg.data_loader import load_calendar, load_events, load_rules, load_week_events
from skaterrpg.models import ATTRIBUTES
from skaterrpg.records import career_record, season_label
from skaterrpg.reputation import fade, reputation_gain, season_end
from skaterrpg.training import rest, roll_session, run_through, train_attribute
from skaterrpg.webapi import WebGame
from skaterrpg.week_events import apply_effect, week_event

RULES = load_rules()
EVENTS = {e.id: e for e in load_events()}


def gain(event, place, reputation=0, category="senior", of=12):
    return reputation_gain(reputation, EVENTS[event], category, place, of, RULES)


def test_better_places_at_bigger_events_earn_more_reputation():
    assert gain("worlds", 1) > gain("worlds", 3) > gain("worlds", 6) > gain("worlds", 11)
    assert gain("worlds", 1) > gain("nationals", 1) > gain("regional", 1) > gain("club_cup", 1) > 0
    assert gain("worlds", 1) > gain("worlds", 1, reputation=80) > 0


def test_small_events_and_young_categories_only_go_so_far():
    limits = RULES.reputation
    for event, category, top in (("club_cup", "senior", limits["level_limit"][0]), ("nationals", "novice", limits["category_limit"]["novice"]),
                                 ("world_juniors", "junior", limits["category_limit"]["junior"]), ("worlds", "senior", 100)):
        value = 0
        for _ in range(300):
            value += gain(event, 1, value, category)
        assert value == top, event
    assert gain("club_cup", 1, reputation=70) == 0


def test_reputation_fades_over_a_season():
    assert fade(50, RULES) < 50 and fade(0, RULES) == 0


def test_a_version_7_save_is_credited_for_its_results():
    career = Career(load_skater())
    career.record("nationals", 1, 16, 200.0)
    data = career.to_dict()
    data["version"] = 7
    for key in ("reputation", "limit_raised"):
        del data["skater"][key]
    again = Career.from_dict(data)
    assert again.skater.reputation == career.skater.reputation > 0
    assert again.skater.limit_raised == {} and {**career.skater.stats, "jump_quality": 40} == again.skater.stats


def test_record_reports_reputation():
    career = Career(load_skater())
    assert career.record("nationals", 1, 16, 200.0)[:1] == [f"Reputation +12, now {career.skater.reputation}."]
    assert career.record("club_cup", 8, 8, 100.0) == []


# ---------------------------------------------------------------- the career record


def result(season, event, place, total, category="senior", week=20):
    return {"season": season, "week": week, "event": event, "place": place, "of": 12, "total": total, "category": category}


def test_career_record():
    history = [result(1, "club_cup", 3, 50, "novice"), result(1, "nationals", 1, 55, "novice"),
               result(2, "club_cup", 6, 140, "junior"), result(3, "worlds", 2, 205), result(3, "nationals", 5, 190)]
    r = career_record(history, lambda n: season_label(17, 3, {1: "novice", 2: "junior", 3: "senior"}, n), EVENTS)
    assert r["medals"] == [1, 1, 1] and r["competitions"] == 5
    assert [s["label"] for s in r["seasons"]] == ["Age 17 · Senior season 1", "Age 16 · Junior season 1", "Age 15 · Novice season 1"]
    assert [x["personal_best"] for x in r["seasons"][0]["results"]] == [True, False]
    assert r["best"][0] == {"category": "Senior", "total": 205, "event": EVENTS["worlds"].name, "season": "Age 17 · Senior season 1"}
    labels = [a["label"] for a in r["achievements"]]
    assert {"First podium", "National champion, Novice", "World medal", "200 points"} <= set(labels)
    assert "World champion" not in labels and "National champion, Senior" not in labels
    assert labels[-1] == "First competition"  # newest first


def test_domestic_scores_are_no_personal_or_season_best():
    history = [result(1, "nationals", 1, 210), result(1, "continental", 4, 180), result(1, "worlds", 9, 170), result(2, "regional", 1, 215)]
    r = career_record(history, str, EVENTS)
    assert [x["personal_best"] for s in reversed(r["seasons"]) for x in s["results"]] == [False, True, False, False]
    assert [b["total"] for b in r["best"]] == [180]
    assert [s["season_best"] for s in r["seasons"]] == [None, 180]
    assert r["medals"][0] == 2  # they still count as results


def test_an_empty_record():
    assert career_record([], str, EVENTS) == {"competitions": 0, "medals": [0, 0, 0], "majors": [], "best": [], "achievements": [], "seasons": []}


# ---------------------------------------------------------------- chance


def test_sessions_vary_but_average_out():
    rng = random.Random(3)
    factors = [roll_session(RULES, rng)["factor"] for _ in range(4000)]
    assert len(set(factors)) == 5 and sum(factors) / len(factors) == pytest.approx(1, abs=0.05)


def test_rest_attribute_and_run_through_sessions_all_vary():
    rng, outcomes = random.Random(4), {"rest": set(), "music": set(), "run": set()}
    for _ in range(80):
        s = load_skater()
        s.energy, s.stats["musicality"], s.potential["musicality"] = 30, 40, 90
        program = s.programs["free"]
        program.familiarity = 40
        rest(s, RULES, rng)
        outcomes["rest"].add(s.energy)
        train_attribute(s, "musicality", RULES, rng)
        outcomes["music"].add(s.stat("musicality"))
        run_through(s, program, RULES, rng)
        outcomes["run"].add(program.familiarity)
    assert all(len(v) >= 4 for v in outcomes.values()), outcomes


def test_week_events_have_known_effects_and_respect_limits():
    known = {"energy", "composure", "familiarity", "reputation", *ATTRIBUTES}
    for event in load_week_events()["events"]:
        assert set(event["effect"]) <= known, event
        s = load_skater()
        s.energy = 100
        s.stats = {a: s.potential_of(a) for a in s.stats}
        before = dict(s.stats)
        apply_effect(s, event["effect"])
        assert 0 <= s.energy <= 100 and s.stats == before


def test_week_events_happen_now_and_then():
    rng, s = random.Random(5), load_skater()
    happened = sum(bool(week_event(s, rng)) for _ in range(1000))
    assert happened / 1000 == pytest.approx(load_week_events()["chance"], abs=0.05)


# ---------------------------------------------------------------- TES and PCS


def test_seasons_show_average_tes_and_pcs_and_the_change():
    def skated(season, tes, pcs, category="senior"):
        marks = {"short": {"tes": tes, "pcs": pcs}, "free": {"tes": 2 * tes, "pcs": 2 * pcs}}
        return {**result(season, "club_cup", 5, 3 * (tes + pcs), category), "marks": marks}

    history = [result(1, "club_cup", 5, 100, "junior"), skated(2, 20, 15, "junior"), skated(3, 30, 20), skated(4, 32, 21), skated(4, 34, 19)]
    s4, s3, s2, s1 = career_record(history, str, EVENTS)["seasons"]
    assert (s1["marks"], s1["results"][0]["marks"]) == ([], [])  # from before they were kept
    sp, fs = s2["marks"]
    assert (sp["label"], sp["tes"], sp["pcs"], sp["tes_change"]) == ("SP", 20, 15, None)
    assert (fs["label"], fs["tes"], fs["pcs"], fs["tes_change"]) == ("FS", 40, 30, None)
    assert [(m["tes"], m["tes_change"]) for m in s3["marks"]] == [(30, None), (60, None)]  # her first Senior season
    assert [(m["tes"], m["tes_change"], m["pcs"], m["pcs_change"]) for m in s4["marks"]] == [(33, 3, 20, 0), (66, 6, 40, 0)]
    assert [m["tes"] for m in s4["results"][0]["marks"]] == [32, 64]


def test_older_results_load_without_tes_and_pcs():
    game = WebGame(1)
    game.roll_recruit(14)
    game.take_recruit("career")
    data = json.loads(game.save())
    data["version"], data["history"] = 12, [result(1, "club_cup", 3, 90, "junior")]
    data["history"][0]["total"] = 90.0
    loaded = migrate_save(data)
    assert loaded["version"] == SAVE_VERSION and loaded["history"][0]["marks"] == {}


# ---------------------------------------------------------------- bad seasons (D54)


def test_only_a_bad_season_costs_reputation():
    def after(*places, event="grand_prix"):
        return season_end(60, [result(1, event, p, 150) for p in places], EVENTS, RULES)

    usual = fade(60, RULES)
    assert after(1, 12) == (usual, "")  # one bad day
    assert after(12) == (usual, "") and after() == (usual, "")  # too few events to judge
    assert after(12, 12, event="club_cup") == after(12, 12, event="gp_final") == (usual, "")
    bad, worst = after(8, 9), after(12, 11)
    assert worst[0] < bad[0] < usual and bad[1] and str(worst[0]) in worst[1]


def test_a_bad_season_shows_when_the_next_one_starts():
    career, calendar, rng = Career(load_skater()), load_calendar(), random.Random(1)
    career.skater.reputation, career.week = 40, calendar["season_weeks"]
    career.history = [result(career.season, e, 12, 90, career.category) for e in ("regional", "nationals")]
    news = career.finish_week(calendar, RULES, rng)
    assert career.skater.reputation < fade(40, RULES) and any("Reputation 40 to" in line for line in news)


def test_surprises_do_not_pass_the_limit_of_her_level(monkeypatch):
    career, calendar = Career(load_skater()), load_calendar()
    career.category = "novice"

    def famous(skater, rng):
        skater.reputation += 2
        return []

    monkeypatch.setattr("skaterrpg.career.week_event", famous)
    for before, now in ((19, 20), (20, 20), (30, 30)):  # 30: from a higher level, kept
        career.skater.reputation, career.week = before, 5
        career.finish_week(calendar, RULES, random.Random(1))
        assert career.skater.reputation == now


def test_the_summary_of_major_competitions():
    history = [result(1, "nationals", 2, 150, "junior"), result(2, "grand_prix", 1, 200), result(2, "grand_prix_2", 1, 205),
               result(2, "nationals", 1, 210), result(2, "worlds", 6, 190), result(2, "club_cup", 3, 180), result(2, "an old event", 4, 170)]
    rows = {m["label"]: m for m in career_record(history, str, EVENTS)["majors"]}
    assert list(rows) == ["Olympics", "Worlds", "Continental Championships", "Grand Prix Final", "Grand Prix", "Nationals", "Others"]
    assert rows["Olympics"] == {"label": "Olympics", "starts": 0, "best": None, "medals": [0, 0, 0]}
    assert rows["Grand Prix"]["medals"] == [2, 0, 0] and rows["Nationals"]["medals"] == [1, 1, 0]
    assert (rows["Worlds"]["best"], rows["Others"]["starts"]) == (6, 2)
    junior = career_record([result(1, "world_juniors", 3, 150, "junior")], str, EVENTS)["majors"]
    assert next(m for m in junior if m["label"] == "World Juniors")["medals"] == [0, 0, 1]
