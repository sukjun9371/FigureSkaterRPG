"""A competition: the player's skater against her rivals.

Opponents skate the category's programs through the same engine as the player.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from .competition_categories import get_segment_rules, segments_for_category
from .engine import Executor, drive, perform_program, skate_program
from .minigame import AutoExecutor
from .models import ElementDef, Event, Rules, SegmentResult, Skater
from .pressure import shortfall
from .rivals import Rival, build_field, to_skater
from .scoring import short_to_free


@dataclass
class Entry:
    name: str
    club: str
    short: float | None = None
    free: float | None = None
    is_player: bool = False
    rival: Rival | None = None  # None for the player

    @property
    def total(self) -> float:
        return round((self.short or 0) + (self.free or 0), 2)


def skate_field(field: list[Rival], event: Event, event_week: int, catalog: dict[str, ElementDef], rules: Rules, category: str,
                season: str, rng: random.Random) -> list[Entry]:
    """Every opponent skates her programs through the performance engine."""
    entries = []
    executor = AutoExecutor(rng)
    for rival in field:
        skater = to_skater(rival, catalog, rules, category, season, event_week, rng)
        results = {}
        for segment in segments_for_category(category):  # the short first: a bad one follows her into the free
            results[segment] = perform_program(skater, skater.programs[segment], catalog, rules, executor, rng,
                                               segment_rules=get_segment_rules(category, season, segment),
                                               pressure=shortfall(skater, event, category, rules),
                                               carried=short_to_free(results.get("short"), rules))
        scores = {segment: r.total for segment, r in results.items()}
        entries.append(Entry(rival.name, rival.club, scores.get("short"), scores["free"], rival=rival))
    return entries


class Competition:
    def __init__(
        self,
        event: Event,
        skater: Skater,
        catalog: dict[str, ElementDef],
        rules: Rules,
        executor: Executor,
        names: dict[str, list[str]],
        rng: random.Random,
        category: str = "senior",
        season: str = "2026-27",
        pool: list[Rival] | None = None,  # rivals she has met before (Career.rivals); not changed here
        week: int = 14,  # week of the season: programs get more familiar as it goes on
    ):
        self.event = event
        self.category, self.season = category, season
        self.segments = segments_for_category(category)
        self.skater = skater
        self.catalog = catalog
        self.rules = rules
        self.executor = executor
        self.rng = rng
        self.player = Entry(skater.name, skater.club, is_player=True)
        field = build_field(pool or [], event, category, skater.name, names, catalog, rules, rng)
        self.entries = skate_field(field, event, week, catalog, rules, category, season, rng) + [self.player]
        self.pressure = shortfall(skater, event, category, rules)  # mentality she is short of here
        self.results: dict[str, SegmentResult] = {}
        # What she came with. Changes between the segments count here only.
        self._entered = {s: (list(p.elements), list(p.gaps), p.familiarity) for s, p in skater.programs.items()}

    def skate(self, segment: str) -> SegmentResult:
        """Skate a segment with the competition's executor (terminal, auto)."""
        return drive(self.skate_steps(segment), self.executor)

    def carried(self, segment: str) -> float:
        """What her short program takes off each component of this segment."""
        return short_to_free(self.results.get("short"), self.rules) if segment == "free" else 0

    def skate_steps(self, segment: str):
        """Skate a segment step by step (a generator, see engine.skate_program),
        for front ends that answer the engine's requests themselves."""
        result = yield from skate_program(self.skater, self.skater.programs[segment], self.catalog, self.rules, self.rng,
                                          get_segment_rules(self.category, self.season, segment), self.pressure, self.carried(segment))
        self.results[segment] = result
        setattr(self.player, segment, result.total)
        return result

    def marks(self) -> dict[str, dict]:
        """Her TES and PCS in every segment, for the career record."""
        return {segment: {"tes": r.tes, "pcs": r.pcs} for segment, r in self.results.items()}

    def restore_programs(self) -> bool:
        """After the event: her programs are again as she entered them. True if one had been changed."""
        changed = False
        for segment, (elements, gaps, familiarity) in self._entered.items():
            p = self.skater.programs[segment]
            changed |= p.elements != elements
            p.elements, p.gaps, p.familiarity = list(elements), list(gaps), familiarity
        return changed

    def situation(self) -> str:
        """Where she stands after the short program, to decide what the free skate needs."""
        order = self.standings("short")
        at = next(i for i, e in enumerate(order) if e.is_player)
        gap = lambda i: f"{abs((order[i].short or 0) - (order[at].short or 0)):.2f}"  # noqa: E731
        parts = [] if at == 0 else [f"{gap(0)} behind the leader"]
        if at > 2:
            parts.append(f"{gap(2)} behind third place")
        if at + 1 < len(order):
            parts.append(f"{gap(at + 1)} ahead of place {at + 2}")
        return f"Place {at + 1} after the short: {', '.join(parts)}."

    def segment_place(self, entry: Entry, segment: str) -> int | None:
        """Her place in one segment alone; equal scores share it. None if it wasn't skated."""
        score = getattr(entry, segment)
        if score is None:
            return None
        return 1 + sum((getattr(e, segment) or 0) > score for e in self.entries)

    def standings(self, after: str) -> list[Entry]:
        """Ranking after 'short' (by short score) or 'free' (by total)."""
        if after == "short":
            return sorted(self.entries, key=lambda e: e.short or 0, reverse=True)
        return sorted(self.entries, key=lambda e: e.total, reverse=True)
