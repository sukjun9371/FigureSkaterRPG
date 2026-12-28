"""Tests for random skater generation (recruitment.py) and the program builder."""

import random

from skaterrpg.data_loader import load_catalog, load_rules
from skaterrpg.programs import build_programs, validate_program
from skaterrpg.recruitment import ATTRIBUTES, generate_skater, mean_potential, roll_potential

CATALOG = load_catalog()
RULES = load_rules()


def skaters(age, n=30, **kw):
    return [generate_skater(age, random.Random(seed), catalog=CATALOG, rules=RULES, **kw) for seed in range(n)]


def count(skater, rank, at_least=90):
    return sum(1 for code, v in skater.consistency.items()
               if CATALOG[code].is_jump and CATALOG[code].rank == rank and code != "3A" and v >= at_least)


# ---------------------------------------------------------------- talent


def test_average_potential_is_70():
    rng = random.Random(1)
    values = [v for _ in range(400) for v in roll_potential(rng, RULES).values()]
    assert abs(sum(values) / len(values) - 70) < 1.5


def test_club_reputation_raises_the_average_but_guarantees_nothing():
    rng = random.Random(2)
    famous = [v for _ in range(400) for v in roll_potential(rng, RULES, reputation=100).values()]
    assert sum(famous) / len(famous) > 80
    assert mean_potential(RULES, 100) > mean_potential(RULES, 50) > mean_potential(RULES, 0)
    assert min(famous) < 70  # still possible to recruit an ordinary skater


def test_potentials_stay_in_range_and_current_never_exceeds_potential():
    for s in skaters(15, n=20):
        assert set(s.potential) == set(ATTRIBUTES)
        assert all(RULES.recruitment["min_potential"] <= v <= RULES.recruitment["max_potential"] for v in s.potential.values())
        assert all(s.stat(a) <= s.potential[a] for a in ATTRIBUTES)
        assert s.stat("stamina") < s.potential["stamina"]  # stamina is trainable, so she starts below it


def test_strengths_and_weaknesses_never_overlap():
    for s in skaters(12, n=40):
        assert len(s.strengths) <= 2 and len(s.weaknesses) <= 2
        assert not set(s.strengths) & set(s.weaknesses)


def test_same_seed_same_skater():
    a = generate_skater(12, random.Random(7), catalog=CATALOG, rules=RULES)
    b = generate_skater(12, random.Random(7), catalog=CATALOG, rules=RULES)
    assert a == b


# ---------------------------------------------------------------- childhood follows the pacing (D9)


def test_six_year_olds_are_beginners():
    assert all(count(s, 2, at_least=50) == 0 for s in skaters(6))


def test_nine_year_olds_have_singles_and_start_doubles():
    group = skaters(9)
    assert sum(count(s, 1) for s in group) / len(group) >= 5  # of 6 singles
    assert sum(count(s, 3, at_least=50) for s in group) / len(group) < 0.5  # triples are still ahead


def test_older_skaters_can_do_more():
    young, old = skaters(11), skaters(16)
    assert sum(count(s, 3) for s in old) > sum(count(s, 3) for s in young)
    assert sum(count(s, 3) for s in old) / len(old) >= 3  # most of the 5 standard triples by 16


# ---------------------------------------------------------------- programs


def test_generated_programs_are_always_legal():
    for age in range(6, 20):
        for s in skaters(age, n=3):
            for program in s.programs.values():
                assert validate_program(program, CATALOG, RULES) == [], (age, s.name, program.elements)


def test_built_programs_are_realistic():
    for s in skaters(15, n=20):
        free = s.programs["free"].elements
        assert len(set(free)) == len(free)  # no element twice
        jump_sets = [tuple(sorted(e.split("+"))) for e in free if "+" in e]
        assert len(set(jump_sets)) == len(jump_sets)  # no combination repeated in another order
        for element in free:
            jumps = element.split("+")
            assert len(set(jumps)) == len(jumps)  # no jump twice inside one combination
            if len(jumps) == 3:
                assert all(int(j[0]) <= 2 for j in jumps[1:])  # 3-jump combos end with doubles


def test_program_builder_prefers_the_highest_learned_spin_level():
    s = generate_skater(14, random.Random(3), catalog=CATALOG, rules=RULES)
    s.consistency.update({"CCoSpB": 100, "CCoSp3": 60})
    spins = [c for c in build_programs(s, CATALOG, RULES)["short"].elements if c.startswith("CCoSp")]
    assert spins and spins[0] != "CCoSpB"
