"""What a skater can do: natural talent, training and unlocking.

    talent     her POTENTIAL in the element's attribute (jumping, spinning...) plus her
               strength bonus or minus her weakness penalty for that family
    ceiling    the most she can ever train an element to. Elements harder
               than her talent get a lower ceiling:
                   100 - (difficulty - talent) x ceiling_slope
               The rare jumps (3A and quads) are out of reach for nearly
               everyone, see in_reach
    training   her training % for the element (Skater.consistency)
    status     mastered (85+), learned (50+), learning (1-49), new (0), or
               locked: the rung below on the ladder is not learned yet, or a
               rare jump that is out of her reach

Ladders: jumps climb by rotation (1T, 2T, 3T, 4T), steps by level (Base, 1, 2,
3, 4). A spin is one skill whose mastery gives the level (spins.py). Anyone who can do a 3T can do a 2T, so a lower rung is
always at least as trained as the rungs above it (fill_ladders).

A jump as the second or third of a combination ("+2T") is a separate skill
(Skater.combo, the combo_ functions below). It opens once the solo jump is at
combo_jumps.unlock_at, and can't become better than the solo jump.

Numbers live in data/rules.json under "capability" and "combo_jumps".
"""

from __future__ import annotations

from . import spins
from .models import ElementDef, Rules, Skater

MASTERED, LEARNED, LEARNING, NEW, LOCKED = "mastered", "learned", "learning", "new", "locked"


def training(skater: Skater, element: ElementDef) -> int:
    return skater.consistency.get(element.code, 0)


def talent(skater: Skater, element: ElementDef, rules: Rules) -> int:
    value = skater.potential_of(element.stat)
    if element.family in skater.strengths:
        value += rules.strength_bonus
    if element.family in skater.weaknesses:
        value -= rules.weakness_penalty
    return value


def in_reach(skater: Skater, element: ElementDef, rules: Rules) -> bool:
    """False for a rare jump she can never learn. It takes exceptional jumping
    potential, or a natural gift (a strength in that jump) with good potential."""
    need = rules.capability["rare_jumps"].get(element.code)
    if need is None:
        return True
    potential = skater.potential_of(element.stat)
    gifted = element.family in skater.strengths and potential >= need["gifted"]
    return gifted or (potential >= need["potential"] and element.family not in skater.weaknesses)


def spin_ceiling(skater: Skater, element: ElementDef, rules: Rules, natural: bool = False) -> int:
    """The spin mastery she can reach; natural: whatever her basic spins allow now."""
    cap = rules.capability
    gap = max(0, rules.spins["difficulty"][element.family] - talent(skater, element, rules))
    top = max(cap["min_ceiling"], min(100, 100 - gap * cap["ceiling_slope"]))
    return top if natural else spins.limit(skater, element.family, top, rules)


def shown_training(skater: Skater, element: ElementDef, after_jump: bool = False) -> int:
    """The % the screens show: a spin's mastery, else skill()."""
    return spins.mastery(skater, element.family) if element.is_leveled_spin else skill(skater, element, after_jump)


def ceiling(skater: Skater, element: ElementDef, rules: Rules) -> int:
    cap = rules.capability
    if element.is_leveled_spin:
        return spins.level_training(spin_ceiling(skater, element, rules), element.rank)
    gap = max(0, element.difficulty - talent(skater, element, rules))
    top = max(cap["min_ceiling"], min(100, 100 - gap * cap["ceiling_slope"]))
    if not in_reach(skater, element, rules):
        return min(top, training(skater, element))  # an older save keeps what she had
    return top


def ladder(element: ElementDef, catalog: dict[str, ElementDef]) -> list[ElementDef]:
    """Every rung of the element's ladder, lowest first (1T, 2T, 3T, 4T)."""
    rungs = [e for e in catalog.values() if e.family == element.family and e.type == element.type]
    return sorted(rungs, key=lambda e: e.rank)


def prerequisite(element: ElementDef, catalog: dict[str, ElementDef]) -> ElementDef | None:
    """The rung just below, which must be learned first (None for the bottom rung)."""
    below = [e for e in ladder(element, catalog) if e.rank < element.rank]
    return below[-1] if below else None


def status(skater: Skater, element: ElementDef, catalog: dict[str, ElementDef], rules: Rules) -> str:
    cap = rules.capability
    value = training(skater, element)
    if value >= cap["mastered"]:
        return MASTERED
    if value >= cap["learned"]:
        return LEARNED
    if value > 0:
        return LEARNING
    below = prerequisite(element, catalog)
    if not in_reach(skater, element, rules) or (below is not None and training(skater, below) < cap["learned"]):
        return LOCKED
    return NEW


