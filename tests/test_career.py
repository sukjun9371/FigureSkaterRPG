"""Tests for capabilities, training weeks, the career calendar and saving."""

import random

import pytest

from skaterrpg.capability import LEARNED, LOCKED, MASTERED, NEW, can_practise, can_train, ceiling, prerequisite, status
from skaterrpg.career import SAVE_VERSION, Career, load_career, migrate_save, new_career, save_career
from skaterrpg.data_loader import load_calendar, load_catalog, load_rules, skater_to_dict
from skaterrpg.schedule import standard_calendar
from skater_fixtures import load_skater, load_skaters
from skaterrpg.minigame import hold_chance, landing_check
from skaterrpg.models import ATTRIBUTES, ElementType, Outcome, Program
from skaterrpg.programs import program_warnings, validate_program
from skaterrpg.training import attribute_gain, can_train_attribute, element_gain, rest, train_element, train_attribute, use_energy

CATALOG = load_catalog()
RULES = load_rules()


def blank_skater(**changes):
    skater = load_skater()
    skater.consistency = {}
    skater.strengths, skater.weaknesses = [], []
    skater.energy, skater.condition = 100, "Normal"
    for name, value in changes.items():
        setattr(skater, name, value)
    return skater


# ---------------------------------------------------------------- capabilities


def test_every_starting_skater_has_legal_programs():
    for skater in load_skaters():
        for program in skater.programs.values():
            assert validate_program(program, CATALOG, RULES) == [], skater.name


def test_lower_rungs_are_filled_in():
    mira = load_skater()
    assert mira.consistency["2Lz"] >= mira.consistency["3Lz"]
    assert mira.consistency["FCSp3"] == mira.consistency["FCSp4"]


def test_ladders_and_prerequisites():
    assert prerequisite(CATALOG["3T"], CATALOG).code == "2T"
    assert prerequisite(CATALOG["2A"], CATALOG).code == "1A"
    assert prerequisite(CATALOG["LSp1"], CATALOG).code == "LSpB"
    assert prerequisite(CATALOG["1T"], CATALOG) is None
    assert prerequisite(CATALOG["StSqB"], CATALOG) is None


def test_status_and_locking():
    skater = blank_skater(consistency={"2T": 90, "3T": 40})
    assert status(skater, CATALOG["2T"], CATALOG, RULES) == MASTERED
    assert status(skater, CATALOG["4T"], CATALOG, RULES) == LOCKED  # 3T not learned yet
    assert status(skater, CATALOG["3S"], CATALOG, RULES) == LOCKED  # 2S never trained
    assert status(skater, CATALOG["1S"], CATALOG, RULES) == NEW
    skater.consistency["3T"] = 55
    assert status(skater, CATALOG["3T"], CATALOG, RULES) == LEARNED
    ok, why = can_train(skater, CATALOG["3S"], CATALOG, RULES)
    assert not ok and "2S" in why


def test_talent_sets_the_ceiling():
    jumper = blank_skater(potential={**load_skater().potential, "jumping": 90})
    weak = blank_skater(potential={**load_skater().potential, "jumping": 60})
    assert ceiling(jumper, CATALOG["3A"], RULES) > ceiling(weak, CATALOG["3A"], RULES)
    assert ceiling(jumper, CATALOG["2T"], RULES) == 100
    weak.weaknesses = ["A"]
    assert ceiling(weak, CATALOG["3Lz"], RULES) < 100 and ceiling(weak, CATALOG["3A"], RULES) == 0


def test_only_rare_talents_can_learn_the_3a_and_quads():
    def jumper(potential, strengths=(), weaknesses=(), **trained):
        return blank_skater(potential={**load_skater().potential, "jumping": potential}, strengths=list(strengths),
                            weaknesses=list(weaknesses), consistency={"2A": 100, "3T": 100, **trained})

    def can(skater, code):
        return can_train(skater, CATALOG[code], CATALOG, RULES)[0]

    assert not can(jumper(80), "3A") and can(jumper(90), "3A") and can(jumper(74, ["A"]), "3A")
    assert not can(jumper(65, ["A"]), "3A") and not can(jumper(90, (), ["A"]), "3A")
    assert not can(jumper(90), "4T") and can(jumper(94), "4T") and can(jumper(82, ["T"]), "4T") and not can(jumper(82, ["A"]), "4T")
    assert status(jumper(80), CATALOG["3A"], CATALOG, RULES) == LOCKED
    assert "rare talent" in can_train(jumper(80), CATALOG["3A"], CATALOG, RULES)[1]
    older = jumper(80, **{"3A": 60})  # trained before this rule: she keeps it, but it no longer grows
    assert status(older, CATALOG["3A"], CATALOG, RULES) == LEARNED and ceiling(older, CATALOG["3A"], RULES) == 60 and not can(older, "3A")


