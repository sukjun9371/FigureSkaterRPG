"""What a skater learns from a competition (athlete spec D58)."""

import random
from dataclasses import replace
from statistics import mean
from types import SimpleNamespace

import pytest
from skater_fixtures import load_skater
from test_webapi import career_game, play
from skaterrpg.capability import ceiling, combo_training, training
from skaterrpg.data_loader import load_catalog, load_events, load_rules
from skaterrpg.experience import landed, learn_elements, learn_mentality, mentality_points, usual_score
from skaterrpg.models import Outcome
from skaterrpg.training import train_attribute

RULES, CATALOG, EVENTS = load_rules(), load_catalog(), load_events()
ALWAYS = replace(RULES, experience={**RULES.experience, "breakthrough": 1})
EVENT = replace(EVENTS[0], mentality=60)


def jump(code, **wrong):
    return {"attempted": code, "popped": False, "fell": False, "rotation_call": None, **wrong}


def element(*jumps, executed="", outcome=Outcome.CLEAN):
    return SimpleNamespace(execution=list(jumps), executed=executed, outcome=outcome)


def points(total, place, usual=100.0, event=EVENT):
    return mentality_points(total, usual, place, event, RULES)


def test_usual_score_is_her_last_few_at_this_level():
    history = [{"category": "senior", "total": t} for t in (50, 100, 110, 120)] + [{"category": "junior", "total": 10}]
    assert usual_score(history, "senior", RULES) == 110
    assert usual_score(history, "novice", RULES) is None


def test_success_and_unexpected_failure():
    assert 0 < points(100, 8) < points(100, 2)  # as usual
    assert points(100, 2) > 0 and points(110, 8) > 0
    assert points(110, 1) > points(100, 1)
    assert points(80, 9) < points(90, 9) < 0
    assert points(80, 3) > 0  # a podium is never a failure
    assert points(50, 9, usual=None) == points(100, 8)  # nothing expected of a first competition
    assert points(100, 1, event=replace(EVENT, mentality=80)) > points(100, 1)


def test_a_good_competition_is_worth_as_much_as_a_week_of_mental_training():
    def average(teach):
        gains = []
        for seed in range(200):
            s = load_skater()
            s.stats["mentality"], s.potential["mentality"] = 50, 80
            teach(s, random.Random(seed))
            gains.append(s.stats["mentality"] - 50)
        return mean(gains)

    session = average(lambda s, rng: train_attribute(s, "mentality", RULES, rng))
    assert average(lambda s, rng: learn_mentality(s, points(110, 1), RULES, rng)) > 2 * session
    assert average(lambda s, rng: learn_mentality(s, points(100, 8), RULES, rng)) > 0.9 * session  # an ordinary result


def test_mentality_stays_within_limits():
    rng, s = random.Random(1), load_skater()
    s.potential["mentality"] = s.stats["mentality"] = 60
    assert learn_mentality(s, 3, RULES, rng) == []
    assert learn_mentality(s, -2, RULES, rng) and s.stats["mentality"] == 58
    for _ in range(50):
        learn_mentality(s, -3, RULES, rng)
    assert s.stats["mentality"] == RULES.experience["lowest"]


def test_only_clean_elements_count():
    assert landed(element(jump("3Lz"), jump("2T", rotation_call="<"))) == [("3Lz", False)]
    assert landed(element(jump("3Lz", fell=True))) == landed(element(jump("3Lz", popped=True))) == []
    assert landed(element(jump("2A"), jump("2T"))) == [("2A", False), ("2T", True)]
    assert landed(element(executed="CCoSp3", outcome=Outcome.SHAKY)) == []


def test_landing_it_makes_it_more_secure():
    def after(results):
        gains = []
        for seed in range(100):
            s = load_skater()
            s.consistency["3Lo"], s.combo["2T"], s.consistency["2T"] = 60, 50, 90
            s.potential["jumping"] = 90
            learn_elements(s, results, CATALOG, ALWAYS, random.Random(seed))
            assert training(s, CATALOG["3Lo"]) <= ceiling(s, CATALOG["3Lo"], RULES)
            gains.append((training(s, CATALOG["3Lo"]) - 60, combo_training(s, CATALOG["2T"]) - 50))
        return [mean(g) for g in zip(*gains)]

    once = SimpleNamespace(elements=[element(jump("3Lo"), jump("2T"))])
    solo, combo = after({"short": once})
    assert 0 < solo < 8 and combo > 0
    assert after({"short": once, "free": once}) == [solo, combo]  # once per competition
    assert after({"short": SimpleNamespace(elements=[element(jump("3Lo", fell=True))])}) == [0, 0]


def test_it_only_clicks_now_and_then():
    results = {"short": SimpleNamespace(elements=[element(jump("3Lo"))])}
    happened = 0
    for seed in range(400):
        s = load_skater()
        s.consistency["3Lo"], s.potential["jumping"] = 30, 95
        happened += bool(learn_elements(s, results, CATALOG, RULES, random.Random(seed)))
    assert 0.25 < happened / 400 <= 0.42


@pytest.mark.parametrize("errors, grows", [(0, True), (9, False)])
def test_a_career_competition_teaches_her(errors, grows):
    game, _ = career_game()
    game.plan_set("club_cup", True)
    game.career.week = next(c["week"] for c in game.calendar["competitions"] if c["event"] == "club_cup")
    game.rules = ALWAYS
    s = game.skater
    before = (dict(s.consistency), dict(s.combo))
    done, _ = play(game, game.start_competition(), errors_for=lambda req: errors)
    assert any("It clicked in competition" in line for line in done["earned"]) is grows
    assert ((s.consistency, s.combo) != before) is grows
