"""A competition: the player's skater against her rivals.

Opponents skate the category's programs through the same engine as the player.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from .competition_categories import get_segment_rules, segments_for_category
from .day import Day, roll_day, roll_panel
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
    skater: Skater | None = None  # the rival as the engine sees her at this event
    short_pcs: float | None = None

    @property
    def total(self) -> float:
        return round((self.short or 0) + (self.free or 0), 2)


def skate_rivals(entries: list[Entry], segment: str, event: Event, catalog: dict[str, ElementDef], rules: Rules, category: str,
                 season: str, rng: random.Random, panel: float = 0) -> None:
    """Every opponent skates one segment through the performance engine."""
    executor = AutoExecutor(rng)
    carried = {id(e): short_shift(e, entries, rules) if segment == "free" else 0 for e in entries}
    for e in entries:
        if e.is_player:
            continue
        result = perform_program(e.skater, e.skater.programs[segment], catalog, rules, executor, rng,
                                 segment_rules=get_segment_rules(category, season, segment),
                                 pressure=shortfall(e.skater, event, category, rules), carried=carried[id(e)],
                                 day=roll_day(panel, rules, rng))
        setattr(e, segment, result.total)
        if segment == "short":
            e.short_pcs = result.pcs


def _place(entry: Entry, entries: list[Entry], score: str) -> int | None:
    """Her place by one of the scores of an entry; equal scores share it. None if she has none."""
    hers = getattr(entry, score)
    return None if hers is None else 1 + sum((getattr(e, score) or 0) > hers for e in entries)


def short_shift(entry: Entry, entries: list[Entry], rules: Rules) -> float:
    """How her short program moves her components in the free: the judges expect
    the place of her components in the short, and mark up or down if she did
    better or worse than that. 0 without a short program (Novice)."""
    if entry.short is None or entry.short_pcs is None:
        return 0
    return short_to_free(_place(entry, entries, "short_pcs"), _place(entry, entries, "short"), len(entries), rules)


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
        self.entries = [Entry(r.name, r.club, rival=r, skater=to_skater(r, catalog, rules, category, season, week, rng))
                        for r in field] + [self.player]
        self.panel = roll_panel(rules, rng)  # the same judges for everyone
        self.days: dict[str, Day] = {s: roll_day(self.panel, rules, rng) for s in self.segments}  # hers
        if "short" in self.segments:  # the free waits for everyone's short, see skate_steps
            self._skate_rivals("short")
        self.pressure = shortfall(skater, event, category, rules)  # mentality she is short of here, below 0: to spare
        self.results: dict[str, SegmentResult] = {}
        # What she came with. Changes between the segments count here only.
        self._entered = {s: (list(p.elements), list(p.gaps), p.familiarity) for s, p in skater.programs.items()}

    def skate(self, segment: str) -> SegmentResult:
        """Skate a segment with the competition's executor (terminal, auto)."""
        return drive(self.skate_steps(segment), self.executor)

    def carried(self, segment: str) -> float:
        """What her short program adds to each component of this segment."""
        return short_shift(self.player, self.entries, self.rules) if segment == "free" else 0

    def _skate_rivals(self, segment: str) -> None:
        skate_rivals(self.entries, segment, self.event, self.catalog, self.rules, self.category, self.season, self.rng, self.panel)

    def skate_steps(self, segment: str):
        """Skate a segment step by step (a generator, see engine.skate_program),
        for front ends that answer the engine's requests themselves."""
        if segment == "free":
            self._skate_rivals("free")
        result = yield from skate_program(self.skater, self.skater.programs[segment], self.catalog, self.rules, self.rng,
                                          get_segment_rules(self.category, self.season, segment), self.pressure, self.carried(segment), self.days[segment])
        self.results[segment] = result
        setattr(self.player, segment, result.total)
        if segment == "short":
            self.player.short_pcs = result.pcs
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
        return _place(entry, self.entries, segment)

    def standings(self, after: str) -> list[Entry]:
        """Ranking after 'short' (by short score) or 'free' (by total)."""
        if after == "short":
            return sorted(self.entries, key=lambda e: e.short or 0, reverse=True)
        return sorted(self.entries, key=lambda e: e.total, reverse=True)
