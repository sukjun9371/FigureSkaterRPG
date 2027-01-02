"""The harder game (athlete spec D40-D46): jump patterns, nerves, jumps in
combination, slower triples, jump quality, weaknesses, season programs."""

import json
import random
from dataclasses import replace

import pytest

from skater_fixtures import load_skater
from skaterrpg import choreography, season_programs
from skaterrpg.capability import can_train_combo, combo_status, combo_training, skill
from skaterrpg.career import Career, migrate_save
from skaterrpg.competition_categories import program_problems, season_id
from skaterrpg.data_loader import load_catalog, load_events, load_rules
from skaterrpg.engine import ComboPlan, decide_goe
from skaterrpg.minigame import jump_pace
from skaterrpg.models import Outcome, Program
from skaterrpg.pad import hide, make_steps, surprises
from skaterrpg.pressure import mentality_needed, mood, nerves, overwhelmed, shortfall
from skaterrpg.training import element_gain, train_attribute, train_combo, train_element
from skaterrpg.webapi import WebGame

CATALOG, RULES = load_catalog(), load_rules()
JUMPS = [e for e in CATALOG.values() if e.is_jump]


def task(code, skater=None):
    return ComboPlan(1, code, [CATALOG[code]], skater or load_skater(), Program("free", []), 0, 12, RULES, CATALOG).planned[0]


# ---------------------------------------------------------------- the pad


def presses(code):
    return sum(2 if h == "B" else 1 for h in RULES.jump_patterns[code])


def test_every_jump_has_a_pattern_as_long_as_its_keys():
    assert set(RULES.jump_patterns) == {e.code for e in JUMPS}
    assert all(len(RULES.jump_patterns[e.code]) == e.keys for e in JUMPS)
    assert RULES.jump_patterns["3T"].startswith("LRRLL")  # blue red red blue blue


def test_a_jump_worth_more_is_harder_to_press():
    for a in JUMPS:
        for b in JUMPS:
            if a.base_value < b.base_value:
                assert presses(a.code) <= presses(b.code), (a.code, b.code)
                assert jump_pace(a.base_value, False, RULES) > jump_pace(b.base_value, False, RULES)
    assert presses("3F") < presses("3Lz")
    assert all("B" in RULES.jump_patterns[e.code] for e in JUMPS if e.rank >= 3)


def test_steps_follow_the_pattern_and_never_repeat_a_button():
    for code in ("2T", "3T", "3Lz", "4S", "StSq4", "CCoSp4"):
        for seed in range(30):
            t = task(code)
            steps = make_steps(t, RULES, random.Random(seed))
            assert len(steps) == t.n_keys
            if t.hands:
                assert ["B" if len(s) == 2 else s[0][0] for s in steps] == list(t.hands)
            assert all(not set(a) & set(b) for a, b in zip(steps, steps[1:]))


def test_nervous_skaters_get_more_surprises_that_keep_the_pattern():
    counts = {}
    for short in (20, 0, -20):  # points of mentality below what the event asks for
        t, rng, n = replace(task("3Lz"), nerves=nerves(50, short, RULES)), random.Random(1), 0
        for _ in range(1500):
            steps = make_steps(t, RULES, rng)
            changes = surprises(steps, t, RULES, rng)
            n += len(changes)
            for c in changes:
                old = steps[c["step"]]
                assert c["btns"] != old and [b[0] for b in c["btns"]] == [b[0] for b in old]
                assert 1 <= c["after"] == c["step"] - 1
        counts[short] = n
    assert counts[20] > 1.4 * counts[0] > 1.4 * counts[-20]


def test_nerves_follow_mentality_against_the_event_and_composure_a_little():
    assert nerves(50, 0, RULES) == 1 and mood(50, 0, RULES) == ""
    assert mood(50, 10, RULES) == "nervous" and mood(50, -10, RULES) == "calm"
    for composure in (25, 80):  # never enough by itself
        assert mood(composure, 0, RULES) == ""
    assert nerves(80, 10, RULES) < nerves(50, 10, RULES) < nerves(25, 10, RULES)
    assert nerves(90, -60, RULES) == RULES.nerves["least"]


