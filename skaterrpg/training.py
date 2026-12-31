"""Training sessions. A training week has two (rules.json "sessions_per_week"),
in any mix, also twice the same (design decision D18):

    train an element   +training % on one element (a spin: its mastery, spins.py), and a
                       little of its attribute (jumping, spinning, footwork, artistry)
    attribute session  skating skills, musicality, performance, mental training
                       or fitness: that attribute grows toward its potential,
                       and once there, slowly raises the potential itself.
                       Jumping, spinning or footwork overall: the same, but
                       the potential only rises by rare luck (limit_chance)
    combination jump   +training % on one jump as the second or third of a
                       combination ("+2T"), a skill of its own
    jump quality       an attribute session: better chances of high GOE on jumps
    run-through        +familiarity with one program
    rest               restores Energy

Energy (0-100) is her readiness to train and compete. Training and competing
use it, rest restores it, and a little comes back every week on its own.
Energy decides her condition (condition.py), which counts in competition and
shifts training gains a little (D47). Costs are the same for
every skater: Stamina does not change them, it only matters while skating a
program (design decision D4).

No session is quite like another: each one, rest included, rolls how it went
(session_days: from "Breakthrough" to "Nothing worked"), which scales what it gives.

All numbers are in data/rules.json under "training". Functions change the
skater and return a short report line for the screen.
"""

from __future__ import annotations

import random

from . import spins
from .capability import (LEARNED, MASTERED, can_practise, can_train_combo, ceiling, combo_ceiling, combo_status, combo_training, fill_combos,
                         fill_ladders, spin_ceiling, status, talent, training)
from .choreography import develop, familiarity_gain
from .condition import condition_modifier
from .models import ElementDef, Program, Rules, Skater


def _clamp(value: float, low: int = 0, high: int = 100) -> int:
    return int(max(low, min(high, round(value))))


def use_energy(skater: Skater, amount: float) -> None:
    """Spend Energy (negative amounts restore it). Stays within 0-100."""
    skater.energy = _clamp(skater.energy - amount)


def roll_session(rules: Rules, rng: random.Random) -> dict:
    """How this session goes: {"name", "rest", "factor"}, from session_days."""
    days = rules.training["session_days"]
    return rng.choices(days, [d["chance"] for d in days])[0]


def _scaled(points: float, factor: float, rng: random.Random) -> int:
    """points x factor as a whole number; the fraction is a chance of one more."""
    exact = points * factor
    return int(exact) + (rng.random() < exact % 1)


def _day(day: dict, key: str = "name") -> str:
    return f"{day[key]}! " if day["factor"] > 1 else f"{day[key]}. " if day["factor"] < 1 else ""


def attribute_gain(skater: Skater, name: str, base: float, rules: Rules) -> int:
    """Points an attribute grows from one session aimed at it.

    base x how much room is left under her potential (full speed while she is
    at least session_room points below it). At least 1 while below
    potential, never past it, nothing once she has reached it.
    """
    room = skater.potential_of(name) - skater.stat(name)
    if room <= 0:
        return 0
    gain = base * min(1.0, room / rules.training["session_room"])
    return min(room, max(1, round(gain)))


def limit_room(skater: Skater, name: str, rules: Rules) -> float:
    """How many points training can still raise this potential."""
    session = rules.training["attributes"].get(name)
    if session is None:
        return 0
    left = session.get("limit_most", rules.training["limit_most"]) - skater.limit_raised.get(name, 0)
    return max(0, min(left, 99 - skater.potential_of(name)))


def can_train_attribute(skater: Skater, name: str, rules: Rules) -> bool:
    return skater.stat(name) < skater.potential_of(name) or limit_room(skater, name, rules) > 0


def raise_limit(skater: Skater, name: str, rules: Rules, factor: float = 1) -> int:
    """A session at her potential pushes it up: limit_step x factor points,
    counted until a whole one is reached. Returns the points gained."""
    before = skater.limit_raised.get(name, 0)
    after = min(rules.training["limit_most"], before + rules.training["limit_step"] * factor)
    skater.limit_raised[name] = after
    up = int(after) - int(before)
    skater.potential[name] = skater.potential_of(name) + up
    skater.stats[name] = skater.stat(name) + up
    return up


def lucky_limit(skater: Skater, name: str, rules: Rules, rng: random.Random, factor: float = 1) -> bool:
    """Jumping, spinning and footwork: rarely, a session raises the potential
    by a point (D46), more likely on a good day. It makes her learn those
    elements faster and further, so it stays rare."""
    chance = rules.training["attributes"][name].get("limit_chance", 0)
    if not chance or limit_room(skater, name, rules) < 1 or rng.random() >= chance * factor:
        return False
    skater.limit_raised[name] = skater.limit_raised.get(name, 0) + 1
    skater.potential[name] = skater.potential_of(name) + 1
    return True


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


def _with_programs(name: str, fresh: float, rules: Rules) -> float:
    """fresh (choreography.freshness) for the attributes behind the components, 1 for the others."""
    return fresh if name in rules.training["program_attributes"] else 1.0


