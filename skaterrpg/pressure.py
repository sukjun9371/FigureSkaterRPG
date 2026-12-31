"""Pressure: bigger competitions ask for more mentality (athlete spec D53).

Every event has a mentality it asks for (events.json "mentality", on the Senior
scale; younger categories are asked for less, rules.json "pressure"). A skater
who has it skates as she does at home. Every point she is short costs a little
consistency and makes buttons change or hide more often. Rivals feel it too.
"""

from __future__ import annotations

from .models import Event, Rules, Skater


def mentality_needed(event: Event, category: str, rules: Rules) -> int:
    return max(0, event.mentality - rules.pressure["easier"].get(category, 0))


def shortfall(skater: Skater, event: Event, category: str, rules: Rules) -> float:
    """Points of mentality she is short of what the event asks for (0: none)."""
    return max(0, mentality_needed(event, category, rules) - skater.stats.get("mentality", rules.mentality["neutral"]))


def overwhelmed(skater: Skater, event: Event, category: str, rules: Rules) -> bool:
    """Short by more than the share guess_from of what the event asks for: some buttons have to be guessed."""
    return shortfall(skater, event, category, rules) > rules.pressure["guess_from"] * mentality_needed(event, category, rules)


def consistency_loss(short: float, rules: Rules) -> float:
    return short * rules.pressure["consistency"]


def nerves_boost(short: float, rules: Rules) -> float:
    """Factor on how often buttons change or hide."""
    return 1 + short * rules.pressure["nerves"]