# ---------------------------------------------------------------- jumps in combination


def test_a_combination_jump_opens_at_80_percent_and_never_passes_the_solo_jump():
    s = load_skater()
    s.combo, s.consistency["2T"] = {}, 79
    assert combo_status(s, CATALOG["2T"], RULES) == "locked" and not can_train_combo(s, CATALOG["2T"], RULES)[0]
    with pytest.raises(ValueError):
        train_combo(s, CATALOG["2T"], CATALOG, RULES, random.Random(1))
    s.consistency["2T"] = 84
    rng = random.Random(1)
    while can_train_combo(s, CATALOG["2T"], RULES)[0]:
        train_combo(s, CATALOG["2T"], CATALOG, RULES, rng)
    assert combo_training(s, CATALOG["2T"]) == 84 == skill(s, CATALOG["2T"], True)
    assert s.combo["1T"] == 84  # whoever does +2T does +1T
    assert s.consistency["2T"] == 84  # the solo jump is trained by itself


@pytest.mark.parametrize("trained", [60, 80, 90, 100])
def test_a_combination_jump_is_harder_than_alone_even_after_a_clean_landing(trained):
    s = load_skater()
    s.strengths, s.consistency["3T"], s.combo["3T"] = [], trained, trained
    plan = ComboPlan(1, "3Lz+3T", [CATALOG["3Lz"], CATALOG["3T"]], s, Program("free", []), 0, 12, RULES, CATALOG)
    alone, behind = task("3T", s), plan.preview(1, Outcome.CLEAN)
    assert behind.consistency < alone.consistency and behind.time_limit < alone.time_limit
    s.combo["3T"] = 0
    assert plan.preview(1, Outcome.CLEAN).consistency < 25


# ---------------------------------------------------------------- training


def test_triples_slow_down_at_80_percent():
    def average(code, at):
        s = load_skater()
        s.potential["jumping"], s.consistency[code] = 95, at
        return sum(element_gain(s, CATALOG[code], RULES, random.Random(i)) for i in range(300)) / 300

    assert average("3T", 80) < 0.8 * average("3T", 79)
    assert average("2T", 80) > 0.9 * average("2T", 79)


def test_jump_quality_raises_goe_on_jumps_only():
    def average(quality, jump):
        s, rng = load_skater(), random.Random(3)
        s.stats["jump_quality"] = quality
        return sum(decide_goe(Outcome.CLEAN, 60, 0.6, 70, s, RULES, rng, jump) for _ in range(800)) / 800

    assert average(40, True) == pytest.approx(average(0, True), abs=0.15)
    assert average(40, True) + 0.4 < average(60, True) < average(90, True)
    assert average(90, False) == pytest.approx(average(0, False), abs=0.15)


def test_a_weakness_is_rarely_overcome():
    gone = 0
    for seed in range(1500):
        s = load_skater()
        s.weaknesses, s.strengths, s.consistency["3S"] = ["S"], [], 40
        report = train_element(s, CATALOG["3S"], CATALOG, RULES, random.Random(seed))
        assert ("overcome" in report) == (s.weaknesses == [])
        gone += not s.weaknesses
    assert 5 < gone < 50


def test_domestic_events_are_easier_than_international_ones():
    events = load_events()
    domestic = [e.strength for e in events if e.tier < 3]
    abroad = {e.entry: e.strength for e in events if e.tier == 3}
    assert max(domestic) < abroad["junior_open"] < abroad["challenger"] < abroad["gp"]
    assert max(domestic) + 8 <= abroad["jgp"]


# ---------------------------------------------------------------- saves