def can_train(skater: Skater, element: ElementDef, catalog: dict[str, ElementDef], rules: Rules) -> tuple[bool, str]:
    """(True, "") if she can train it this week, else (False, reason)."""
    if training(skater, element) == 0 and not in_reach(skater, element, rules):
        need = rules.capability["rare_jumps"][element.code]
        return False, f"needs a rare talent: {element.stat} potential {need['potential']}+, or a gift for this jump and {need['gifted']}+"
    if element.is_leveled_spin:
        return _can_train_spin(skater, element, rules)
    if status(skater, element, catalog, rules) == LOCKED:
        below = prerequisite(element, catalog)
        return False, f"locked: learn {below.code} first (needs {rules.capability['learned']}%)"
    top = ceiling(skater, element, rules)
    if training(skater, element) >= top:
        return False, f"at her natural limit ({top}%)"
    return True, ""


def _can_train_spin(skater: Skater, element: ElementDef, rules: Rules) -> tuple[bool, str]:
    family = element.family
    position = spins.missing_position(skater, family, rules)
    if position:
        return False, f"needs the {position} at Level {rules.spins['flying_level']} first"
    if spins.mastery(skater, family) < spin_ceiling(skater, element, rules):
        return True, ""
    basic = spins.held_by(skater, family, rules)
    if basic:
        return False, f"can't pass her weakest basic spin: train the {basic} ({spins.mastery(skater, basic)}%)"
    return False, f"at her natural limit ({spin_ceiling(skater, element, rules)}%)"


def can_practise(skater: Skater, element: ElementDef, catalog: dict[str, ElementDef], rules: Rules) -> tuple[bool, str]:
    """Like can_train, but an element at her limit can still be practised while
    its attribute (say Jumping) has room to grow; the reason then says so."""
    ok, why = can_train(skater, element, catalog, rules)
    if ok or status(skater, element, catalog, rules) == LOCKED:
        return ok, why
    if element.is_leveled_spin and (not spins.mastery(skater, element.family) or spins.missing_position(skater, element.family, rules)):
        return ok, why
    if skater.stat(element.stat) < skater.potential_of(element.stat):
        return True, f"{why}, only builds {element.stat}"
    return False, why


# ---------------------------------------------------------------- jumps in combination


def combo_training(skater: Skater, element: ElementDef) -> int:
    return skater.combo.get(element.code, 0)


def skill(skater: Skater, element: ElementDef, after_jump: bool = False) -> int:
    """Her training for an element where it stands: a second or third jump of a
    combination is only as good as both the solo jump and the combination."""
    solo = training(skater, element)
    return min(solo, combo_training(skater, element)) if after_jump else solo


def combo_ceiling(skater: Skater, element: ElementDef, rules: Rules) -> int:
    """What she can train it to now: as good as her solo jump, once that is far enough."""
    solo = training(skater, element)
    return solo if solo >= rules.combo_jumps["unlock_at"] else combo_training(skater, element)


def combo_status(skater: Skater, element: ElementDef, rules: Rules) -> str:
    cap, value = rules.capability, combo_training(skater, element)
    if value >= cap["mastered"]:
        return MASTERED
    if value >= cap["learned"]:
        return LEARNED
    if value > 0:
        return LEARNING
    return NEW if training(skater, element) >= rules.combo_jumps["unlock_at"] else LOCKED


def can_train_combo(skater: Skater, element: ElementDef, rules: Rules) -> tuple[bool, str]:
    """(True, "") if she can train this jump in combination, else (False, reason)."""
    solo, unlock = training(skater, element), rules.combo_jumps["unlock_at"]
    if solo < unlock:
        return False, f"needs {element.code} at {unlock}%, now {solo}%"
    if combo_training(skater, element) >= solo:
        return False, "as good as her solo jump" + ("" if solo >= 100 else ", train that first")
    return True, ""


def fill_combos(skater: Skater, catalog: dict[str, ElementDef]) -> None:
    """Whoever does a +3T can do a +2T at least as well."""
    for code, value in list(skater.combo.items()):
        for rung in ladder(catalog[code], catalog):
            if rung.rank < catalog[code].rank and skater.combo.get(rung.code, 0) < value:
                skater.combo[rung.code] = value


def known_combos(skater: Skater, catalog: dict[str, ElementDef], rules: Rules) -> None:
    """For a skater from before combinations were a skill of their own: she keeps
    what she could do. Toe loops and loops that are far enough, and every second or
    third jump in her programs, are as good in combination as alone."""
    codes = [e.code for e in catalog.values() if e.is_jump and e.family in ("T", "Lo") and training(skater, e) >= rules.combo_jumps["unlock_at"]]
    codes += [c for p in skater.programs.values() for entry in p.elements for c in entry.split("+")[1:]]
    for code in codes:
        if code in catalog and skater.consistency.get(code, 0):
            skater.combo[code] = max(skater.combo.get(code, 0), skater.consistency[code])
    fill_combos(skater, catalog)


def fill_ladders(skater: Skater, catalog: dict[str, ElementDef]) -> None:
    """Make every lower rung at least as trained as the rungs above it."""
    for code in list(skater.consistency):
        element = catalog.get(code)
        if element is None:
            continue
        for rung in ladder(element, catalog):
            if rung.rank < element.rank and skater.consistency.get(rung.code, 0) < skater.consistency[code]:
                skater.consistency[rung.code] = skater.consistency[code]
