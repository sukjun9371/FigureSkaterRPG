"""Tests for the key mini-game rules."""

import random

from skaterrpg.data_loader import load_catalog, load_rules
from skaterrpg.minigame import CLEAR_LINE, KeyPressExecutor, LiveKeyExecutor, ElementTask, render_timer_line, count_errors, judge, make_sequence, time_limit
from skaterrpg.models import ElementType, Outcome


def test_count_errors_ignores_case_and_spaces():
    assert count_errors(["J", "K", "D"], "j k d") == 0


def test_count_errors_one_missing_key_is_one_error():
    assert count_errors(["J", "K", "D", "F"], "JDF") == 1
    assert count_errors(["J", "K", "D", "F"], "JKXF") == 1
    assert count_errors(["J", "K", "D", "F"], "") == 4


def test_judge_outcomes():
    assert judge(0, 1.0, 4.0).outcome is Outcome.CLEAN
    assert judge(1, 1.0, 4.0).outcome is Outcome.SHAKY
    assert judge(2, 1.0, 4.0).outcome is Outcome.UNDER_ROTATED
    assert judge(3, 1.0, 4.0).outcome is Outcome.FALL
    assert judge(0, 4.5, 4.0).outcome is Outcome.FALL  # too slow


def test_sequence_length_and_no_immediate_repeats():
    seq = make_sequence(6, [["A", "S", "D"]], random.Random(1))
    assert len(seq) == 6
    assert all(a != b for a, b in zip(seq, seq[1:]))


def test_two_key_groups_take_turns():
    left, right = ["Q", "W", "Z"], ["P", ".", ";"]
    for seed in range(20):
        seq = make_sequence(5, [left, right], random.Random(seed))
        sides = ["L" if k in left else "R" for k in seq]
        assert all(a != b for a, b in zip(sides, sides[1:])), seq


def test_every_element_has_a_known_layout():
    keys = load_rules().keys
    for element in load_catalog().values():
        assert element.layout in keys, element.code


def test_jumps_spins_and_steps_use_different_keys():
    keys = load_rules().keys
    flat = {name: {k for group in groups for k in group} for name, groups in keys.items()}
    jumps = flat["jump_easy"] | flat["jump_mid"] | flat["jump_hard"]
    assert not flat["spin"] & flat["step"]
    assert not jumps & flat["spin"] and not jumps & flat["step"]
    for name in ("jump_easy", "jump_mid", "jump_hard"):
        assert len(keys[name]) == 2  # far left / far right


def test_harder_jumps_get_harder_layouts():
    catalog = load_catalog()
    assert catalog["2T"].layout == "jump_easy"
    assert catalog["3T"].layout == "jump_mid"
    assert catalog["3Lz"].layout == "jump_hard"


def test_punctuation_keys_count_as_typed():
    assert count_errors(["Q", ".", "W", ";"], "q.w;") == 0


def test_better_skater_gets_more_time():
    rules = load_rules()
    assert time_limit(5, 90, 80, rules) > time_limit(5, 40, 30, rules)


def test_keypress_executor_with_scripted_input():
    """Type the shown keys exactly -> clean."""
    shown = []
    answers = iter(["", None])  # Enter for 'ready', then the typed keys

    def fake_input(prompt):
        value = next(answers)
        return "".join(shown[-1].split()) if value is None else value

    times = iter([0.0, 1.2])
    keys = {"jump": [["Q", "W"], ["P", "."]]}
    executor = KeyPressExecutor(keys, random.Random(0), fake_input, shown.append, lambda: next(times))
    task = ElementTask(1, "3Lz", ElementType.JUMP, "jump", 5, 6.0, 70)
    attempt = executor.attempt(task)
    assert attempt.outcome is Outcome.CLEAN
    assert abs(attempt.speed_ratio - 0.2) < 1e-9
    assert "JUMP" in shown[0]
    typed = "".join(shown[-2].split())
    assert all(k in "QWP." for k in typed)


class FakeReader:
    """Stands in for the terminal: hands out scripted keys, one per read,
    and moves a fake clock forward by `step` seconds each read."""

    def __init__(self, keys, clock, step=0.3):
        self.keys, self.clock, self.step = list(keys), clock, step

    def __call__(self):  # used as the reader factory
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass

    def read(self, timeout=None):
        self.clock[0] += self.step
        return self.keys.pop(0) if self.keys else None


def live_attempt(keys_for, step=0.3, limit=6.0):
    """Run LiveKeyExecutor; keys_for(seq) returns what the player types after Space."""
    clock = [0.0]
    out = []
    keys = {"jump": [["Q", "W"], ["P", "."]]}
    seq = make_sequence(5, keys["jump"], random.Random(0))  # the same sequence the executor will draw
    reader = FakeReader([" "] + keys_for(seq), clock, step)
    executor = LiveKeyExecutor(keys, random.Random(0), reader, out.append, lambda: clock[0])
    attempt = executor.attempt(ElementTask(1, "3Lz", ElementType.JUMP, "jump", 5, limit, 70))
    return attempt, "".join(out)


