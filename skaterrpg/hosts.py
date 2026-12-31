"""Names of the events in a series: other hosts each season (events.json "hosts").

Drawn from the skater and the season, so the same career always gets the same
hosts and nothing has to be saved. Only the names change here; the weeks are
drawn in schedule.py.
"""

from __future__ import annotations

import random
from dataclasses import replace

from .data_loader import load_events, load_hosts, load_hosts_in_order
from .models import Event


def season_events(skater_name: str, season: int) -> dict[str, Event]:
    """Every event by id, with this season's hosts. No host appears twice."""
    events = {e.id: e for e in load_events()}
    for entry, names in load_hosts().items():
        series = [e for e in events.values() if e.entry == entry]
        drawn = random.Random(f"{entry} {skater_name} {season}").sample(names, len(series))
        if entry in load_hosts_in_order():
            drawn.sort(key=names.index)
        for event, name in zip(series, drawn):
            events[event.id] = replace(event, name=name)
    return events
