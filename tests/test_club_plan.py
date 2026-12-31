"""Training upgrades, choreography, costumes, club reputation and recruiting (D29-D32)."""

import json
import random

import pytest

from skater_fixtures import load_skater
from skaterrpg import choreography, scouting
from skaterrpg.career import Career, club_reputation, load_career, save_career
from skaterrpg.club import Club, area_of, buy_upgrade, season_reputation, training_boost, upgrade_cost, windfall
from skaterrpg.data_loader import load_calendar, load_catalog, load_club_rules, load_events, load_names, load_rules
from skaterrpg.models import ATTRIBUTES, Program
from skaterrpg.scoring import program_components
from skaterrpg.training import train_attribute, train_element
from skaterrpg.webapi import WebGame

RULES, CATALOG, CALENDAR, NAMES = load_rules(), load_catalog(), load_calendar(), load_names()
EVENTS = {e.id: e for e in load_events()}


# ---------------------------------------------------------------- training upgrades


def test_every_attribute_and_element_belongs_to_one_area():
    listed = [a for area in load_club_rules()["upgrades"]["areas"].values() for a in area["attributes"]]
    assert sorted(listed) == sorted(ATTRIBUTES)
    for element in CATALOG.values():
        assert area_of(element.stat)


def test_upgrades_cost_more_each_level_and_stop_at_the_top():
    club, paid = Club("Test", funds=100_000), []
    while upgrade_cost(club, "jump"):
        paid.append(upgrade_cost(club, "jump"))
        buy_upgrade(club, "jump", 1, 1)
    assert len(paid) == 4 and paid == sorted(set(paid)) and club.funds == 100_000 - sum(paid)
    assert training_boost(club, "jumping") == pytest.approx(1.2) and training_boost(club, "spinning") == 1
    with pytest.raises(ValueError):
        buy_upgrade(club, "jump", 1, 1)


def test_an_upgrade_needs_the_money():
    club = Club("Test", funds=10)
    with pytest.raises(ValueError):
        buy_upgrade(club, "mental", 1, 1)
    assert club.funds == 10 and training_boost(club, "mentality") == 1


def test_a_boost_makes_sessions_give_more_but_never_past_the_limit():
    def gained(boost):
        total = 0
        for seed in range(600):
            s = load_skater()
            s.stats["musicality"], s.potential["musicality"] = 40, 80
            train_attribute(s, "musicality", RULES, random.Random(seed), boost)
            total += s.stat("musicality") - 40
        return total

    assert gained(1.2) / gained(1.0) == pytest.approx(1.2, abs=0.08)
    s = load_skater()
    for seed in range(60):
        s.energy = 100
        train_element(s, CATALOG["2A"], CATALOG, RULES, random.Random(seed), 1.2)
    assert s.consistency["2A"] <= 100


# ---------------------------------------------------------------- choreography


def test_new_choreography_starts_unfamiliar_and_leaves_the_other_program_alone():
    s, club = load_skater(), Club("Test", funds=10_000)
    short, free = s.programs["short"], s.programs["free"]
    elements, other = list(short.elements), (free.familiarity, free.choreo_quality)
    choreography.commission(club, short, "elite", 1, 1, True, random.Random(1))
    r = load_club_rules()["choreography"]
    assert short.familiarity == r["new_familiarity"] and short.elements == elements
    assert (free.familiarity, free.choreo_quality) == other
    assert short.choreo_quality < short.choreo_limit <= r["best_quality"]


def test_better_choreography_costs_more_and_so_does_the_season():
    tiers = list(load_club_rules()["choreography"]["tiers"])
    costs = [choreography.commission_cost(t, True) for t in tiers]
    assert costs == sorted(costs) and all(choreography.commission_cost(t, False) > c for t, c in zip(tiers, costs))