def test_a_version_9_save_keeps_what_she_could_do():
    career = Career(load_skater(), week=9, plan_ready=True)
    career.club.candidates = [{"skater": career.to_dict()["skater"], "fee": 100}]
    data = json.loads(json.dumps(career.to_dict()))
    data["version"] = 9
    del data["programs_ready"]
    for skater in (data["skater"], data["club"]["candidates"][0]["skater"]):
        del skater["combo"], skater["stats"], skater["potential"]
        skater["stats"], skater["potential"] = {"jumping": 70}, {"jumping": 80}
    new = Career.from_dict(migrate_save(data))
    s = new.skater
    assert new.programs_ready and s.stat("jump_quality") == RULES.jump_quality["from"] and s.potential_of("jump_quality") == 80
    for p in s.programs.values():
        for entry in p.elements:
            assert all(s.combo[c] == s.consistency[c] for c in entry.split("+")[1:])
    assert new.club.candidates[0]["skater"]["combo"] == s.combo


# ---------------------------------------------------------------- programs at the start of a season


def new_season_game(age=16, seed=2):
    game = WebGame(seed)
    game.roll_recruit(age)
    game.take_recruit("career")
    return game


def test_keeping_a_program_changes_nothing():
    game = new_season_game()
    assert not game.week()["programs_ready"]
    game.confirm_programs()
    game.career.plan_ready = True
    game.career.week = game.calendar["season_weeks"]
    game.rest()
    game.rest()
    assert not game.career.programs_ready and game.career.season == 2
    before = game.career.skater.programs["free"]
    game.set_category(game.career.levels[1])
    assert game.career.skater.programs["free"] is before
    assert not program_problems(game.career.skater.programs["short"], CATALOG, RULES, game.career.category,
                                season_id(game.career.season_start_year))


def trained(fresh, name="artistry"):
    skater, rng = load_skater(), random.Random(1)
    skater.stats[name], skater.potential[name] = 40, 95
    for _ in range(20):
        train_attribute(skater, name, RULES, rng, fresh=fresh)
    return skater.stats[name] - 40


def test_repeated_programs_hold_back_what_makes_up_the_components():
    game = new_season_game()
    c, rng = game.career, random.Random(0)
    assert c.program_freshness() == 1 and not any(a["held_back"] for a in game.attributes())
    c.week = game.calendar["season_weeks"]
    c.finish_week(game.calendar, RULES, rng)
    game.set_category(c.levels[1])
    share = c.program_freshness()
    assert share < 0.2 and {a["id"] for a in game.attributes() if a["held_back"]} == {"artistry", "musicality", "skating_skills"}
    assert all(p["repeated"] == 1 for p in game.season_programs()["programs"])
    for name in RULES.training["program_attributes"]:
        assert trained(share, name) <= trained(1, name) / 4
    assert trained(share, "stamina") == trained(1, "stamina")
    game.draft_program("free", "suggested")
    assert game.draft.seasons == 1  # other elements alone don't make it new
    game.adopt_program("basic")
    assert game.skater.programs["free"].seasons == 0 and share < c.program_freshness() < 1


def test_a_repeated_program_hardly_improves():
    gains = []
    for seasons in (0, 1):
        program, rng = Program("free", [], choreo_quality=60, choreo_limit=72, seasons=seasons), random.Random(2)
        gains.append(sum(choreography.develop(program, rng) for _ in range(20)))
    assert gains[1] <= gains[0] / 3


def test_a_new_program_is_designed_first_and_paid_last():
    game = new_season_game()
    old, funds = game.skater.programs["free"], game.career.club.funds
    elements, familiarity = list(old.elements), old.familiarity
    assert json.loads(json.dumps(game.season_programs()))["programs"]
    assert game.draft_program("free")["draft"]
    game.program_edit("free", "set", 0, "2T")
    assert game.program("free")["elements"][0]["code"] == "2T"
    assert old.elements == elements and old.familiarity == familiarity and game.career.club.funds == funds
    view = game.adopt_program("professional")
    new = game.skater.programs["free"]
    assert view["ok"] and new.elements[0] == "2T" and new.familiarity == 20 and game.career.club.funds == funds - 1000
    assert 58 <= new.choreo_quality <= 78 and game.draft is None
    assert game.confirm_programs()["programs_ready"]


