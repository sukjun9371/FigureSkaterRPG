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
from .rivals import Rival, build_field, to_skater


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


def skate_field(field: list[Rival], event_week: int, catalog: dict[str, ElementDef], rules: Rules, category: str,
                season: str, rng: random.Random) -> list[Entry]:
    """Every opponent skates her programs through the performance engine."""
    entries = []
    executor = AutoExecutor(rng)
    for rival in field:
        skater = to_skater(rival, catalog, rules, category, season, event_week, rng)
        scores = {segment: perform_program(skater, skater.programs[segment], catalog, rules, executor, rng,
                                           segment_rules=get_segment_rules(category, season, segment)).total
                  for segment in segments_for_category(category)}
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
        self.entries = skate_field(field, week, catalog, rules, category, season, rng) + [self.player]
        self.results: dict[str, SegmentResult] = {}

    def skate(self, segment: str) -> SegmentResult:
        """Skate a segment with the competition's executor (terminal, auto)."""
        return drive(self.skate_steps(segment), self.executor)

    def skate_steps(self, segment: str):
        """Skate a segment step by step (a generator, see engine.skate_program),
        for front ends that answer the engine's requests themselves."""
        result = yield from skate_program(self.skater, self.skater.programs[segment], self.catalog, self.rules, self.rng,
                                          get_segment_rules(self.category, self.season, segment))
        self.results[segment] = result
        setattr(self.player, segment, result.total)
        return result

    def standings(self, after: str) -> list[Entry]:
        """Ranking after 'short' (by short score) or 'free' (by total)."""
        if after == "short":
            return sorted(self.entries, key=lambda e: e.short or 0, reverse=True)
        return sorted(self.entries, key=lambda e: e.total, reverse=True)