def test_one_refresh_a_season_keeps_familiarity():
    p, club = Program("short", [], choreo_quality=50, familiarity=80), Club("Test", funds=1000)
    choreography.refresh(club, p, 1, 1)
    assert p.choreo_quality > 50 and p.familiarity == 80
    with pytest.raises(ValueError):
        choreography.refresh(club, p, 1, 5)
    choreography.refresh(club, p, 2, 1)


def test_quality_grows_with_practice_up_to_its_limit():
    p, rng = Program("short", [], choreo_quality=50, familiarity=50), random.Random(3)
    limit = choreography.quality_limit(p)
    for _ in range(2000):
        choreography.develop(p, rng)
    assert 50 < p.choreo_quality <= limit == choreography.quality_limit(p)


def test_competing_helps_familiarity_less_and_less():
    gains = []
    for start in (20, 90, 100):
        p = Program("short", [], choreo_quality=50, familiarity=start)
        gains.append(choreography.after_competition(p, False, RULES, random.Random(0)))
        assert p.familiarity <= 100
    assert gains[0] > gains[1] > gains[2] == 0


def test_changing_elements_keeps_choreography_and_costume():
    old = Program("short", ["2A"], 70, 60, choreo_limit=82, choreo_tier="elite", refreshed=2, costume=0)
    new = Program("short", ["3A"])
    choreography.carry_over(old, new)
    assert new.elements == ["3A"] and (new.choreo_limit, new.choreo_tier, new.refreshed, new.costume) == (82, "elite", 2, 0)


def test_familiarity_belongs_to_presentation():  # D25 point 8
    s = load_skater()
    low, high = (program_components(s, Program("short", [], 60, f), 0, RULES) for f in (0, 100))
    assert low["Composition"] == high["Composition"] and low["Presentation"] < high["Presentation"]


def test_costumes_are_shared_and_hardly_score():
    s, club = load_skater(), Club("Test", funds=5000)
    short, free = s.programs["short"], s.programs["free"]
    choreography.buy_costume(club, s, short, "designer", "Gold", 1, 1)
    assert free.costume is None
    choreography.wear(s, free, 0)
    assert 0 < choreography.costume_bonus(s, free) <= 0.1
    with pytest.raises(ValueError):
        choreography.wear(s, free, 3)


# ---------------------------------------------------------------- club reputation


def result(event, place, of=20, category="senior"):
    return {"event": event, "place": place, "of": of, "category": category, "season": 1}


def test_reputation_fades_without_results_and_taking_part_is_not_enough():
    assert season_reputation(60, [], 0, False, EVENTS) == 57
    assert season_reputation(0, [result("club_cup", 8, 8)] * 6, 6, True, EVENTS) == 0


def test_bigger_events_and_better_places_count_more():
    def one(event, place):
        return season_reputation(0, [result(event, place)], 0, False, EVENTS)

    assert one("worlds", 1) > one("worlds", 3) > one("worlds", 9) and one("worlds", 1) > one("nationals", 1) > one("club_cup", 1)
    many = season_reputation(0, [result("club_cup", 1, 8)] * 8, 0, False, EVENTS)
    assert many < one("worlds", 1)  # small events can't be farmed
    assert season_reputation(100, [result("worlds", 1)] * 6, 6, True, EVENTS) <= 100


def test_the_club_is_judged_at_the_season_end():
    career = Career(load_skater())
    career.record("nationals", 1, 16, 200.0)
    assert career.club.reputation == 0
    career.week = CALENDAR["season_weeks"]
    expected = club_reputation(0, career.history, 1)
    news = career.finish_week(CALENDAR, RULES, random.Random(0))
    assert career.club.reputation == expected > 0 and any("club reputation" in line for line in news)


# ---------------------------------------------------------------- the next skater


def signed_club(reputation=0, funds=10_000):
    career = Career(load_skater())
    career.club.reputation, career.club.funds = reputation, funds
    return career