# ---------------------------------------------------------------- landing beyond capability


def test_untrained_elements_rarely_hold_even_when_typed_right():
    learned = RULES.capability["learned"]
    assert hold_chance(5, RULES.luck_scale, learned, RULES.landing_floor) < 0.15
    assert hold_chance(80, RULES.luck_scale, learned, RULES.landing_floor) == pytest.approx(0.93)
    assert hold_chance(99, RULES.luck_scale, learned, RULES.landing_floor) < 1  # not fully trained: below 100%
    # no jump at the learned line
    just_below = hold_chance(49.999, RULES.luck_scale, learned, RULES.landing_floor)
    assert just_below == pytest.approx(hold_chance(50, RULES.luck_scale, learned, RULES.landing_floor), abs=1e-3)


def test_beyond_capability_slips_two_steps():
    rng = random.Random(0)
    outcome, note = landing_check(Outcome.CLEAN, 0, ElementType.JUMP, 1.0, rng, learned_at=50, floor=0.0)
    assert outcome is Outcome.UNDER_ROTATED and note


def test_program_warnings_flag_unlearned_elements():
    mira = load_skater()
    program = Program("short", ["3A", "3Lz+3T", "LSp4"])
    warnings = program_warnings(program, mira, CATALOG, RULES)
    assert len(warnings) == 1 and warnings[0].startswith("3A")


# ---------------------------------------------------------------- training


def test_training_raises_an_element_and_uses_energy():
    skater = blank_skater(consistency={"2A": 80})
    line = train_element(skater, CATALOG["2A"], CATALOG, RULES, random.Random(0))
    assert skater.consistency["2A"] > 80
    assert skater.consistency["1A"] == skater.consistency["2A"]  # ladder kept in order
    assert skater.energy < 100
    assert "2A training" in line


def test_training_slows_near_the_ceiling():
    low = element_gain(blank_skater(consistency={"2T": 10}), CATALOG["2T"], RULES, random.Random(1))
    high = element_gain(blank_skater(consistency={"2T": 90}), CATALOG["2T"], RULES, random.Random(1))
    assert low > high >= 1


def test_more_talent_learns_faster():
    def gain(jumping):
        potential = {**load_skater().potential, "jumping": jumping}
        return element_gain(blank_skater(potential=potential, consistency={"2A": 60, "3T": 20}), CATALOG["3T"], RULES, random.Random(2))

    assert gain(90) > gain(55)


def test_training_never_passes_the_ceiling():
    skater = blank_skater(consistency={"2A": 90}, strengths=["A"], potential={**load_skater().potential, "jumping": 75})
    top = ceiling(skater, CATALOG["3A"], RULES)
    rng = random.Random(3)
    for _ in range(200):
        skater.energy = 100
        if not can_train(skater, CATALOG["3A"], CATALOG, RULES)[0]:
            break
        train_element(skater, CATALOG["3A"], CATALOG, RULES, rng)
    assert skater.consistency["3A"] == top


def test_locked_elements_cannot_be_trained():
    with pytest.raises(ValueError):
        train_element(blank_skater(), CATALOG["3T"], CATALOG, RULES, random.Random(0))


def test_energy_costs_do_not_depend_on_stamina():  # D4: stamina only matters in programs
    fit = blank_skater(stats={**load_skater().stats, "stamina": 95})
    unfit = blank_skater(stats={**load_skater().stats, "stamina": 40})
    for skater in (fit, unfit):
        train_element(skater, CATALOG["1T"], CATALOG, RULES, random.Random(0))
    assert fit.energy == unfit.energy == 100 - RULES.training["energy"]["jump"]


def test_rest_restores_energy_within_limits():
    skater = blank_skater(energy=50)
    rest(skater, RULES, random.Random(0))
    assert 50 < skater.energy <= 100
    use_energy(skater, -500)
    assert skater.energy == 100
    use_energy(skater, 500)
    assert skater.energy == 0


