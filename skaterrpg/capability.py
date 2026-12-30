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

Ladders: jumps climb by rotation (1T, 2T, 3T, 4T), spins and steps by level
(Base, 1, 2, 3, 4). Anyone who can do a 3T can do a 2T, so a lower rung is
always at least as trained as the rungs above it (fill_ladders).

Numbers live in data/rules.json under "capability".
"""

from __future__ import annotations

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


def ceiling(skater: Skater, element: ElementDef, rules: Rules) -> int:
    cap = rules.capability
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
    if status(skater, element, catalog, rules) == LOCKED:
        below = prerequisite(element, catalog)
        return False, f"locked: learn {below.code} first (needs {rules.capability['learned']}%)"
    top = ceiling(skater, element, rules)
    if training(skater, element) >= top:
        return False, f"at her natural limit ({top}%)"
    return True, ""


def can_practise(skater: Skater, element: ElementDef, catalog: dict[str, ElementDef], rules: Rules) -> tuple[bool, str]:
    """Like can_train, but an element at her limit can still be practised while
    its attribute (say Jumping) has room to grow; the reason then says so."""
    ok, why = can_train(skater, element, catalog, rules)
    if ok or status(skater, element, catalog, rules) == LOCKED:
        return ok, why
    if skater.stat(element.stat) < skater.potential_of(element.stat):
        return True, f"{why}, only builds {element.stat}"
    return False, why


def fill_ladders(skater: Skater, catalog: dict[str, ElementDef]) -> None:
    """Make every lower rung at least as trained as the rungs above it."""
    for code in list(skater.consistency):
        element = catalog.get(code)
        if element is None:
            continue
        for rung in ladder(element, catalog):
            if rung.rank < element.rank and skater.consistency.get(rung.code, 0) < skater.consistency[code]:
                skater.consistency[rung.code] = skater.consistency[code]