def test_dropping_a_design_or_not_paying_keeps_the_old_program():
    game = new_season_game()
    old = game.skater.programs["free"]
    game.draft_program("free", "suggested")
    game.career.club.funds = 100
    assert not game.adopt_program("basic")["ok"]
    assert game.skater.programs["free"] is old and game.career.club.funds == 100
    game.season_programs()
    assert not game.program("free")["draft"]


def test_moving_up_fits_the_programs_to_the_new_category():
    game = new_season_game(age=13)
    c = game.career
    c.levels, c.season, c.season_start_year = {1: "novice"}, 2, c.season_start_year + 1
    c.skater.programs["free"].choreo_quality = 77
    c.choose_category("junior")
    news = season_programs.open_programs(c, CATALOG, RULES)
    assert len(news) == 3 and "solo F, flying spin FSSp" in news[-1] and c.skater.programs["free"].choreo_quality == 77
    for p in c.skater.programs.values():
        assert not program_problems(p, CATALOG, RULES, "junior", season_id(c.season_start_year))


# ---------------------------------------------------------------- the page


def test_the_page_gets_buttons_and_combination_training():
    game = new_season_game(age=17)
    rows = json.loads(json.dumps(game.elements("combo")))
    assert len(rows) == len(JUMPS) and {r["status"] for r in rows} & {"locked"}
    row = next(r for r in rows if r["trainable"])
    game.career.programs_ready = game.career.plan_ready = True
    assert row["code"] in game.train(row["code"])["sessions"]["reports"][0]
    assert "error" in game.train(next(r["code"] for r in rows if r["status"] == "locked"))
    assert len(game.capabilities()["combos"]) == 6
    game.career.plan["club_cup"], game.career.week = "registered", 10
    game.career.sessions = []
    view = json.loads(json.dumps(game.start_competition()))
    for t in view["planned"]:
        assert len(t["steps"]) == t["n_keys"] and all(c["step"] < t["n_keys"] for c in t["changes"])
    assert replace(task("3T"), nerves=2).nerves == 2


# ---------------------------------------------------------------- hidden buttons (D52)


def test_hidden_buttons_can_be_seen_or_guessed_first():
    kinds = {None: 0, "memorize": 0, "guess": 0}
    t, rng = task("3Lz"), random.Random(2)
    for _ in range(3000):
        steps = make_steps(t, RULES, rng)
        h = hide(steps, t, RULES, rng, guess=True)
        kinds[h and h["kind"]] += 1
        if h:
            assert 0 < h["steps"][0] and h["steps"][-1] < len(steps)
            assert h["steps"] == list(range(h["steps"][0], h["steps"][0] + len(h["steps"])))
        if h and h["kind"] == "guess":
            assert len(h["steps"]) == 1 and len(steps[h["steps"][0]]) == 1
        elif h:
            assert 2 <= len(h["steps"]) <= max(RULES.hidden["lengths"])
    assert 0.1 < 1 - kinds[None] / 3000 < 0.3 and kinds["memorize"] > kinds["guess"] > 0


def test_a_guess_only_comes_when_mentality_is_more_than_a_tenth_too_low():
    s, olympics = load_skater(), next(e for e in load_events() if e.id == "olympics")
    for mentality, expected in ((85, False), (80, False), (72, False), (71, True)):
        s.stats["mentality"] = mentality
        assert overwhelmed(s, olympics, "senior", RULES) is expected
    t, rng = task("3Lz"), random.Random(2)
    found = [hide(make_steps(t, RULES, rng), t, RULES, rng) for _ in range(1500)]
    assert {h["kind"] for h in found if h} == {"memorize"}


def test_short_elements_hide_nothing_and_nervous_skaters_more():
    rng = random.Random(3)
    easy = task("1T")
    assert all(hide(make_steps(easy, RULES, rng), easy, RULES, rng) is None for _ in range(300))

    def share(nerves):
        t = replace(task("3Lz"), nerves=nerves)
        return sum(hide(make_steps(t, RULES, rng), t, RULES, rng) is not None for _ in range(1500))

    assert share(2) > 1.5 * share(1)