def test_energy_does_not_change_training_gains_for_now():  # D7
    def gain(energy):
        skater = blank_skater(energy=energy, consistency={"2A": 60, "3T": 20})
        return element_gain(skater, CATALOG["3T"], RULES, random.Random(2))

    assert gain(100) == gain(10)


def test_more_rotations_learn_slower():
    def gain(code):
        talented = {**load_skater().potential, "jumping": 95}
        return element_gain(blank_skater(consistency={code: 20}, potential=talented), CATALOG[code], RULES, random.Random(5))

    assert gain("1Lo") > gain("2Lo") > gain("3Lo")
    assert gain("1Lo") > gain("1A") > gain("2Lo")  # Axels sit between rotations: 1A is 1.5
    assert gain("2Lo") > gain("2A") > gain("3Lo")
    assert gain("3Lo") > gain("3A") > gain("4T")


def test_higher_spin_and_step_levels_learn_slower():
    def gain(code):
        return element_gain(blank_skater(consistency={code: 20}), CATALOG[code], RULES, random.Random(5))

    assert gain("LSpB") > gain("LSp2") > gain("LSp4")
    assert gain("StSq1") > gain("StSq4")


# ---------------------------------------------------------------- attributes and potential


def test_fitness_grows_stamina_to_her_limit_then_raises_the_limit():
    skater = blank_skater(potential={"stamina": 90})
    skater.stats["stamina"] = 40
    gains, rng = [], random.Random(0)
    while can_train_attribute(skater, "stamina", RULES):
        skater.energy = 100
        before = skater.stat("stamina")
        train_attribute(skater, "stamina", RULES, rng)
        gains.append(skater.stat("stamina") - before)
    limit = 90 + RULES.training["limit_most"]
    assert skater.stat("stamina") == skater.potential_of("stamina") == min(99, limit)
    assert 30 < len(gains) < 80 and sum(gains[:15]) > 2 * sum(gains[-15:])  # quick at first, slow once she raises her limit
    with pytest.raises(ValueError):
        train_attribute(skater, "stamina", RULES, rng)


def test_more_room_under_potential_grows_faster():
    near = blank_skater(potential={"stamina": 64})
    far = blank_skater(potential={"stamina": 90})
    near.stats["stamina"] = far.stats["stamina"] = 62
    assert attribute_gain(far, "stamina", 3, RULES) > attribute_gain(near, "stamina", 3, RULES)


def test_potential_defaults_to_current_value():
    skater = blank_skater(potential={})
    assert skater.potential_of("jumping") == skater.stat("jumping")
    assert attribute_gain(skater, "jumping", 3, RULES) == 0


def test_starting_skaters_have_potential_for_every_attribute():
    for skater in load_skaters():
        assert set(skater.potential) == set(skater.stats)
        assert all(skater.potential[k] >= v for k, v in skater.stats.items()), skater.name


# ---------------------------------------------------------------- career


def test_calendar_and_competition_weeks():
    calendar = standard_calendar(load_calendar())
    career = Career(load_skater())
    assert career.is_off_season(calendar) and career.can_train(calendar)
    assert career.next_competition(calendar) is None  # nothing entered yet
    career.plan["regional"] = "registered"
    week, event = career.next_competition(calendar)
    assert week > calendar["off_season_until"]
    career.week = week
    assert career.competition_this_week(calendar) == event
    assert not career.can_train(calendar)


def test_season_rolls_over():
    calendar = load_calendar()
    career = new_career(load_skater(), RULES, random.Random(0))
    age = career.skater.age
    career.week = calendar["season_weeks"]
    news = career.finish_week(calendar, RULES, random.Random(0))
    assert (career.season, career.week, career.skater.age) == (2, 1, age + 1)
    assert news


def test_save_and_load_round_trip(tmp_path):
    career = new_career(load_skaters()[2], RULES, random.Random(0))
    career.week = 7
    career.skater.programs["short"].elements.append("3A")
    career.record("club_cup", 2, 8, 101.5)
    path = tmp_path / "career.json"
    save_career(career, path)
    loaded = load_career(path)
    assert loaded.week == 7 and loaded.history == career.history
    assert loaded.skater == career.skater
    assert load_career(tmp_path / "missing.json") is None