def _also(name: str, gain: int) -> str:
    return f", {name.replace('_', ' ')} +{gain}" if gain else ""


def jump_base(element: ElementDef, rules: Rules) -> float:
    t = rules.training
    return t["jump_gain_by_code"].get(element.code, t["jump_gain_by_rotation"][str(element.rank)])


def _gain(skater: Skater, element: ElementDef, base: float, current: int, top: int, rules: Rules, rng: random.Random) -> int:
    """base x talent x room left x condition x luck, see element_gain."""
    t = rules.training
    gain = base * talent(skater, element, rules) / t["talent_center"]
    gain *= max(t["min_room_factor"], (top - current) / top)
    gain *= 1 + condition_modifier(skater.condition, rules) / 50
    gain *= rng.uniform(1 - t["gain_random"], 1 + t["gain_random"])
    return min(top - current, max(1, round(gain)))


def combo_gain(skater: Skater, element: ElementDef, rules: Rules, rng: random.Random) -> int:
    """Training % gained on a jump as the second or third of a combination."""
    current, top = combo_training(skater, element), combo_ceiling(skater, element, rules)
    return _gain(skater, element, jump_base(element, rules) * rules.training["combo_gain"], current, top, rules, rng) if current < top else 0


def overcome_weakness(skater: Skater, element: ElementDef, rules: Rules, rng: random.Random) -> str:
    """Rarely, work on something she is weak at pays off for good."""
    if element.family not in skater.weaknesses or rng.random() >= rules.training["overcome_weakness"]:
        return ""
    skater.weaknesses.remove(element.family)
    return f"  She has overcome her weakness: {element.family} is no longer a problem for her!"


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
    if element.is_leveled_spin:
        current, top = spins.mastery(skater, element.family), spin_ceiling(skater, element, rules)
        natural = spin_ceiling(skater, element, rules, natural=True)
        return min(top - current, _gain(skater, element, t["spin_gain"], current, max(natural, top), rules, rng)) if current < top else 0
    current, top = training(skater, element), ceiling(skater, element, rules)
    if current >= top:
        return 0
    if element.is_jump:
        base = jump_base(element, rules)
        if current >= t["late_jump"]["from"]:  # triples: the last stretch takes longer
            base *= t["late_jump"]["factor"].get(str(element.rank), 1)
    else:
        base = t["level_gain"][str(element.rank)]
    return _gain(skater, element, base, current, top, rules, rng)


def train_element(
    skater: Skater, element: ElementDef, catalog: dict[str, ElementDef], rules: Rules, rng: random.Random,
    boost: float = 1.0, can_overcome: bool = True, fresh: float = 1.0,
) -> str:
    """fresh: how new her programs are (choreography.freshness), for what this adds to Artistry.
    boost: what the club's training upgrades multiply the gains with (club.training_boost).
    can_overcome: False in a simulated childhood, so recruits keep the weaknesses they were given."""
    ok, why = can_practise(skater, element, catalog, rules)
    if not ok:
        raise ValueError(f"Can't train {element.code}: {why}")
    if element.is_leveled_spin:
        return _train_spin(skater, element, catalog, rules, rng, boost, can_overcome)
    before_status = status(skater, element, catalog, rules)
    before = training(skater, element)
    day = roll_session(rules, rng)
    gain = min(ceiling(skater, element, rules) - before, _scaled(element_gain(skater, element, rules, rng), day["factor"] * boost, rng))
    skater.consistency[element.code] = before + gain
    fill_ladders(skater, catalog)
    extra = small_gain(skater, element.stat, rules.training["element_also"][element.stat] * boost * _with_programs(element.stat, fresh, rules),
                       rules, rng)
    cost = rules.training["energy"]
    use_energy(skater, cost["jump"] if element.is_jump else cost["element"])
    after_status = status(skater, element, catalog, rules)
    line = _day(day) + f"{element.code} training: {before}% -> {before + gain}% (+{gain})" + _also(element.stat, extra)
    if after_status != before_status and after_status in (LEARNED, MASTERED):
        line += f"  {after_status.upper()}!"
    top = ceiling(skater, element, rules)
    if before + gain >= top:
        line += f"  (her natural limit is {top}%)"
    if element.is_jump and before < rules.combo_jumps["unlock_at"] <= before + gain:
        line += f"  She can now learn it in combination (+{element.code})."
    return line + (overcome_weakness(skater, element, rules, rng) if can_overcome else "")


def _train_spin(skater: Skater, element: ElementDef, catalog: dict[str, ElementDef], rules: Rules, rng: random.Random,
                boost: float, can_overcome: bool) -> str:
    """One session on a spin, whatever level `element` has."""
    family, top = element.family, spin_ceiling(skater, element, rules)
    before, day = spins.mastery(skater, family), roll_session(rules, rng)
    after = min(top, before + _scaled(element_gain(skater, element, rules, rng), day["factor"] * boost, rng))
    spins.set_mastery(skater, family, after, catalog)
    extra = small_gain(skater, element.stat, rules.training["element_also"][element.stat] * boost, rules, rng)
    use_energy(skater, rules.training["energy"]["element"])
    line = _day(day) + f"{family} training: {before}% -> {after}% (+{after - before})" + _also(element.stat, extra)
    if spins.level_of(after) > spins.level_of(before):
        line += f"  {spins.level_name(after).upper()}!"
    basic = spins.held_by(skater, family, rules)
    if after >= top:
        line += f"  (no further than her weakest basic spin, the {basic})" if basic else f"  (her natural limit is {top}%)"
    return line + (overcome_weakness(skater, element, rules, rng) if can_overcome else "")