def look(career, seed=1):
    return scouting.candidates(career, CATALOG, RULES, CALENDAR, NAMES, random.Random(seed))


def test_three_different_candidates_and_the_same_ones_again():
    career = signed_club()
    first = json.dumps(look(career, 1))
    assert json.dumps(look(career, 2)) == first
    found = json.loads(first)
    assert len(found) == 3 and len({x["skater"]["age"] for x in found}) == 3


def test_only_in_the_off_season():
    career = signed_club()
    career.week = CALENDAR["season_weeks"]
    with pytest.raises(ValueError):
        look(career)


def test_a_known_club_gets_better_and_older_candidates():
    def pool(reputation):
        skaters = [x["skater"] for seed in range(12) for x in look(signed_club(reputation), seed)]
        return (sum(sum(s["potential"].values()) / len(s["potential"]) for s in skaters) / len(skaters), max(s["age"] for s in skaters))

    unknown, famous = pool(0), pool(90)
    assert famous[0] > unknown[0] + 5 and unknown[1] <= 13


def test_candidates_are_nearly_always_8_to_12():
    rng = random.Random(1)
    famous = [scouting._ages(90, 3, rng) for _ in range(1000)]
    ages = [a for three in famous for a in three]
    assert 0.85 < sum(8 <= a <= 12 for a in ages) / len(ages) < 0.97 and max(ages) > 15  # an older one only now and then
    assert all(len(set(three)) == 3 for three in famous)
    assert max(a for _ in range(1000) for a in scouting._ages(0, 3, rng)) == 13


def search(career, seed=2):
    return scouting.refresh(career, CATALOG, RULES, CALENDAR, NAMES, random.Random(seed))


def test_only_a_club_without_a_skater_can_pay_for_three_others():
    career = signed_club(funds=1000)
    first = look(career)
    with pytest.raises(ValueError):
        search(career)
    assert career.club.funds == 1000
    scouting.retire(career)
    assert look(career) == first  # retiring alone does not bring new ones
    search(career)
    assert look(career) != first and len(look(career)) == 3
    assert career.club.funds == 1000 - scouting.refresh_cost()
    career.club.funds = scouting.refresh_cost() - 1
    kept = look(career)
    with pytest.raises(ValueError):
        search(career)
    assert look(career) == kept


def test_the_web_page_offers_the_search_only_after_retiring():
    game = WebGame(3)
    game.roll_recruit(16)
    game.take_recruit("career", "junior")
    assert game.candidate_search() is None and not game.refresh_candidates()["ok"]
    before = game.candidates()
    game.retire()
    assert game.candidate_search()["affordable"] and game.refresh_candidates()["ok"]
    assert game.candidates() != before
    game.career.club.funds = 0
    assert not game.candidate_search()["affordable"] and not game.refresh_candidates()["ok"]
    assert not game.sign([x["affordable"] for x in game.candidates()].index(True))["retired"]


def test_signing_ends_her_career_and_the_club_stays(tmp_path):
    career = signed_club(30)
    career.record("nationals", 2, 16, 190.0)
    career.club.upgrades["jump"] = 3
    old, funds, fee = career.skater.name, career.club.funds, look(career)[1]["fee"]
    new = career.club.candidates[1]["skater"]["name"]
    scouting.sign(career, 1, CALENDAR, RULES, random.Random(0))
    assert career.skater.name == new and career.club.funds == funds - fee
    assert career.club.reputation == 30 and career.club.upgrades["jump"] == 3
    assert not career.history and not career.rivals and not career.category_locked
    path = tmp_path / "career.json"
    save_career(career, path)
    loaded = load_career(path)
    view = scouting.alumni_view(loaded)
    assert view[0]["name"] == old and view[0]["record"]["medals"][1] == 1
    with pytest.raises(ValueError):  # one signing a season
        look(career)