def test_auto_mode_is_harsh_on_unlearned_elements():
    from skaterrpg.minigame import AutoExecutor, ElementTask

    def falls(consistency):
        executor = AutoExecutor(random.Random(4), learned_at=50)
        task = ElementTask(1, "3A", ElementType.JUMP, "jump_hard", 5, 6.0, consistency)
        return sum(executor.attempt(task).outcome is Outcome.FALL for _ in range(1000))

    assert falls(5) > 600  # an untrained 3A mostly ends on the ice
    assert falls(80) < 100



# ---------------------------------------------------------------- save versions


def version1_save():
    """A save written before Energy and potential existed (no version field)."""
    skater = load_skaters()[0]
    data = {"season": 2, "week": 5, "history": [], "skater": skater_to_dict(skater)}
    del data["skater"]["energy"], data["skater"]["potential"]
    data["skater"]["fatigue"] = 30
    data["skater"]["stats"]["jumping"] = 80  # grew past the starting skater's potential
    return data


def test_old_saves_upgrade_without_losing_anything(tmp_path):
    import json

    path = tmp_path / "career.json"
    path.write_text(json.dumps(version1_save()))
    career = load_career(path)
    s = career.skater
    assert (career.season, career.week) == (2, 5)
    assert s.energy == 70  # 100 - fatigue
    assert s.stat("jumping") == 80  # current values untouched
    assert s.potential_of("jumping") == 80  # never below current
    assert s.potential_of("artistry") == load_skaters()[0].potential["artistry"]  # from her starting profile
    assert s.consistency == load_skaters()[0].consistency
    save_career(career, path)
    assert json.loads(path.read_text())["version"] == SAVE_VERSION


def test_unknown_old_skater_gets_potential_equal_to_current():
    data = version1_save()
    data["skater"]["name"] = "Someone New"
    s = Career.from_dict(data).skater
    later = ("musicality", "mentality", "jump_quality")  # added by save upgrades, with room to train
    assert {k: v for k, v in s.potential.items() if k not in later} == {k: v for k, v in s.stats.items() if k not in later}


def test_saves_from_a_newer_game_are_refused():
    data = Career(load_skater()).to_dict()
    data["version"] = SAVE_VERSION + 1
    with pytest.raises(ValueError):
        migrate_save(data)


def test_standard_programs_from_the_pacing_target_are_legal():  # D9
    short = Program("short", ["3Lz+3T", "3F", "2A", "LSp4", "FCSp4", "StSq3", "CCoSp4"])
    free = Program("free", ["3Lz+3T", "3F", "3Lo", "3Lz+2T+2Lo", "3S", "2A",
                            "FCSp4", "CCoSp4", "ChSp1", "StSq3", "ChSq1"])
    assert validate_program(short, CATALOG, RULES) == []
    assert validate_program(free, CATALOG, RULES) == []


# ---------------------------------------------------------------- layout rules for spins and combinations


def test_short_program_spins_must_be_flying_one_position_and_change_foot_combination():
    bad = Program("short", ["2A", "3Lz+3T", "3F", "FCCoSp4", "FCSp4", "CCoSp4", "StSq3"])
    assert any("spins must be" in p for p in validate_program(bad, CATALOG, RULES))
    two_flying = Program("short", ["2A", "3Lz+3T", "3F", "FSSp4", "FCSp4", "CCoSp4", "StSq3"])
    assert any("spins must be" in p for p in validate_program(two_flying, CATALOG, RULES))


def test_free_skate_spins_must_be_three_different_kinds():
    same_family = Program("free", ["3Lz+3T", "3F", "3Lo", "3Lz+2T+2Lo", "2A+3T", "3S", "2A",
                                   "CCoSp4", "CCoSp3", "FCSp4", "StSq3", "ChSq1"])
    assert any("spins must be" in p for p in validate_program(same_family, CATALOG, RULES))
    no_combination = Program("free", ["3Lz+3T", "3F", "3Lo", "3Lz+2T+2Lo", "2A+3T", "3S", "2A",
                                      "LSp4", "FCSp4", "SSp4", "StSq3", "ChSq1"])
    assert any("spins must be" in p for p in validate_program(no_combination, CATALOG, RULES))