def train_combo(skater: Skater, element: ElementDef, catalog: dict[str, ElementDef], rules: Rules, rng: random.Random,
                boost: float = 1.0, can_overcome: bool = True) -> str:
    """One session on a jump as the second or third of a combination."""
    ok, why = can_train_combo(skater, element, rules)
    if not ok:
        raise ValueError(f"Can't train +{element.code}: {why}")
    before, before_status = combo_training(skater, element), combo_status(skater, element, rules)
    day = roll_session(rules, rng)
    after = min(combo_ceiling(skater, element, rules), before + _scaled(combo_gain(skater, element, rules, rng), day["factor"] * boost, rng))
    skater.combo[element.code] = after
    fill_combos(skater, catalog)
    extra = small_gain(skater, element.stat, rules.training["element_also"][element.stat] * boost, rules, rng)
    use_energy(skater, rules.training["energy"]["jump"])
    line = _day(day) + f"+{element.code} in combination: {before}% -> {after}% (+{after - before})" + _also(element.stat, extra)
    now = combo_status(skater, element, rules)
    if now != before_status and now in (LEARNED, MASTERED):
        line += f"  {now.upper()}!"
    return line + (overcome_weakness(skater, element, rules, rng) if can_overcome else "")


def train_attribute(skater: Skater, name: str, rules: Rules, rng: random.Random, boost: float = 1.0, fresh: float = 1.0) -> str:
    """One session aimed at an attribute (rules.json "attributes"). The boost
    of the club's upgrades does not speed up raising a limit (D24). fresh: how new her programs are
    (choreography.freshness); repeated ones hold back the attributes behind the components."""
    session = rules.training["attributes"][name]
    before = skater.stat(name)
    if not can_train_attribute(skater, name, rules):
        raise ValueError(f"She can't get any better at {name.replace('_', ' ')}.")
    day = roll_session(rules, rng)
    rare = "limit_chance" in session
    lucky = lucky_limit(skater, name, rules, rng, day["factor"])
    at_limit = before >= skater.potential_of(name)
    if at_limit and not rare:
        raise_limit(skater, name, rules, day["factor"] * _with_programs(name, fresh, rules))
    else:
        gain = _scaled(attribute_gain(skater, name, session["gain"], rules), day["factor"] * boost * _with_programs(name, fresh, rules), rng)
        skater.stats[name] = min(skater.potential_of(name), before + gain)
    extra = "".join(_also(k, small_gain(skater, k, v * boost * _with_programs(k, fresh, rules), rules, rng)) for k, v in session["also"].items())
    use_energy(skater, rules.training["energy"][session.get("energy", "attribute")])
    line = _day(day) + f"{session['label']}: {name.replace('_', ' ')} {before} -> {skater.stats[name]}" + extra
    if lucky:
        line += f"  A rare step forward: her limit is now {skater.potential_of(name)}!"
    elif rare and skater.stat(name) >= skater.potential_of(name):
        line += "  (at her limit; only rarely does more training raise it)"
    elif at_limit:
        line += "  Her limit went up!" if skater.stat(name) > before else "  (at her limit; keep going to raise it)"
    elif skater.stat(name) >= skater.potential_of(name):
        line += "  (she reached her limit; more training can raise it a little)"
    return line


def run_through(skater: Skater, program: Program, rules: Rules, rng: random.Random) -> str:
    before = program.familiarity
    day = roll_session(rules, rng)
    gain = familiarity_gain(program, rules.training["run_through_familiarity"], rules) * day["factor"]
    program.familiarity = _clamp(before + (max(1, gain) if day["factor"] >= 1 else gain))
    polish = develop(program, rng)
    use_energy(skater, rules.training["energy"]["run_through"])
    return _day(day) + f"Run-through: {program.segment} program familiarity {before} -> {program.familiarity}" + _also("choreography", polish)


def rest(skater: Skater, rules: Rules, rng: random.Random, sessions: int = 1) -> str:
    before = skater.energy
    day = roll_session(rules, rng)
    use_energy(skater, -rules.training["energy"]["rest"] * sessions * day["rest_factor"])
    return _day(day, "rest") + f"Rest: energy {before} -> {skater.energy}"


def competition_energy(skater: Skater, rules: Rules) -> None:
    use_energy(skater, rules.training["energy"]["competition"])


def weekly_recovery(skater: Skater, rules: Rules) -> None:
    use_energy(skater, -rules.training["energy"]["weekly_recovery"])


def edit_familiarity(program: Program, rules: Rules) -> None:
    """Changing a program's elements makes it less familiar."""
    t = rules.training
    program.familiarity = max(t["min_familiarity"], program.familiarity - t["edit_familiarity_loss"])
