"""End-to-end checks of the performance engine with a fixed executor."""

import random

from skaterrpg.data_loader import load_catalog, load_rules
from skater_fixtures import load_skater
from skaterrpg.engine import ComboPlan, level_down, perform_program
from skaterrpg.minigame import Attempt
from skaterrpg.models import Outcome, Program
from skaterrpg.programs import validate_program


class Always:
    """Executor that returns the same outcome every time."""

    def __init__(self, outcome):
        self.outcome = outcome

    def attempt(self, task):
        return Attempt(self.outcome, 0.6)


class Scripted:
    """Executor that plays back a list of outcomes and records the tasks."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.tasks = []

    def attempt(self, task):
        self.tasks.append(task)
        return Attempt(self.outcomes.pop(0), 0.6)


def skate_one(planned, executor):
    """Skate a one-element program and return its score sheet line."""
    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    program = Program("free", [planned])
    return perform_program(skater, program, catalog, rules, executor, random.Random(0)).elements[0]


def test_sample_programs_are_legal():
    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    for program in skater.programs.values():
        assert validate_program(program, catalog, rules) == []


def test_illegal_short_program_is_reported():
    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    program = skater.programs["short"]
    program.elements = ["3F", "3Lz", "3Lz+3T", "FCSp4", "LSp4", "StSq3"]
    problems = validate_program(program, catalog, rules)
    assert any("Axel" in p for p in problems)
    assert any("spin" in p for p in problems)


def test_all_falls_short_program():
    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    result = perform_program(skater, skater.programs["short"], catalog, rules, Always(Outcome.FALL), random.Random(0))
    assert result.falls == 7
    assert result.deductions == {"Falls (7)": 15.0}  # 1+1+2+2+3+3+3
    assert all(e.goe == -5 for e in result.elements)
    combo = result.elements[2]
    assert combo.executed == "3Lz"  # fall is recorded separately from the rotation call
    assert combo.execution[0]["fell"] is True
    assert combo.execution[0]["rotation_call"] is None
    assert combo.base_value == 5.90
    spin = result.elements[3]
    assert spin.executed == "FCSp3"  # a fall on a spin costs a level
    assert result.total == round(result.tes + result.pcs - 15.0, 2)


def test_clean_skate_scores_more_than_falls():
    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    clean = perform_program(skater, skater.programs["free"], catalog, rules, Always(Outcome.CLEAN), random.Random(0))
    falls = perform_program(skater, skater.programs["free"], catalog, rules, Always(Outcome.FALL), random.Random(0))
    assert clean.total > falls.total
    assert all(e.goe >= 0 for e in clean.elements)
    assert not clean.deductions


def test_level_down():
    catalog = load_catalog()
    assert level_down(catalog["CCoSp4"], catalog).code == "CCoSp3"
    assert level_down(catalog["StSq1"], catalog).code == "StSqB"
    assert level_down(catalog["StSqB"], catalog).code == "StSqB"
    assert level_down(catalog["3Lz"], catalog).code == "3Lz"


def test_combination_is_one_attempt_per_jump():
    executor = Scripted(Outcome.CLEAN, Outcome.CLEAN, Outcome.CLEAN)
    element = skate_one("3S+2T+2Lo", executor)
    assert [t.part for t in executor.tasks] == ["jump 1 of 3: 3S", "jump 2 of 3: 2T", "jump 3 of 3: 2Lo"]
    assert [t.n_keys for t in executor.tasks] == [6, 4, 4]
    assert element.executed == "3S+2T+2Lo"
    assert element.base_value == 7.30


def test_fall_on_first_jump_ends_the_combination():
    executor = Scripted(Outcome.FALL)
    element = skate_one("3Lz+3T", executor)
    assert len(executor.tasks) == 1  # the 3T is never attempted
    assert element.executed == "3Lz"
    assert element.info == "F"
    assert element.execution[0]["fell"] is True
    assert element.base_value == 5.90
    assert element.goe == -5


def test_fall_on_second_jump_keeps_the_first():
    element = skate_one("3Lz+3T", Scripted(Outcome.CLEAN, Outcome.FALL))
    assert element.executed == "3Lz+3T"
    assert element.execution[1]["fell"] is True
    assert round(element.base_value, 2) == 10.10


def test_each_jump_keeps_its_own_mark():
    element = skate_one("3Lz+3T", Scripted(Outcome.UNDER_ROTATED, Outcome.CLEAN))
    assert element.execution[0]["rotation_call"] in ("<", "<<")
    assert element.execution[1]["rotation_call"] is None
    assert element.outcome is Outcome.UNDER_ROTATED  # GOE follows the worst jump
    assert -4 <= element.goe <= -2


def test_second_jump_of_a_combination_is_harder_before_flow():

    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    parts = [catalog["3T"], catalog["3T"]]
    plan = ComboPlan(1, "3T+3T", parts, skater, Program("free", ["3T+3T"]), 0, 1, rules)
    first, second = plan.planned
    assert second.consistency < first.consistency  # combo_consistency_factor


def test_landing_changes_the_next_jump():  # clean helps, bad landings hurt
    rules = load_rules()

    def second_jump_after(outcome):
        executor = Scripted(outcome, Outcome.CLEAN)
        skate_one("3Lz+3T", executor)
        return executor.tasks[1]

    planned = second_jump_after(Outcome.CLEAN).consistency - rules.combo_flow["clean"]
    shaky, under = second_jump_after(Outcome.SHAKY), second_jump_after(Outcome.UNDER_ROTATED)
    clean = second_jump_after(Outcome.CLEAN)
    assert clean.consistency > shaky.consistency > under.consistency
    assert shaky.consistency == planned + rules.combo_flow["shaky"]
    assert clean.time_limit > shaky.time_limit > under.time_limit  # less time after a bad landing


def test_a_late_clean_jump_helps_the_next_one_less_or_hurts_it():
    catalog, rules = load_catalog(), load_rules()
    skater = load_skater()
    plan = ComboPlan(1, "3Lz+3T", [catalog["3Lz"], catalog["3T"]], skater, Program("free", ["3Lz+3T"]), 0, 1, rules, catalog)
    skater.stats["mentality"] = rules.mentality["neutral"]
    flows = [plan.flow_after(Outcome.CLEAN, ratio) for ratio in (0.3, 0.6, 0.8, 1.0)]
    assert flows[0] == flows[1] == rules.combo_flow["clean"] > flows[2] > flows[3] == rules.tight_landing["worst"]
    assert flows[3] > plan.flow_after(Outcome.SHAKY, 0.3) > plan.flow_after(Outcome.UNDER_ROTATED, 0.3)


def test_single_elements_have_no_part_label():
    executor = Scripted(Outcome.CLEAN)
    skate_one("CCoSp4", executor)
    assert executor.tasks[0].part == ""
    assert executor.tasks[0].n_keys == 6


# ---------------------------------------------------------------- GOE


def goe(outcome, speed, consistency, seed=0, traits=()):
    from skaterrpg.engine import decide_goe

    rules, skater = load_rules(), load_skater()
    skater.traits = list(traits)
    return decide_goe(outcome, 67, speed, consistency, skater, rules, random.Random(seed))


def average_goe(outcome, speed, consistency):
    return sum(goe(outcome, speed, consistency, seed) for seed in range(200)) / 200


def test_faster_typing_earns_more_goe():
    assert average_goe(Outcome.CLEAN, 0.2, 70) > average_goe(Outcome.CLEAN, 0.8, 70)
    assert goe(Outcome.SHAKY, 0.1, 70) > goe(Outcome.SHAKY, 0.9, 70)


def test_better_trained_and_better_condition_earns_more_goe():
    assert average_goe(Outcome.CLEAN, 0.5, 95) > average_goe(Outcome.CLEAN, 0.5, 50)


def test_goe_ranges_per_outcome():
    for speed in (0.05, 0.5, 0.95):
        for seed in range(30):
            assert 0 <= goe(Outcome.CLEAN, speed, 30, seed) <= 5
            assert -3 <= goe(Outcome.SHAKY, speed, 70, seed) <= -1
            assert -4 <= goe(Outcome.UNDER_ROTATED, speed, 70, seed) <= -2
    assert goe(Outcome.FALL, 0.1, 99) == -5


def test_engine_hands_combinations_to_attempt_combination():
    class ComboAware(Scripted):
        def attempt_combination(self, plan):
            self.combos = [t.code for t in plan.planned]
            return [Attempt(Outcome.CLEAN, 0.4) for j in range(len(plan.planned)) if plan.next_task(j, Outcome.CLEAN)]

    executor = ComboAware()
    element = skate_one("3S+2T+2Lo", executor)
    assert executor.combos == ["3S", "2T", "2Lo"]
    assert element.executed == "3S+2T+2Lo"


# ---------------------------------------------------------------- Plan B and tag-ons


class Deciding(Scripted):
    """Scripted outcomes plus scripted Plan B choices; records what was offered."""

    def __init__(self, outcomes, choices=()):
        super().__init__(*outcomes)
        self.choices, self.offered = list(choices), []

    def decide(self, options, plan, j, outcome):
        self.offered.append(list(options))
        return self.choices.pop(0)


def skate(elements, executor, segment="free"):
    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    return perform_program(skater, Program(segment, elements), catalog, rules, executor, random.Random(0)).elements


def test_plan_b_double_it():
    from skaterrpg.minigame import DOUBLE

    executor = Deciding([Outcome.SHAKY, Outcome.CLEAN], [DOUBLE])
    element = skate(["3Lz+3T"], executor)[0]
    assert executor.offered == [["go", "double", "skip"]]
    assert element.executed == "3Lzq+2T"
    assert element.base_value == 5.90 + 1.30
    assert executor.tasks[1].code == "2T"


def test_plan_b_skip_then_tag_on_later():
    from skaterrpg.minigame import ADD, SKIP

    executor = Deciding([Outcome.SHAKY, Outcome.CLEAN, Outcome.CLEAN], [SKIP, ADD])
    first, later = skate(["3Lz+3T", "3F"], executor)
    assert first.executed == "3Lzq"
    assert later.planned == "3F" and later.executed == "3F+3T"  # made up
    assert executor.offered[1][0] == "add"


def test_plan_b_jumps_are_less_consistent_than_the_same_jump_planned():
    from skaterrpg.minigame import ADD, DOUBLE

    catalog, rules, loss = load_catalog(), load_rules(), load_rules().plan_b["unplanned"]

    def plan(label, **extra):
        return ComboPlan(1, label, [catalog[c] for c in label.split("+")], load_skater(), Program("free", [label]), 0, 1, rules, catalog, **extra)

    doubled, as_planned = plan("3Lz+3T"), plan("3Lz+2T")
    doubled.apply(DOUBLE, 0)
    for previous in (Outcome.CLEAN, Outcome.SHAKY):
        assert as_planned.preview(1, previous).consistency - doubled.preview(1, previous).consistency == loss > 0
    tagged, as_planned = plan("3F", makeup=[catalog["3T"]]), plan("3F+3T")
    tagged.apply(ADD, 0)
    assert as_planned.preview(1, Outcome.CLEAN).consistency - tagged.preview(1, Outcome.CLEAN).consistency == loss
    assert plan("3Lz+3T").unplanned_loss(1) == 0  # going for it is still the plan


def test_no_choice_after_a_clean_landing_and_go_is_the_default():
    executor = Scripted(Outcome.SHAKY, Outcome.CLEAN)  # no decide(): default = go for it
    element = skate(["3Lz+3T"], executor)[0]
    assert element.executed == "3Lzq+3T"
    clean_first = Deciding([Outcome.CLEAN, Outcome.CLEAN])
    skate(["3Lz+3T"], clean_first)
    assert clean_first.offered == []


def test_tag_on_only_after_a_clean_solo_jump():
    from skaterrpg.minigame import SKIP

    executor = Deciding([Outcome.SHAKY, Outcome.SHAKY], [SKIP])
    first, later = skate(["3Lz+3T", "3F"], executor)
    assert later.executed == "3Fq" and len(executor.offered) == 1


def test_a_fall_also_leaves_the_jump_owed():
    from skaterrpg.minigame import ADD

    executor = Deciding([Outcome.FALL, Outcome.CLEAN, Outcome.CLEAN], [ADD])
    first, later = skate(["3Lz+3T", "3F"], executor)
    assert first.executed == "3Lz" and first.execution[0]["fell"] is True
    assert later.executed == "3F+3T"


def test_tag_on_options_are_not_filtered_by_program_legality():
    from skaterrpg.engine import makeup_options

    catalog, rules = load_catalog(), load_rules()
    done = ["3Lz", "2A+2T", "3S+2T", "3Lo+2T"]  # already at the usual combination limit
    options = makeup_options(catalog["3T"], catalog["3F"], done, [], "free", catalog, rules)
    assert [e.code for e in options] == ["3T", "2T"]
    # A third use is still offered when it is physically possible.
    options = makeup_options(catalog["3T"], catalog["3F"], ["3Lz", "3T", "2A+3T"], [], "free", catalog, rules)
    assert [e.code for e in options] == ["3T", "2T"]


def test_auto_mode_uses_judgment_to_choose_highest_expected_value():
    from skaterrpg.minigame import AutoExecutor

    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    skater.consistency["3T"] = 0
    skater.consistency["2T"] = 100
    skater.competitive_judgment = 100
    plan = ComboPlan(1, "3Lz+3T", [catalog["3Lz"], catalog["3T"]], skater, Program("free", []), 0, 1, rules, catalog)
    choice = AutoExecutor(random.Random(0)).decide(["go", "double", "skip"], plan, 0, Outcome.UNDER_ROTATED)
    assert choice == "double"


def test_every_missed_combination_can_be_made_up():  # D15: one make-up per missed combination
    from skaterrpg.minigame import ADD, SKIP

    C, S = Outcome.CLEAN, Outcome.SHAKY
    executor = Deciding([S, S, C, C, C, C, C], [SKIP, SKIP, ADD, ADD])
    first, second, solo1, solo2, solo3 = skate(["3F+2Lo", "3Lz+3T", "3S", "2A", "3Lo"], executor)
    assert (first.executed, second.executed) == ("3Fq", "3Lzq")
    assert solo1.executed == "3S+3T"  # the most valuable missed jump first
    assert solo2.executed == "2A+2Lo"  # then the other one
    assert solo3.executed == "3Lo"  # nothing left to make up
    assert [o[0] for o in executor.offered] == ["go", "go", "add", "add"]


def test_make_up_option_remains_available_even_if_it_breaks_program_rules():
    class ChoosingNo(Deciding):
        def decide(self, options, plan, j, outcome):
            self.offered.append(list(options))
            return "skip" if "skip" in options else "no"

    C, S = Outcome.CLEAN, Outcome.SHAKY
    executor = ChoosingNo([C, S, C, C, C, C, S, C], [])
    elements = skate(["3F+2T+2Lo", "3S+2T", "2A+2T", "3Lz+3T", "3Lo"], executor)
    assert elements[-1].executed == "3Lo"
    assert any("add" in options for options in executor.offered)


def test_mentality_softens_a_mistake_in_a_combination():
    def flow(mentality):
        skater = load_skater()
        skater.stats["mentality"] = mentality
        catalog, rules = load_catalog(), load_rules()
        program = Program("free", ["3Lz+3T"])
        plan = ComboPlan(1, "3Lz+3T", [catalog["3Lz"], catalog["3T"]], skater, program, 0, 1, rules, catalog, [], random.Random(0))
        return plan.flow_after(Outcome.SHAKY), plan.flow_after(Outcome.CLEAN)

    assert flow(50)[0] == load_rules().combo_flow["shaky"] < flow(90)[0] < 0
    assert flow(50)[1] == flow(90)[1]


def test_top_goe_is_rare_even_for_a_well_trained_skater():
    assert average_goe(Outcome.CLEAN, 0.4, 92) < 3
    assert average_goe(Outcome.CLEAN, 0.4, 92) > average_goe(Outcome.CLEAN, 0.4, 75) > 0.5
    assert sum(goe(Outcome.CLEAN, 0.4, 92, seed) == 5 for seed in range(200)) == 0
