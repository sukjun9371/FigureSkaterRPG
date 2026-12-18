"""One week of training. Each week the skater does ONE thing:

    train an element   +training % on one element (see element_gain)
    fitness            +stamina
    run-through        +familiarity with one program
    rest               fatigue goes down a lot

Training and competing add fatigue; more stamina means less fatigue. Every
week some fatigue wears off on its own. A tired skater gains less from
training and is more likely to have a bad week (condition.py).

All numbers are in data/rules.json under "training". Functions change the
skater and return a short report line for the screen.
"""

from __future__ import annotations

import random

from .capability import LEARNED, MASTERED, can_train, ceiling, fill_ladders, status, talent, training
from .condition import condition_modifier
from .models import ElementDef, Program, Rules, Skater


def _clamp(value: float, low: int = 0, high: int = 100) -> int:
    return int(max(low, min(high, round(value))))


def fatigue_scale(skater: Skater) -> float:
    """Stamina 60 -> 0.9x fatigue, 100 -> 0.5x, 30 -> 1.2x."""
    return 1.5 - skater.stat("stamina") / 100


def add_fatigue(skater: Skater, amount: float) -> None:
    """Positive amounts are scaled by stamina; rest (negative) is not."""
    if amount > 0:
        amount *= fatigue_scale(skater)
    skater.fatigue = _clamp(skater.fatigue + amount)


def element_gain(skater: Skater, element: ElementDef, rules: Rules, rng: random.Random) -> int:
    """Training % gained on one element in one week.

    element_gain x talent / talent_center     more talent, faster learning
                 x room left under the ceiling   slower near her limit
                 x condition and fatigue         a good, fresh week helps
                 +- gain_random
    At least 1 while below the ceiling, never past it.
    """
    t = rules.training
    current, top = training(skater, element), ceiling(skater, element, rules)
    if current >= top:
        return 0
    gain = t["element_gain"] * talent(skater, element, rules) / t["talent_center"]
    gain *= (top - current) / top
    gain *= 1 + condition_modifier(skater.condition, rules) / 50
    gain *= 1 - skater.fatigue / 200
    gain *= rng.uniform(1 - t["gain_random"], 1 + t["gain_random"])
    return min(top - current, max(1, round(gain)))


def train_element(
    skater: Skater, element: ElementDef, catalog: dict[str, ElementDef], rules: Rules, rng: random.Random
) -> str:
    ok, why = can_train(skater, element, catalog, rules)
    if not ok:
        raise ValueError(f"Can't train {element.code}: {why}")
    before_status = status(skater, element, catalog, rules)
    before = training(skater, element)
    gain = element_gain(skater, element, rules, rng)
    skater.consistency[element.code] = before + gain
    fill_ladders(skater, catalog)
    fatigue = rules.training["fatigue"]
    add_fatigue(skater, fatigue["jump"] if element.is_jump else fatigue["element"])
    after_status = status(skater, element, catalog, rules)
    line = f"{element.code} training: {before}% -> {before + gain}% (+{gain})"
    if after_status != before_status and after_status in (LEARNED, MASTERED):
        line += f"  {after_status.upper()}!"
    top = ceiling(skater, element, rules)
    if before + gain >= top:
        line += f"  (her natural limit is {top}%)"
    return line


def train_fitness(skater: Skater, rules: Rules) -> str:
    before = skater.stat("stamina")
    skater.stats["stamina"] = _clamp(before + rules.training["fitness_stamina_gain"])
    add_fatigue(skater, rules.training["fatigue"]["fitness"])
    return f"Fitness: stamina {before} -> {skater.stats['stamina']}"


def run_through(skater: Skater, program: Program, rules: Rules) -> str:
    before = program.familiarity
    program.familiarity = _clamp(before + rules.training["run_through_familiarity"])
    add_fatigue(skater, rules.training["fatigue"]["run_through"])
    return f"Run-through: {program.segment} program familiarity {before} -> {program.familiarity}"


def rest(skater: Skater, rules: Rules) -> str:
    before = skater.fatigue
    add_fatigue(skater, rules.training["fatigue"]["rest"])
    return f"Rest: fatigue {before} -> {skater.fatigue}"


def competition_fatigue(skater: Skater, rules: Rules) -> None:
    add_fatigue(skater, rules.training["fatigue"]["competition"])


def weekly_recovery(skater: Skater, rules: Rules) -> None:
    add_fatigue(skater, -rules.training["fatigue"]["weekly_recovery"])


def edit_familiarity(program: Program, rules: Rules) -> None:
    """Changing a program's elements makes it less familiar."""
    t = rules.training
    program.familiarity = max(t["min_familiarity"], program.familiarity - t["edit_familiarity_loss"])
