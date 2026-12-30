"""Training sessions. A training week has two (rules.json "sessions_per_week"),
in any mix, also twice the same (design decision D18):

    train an element   +training % on one element (see element_gain), and a
                       little of its attribute (jumping, spinning, footwork, artistry)
    attribute session  skating skills, musicality, performance, mental training
                       or fitness: that attribute grows toward its potential
    run-through        +familiarity with one program
    rest               restores Energy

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

from .capability import LEARNED, MASTERED, can_practise, ceiling, fill_ladders, status, talent, training
from .condition import condition_modifier
from .models import ElementDef, Program, Rules, Skater


def _clamp(value: float, low: int = 0, high: int = 100) -> int:
    return int(max(low, min(high, round(value))))


def use_energy(skater: Skater, amount: float) -> None:
    """Spend Energy (negative amounts restore it). Stays within 0-100."""
    skater.energy = _clamp(skater.energy - amount)


def attribute_gain(skater: Skater, name: str, base: float, rules: Rules) -> int:
    """Points an attribute grows from one session aimed at it.

    base x how much room is left under her potential (full speed while she is
    at least attribute_room points below it). At least 1 while below
    potential, never past it, nothing once she has reached it.
    """
    room = skater.potential_of(name) - skater.stat(name)
    if room <= 0:
        return 0
    gain = base * min(1.0, room / rules.training["attribute_room"])
    return min(room, max(1, round(gain)))


def small_gain(skater: Skater, name: str, average: float, rules: Rules, rng: random.Random) -> int:
    """A side effect of a session: `average` points over many sessions (so often
    0 in a single one), less near her potential, never past it. Changes the
    skater and returns the points. `name` is an attribute or "composure"."""
    if name == "composure":
        room = rules.training["composure_limit"] - skater.composure
    else:
        room = skater.potential_of(name) - skater.stat(name)
    if room <= 0:
        return 0
    exact = average * min(1.0, room / rules.training["attribute_room"])
    gain = min(room, int(exact) + (rng.random() < exact % 1))
    if name == "composure":
        skater.composure += gain
    else:
        skater.stats[name] = skater.stat(name) + gain
    return gain


def _also(name: str, gain: int) -> str:
    return f", {name.replace('_', ' ')} +{gain}" if gain else ""


def element_gain(skater: Skater, element: ElementDef, rules: Rules, rng: random.Random) -> int:
    """Training % gained on one element in one session.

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
    ok, why = can_practise(skater, element, catalog, rules)
    if not ok:
        raise ValueError(f"Can't train {element.code}: {why}")
    before_status = status(skater, element, catalog, rules)
    before = training(skater, element)
    gain = element_gain(skater, element, rules, rng)
    skater.consistency[element.code] = before + gain
    fill_ladders(skater, catalog)
    extra = small_gain(skater, element.stat, rules.training["element_also"][element.stat], rules, rng)
    cost = rules.training["energy"]
    use_energy(skater, cost["jump"] if element.is_jump else cost["element"])
    after_status = status(skater, element, catalog, rules)
    line = f"{element.code} training: {before}% -> {before + gain}% (+{gain})" + _also(element.stat, extra)
    if after_status != before_status and after_status in (LEARNED, MASTERED):
        line += f"  {after_status.upper()}!"
    top = ceiling(skater, element, rules)
    if before + gain >= top:
        line += f"  (her natural limit is {top}%)"
    return line


def train_attribute(skater: Skater, name: str, rules: Rules, rng: random.Random) -> str:
    """One session aimed at an attribute (rules.json "attributes")."""
    session = rules.training["attributes"][name]
    before = skater.stat(name)
    skater.stats[name] = before + attribute_gain(skater, name, session["gain"], rules)
    extra = "".join(_also(k, small_gain(skater, k, v, rules, rng)) for k, v in session["also"].items())
    use_energy(skater, rules.training["energy"]["fitness" if name == "stamina" else "attribute"])
    line = f"{session['label']}: {name.replace('_', ' ')} {before} -> {skater.stats[name]}" + extra
    if skater.stat(name) >= skater.potential_of(name):
        line += f"  (at her potential, {skater.potential_of(name)})"
    return line


def run_through(skater: Skater, program: Program, rules: Rules) -> str:
    before = program.familiarity
    program.familiarity = _clamp(before + rules.training["run_through_familiarity"])
    use_energy(skater, rules.training["energy"]["run_through"])
    return f"Run-through: {program.segment} program familiarity {before} -> {program.familiarity}"


def rest(skater: Skater, rules: Rules, sessions: int = 1) -> str:
    before = skater.energy
    use_energy(skater, -rules.training["energy"]["rest"] * sessions)
    return f"Rest: energy {before} -> {skater.energy}"


def competition_energy(skater: Skater, rules: Rules) -> None:
    use_energy(skater, rules.training["energy"]["competition"])


def weekly_recovery(skater: Skater, rules: Rules) -> None:
    use_energy(skater, -rules.training["energy"]["weekly_recovery"])


def edit_familiarity(program: Program, rules: Rules) -> None:
    """Changing a program's elements makes it less familiar."""
    t = rules.training
    program.familiarity = max(t["min_familiarity"], program.familiarity - t["edit_familiarity_loss"])
