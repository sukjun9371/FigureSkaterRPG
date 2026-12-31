"""Spins: one mastery (0-100%) per spin, which gives her its level.

    mastery   Skater.spins: spin family -> %. Every 20% is a level: Level 1 from
              20%, Level 4 from 80%. Below 20% it is a base-level spin.
    basics    the camel, sit and layback spin
    flying    a flying spin opens once its basic position is at Level 2 (the
              flying combination: all of them)
    combination spins  can't be mastered further than her weakest basic spin

How reliable a level is follows from the mastery (level_training): 50% when she
just reached it, 100% twenty points later. It is kept in Skater.consistency,
like every other element, so competing and building programs need not know
about any of this. Numbers are in data/rules.json ("spins").
"""

from __future__ import annotations

from .models import ElementDef, ElementType, Program, Rules, Skater

TOP_LEVEL = 4
PER_LEVEL = 20


def mastery(skater: Skater, family: str) -> int:
    return skater.spins.get(family, 0)


def level_of(value: int) -> int:
    """The level a mastery gives; 0 is the base level."""
    return min(TOP_LEVEL, value // PER_LEVEL)


def level_name(value: int) -> str:
    return f"Level {level_of(value)}" if level_of(value) else "Base level" if value else "New"


def level_training(value: int, level: int) -> int:
    """How well she does this spin at one level, as a training %."""
    return 0 if value <= 0 else max(0, min(100, round(50 + (value - PER_LEVEL * level) * 50 / PER_LEVEL)))


def set_mastery(skater: Skater, family: str, value: int, catalog: dict[str, ElementDef]) -> None:
    skater.spins[family] = value
    for e in rungs(family, catalog):
        skater.consistency[e.code] = level_training(value, e.rank)


def rungs(family: str, catalog: dict[str, ElementDef]) -> list[ElementDef]:
    """The spin at each of its levels, Base first."""
    return sorted((e for e in catalog.values() if e.family == family and e.type is ElementType.SPIN), key=lambda e: e.rank)


def families(catalog: dict[str, ElementDef]) -> list[str]:
    return list(dict.fromkeys(e.family for e in catalog.values() if e.is_leveled_spin))


def limit(skater: Skater, family: str, natural: int, rules: Rules) -> int:
    """The mastery she can reach now: her natural limit, and for a combination
    spin also her weakest basic spin. Never below what she already has."""
    if family in rules.spins["combination"]:
        natural = min(natural, *(mastery(skater, b) for b in rules.spins["basic"]))
    return max(natural, mastery(skater, family))


def missing_position(skater: Skater, family: str, rules: Rules) -> str:
    """The basic spin that is not good enough yet for this flying spin, or ""."""
    need = rules.spins["flying_level"] * PER_LEVEL
    return next((b for b in rules.spins["flying_needs"].get(family, []) if mastery(skater, b) < need), "")


def held_by(skater: Skater, family: str, rules: Rules) -> str:
    """Her weakest basic spin, if that is what keeps this combination spin down now, or ""."""
    if family not in rules.spins["combination"]:
        return ""
    weakest = min(rules.spins["basic"], key=lambda b: mastery(skater, b))
    return weakest if mastery(skater, weakest) <= mastery(skater, family) < 100 else ""


def from_levels(skater: Skater, catalog: dict[str, ElementDef]) -> None:
    """Work out the masteries of a skater from when every level was trained on
    its own: she keeps the level she had learned, and how far she was with it."""
    for family in families(catalog):
        row = [skater.consistency.get(e.code, 0) for e in rungs(family, catalog)]
        if not any(row):
            continue
        level = max((n for n, v in enumerate(row) if v >= 50), default=0)
        value = round(PER_LEVEL * level + (row[level] - 50) * PER_LEVEL / 50)
        if level < TOP_LEVEL:
            value = min(PER_LEVEL * (level + 1) - 1, value)
        set_mastery(skater, family, max(1, value), catalog)


# ---------------------------------------------------------------- in programs


def at_her_level(skater: Skater, element: ElementDef, catalog: dict[str, ElementDef], top: int = TOP_LEVEL) -> ElementDef:
    """The same spin at the level she has now (at most `top`, the category's limit)."""
    if not element.is_leveled_spin:
        return element
    return rungs(element.family, catalog)[min(top, level_of(mastery(skater, element.family)))]


def one_per_spin(skater: Skater, elements: list[ElementDef], catalog: dict[str, ElementDef]) -> list[ElementDef]:
    """For pickers: every spin once, at her level (at most the highest level offered)."""
    top = max((e.rank for e in elements if e.is_leveled_spin), default=0)
    return list({e.code: e for e in (at_her_level(skater, x, catalog, top) for x in elements)}.values())


def update_program(skater: Skater, program: Program, catalog: dict[str, ElementDef], top: int = TOP_LEVEL) -> None:
    """A planned spin always has her current level."""
    program.elements = [code if "+" in code else at_her_level(skater, catalog[code], catalog, top).code for code in program.elements]
