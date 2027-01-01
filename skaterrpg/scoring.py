"""Score arithmetic, ISU-style but simplified.

Everything here is a pure function: same inputs, same output, no randomness.
That keeps the math easy to test (see tests/test_scoring.py).

    segment score = TES + PCS - deductions
    TES = sum over elements of (base value + GOE value)
    GOE value = GOE (-5..+5) x 10% x base value of the element
                (for a jump combination: of its highest-value jump)
    PCS = (Composition + Presentation + Skating Skills) x segment factor
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal
from typing import Iterable

from .choreography import costume_bonus
from .models import ElementDef, Program, Skater
from .reputation import component_bonus


def round2(value: float) -> float:
    """Round to 2 decimals, halves away from zero (1.005 -> 1.01)."""
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


# ---------------------------------------------------------------- elements


def reduced_base_value(base_value: float, factor: float) -> float:
    """Base value after under-rotation or a fall, e.g. 3Lz 5.90 x 0.8 = 4.72."""
    return round2(base_value * factor)


def goe_value(goe: int, reference_base_value: float, goe_step: float = 0.10) -> float:
    """Points that a GOE adds or removes, e.g. +2 on 3Lz (5.90) = +1.18."""
    return round2(reference_base_value * goe * goe_step)


def element_score(base_values: list[float], goe: int, goe_step: float = 0.10,
                  factor: float = 1.0, values: list[float] | None = None,
                  goe_points: float | None = None) -> tuple[float, float, float]:
    """Score one element (a single element or a jump combination).

    Returns (total base value, GOE value, element score). In a combination the
    GOE is taken from the highest-value jump, as in the real system. `factor`
    (the second-half bonus) multiplies the element's base value, never its GOE.
    `values` is the share of each jump that counts (judging.py: 0.8 for "+REP",
    0 for "*"); an element without any value has no GOE either. `goe_points`
    are fixed points per GOE step (choreographic sequence and spin).
    """
    values = values or [1.0] * len(base_values)
    if not any(values):
        return 0.0, 0.0, 0.0
    total_bv = round2(round2(sum(round2(b * v) for b, v in zip(base_values, values))) * factor)
    if goe_points is not None:
        gv = round2(goe * goe_points)
    else:
        gv = goe_value(goe, max(b for b, v in zip(base_values, values) if v), goe_step)
    return total_bv, gv, round2(total_bv + gv)


def bonus_positions(elements: list[str], catalog: dict[str, ElementDef], segment_rules: dict | None) -> set[int]:
    """Positions of the planned elements that get the second-half bonus: always
    the last jump elements, as many as the segment's rules say (Junior and
    Senior: one in the short program, three in the free skate). A combination
    is one jump element. No bonus rule (Novice): none.
    """
    bonus = (segment_rules or {}).get("second_half_bonus")
    if not bonus:
        return set()
    jumps = [i for i, entry in enumerate(elements) if catalog[entry.split("+")[0]].is_jump]
    return set(jumps[-bonus["jump_elements"]:])


def total_element_score(scores: Iterable[float]) -> float:
    return round2(sum(scores))


# ---------------------------------------------------------------- deductions


def fall_deduction(falls: int, schedule: list[float]) -> float:
    """Points lost for falls. schedule[i] is the cost of fall number i+1;
    the last entry repeats (senior: -1, -1, -2, -2, then -3 each)."""
    if falls <= 0 or not schedule:
        return 0.0
    return round2(sum(schedule[min(i, len(schedule) - 1)] for i in range(falls)))


# ---------------------------------------------------------------- components


def component_mark(raw: float) -> float:
    """Clamp a raw 0-10 value to a judge's mark: 0.25 to 10 in 0.25 steps."""
    clamped = max(0.25, min(10.0, raw))
    return math.floor(clamped * 4 + 0.5) / 4  # nearest quarter, halves up


def short_to_free(expected: int, place: int, field_size: int, rules: Rules) -> float:
    """What the short program adds to (or takes off) each component of the free
    skate: up if she placed better than expected, down if worse."""
    r, places = rules.short_to_free, expected - place
    if abs(places) < r["min_places"]:
        return 0
    points = next((t["points"] for t in r["tiers"] if abs(places) / (field_size - 1) >= t["from"]), 0)
    return points if places > 0 else -points


def program_components(skater: Skater, program: Program, falls: int, rules: Rules, carried: float = 0,
                       marks: dict[str, float] | None = None) -> dict[str, float]:
    """The three components, each 0.25-10, from stats and the program.

    Composition    <- choreography quality and musicality
    Presentation   <- artistry, musicality, familiarity, composure and a little
                      the costume, minus 0.5 per fall
    Skating Skills <- skating skills
    All three rise with her reputation, and move by `carried` (short_to_free)
    and a little by `marks`, the swing of the day (day.py).
    """
    known = component_bonus(skater, rules) + carried
    share = rules.composition
    composition = (program.choreo_quality * share["choreography"] + skater.stat("musicality") * share["musicality"]) / 10
    share = rules.presentation
    presentation = (skater.stat("artistry") * share["artistry"] + skater.stat("musicality") * share["musicality"]
                    + program.familiarity * share["familiarity"] + skater.composure * share["composure"]) / 10 + costume_bonus(skater, program) - 0.5 * falls
    skating_skills = skater.stat("skating_skills") / 10 - 0.25 * falls
    raw = {"Composition": composition, "Presentation": presentation, "Skating Skills": skating_skills}
    return {name: component_mark(value + known + (marks or {}).get(name, 0)) for name, value in raw.items()}


def program_component_score(components: dict[str, float], factor: float) -> float:
    """PCS = sum of the component marks x segment factor."""
    return round2(sum(components.values()) * factor)


# ---------------------------------------------------------------- segment


def segment_score(tes: float, pcs: float, deductions: float) -> float:
    return round2(tes + pcs - deductions)