# ---------------------------------------------------------------- pressure (D53)


def test_bigger_events_ask_for_more_mentality():
    events = {e.id: e for e in load_events()}
    order = ["club_cup", "regional", "nationals", "grand_prix", "worlds", "olympics"]
    needed = [mentality_needed(events[e], "senior", RULES) for e in order]
    assert needed == sorted(set(needed)) and all(e.mentality for e in events.values())
    assert mentality_needed(events["nationals"], "novice", RULES) < mentality_needed(events["nationals"], "junior", RULES) < needed[2]


def test_short_of_mentality_means_less_consistency_and_more_nerves():
    s, worlds = load_skater(), next(e for e in load_events() if e.id == "worlds")
    s.stats["mentality"] = 80
    assert shortfall(s, worlds, "senior", RULES) < 0  # to spare: no more consistent, only calmer
    even, spare = (ComboPlan(1, "3Lz", [CATALOG["3Lz"]], s, Program("free", []), 0, 12, RULES, CATALOG, pressure=p).planned[0] for p in (0, -5))
    assert even.consistency == spare.consistency and spare.nerves < even.nerves
    s.stats["mentality"] = 45
    short = shortfall(s, worlds, "senior", RULES)
    calm, tense = (ComboPlan(1, "3Lz", [CATALOG["3Lz"]], s, Program("free", []), 0, 12, RULES, CATALOG, pressure=p).planned[0] for p in (0, short))
    assert short == 30 and tense.consistency < calm.consistency - 5 and tense.nerves > 1.4 * calm.nerves


# ---------------------------------------------------------------- the same buttons for a program (D57)


def buttons(skater, program, position):
    entry = program.elements[position]
    plan = ComboPlan(position + 1, entry, [CATALOG[c] for c in entry.split("+")], skater, program, position, len(program.elements), RULES, CATALOG)
    return [make_steps(t, RULES, random.Random()) for t in plan.planned]


def test_buttons_stay_until_the_program_changes():
    s = load_skater()
    p = Program("free", ["3Lz+3T", "3Lz", "CCoSp3", "3F", "2A", "2A", "StSq3"])
    first = [buttons(s, p, i) for i in range(7)]
    assert first == [buttons(s, p, i) for i in range(7)]  # the next competition
    assert first[4] != first[5]  # the same jump twice
    p.elements = ["3F", "3Lz+3T", "3Lo", "CCoSp4", "2A", "2A", "StSq3"]  # moved, one jump changed, a better spin
    now = [buttons(s, p, i) for i in range(7)]
    assert (now[0], now[1], now[4:]) == (first[3], first[0], first[4:])
    assert now[3][0][:len(first[2][0])] == first[2][0]
    p.buttons += 1
    new = [buttons(s, p, i) for i in range(7)]
    assert all(a != b for a, b in zip(now, new))


def test_new_choreography_brings_new_buttons_and_a_refresh_does_not():
    career = Career(load_skater())
    career.club.funds = 10**6
    p = career.skater.programs["free"]
    before = buttons(career.skater, p, 0)
    choreography.refresh(career.club, p, 1, 1)
    assert buttons(career.skater, p, 0) == before
    new = season_programs.draft(career, "free", CATALOG, RULES)
    season_programs.adopt(career, new, "cheap" if "cheap" in choreography._rules()["tiers"] else next(iter(choreography._rules()["tiers"])), True, random.Random(1))
    assert career.skater.programs["free"].elements == p.elements and buttons(career.skater, career.skater.programs["free"], 0) != before


def test_earlier_saves_get_fixed_buttons():
    data = Career(load_skater()).to_dict()
    data["version"] = 13
    for p in data["skater"]["programs"].values():
        del p["buttons"]
    assert all(p["buttons"] == 0 for p in migrate_save(data)["skater"]["programs"].values())
