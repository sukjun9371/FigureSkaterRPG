"""Reputation (0-100): how well judges know her. It raises all three components.

She earns it with good placings; bigger events give more. Small events and the
younger categories only take her so far (rules.json "reputation"). It fades a
little at the end of every season, so a champion has to keep skating well,
and more after a bad season.
"""

from __future__ import annotations

from .models import Event, Rules, Skater


def component_bonus(skater: Skater, rules: Rules) -> float:
    """What her name adds to each component mark (0-10 scale)."""
    return rules.reputation["component_bonus"] * skater.reputation / 100


def reputation_gain(reputation: int, event: Event, category: str, place: int, field_size: int, rules: Rules) -> int:
    """Points for a placing. Less the closer she is to what this level and
    category can give; nothing once she is there. One bad result costs nothing, a bad season does (season_end)."""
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


FINALS = ("jgp_final", "gp_final")  # getting there is a success, even in last place


def season_form(results: list[dict], events: dict[str, Event], rules: Rules) -> float | None:
    """How far down the field she finished on average, 0 (always won) to 1 (always
    last). Local events and finals don't count. None: too few events to judge."""
    r = rules.reputation["bad_season"]
    places = [(h["place"] - 1) / (h["of"] - 1) for h in results
              if h["of"] > 1 and h["event"] in events and events[h["event"]].tier >= 1 and events[h["event"]].entry not in FINALS]
    return sum(places) / len(places) if len(places) >= r["events"] else None


def season_end(reputation: int, results: list[dict], events: dict[str, Event], rules: Rules) -> tuple[int, str]:
    """Her reputation after a season, and what to say if a bad season cost her some."""
    kept, form = fade(reputation, rules), season_form(results, events, rules)
    worst = next((t for t in rules.reputation["bad_season"]["tiers"] if form is not None and form >= t["from"]), None)
    if worst is None:
        return kept, ""
    after = round(kept * (1 - worst["lose"]))
    return after, f"{worst['text']} Reputation {reputation} to {after}." if after < kept else ""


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