def test_a_fee_the_club_cannot_pay_changes_nothing():
    career = signed_club(funds=0)
    fees = [x["fee"] for x in look(career)]
    old = career.skater.name
    with pytest.raises(ValueError):
        scouting.sign(career, fees.index(max(fees)), CALENDAR, RULES, random.Random(0))
    assert career.skater.name == old and not career.club.alumni


# ---------------------------------------------------------------- the web page's side


def test_the_web_calls_answer_with_a_message_and_the_new_screen():
    game = WebGame(3)
    game.roll_recruit(14)
    game.take_recruit("career", "junior")
    json.dumps(game.club())
    assert game.buy_upgrade("mental")["ok"]
    assert game.commission("short", "professional")["ok"]
    assert game.buy_costume("short", "simple", "Black")["ok"]
    poor = game.commission("free", "elite")
    assert not poor["ok"] and poor["message"] and poor["segment"] == "free"
    game.career.club.funds = 9000
    assert len(json.loads(json.dumps(game.candidates()))) == 3
    game.sign(0)
    assert game.club()["alumni"] and game.club()["scouting_closed"]


# ---------------------------------------------------------------- retiring


def test_retiring_waits_for_the_next_skater_and_survives_a_save(tmp_path):
    career = signed_club(20)
    career.record("nationals", 1, 16, 200.0)
    scouting.retire(career)
    path = tmp_path / "career.json"
    save_career(career, path)
    career = load_career(path)
    assert career.retired and career.history
    look(career)
    news = scouting.sign(career, 0, CALENDAR, RULES, random.Random(0))
    assert not career.retired and len(career.club.alumni) == 1 and "retired" not in news[0]
    scouting.retire(career)  # even the one who has only just signed
    assert career.retired and len(look(career)) == 3


def test_she_can_retire_during_the_season_and_the_next_one_starts_the_next_season():
    game = WebGame(3)
    game.roll_recruit(16)
    game.take_recruit("career", "junior")
    career = game.career
    career.week = 15
    career.record("nationals", 1, 16, 180.0)
    game.retire()
    assert game.week()["retired"]
    game.candidates()
    age, year = career.club.candidates[0]["skater"]["age"], career.season_start_year
    game.sign(0)
    assert (career.season, career.week, career.season_start_year) == (2, 1, year + 1) and not career.history and not career.plan
    assert career.skater.age == age and career.skater.energy == 100
    assert career.club.reputation > 0  # the results of the one who retired still count for the club
    assert "season 1" in career.season_label() and career.club.alumni[0]["name"] in career.season_label(1)
    game.set_category(career.category if career.category in [c["id"] for c in game.week()["category_options"]] else "novice")
    game.confirm_programs()
    game.plan_view()
    game.plan_confirm()
    assert game.week()["week"] == 1
    json.dumps([game.week(), game.club()])


def test_retiring_in_the_off_season_loses_no_season():
    career = signed_club()
    career.week = CALENDAR["off_season_until"]
    scouting.retire(career)
    look(career)
    scouting.sign(career, 0, CALENDAR, RULES, random.Random(0))
    assert (career.season, career.week) == (1, CALENDAR["off_season_until"])


# ---------------------------------------------------------------- money that comes in by luck


def luck(fame, reputation, weeks=4000):
    club, news = Club("Test", 0, reputation=reputation), []
    rng = random.Random(1)
    for _ in range(weeks):
        news += windfall(club, fame, 1, 1, rng)
    assert club.funds == sum(r["amount"] for r in club.ledger) and len(news) == len(club.ledger)
    return club


def test_money_comes_in_now_and_then_and_more_for_a_known_skater():
    rules = load_club_rules()["windfalls"]
    unknown, famous = luck(0, 0), luck(90, 90)
    assert len(unknown.ledger) / 4000 == pytest.approx(rules["chance"], abs=0.015)
    assert not any("Advertisement" in r["text"] or "grant" in r["text"] for r in unknown.ledger)
    assert {r["text"] for r in famous.ledger} == {e["label"] for e in rules["events"]}
    assert famous.funds > 2 * unknown.funds
    assert all(r["amount"] > 0 for r in famous.ledger)