def test_only_one_three_jump_combination_in_the_free_and_none_in_the_short():
    free = Program("free", ["2A+2T+2Lo", "3F+2T+2Lo", "3Lz", "3Lo", "3S", "2A", "3T",
                            "FCSp4", "CCoSp4", "FCCoSp4", "StSq3", "ChSq1"])
    assert any("three-jump" in p for p in validate_program(free, CATALOG, RULES))
    short = Program("short", ["2A", "3Lz+2T+2Lo", "3F", "LSp4", "FCSp4", "CCoSp4", "StSq3"])
    assert any("at most 2 jumps" in p for p in validate_program(short, CATALOG, RULES))


# ---------------------------------------------------------------- two sessions, eight attributes (D18)


def test_a_version_6_save_gets_the_new_attributes_without_losing_anything():
    data = Career(load_skater()).to_dict()
    skater = data["skater"]
    data["version"] = 6
    del data["sessions"], skater["consistency"]["ChSp1"]
    for values in (skater["stats"], skater["potential"]):
        values["skating"] = values.pop("skating_skills")
        del values["musicality"], values["mentality"]
    skater["potential"]["artistry"] = skater["stats"]["artistry"]
    before = {k: dict(skater[k]) for k in ("stats", "potential", "consistency")}
    new = Career.from_dict(data).skater
    assert set(new.stats) == set(new.potential) == set(ATTRIBUTES)
    assert new.stats["skating_skills"] == before["stats"]["skating"]
    assert new.stats["musicality"] == before["stats"]["artistry"] and new.potential["musicality"] > new.stats["musicality"]
    assert new.stats["mentality"] == RULES.mentality["neutral"] < new.potential["mentality"]
    assert all(new.consistency[c] == v for c, v in before["consistency"].items())
    assert new.consistency["ChSp1"] == new.consistency["ChSq1"]


def test_element_sessions_also_build_their_attribute():
    skater = blank_skater(potential={k: 95 for k in ATTRIBUTES})
    skater.stats = {k: 40 for k in ATTRIBUTES}
    rng = random.Random(1)
    for _ in range(12):
        skater.consistency["StSq4"] = 60
        train_element(skater, CATALOG["StSq4"], CATALOG, RULES, rng)
    assert skater.stats["footwork"] > 45
    assert all(v == 40 for k, v in skater.stats.items() if k != "footwork")


def test_attribute_sessions_grow_their_attribute_and_little_else():
    for name, session in RULES.training["attributes"].items():
        skater = blank_skater(potential={k: 95 for k in ATTRIBUTES}, composure=50)
        skater.stats = {k: 40 for k in ATTRIBUTES}
        rng = random.Random(1)
        for _ in range(10):
            train_attribute(skater, name, RULES, rng)
        grown = {k: v - 40 for k, v in skater.stats.items() if v != 40} | ({"composure": skater.composure - 50} if skater.composure != 50 else {})
        assert set(grown) <= {name, *session["also"]}
        assert grown[name] >= 15 and all(v < grown[name] for k, v in grown.items() if k != name)


@pytest.mark.parametrize("name", ["jumping", "spinning", "footwork"])
def test_overall_sessions_rarely_raise_the_limit(name):
    rng, most = random.Random(3), RULES.training["attributes"][name]["limit_most"]
    raised = 0
    for _ in range(100):
        skater = blank_skater(consistency={"1T": 50}, potential={k: 70 for k in ATTRIBUTES})
        skater.stats = {k: 70 for k in ATTRIBUTES}
        for _ in range(20):
            line = train_attribute(skater, name, RULES, rng)
            assert skater.stats[name] < skater.potential[name] or "her limit is now" in line or "only rarely" in line
        raised += skater.potential[name] - 70
        assert 70 <= skater.stats[name] <= skater.potential[name] <= 70 + most
        assert skater.consistency == {"1T": 50}
    assert 30 < raised < 95  # about 3 in 100 sessions
    skater.limit_raised[name] = most
    skater.stats[name] = skater.potential[name]
    assert not can_train_attribute(skater, name, RULES)


def test_an_element_at_her_limit_can_be_practised_while_its_attribute_grows():
    skater = blank_skater(consistency={"1T": 100})
    skater.stats["jumping"], skater.potential["jumping"] = 60, 80
    assert not can_train(skater, CATALOG["1T"], CATALOG, RULES)[0]
    ok, why = can_practise(skater, CATALOG["1T"], CATALOG, RULES)
    assert ok and "only builds jumping" in why
    skater.stats["jumping"] = 80
    assert not can_practise(skater, CATALOG["1T"], CATALOG, RULES)[0]
