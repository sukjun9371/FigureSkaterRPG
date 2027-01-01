"""How a competition day goes: small swings that training doesn't control (athlete spec D56).

    form     each skater, each segment: a little more or less consistent than usual
    panel    each competition: judges a touch generous or strict with GOE, the same for everyone
    marks    each skater, each segment: her components a little up or down, mostly together

They average out to nothing, so over a season the trend is her training.
Numbers in rules.json "day"; form and marks are normal spreads, cut at twice the spread.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .models import Rules

COMPONENTS = ("Composition", "Presentation", "Skating Skills")


@dataclass(frozen=True)
class Day:
    form: float = 0  # points of consistency
    goe: float = 0  # steps on every clean element, from the panel
    marks: dict[str, float] = field(default_factory=dict)  # on each component


def _swing(spread: float, rng: random.Random) -> float:
    return max(-2 * spread, min(2 * spread, rng.gauss(0, spread)))


def roll_panel(rules: Rules, rng: random.Random) -> float:
    return rng.uniform(-1, 1) * rules.day["panel"]


def roll_day(panel: float, rules: Rules, rng: random.Random) -> Day:
    d = rules.day
    liked = _swing(d["marks"], rng)
    return Day(_swing(d["form"], rng), panel, {c: liked + _swing(d["marks"] / 2, rng) for c in COMPONENTS})


def feeling(day: Day, rules: Rules) -> str:
    """"sharp", "off" or "" for an ordinary day."""
    return "sharp" if day.form >= rules.day["form"] else "off" if day.form <= -rules.day["form"] else ""
