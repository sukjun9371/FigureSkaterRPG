"""Where the Grand Prix events are held: other hosts each season (events.json "hosts").

Drawn from the skater and the season, so the same career always gets the same
hosts and nothing has to be saved. Only the names change, not the weeks or the
strength of the events.
"""

from __future__ import annotations

import random
from dataclasses import replace

from .data_loader import load_events, load_hosts
from .models import Event


def season_events(skater_name: str, season: int) -> dict[str, Event]:
    """Every event by id, with this season's hosts. No host appears twice."""
    events = {e.id: e for e in load_events()}
    for entry, names in load_hosts().items():
        series = [e for e in events.values() if e.entry == entry]
        for event, name in zip(series, random.Random(f"{entry} {skater_name} {season}").sample(names, len(series))):
            events[event.id] = replace(event, name=name)
    return events
