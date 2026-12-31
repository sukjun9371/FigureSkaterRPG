"""Which competitions a season has, and when: a little different every year.

data/calendar.json "competitions" lists every event that can take place. One
with "week" is always then. One with "weeks" gets one of those that is still
free, "chance" says how often it is held at all, and "every"/"after" makes it
come back only every so many years (the Olympics). Drawn from the skater and
the season, like the hosts (hosts.py), so nothing has to be saved.
"""

from __future__ import annotations

import random

from .data_loader import load_events


def is_held(comp: dict, start_year: int) -> bool:
    """False only for events that skip years."""
    return (start_year - comp.get("after", 0)) % comp.get("every", 1) == 0


def seasons_until(event_id: str, calendar: dict, start_year: int) -> int:
    """0 if the event is held in the season that began in start_year."""
    comp = next(c for c in calendar["all_competitions"] if c["event"] == event_id)
    return next(n for n in range(comp.get("every", 1)) if is_held(comp, start_year + n))


def season_calendar(calendar: dict, skater_name: str, season: int, start_year: int) -> dict:
    """The calendar with this season's competitions, each in its week.
    No two events that are open to the same category share a week."""
    rng = random.Random(f"schedule {skater_name} {season}")
    open_to = {e.id: e.categories for e in load_events()}
    held = [c for c in calendar["competitions"] if is_held(c, start_year)]
    drawn = [{"week": c["week"], "event": c["event"]} for c in held if "week" in c]
    for comp in (c for c in held if "weeks" in c):
        if rng.random() >= comp.get("chance", 1):
            continue
        taken = {d["week"] for d in drawn if set(open_to[d["event"]]) & set(open_to[comp["event"]])}
        free = [w for w in comp["weeks"] if w not in taken]
        if free:
            drawn.append({"week": rng.choice(free), "event": comp["event"]})
    return _with(calendar, drawn)


def standard_calendar(calendar: dict) -> dict:
    """The fixed weeks every season had before save format 10."""
    return _with(calendar, calendar["standard_competitions"])


def _with(calendar: dict, competitions: list[dict]) -> dict:
    return {**calendar, "competitions": sorted(competitions, key=lambda c: c["week"]), "all_competitions": calendar["competitions"]}
