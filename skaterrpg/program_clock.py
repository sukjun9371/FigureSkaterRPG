"""When each element of a program starts, and which jumps earn the second-half bonus.

The music fixes the timing: elements start where the choreography puts them,
so start times come from the planned program and don't move when a jump is
popped, skipped or tagged on. Each kind of element takes a set number of
seconds (rules.json "program_timing"); the rest of the time is shared equally
as skating between elements.

ISU Rule 353 (2026-27): in Junior and Senior, the base value (not the GOE) of
the last jump element started in the second half of the short program, and of
the last three in the free skating, is multiplied by 1.1. A combination is one
jump element. The second half starts in the middle of the required time,
without the +-10 seconds.
"""

from __future__ import annotations

from .models import ElementDef, ElementType, Rules


def _seconds(entry: str, catalog: dict[str, ElementDef], timing: dict[str, float]) -> float:
    parts = entry.split("+")
    kind = catalog[parts[0]].type
    return timing[kind.value] + timing["extra_jump"] * (len(parts) - 1)


def element_starts(elements: list[str], catalog: dict[str, ElementDef], duration: float, rules: Rules) -> list[float]:
    """Start time in seconds of each planned element."""
    lengths = [_seconds(e, catalog, rules.program_timing) for e in elements]
    gap = max(0.0, duration - sum(lengths)) / (len(elements) + 1)
    starts, now = [], gap
    for length in lengths:
        starts.append(round(now, 2))
        now += length + gap
    return starts


def bonus_positions(elements: list[str], starts: list[float], catalog: dict[str, ElementDef],
                    segment_rules: dict | None) -> set[int]:
    """Positions of the jump elements whose base value gets the second-half factor."""
    bonus = (segment_rules or {}).get("second_half_bonus")
    if not bonus:
        return set()
    midpoint = segment_rules["duration_seconds"] / 2
    late = [i for i, e in enumerate(elements)
            if catalog[e.split("+")[0]].type is ElementType.JUMP and starts[i] >= midpoint]
    return set(late[-bonus["jump_elements"]:])


def program_clock(elements: list[str], catalog: dict[str, ElementDef], rules: Rules,
                  segment_rules: dict | None) -> tuple[list[float | None], set[int]]:
    """(start time per element, positions with the bonus). No duration known: no times, no bonus."""
    if not segment_rules or not segment_rules.get("duration_seconds"):
        return [None] * len(elements), set()
    starts = element_starts(elements, catalog, segment_rules["duration_seconds"], rules)
    return starts, bonus_positions(elements, starts, catalog, segment_rules)


def arrange_for_bonus(elements: list[str], catalog: dict[str, ElementDef], rules: Rules,
                      segment_rules: dict | None) -> list[str]:
    """Reorder a generated layout so its last jump elements start in the second half.

    Jumps keep their order; just enough spins and sequences move in front of the
    late ones. Without a bonus rule (Novice) the order is left alone.
    """
    bonus = (segment_rules or {}).get("second_half_bonus")
    if not bonus:
        return list(elements)
    jumps = [e for e in elements if catalog[e.split("+")[0]].is_jump]
    others = [e for e in elements if not catalog[e.split("+")[0]].is_jump]
    late = min(bonus["jump_elements"], len(jumps))
    early, last = jumps[: len(jumps) - late], jumps[len(jumps) - late:]
    for moved in range(len(others) + 1):
        layout = early + others[:moved] + last + others[moved:]
        if len(program_clock(layout, catalog, rules, segment_rules)[1]) == late:
            return layout
    return layout