def test_live_typing_the_keys_is_clean_without_enter():
    attempt, screen = live_attempt(lambda seq: [k.lower() for k in seq])
    assert attempt.outcome is Outcome.CLEAN
    assert "s " in screen and "█" in screen  # the timer bar was drawn


def test_live_backspace_fixes_a_mistake():
    attempt, _ = live_attempt(lambda seq: ["X", "\x7f"] + seq)
    assert attempt.outcome is Outcome.CLEAN


def test_live_running_out_of_time_is_a_fall():
    attempt, _ = live_attempt(lambda seq: seq[:2], step=1.0, limit=4.0)
    assert attempt.outcome is Outcome.FALL
    assert attempt.note == "time ran out"


def test_timer_bar_shrinks():
    full = render_timer_line(["Q", "P"], [], 4.0, 4.0)
    half = render_timer_line(["Q", "P"], [], 2.0, 4.0)
    assert full.count("█") > half.count("█") > 0


# ---------------------------------------------------------------- live combinations


def combo_tasks(limit=6.0):
    keys = {"jump": [["Q", "W", "Z", "X"], ["P", "O", ".", ","]]}
    tasks = [
        ElementTask(3, "3Lz+3T", ElementType.JUMP, "jump", 5, limit, 70, "jump 1 of 2: 3Lz", "3Lz"),
        ElementTask(3, "3Lz+3T", ElementType.JUMP, "jump", 4, limit, 70, "jump 2 of 2: 3T", "3T"),
    ]
    rng = random.Random(0)
    seqs = [make_sequence(t.n_keys, keys["jump"], rng) for t in tasks]  # what the executor will draw
    return keys, tasks, seqs


def run_combo(typing, step=0.3, limit=6.0):
    keys, tasks, seqs = combo_tasks(limit)
    clock, out = [0.0], []
    reader = FakeReader([" "] + typing(seqs), clock, step)
    executor = LiveKeyExecutor(keys, random.Random(0), reader, out.append, lambda: clock[0])
    return executor.attempt_combination(tasks), "".join(out)


def test_live_combination_is_one_element_on_one_line():
    attempts, screen = run_combo(lambda seqs: seqs[0] + seqs[1])
    assert [a.outcome for a in attempts] == [Outcome.CLEAN, Outcome.CLEAN]
    assert screen.count("Press Space") == 1  # one "ready" for the whole combination
    assert screen.count("[3]") == 1  # one header
    assert "5+4 keys" in screen and "12.0s" in screen  # both jumps' keys and time
    assert "3Lz: " in screen and "3T: " in screen


def test_live_combination_stops_after_a_fall():
    attempts, screen = run_combo(lambda seqs: ["1", "2", "3", "4", "5"] + seqs[1])
    assert len(attempts) == 1 and attempts[0].outcome is Outcome.FALL
    assert "(not done)" in screen
    assert "ends the combination" in screen


def test_live_combination_carries_time_over():
    # Each jump alone is allowed 3.0s. 3T keys take 4 reads x 1.0s = 4.0s,
    # which only fits because the 3Lz was typed fast (5 x 0.3s at the start).
    keys, tasks, seqs = combo_tasks(limit=3.0)
    clock, out = [0.0], []

    class Uneven(FakeReader):
        def read(self, timeout=None):
            key = super().read(timeout)
            self.step = 1.0 if len(self.keys) < 4 else 0.3
            return key

    reader = Uneven([" "] + seqs[0] + seqs[1], clock, 0.3)
    executor = LiveKeyExecutor(keys, random.Random(0), reader, out.append, lambda: clock[0])
    attempts = executor.attempt_combination(tasks)
    assert [a.outcome for a in attempts] == [Outcome.CLEAN, Outcome.CLEAN]



def test_spins_and_steps_lose_a_level_instead_of_under_rotating():
    from skaterrpg.minigame import outcome_label

    assert outcome_label(Outcome.UNDER_ROTATED, ElementType.JUMP) == "UNDER-ROTATED"
    assert outcome_label(Outcome.UNDER_ROTATED, ElementType.SPIN) == "LOST LEVEL"
    assert outcome_label(Outcome.UNDER_ROTATED, ElementType.STEP) == "LOST LEVEL"
    assert outcome_label(Outcome.SHAKY, ElementType.SPIN) == "SHAKY"


def test_live_spin_never_says_under_rotated():
    clock, out = [0.0], []
    keys = {"spin": [["A", "S", "D", "F"]]}
    seq = make_sequence(5, keys["spin"], random.Random(0))  # the sequence the executor will draw
    reader = FakeReader([" ", "X", "X"] + seq[2:], clock, 0.2)  # first two keys wrong -> 2 errors
    executor = LiveKeyExecutor(keys, random.Random(0), reader, out.append, lambda: clock[0])
    attempt = executor.attempt(ElementTask(4, "CCoSp4", ElementType.SPIN, "spin", 5, 6.0, 70))
    screen = "".join(out)
    assert attempt.outcome is Outcome.UNDER_ROTATED
    assert "LOST LEVEL" in screen and "UNDER-ROTATED" not in screen



