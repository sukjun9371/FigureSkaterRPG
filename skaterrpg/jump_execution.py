"""Jump-specific technical calls, kept separate from a fall.

The probability curve is a game-balance baseline, not an official ISU
probability model. Jump mastery is the dominant input; general jumping,
Energy, composure, and condition are secondary modifiers.
"""
from __future__ import annotations

import random
from dataclasses import asdict, dataclass

from .capability import skill
from .models import ElementDef, ElementType, Outcome, Skater


@dataclass(frozen=True)
class JumpExecution:
    intended: str
    attempted: str
    performed: str
    rotation_call: str | None
    popped: bool
    fell: bool
    effective_mastery: float

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def summary_outcome(self) -> Outcome:
        if self.fell:
            return Outcome.FALL
        if self.rotation_call in ("<", "<<"):
            return Outcome.UNDER_ROTATED
        if self.rotation_call == "q" or self.popped:
            return Outcome.SHAKY
        return Outcome.CLEAN


def lower_rotation(code: str, catalog: dict[str, ElementDef]) -> ElementDef | None:
    element = catalog[code]
    if not element.is_jump or element.rank <= 1:
        return None
    return next((candidate for candidate in catalog.values()
                 if candidate.is_jump and candidate.family == element.family
                 and candidate.rank == element.rank - 1), None)


def effective_jump_mastery(
    skater: Skater,
    attempted: ElementDef,
    condition_modifier: float = 0.0,
    pressure: float = 50.0,
    after_jump: bool = False,
) -> float:
    """Jump mastery is weighted most heavily; other attributes are modifiers."""
    mastery = skill(skater, attempted, after_jump)
    value = (
        mastery * 0.82
        + skater.stat("jumping") * 0.08
        + skater.energy * 0.05
        + skater.composure * 0.05
        + condition_modifier * 0.15
        - max(0.0, pressure - 50.0) * 0.08
    )
    return max(0.0, min(100.0, value))


def resolve_jump_execution(
    intended_code: str,
    attempted_code: str,
    signal: Outcome,
    skater: Skater,
    catalog: dict[str, ElementDef],
    rng: random.Random,
    condition_modifier: float = 0.0,
    pressure: float = 50.0,
    after_jump: bool = False,  # the second or third jump of a combination
) -> JumpExecution:
    """Resolve pop, rotation call, and fall as distinct execution dimensions.

    The input signal comes from the existing interactive/auto execution
    challenge. A fall signal sets the fall event, but does not force a
    rotation call. The model can also produce q, <, <<, or a pop independently.
    """
    effective = effective_jump_mastery(skater, catalog[attempted_code], condition_modifier, pressure, after_jump)
    lower = lower_rotation(attempted_code, catalog)

    pop_chance = 0.0002 + 0.12 * (1.0 - effective / 100.0) ** 3
    popped = bool(lower and rng.random() < pop_chance)
    rotation_call = None

    if not popped:
        if signal is Outcome.SHAKY:
            rotation_call = "q"
        elif signal is Outcome.UNDER_ROTATED:
            double_call_chance = 0.02 + 0.28 * (1.0 - effective / 100.0)
            rotation_call = "<<" if lower and rng.random() < double_call_chance else "<"
        elif signal is Outcome.CLEAN:
            # Even a well-mastered jump is not mechanically guaranteed perfect.
            q_chance = 0.00001 + 0.0005 * (1.0 - effective / 100.0)
            if rng.random() < q_chance:
                rotation_call = "q"
        else:  # a fall is independent of the rotation call
            q_chance = 0.015 + 0.08 * (1.0 - effective / 100.0)
            under_chance = 0.01 + 0.05 * (1.0 - effective / 100.0)
            draw = rng.random()
            if draw < q_chance:
                rotation_call = "q"
            elif draw < q_chance + under_chance:
                rotation_call = "<<" if lower and rng.random() < 0.2 else "<"

    performed = lower.code if popped and lower else attempted_code
    return JumpExecution(
        intended=intended_code,
        attempted=attempted_code,
        performed=performed,
        rotation_call=rotation_call,
        popped=popped,
        fell=signal is Outcome.FALL,
        effective_mastery=round(effective, 2),
    )