def test_a_week_can_bring_money():
    career = signed_club(funds=0)
    for n in range(200):
        career.week = 1
        news = career.finish_week(CALENDAR, RULES, random.Random(n))
        if career.club.funds:
            break
    assert career.club.ledger[-1]["amount"] == career.club.funds and any("+$" in line for line in news)


@pytest.mark.parametrize("funds", [0, 100, 10_000])
def test_a_retired_skater_never_leaves_the_club_stuck(funds):
    career = signed_club(funds=funds)
    scouting.retire(career)
    fees = [x["fee"] for x in look(career)]
    assert min(fees) <= funds and max(fees) > 100
    scouting.sign(career, fees.index(min(fees)), CALENDAR, RULES, random.Random(0))
    assert career.club.funds == funds - min(fees) >= 0


def test_the_farewell_shows_her_career():
    game = WebGame(3)
    game.roll_recruit(16)
    game.take_recruit("career", "junior")
    game.career.record("nationals", 1, 16, 180.0)
    assert not game.farewell()["retired"] and game.farewell()["medals"][0] == 1
    game.retire()
    assert game.load(game.save())["retired"]
    game.candidates()
    assert not game.sign(0)["retired"]


def test_the_terminal_asks_again_after_a_candidate_it_cannot_pay(monkeypatch):
    from skaterrpg import career_menu

    class Done(Exception):
        pass

    career = signed_club(funds=100)
    scouting.retire(career)
    fees = [x["fee"] for x in look(career)]
    answers = iter([str(fees.index(max(fees)) + 1), "", str(fees.index(min(fees)) + 1), "Mina Seo"])

    def answer(*_):
        try:
            return next(answers)
        except StopIteration:
            raise Done from None

    monkeypatch.setattr("builtins.input", answer)
    monkeypatch.setattr(career_menu, "save_career", lambda c: None)
    with pytest.raises(Done):
        career_menu.CareerScreens(career, random.Random(1)).run()
    assert not career.retired and career.club.funds == 0 and career.skater.name == "Mina Seo"


# ---------------------------------------------------------------- how seasons are named (no years)


def test_seasons_are_named_by_age_and_level():
    from skaterrpg.career import migrate_save

    career = signed_club()
    career.skater.age, career.category = 16, "junior"
    for category in ("junior", "senior", "senior"):
        career.week = CALENDAR["season_weeks"]
        career.finish_week(CALENDAR, RULES, random.Random(0))
        career.choose_category(category)
    assert career.season_label() == "Age 19 · Senior season 2"
    assert career.season_label(2) == "Age 17 · Junior season 2"
    data = json.loads(json.dumps(career.to_dict()))
    assert Career.from_dict(json.loads(json.dumps(data))).season_label(1) == "Age 16 · Junior season 1"

    old = {**data, "version": 8, "history": [{**result("club_cup", 3, 8, "junior"), "week": 9, "total": 90.0}]}  # an older save: worked out from her results
    del old["levels"], old["club"]
    assert migrate_save(old)["levels"] == {1: "junior", 2: "junior", 3: "junior"}

    name = career.skater.name
    look(career)
    scouting.sign(career, 0, CALENDAR, RULES, random.Random(0))
    assert career.season_label().endswith("season 1") and career.season_label(3) == f"{name} · Age 18 · Senior season 1"


def test_no_screen_shows_a_calendar_year():
    import re

    game = WebGame(3)
    game.roll_recruit(16)
    game.take_recruit("career", "junior")
    game.career.record("nationals", 1, 16, 180.0)
    screens = [game.week(), game.plan_view(), game.club(), game.record(), game.farewell(), game.summary(game.save())]
    assert not re.search(r"20[23]\d-\d\d", json.dumps(screens))
