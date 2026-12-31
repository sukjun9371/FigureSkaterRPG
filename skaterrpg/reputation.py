"""Reputation (0-100): how well judges know her. It raises all three components.

She earns it with good placings; bigger events give more. Small events and the
younger categories only take her so far (rules.json "reputation"). It fades a
little at the end of every season, so a champion has to keep skating well.
"""

from __future__ import annotations

from .models import Event, Rules, Skater


def component_bonus(skater: Skater, rules: Rules) -> float:
    """What her name adds to each component mark (0-10 scale)."""
    return rules.reputation["component_bonus"] * skater.reputation / 100


def reputation_gain(reputation: int, event: Event, category: str, place: int, field_size: int, rules: Rules) -> int:
    """Points for a placing. Less the closer she is to what this level and
    category can give; nothing once she is there. A bad result costs nothing."""
    r = rules.reputation
    top = min(r["level_limit"][event.tier], r["category_limit"][category])
    if reputation >= top:
        return 0
    if place <= len(r["podium"]):
        share = r["podium"][place - 1]
    else:
        share = r["top_half"] if place <= field_size / 2 else r["others"]
    gain = round(r["level_points"][event.tier] * event.prestige * share * (1 - reputation / top))
    return min(top - reputation, max(gain, 1 if share >= r["top_half"] else 0))


def fade(reputation: int, rules: Rules) -> int:
    """After a season."""
    return round(reputation * rules.reputation["season_keep"])


def from_history(history: list[dict], season: int, events: dict[str, Event], rules: Rules) -> int:
    """What her results so far would have earned, for careers from before reputation."""
    value, at = 0, 1
    for h in history:
        while at < h["season"]:
            value, at = fade(value, rules), at + 1
        if h["event"] in events:
            value += reputation_gain(value, events[h["event"]], h.get("category", "senior"), h["place"], h["of"], rules)
    while at < season:
        value, at = fade(value, rules), at + 1
    return value
