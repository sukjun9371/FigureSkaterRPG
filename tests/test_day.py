"""Small swings per competition (athlete spec D56)."""

import random
from statistics import mean

from skater_fixtures import load_skater
from skaterrpg.competition import Competition
from skaterrpg.data_loader import load_catalog, load_events, load_names, load_rules
from skaterrpg.day import Day, feeling, roll_day, roll_panel
from skaterrpg.engine import decide_goe, perform_program
from skaterrpg.minigame import AutoExecutor
from skaterrpg.models import Outcome

RULES, CATALOG = load_rules(), load_catalog()


def test_swings_are_small_and_average_out():
    rng, d = random.Random(1), RULES.day
    days = [roll_day(roll_panel(RULES, rng), RULES, rng) for _ in range(4000)]
    assert abs(mean(x.form for x in days)) < 0.3 and abs(mean(x.goe for x in days)) < 0.05
    assert all(abs(x.form) <= 2 * d["form"] and abs(x.goe) <= d["panel"] for x in days)
    marks = [m for x in days for m in x.marks.values()]
    assert abs(mean(marks)) < 0.03 and max(map(abs, marks)) <= 3 * d["marks"]
    assert {feeling(x, RULES) for x in days} == {"sharp", "off", ""}


def test_a_generous_panel_gives_more_goe():
    def average(lean):
        rng = random.Random(2)
        return mean(decide_goe(Outcome.CLEAN, 65, 0.5, 75, load_skater(), RULES, rng, lean=lean) for _ in range(600))

    assert average(0.5) > average(0) > average(-0.5)


def test_training_still_sets_the_trend():
    def average(better):
        totals = []
        for seed in range(60):
            rng, s = random.Random(seed), load_skater()
            s.consistency = {k: min(99, v + better) for k, v in s.consistency.items()}
            s.stats = {k: min(97, v + better) for k, v in s.stats.items()}
            totals.append(perform_program(s, s.programs["free"], CATALOG, RULES, AutoExecutor(rng), rng,
                                          day=roll_day(roll_panel(RULES, rng), RULES, rng)).total)
        return mean(totals)

    assert average(0) < average(5) < average(10)


def test_everyone_at_an_event_has_the_same_panel():
    rng = random.Random(3)
    event = next(e for e in load_events() if e.id == "nationals")
    comp = Competition(event, load_skater(), CATALOG, RULES, AutoExecutor(rng), load_names(), rng)
    assert {d.goe for d in comp.days.values()} == {comp.panel} and comp.days["short"].form != comp.days["free"].form
    assert Day() == Day(0, 0, {})  # without one, an ordinary day