def test_live_combination_uses_the_plan_for_the_next_jump():
    """After a clean first jump, the live screen asks the plan for the second
    jump and moves the shared deadline by its time."""
    keys, tasks, seqs = combo_tasks(limit=6.0)

    class Plan:
        planned = tasks
        asked = []

        def options_after(self, j, outcome):
            return []

        def next_task(self, j, previous, speed_ratio=0):
            self.asked.append((j, previous))
            if j == 0:
                return tasks[0]
            from dataclasses import replace
            return replace(tasks[1], consistency=tasks[1].consistency + 5, time_limit=tasks[1].time_limit + 1.0)

    clock, out = [0.0], []
    reader = FakeReader([" "] + seqs[0] + seqs[1], clock, 0.3)
    executor = LiveKeyExecutor(keys, random.Random(0), reader, out.append, lambda: clock[0])
    plan = Plan()
    attempts = executor.attempt_combination(plan)
    assert [a.outcome for a in attempts] == [Outcome.CLEAN, Outcome.CLEAN]
    assert plan.asked == [(0, None), (1, Outcome.CLEAN)]
    assert "flow +5" in "".join(out)


def plan_b_screen(keys_after_first_jump, outcome_typing="shaky"):
    """Live combination 3Lz+3T where the first jump is typed with one mistake (shaky)."""
    from skaterrpg.data_loader import load_catalog, load_rules
    from skaterrpg.engine import ComboPlan
    from skater_fixtures import load_skater
    from skaterrpg.models import Program

    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    plan = ComboPlan(3, "3Lz+3T", [catalog["3Lz"], catalog["3T"]], skater, Program("free", []), 0, 1, rules, catalog)
    rng = random.Random(0)
    first = make_sequence(plan.planned[0].n_keys, rules.keys[plan.planned[0].layout], rng, plan.planned[0].hands)
    typed = ["#"] + first[1:]  # one wrong key -> shaky
    clock, out = [0.0], []
    reader = FakeReader([" "] + typed + keys_after_first_jump, clock, 0.1)
    executor = LiveKeyExecutor(rules.keys, random.Random(0), reader, out.append, lambda: clock[0])
    attempts = executor.attempt_combination(plan)
    return plan, attempts, "".join(out)


def test_live_plan_b_choice_appears_and_d_doubles():
    plan, attempts, screen = plan_b_screen(["d"] + list("XXX"))
    assert "[Space] go (3T)" in screen and "[D] double (2T)" in screen
    assert plan.used[1].code == "2T"
    assert "Plan B: doubled to 2T" in screen


def test_live_plan_b_no_answer_goes_for_it():
    plan, attempts, screen = plan_b_screen([])  # nothing pressed: the window runs out
    assert [e.code for e in plan.used] == ["3Lz", "3T"]  # went for the planned 3T
    assert "[Space] go (3T)" in screen


def test_redrawn_lines_never_wrap():
    """A redrawn line wider than the window wraps, and '\\r' then leaves copies
    of it behind (repeated rows). Every redrawn line must fit, even for a
    three-jump combination with Plan B prompts and surprise keys."""
    import re
    from skaterrpg.data_loader import load_catalog, load_rules
    from skaterrpg.engine import ComboPlan
    from skaterrpg.minigame import visible_len
    from skater_fixtures import load_skater
    from skaterrpg.models import Program

    catalog, rules, skater = load_catalog(), load_rules(), load_skater()
    for columns in (80, 50):
        for seed in range(5):
            plan = ComboPlan(5, "3Lz+2T+2Lo", [catalog["3Lz"], catalog["2T"], catalog["2Lo"]], skater,
                             Program("free", []), 0, 1, rules, catalog)
            rng = random.Random(seed)
            seqs = [make_sequence(t.n_keys, rules.keys[t.layout], rng, t.hands) for t in plan.planned]
            typing = ["#"] + seqs[0][1:] + [" "] + ["#"] + seqs[1][1:] + [" "] + seqs[2]  # shaky, go, shaky, go
            clock, out = [0.0], []
            executor = LiveKeyExecutor(rules.keys, random.Random(seed), FakeReader([" "] + typing, clock, 0.1),
                                       out.append, lambda: clock[0], surprise_chance={"jump_mid": 1.0, "jump_easy": 1.0},
                                       columns=columns)
            executor.attempt_combination(plan)
            redrawn = [f[len(CLEAR_LINE):] for f in out if f.startswith(CLEAR_LINE)]
            assert redrawn and max(visible_len(line) for line in redrawn) <= columns - 1
            assert any("[Space] go" in re.sub(r"\x1b\[[0-9;]*m", "", line) for line in redrawn)


def test_fit_line_keeps_short_lines_and_cuts_long_ones():
    from skaterrpg.minigame import fit_line, visible_len, GREEN, RESET

    short = f"    {GREEN}Q{RESET}  P"
    assert fit_line(short, 80) == short
    long_line = "    " + "  ".join(f"{GREEN}K{RESET}" for _ in range(60))
    fitted = fit_line(long_line, 40)
    assert visible_len(fitted) <= 39
