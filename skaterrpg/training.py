"""One week of training. Each week the skater does ONE thing:

    train an element   +training % on one element (see element_gain)
    fitness            +stamina, toward her stamina potential
    run-through        +familiarity with one program
    rest               restores a lot of Energy

Energy (0-100) is her readiness to train and compete. Training and competing
use it, rest restores it, and a little comes back every week on its own.
Low Energy makes a bad week more likely and hurts in competition; for now it
does not change training gains (design decision D7). Costs are the same for
every skater: Stamina does not change them, it only matters while skating a
program (design decision D4).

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


def use_energy(skater: Skater, amount: float) -> None:
    """Spend Energy (negative amounts restore it). Stays within 0-100."""
    skater.energy = _clamp(skater.energy - amount)


def attribute_gain(skater: Skater, name: str, base: float, rules: Rules) -> int:
    """Points an attribute grows from one week aimed at it.

    base x how much room is left under her potential (full speed while she is
    at least attribute_room points below it). At least 1 while below
    potential, never past it, nothing once she has reached it.
    """
    room = skater.potential_of(name) - skater.stat(name)
    if room <= 0:
        return 0
    gain = base * min(1.0, room / rules.training["attribute_room"])
    return min(room, max(1, round(gain)))


def element_gain(skater: Skater, element: ElementDef, rules: Rules, rng: random.Random) -> int:
    """Training % gained on one element in one week.

    base x talent / talent_center      more talent, faster learning
         x room left under the ceiling  slower near her limit, but never below
                                        min_room_factor (no endless crawl at the top)
         x condition                    a good week helps
         +- gain_random
    base: for jumps by rotation (jump_gain_by_rotation: singles fastest, each
    rotation slower), with per-jump exceptions in jump_gain_by_code (Axels
    sit between rotations: 1A between single and double, and so on); for
    spins, steps and the choreo sequence
    by level (level_gain: Base fastest, level 4 slowest).
    At least 1 while below the ceiling, never past it.
    """
    t = rules.training
    current, top = training(skater, element), ceiling(skater, element, rules)
    if current >= top:
        return 0
    if element.is_jump:
        base = t["jump_gain_by_code"].get(element.code, t["jump_gain_by_rotation"][str(element.rank)])
    else:
        base = t["level_gain"][str(element.rank)]
    gain = base * talent(skater, element, rules) / t["talent_center"]
    gain *= max(t["min_room_factor"], (top - current) / top)
    gain *= 1 + condition_modifier(skater.condition, rules) / 50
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
    cost = rules.training["energy"]
    use_energy(skater, cost["jump"] if element.is_jump else cost["element"])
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
    skater.stats["stamina"] = before + attribute_gain(skater, "stamina", rules.training["fitness_gain"], rules)
    use_energy(skater, rules.training["energy"]["fitness"])
    line = f"Fitness: stamina {before} -> {skater.stats['stamina']}"
    if skater.stat("stamina") >= skater.potential_of("stamina"):
        line += f"  (at her stamina potential, {skater.potential_of('stamina')})"
    return line


def run_through(skater: Skater, program: Program, rules: Rules) -> str:
    before = program.familiarity
    program.familiarity = _clamp(before + rules.training["run_through_familiarity"])
    use_energy(skater, rules.training["energy"]["run_through"])
    return f"Run-through: {program.segment} program familiarity {before} -> {program.familiarity}"


def rest(skater: Skater, rules: Rules) -> str:
    before = skater.energy
    use_energy(skater, -rules.training["energy"]["rest"])
    return f"Rest: energy {before} -> {skater.energy}"


def competition_energy(skater: Skater, rules: Rules) -> None:
    use_energy(skater, rules.training["energy"]["competition"])


def weekly_recovery(skater: Skater, rules: Rules) -> None:
    use_energy(skater, -rules.training["energy"]["weekly_recovery"])


def edit_familiarity(program: Program, rules: Rules) -> None:
    """Changing a program's elements makes it less familiar."""
    t = rules.training
    program.familiarity = max(t["min_familiarity"], program.familiarity - t["edit_familiarity_loss"])
