"""Small surprises between weeks: a cold, a good weekend, a visiting coach.

The list, its chances and effects are in data/week_events.json.
"""

from __future__ import annotations

import random

from .data_loader import load_week_events
from .models import ATTRIBUTES, Skater


def _points(value: int) -> str:
    return f"+{value}" if value > 0 else str(value)


def apply_effect(skater: Skater, effect: dict[str, int]) -> list[str]:
    """Change the skater; returns what really changed, e.g. ["energy -8"]."""
    changed = []
    for name, points in effect.items():
        if name == "familiarity":
            for program in skater.programs.values():
                program.familiarity = max(0, min(100, program.familiarity + points))
            changed.append(f"familiarity {_points(points)}")
            continue
        if name in ATTRIBUTES:
            before = skater.stat(name)
            after = max(before, min(skater.potential_of(name), before + points))
            skater.stats[name] = after
        else:
            before = getattr(skater, name)
            after = max(0, min(100, before + points))
            setattr(skater, name, after)
        if after != before:
            changed.append(f"{name.replace('_', ' ')} {_points(after - before)}")
    return changed


def week_event(skater: Skater, rng: random.Random) -> list[str]:
    """Maybe something happens this week. Returns news lines."""
    data = load_week_events()
    if rng.random() >= data["chance"]:
        return []
    event = rng.choices(data["events"], [e["weight"] for e in data["events"]])[0]
    changed = apply_effect(skater, event["effect"])
    return [event["text"] + (f" ({', '.join(changed)})" if changed else "")]
