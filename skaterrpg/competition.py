"""A competition: the player's skater against a generated field.

Opponents skate the category's programs through the same engine as the player.
"""

from __future__ import annotations

import copy
import random
from dataclasses import dataclass

from .capability import fill_ladders
from .competition_categories import get_segment_rules, programs_for_category, segments_for_category
from .engine import Executor, drive, perform_program, skate_program
from .minigame import AutoExecutor
from .models import ElementDef, Event, Rules, SegmentResult, Skater

SHORT_SHARE = 0.35  # roughly how much of a total comes from the short program


@dataclass
class Entry:
    name: str
    club: str
    short: float | None = None
    free: float | None = None
    is_player: bool = False

    @property
    def total(self) -> float:
        return round((self.short or 0) + (self.free or 0), 2)


def generate_field(
    event: Event,
    names: dict[str, list[str]],
    rng: random.Random,
    player: Skater | None = None,
    catalog: dict[str, ElementDef] | None = None,
    rules: Rules | None = None,
    category: str = "senior",
    season: str = "2026-27",
) -> list[Entry]:
    """Generate opponents and simulate them through the same performance engine.

    Opponents are built around the player's current competitive level, then
    vary in technical attributes, element mastery, composure, and Judgment.
    Judgment affects only their AutoExecutor decisions, never their scores
    directly. The old score-roll path remains for isolated callers without
    a player context.
    """
    if player is None or catalog is None or rules is None:
        entries = []
        used: set[str] = set()
        winner_total = event.winning_total * rng.uniform(0.95, 1.05)
        for i in range(event.field_size - 1):
            while True:
                name = f"{rng.choice(names['first'])} {rng.choice(names['last'])}"
                if name not in used:
                    used.add(name)
                    break
            total = winner_total if i == 0 else winner_total * rng.uniform(0.55, 0.98)
            short_part = total * rng.uniform(SHORT_SHARE - 0.03, SHORT_SHARE + 0.03)
            entries.append(Entry(name, rng.choice(names["clubs"]), round(short_part, 2), round(total - short_part, 2)))
        return entries

    entries = []
    used: set[str] = {player.name}
    age_ranges = {"novice": (12, 15), "junior": (13, 18), "senior": (17, 23)}
    min_age, max_age = age_ranges[category]
    for _ in range(event.field_size - 1):
        while True:
            name = f"{rng.choice(names['first'])} {rng.choice(names['last'])}"
            if name not in used:
                used.add(name)
                break
        club = rng.choice(names["clubs"])
        ai = copy.deepcopy(player)
        ai.name, ai.club, ai.age = name, club, rng.randint(min_age, max_age)
        ai.stats = {key: max(15, min(95, round(value + rng.gauss(0, 9)))) for key, value in player.stats.items()}
        ai.potential = dict(ai.stats)
        ai.composure = max(20, min(90, round(player.composure + rng.gauss(0, 12))))
        ai.energy = rng.randint(75, 100)
        ai.condition = "Normal"
        ai.competitive_judgment = max(15, min(95, round(rng.gauss(50, 15))))
        ai.consistency = {
            code: max(0, min(100, round(value + rng.gauss(0, 14))))
            for code, value in player.consistency.items()
        }
        fill_ladders(ai, catalog)
        ai.programs = programs_for_category(ai, catalog, rules, category, season)
        executor = AutoExecutor(rng)
        short_score = None
        if category != "novice":
            short_score = perform_program(ai, ai.programs["short"], catalog, rules, executor, rng,
                                          segment_rules=get_segment_rules(category, season, "short")).total
        free_score = perform_program(ai, ai.programs["free"], catalog, rules, executor, rng,
                                     segment_rules=get_segment_rules(category, season, "free")).total
        entries.append(Entry(name, club, short_score, free_score))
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
        self.entries = generate_field(event, names, rng, skater, catalog, rules, category, season) + [self.player]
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
