"""A career: one skater moving week by week through seasons.

The calendar (data/calendar.json) says when competitions are; the season plan
(season_plan.py) says which of them she is in. Weeks up to "off_season_until"
are the off-season (training only). In a week with a competition she has
entered she competes (or withdraws and rests) and cannot train.

Saved as JSON in saves/career.json (ignored by git). Every save carries a
format version; older saves are upgraded on load (migrate_save) without
lowering anything the skater already has.

    version 1  (no "version" field) fatigue, stats only
    version 2  energy replaces fatigue (energy = 100 - fatigue), per-attribute potential
    version 3  competition category and season year
    version 4  Competitive Judgment
    version 5  season plan: chosen competitions and what her results have earned
    version 6  rivals: the opponents she has met
    version 7  eight attributes, two training sessions a week
    version 8  reputation, and limits that training can raise
    version 9  the club and its money
"""

from __future__ import annotations

import copy
import json
import random
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .club import Club, new_club, settle
from .condition import roll_condition
from .competition_categories import (DEFAULT_SEASON_START_YEAR, eligible_categories, recommended_category, validate_category_choice)
from .data_loader import load_events, load_rules, skater_from_dict, skater_to_dict
from .models import Rules, Skater
from .reputation import fade, from_history, reputation_gain
from .rivals import Rival, new_season, rival_to_dict
from .training import weekly_recovery
from .week_events import week_event

SAVE_PATH = Path(__file__).resolve().parent.parent / "saves" / "career.json"
SAVE_VERSION = 9

# States of a season-plan entry (season_plan.py) that mean she competes that week.
ENTERED = ("registered", "assigned", "accepted", "qualified", "selected")

# Potentials of the three preset skaters that version-1 saves could hold. The
# presets are gone from the game, but their saves still upgrade with them.
LEGACY_POTENTIAL = {
    "Mira Solberg": {"skating": 75, "jumping": 76, "spinning": 72, "footwork": 66, "artistry": 78, "stamina": 75},
    "Ines Falk": {"skating": 82, "jumping": 72, "spinning": 90, "footwork": 88, "artistry": 92, "stamina": 80},
    "Rin Tamm": {"skating": 80, "jumping": 97, "spinning": 70, "footwork": 70, "artistry": 72, "stamina": 78},
}


@dataclass
class Career:
    skater: Skater
    season: int = 1
    week: int = 1
    history: list[dict] = field(default_factory=list)  # one entry per competition skated
    category: str = "senior"
    season_start_year: int = DEFAULT_SEASON_START_YEAR
    category_locked: bool = True
    plan: dict[str, str] = field(default_factory=dict)  # event id -> state, see season_plan.py
    earned: dict = field(default_factory=dict)  # what results have given her this season
    sessions: list[str] = field(default_factory=list)  # report lines of this week's training sessions so far
    rivals: list[Rival] = field(default_factory=list)  # active opponents she has met
    retired_rivals: list[Rival] = field(default_factory=list)
    club: Club = None  # money and what else outlasts a skater; a new one if not given
    plan_ready: bool = False  # she has a season plan (chosen at the start of the season)

    def __post_init__(self) -> None:
        if self.club is None:
            self.club = new_club(self.skater.club)

    # -- calendar

    def competition_this_week(self, calendar: dict) -> str | None:
        """Event id if she is entered in a competition this week."""
        for comp in calendar["competitions"]:
            if comp["week"] == self.week and self.plan.get(comp["event"]) in ENTERED:
                return comp["event"]
        return None

    def next_competition(self, calendar: dict) -> tuple[int, str] | None:
        """(week, event id) of the next competition she is entered in, this week included."""
        upcoming = [c for c in calendar["competitions"]
                    if c["week"] >= self.week and self.plan.get(c["event"]) in ENTERED]
        if not upcoming:
            return None
        first = min(upcoming, key=lambda c: c["week"])
        return first["week"], first["event"]

    def is_off_season(self, calendar: dict) -> bool:
        return self.week <= calendar["off_season_until"]

    def can_train(self, calendar: dict) -> bool:
        return self.competition_this_week(calendar) is None and self.category_locked

    def choose_category(self, category: str) -> None:
        """Choose an age-eligible category for this season; locked until rollover."""
        self.category = validate_category_choice(category, self.skater.age)
        self.category_locked = True

    # -- progress

    def record(self, event_id: str, place: int, field_size: int, total: float) -> list[str]:
        """Note a result. Returns news lines."""
        # Competition experience improves decision quality with diminishing returns.
        if self.skater.competitive_judgment < 90:
            self.skater.competitive_judgment += max(1, (90 - self.skater.competitive_judgment) // 25)
        self.history.append(
            {"season": self.season, "week": self.week, "event": event_id, "place": place, "of": field_size, "total": total,
             "category": self.category}
        )
        event = {e.id: e for e in load_events()}.get(event_id)
        gain = reputation_gain(self.skater.reputation, event, self.category, place, field_size, load_rules()) if event else 0
        self.skater.reputation += gain
        news = [f"Reputation +{gain}, now {self.skater.reputation}."] if gain else []
        return news + (settle(self.club, event_id, event.name, place, self.season, self.week) if event else [])

    def season_results(self, season: int | None = None) -> list[dict]:
        season = self.season if season is None else season
        return [h for h in self.history if h["season"] == season]

    def finish_session(self, report: str, rules: Rules) -> bool:
        """Note a training session; True when the week's sessions are used up."""
        self.sessions.append(report)
        return len(self.sessions) >= rules.training["sessions_per_week"]

    def finish_week(self, calendar: dict, rules: Rules, rng: random.Random) -> list[str]:
        """End the week: a little Energy comes back, move on, roll next week's
        condition. Starts a new season after the last week. Returns news lines."""
        weekly_recovery(self.skater, rules)
        news = week_event(self.skater, rng)
        self.sessions = []
        self.week += 1
        if self.week > calendar["season_weeks"]:
            self.season += 1
            self.week = 1
            self.skater.age += 1
            self.skater.reputation = fade(self.skater.reputation, rules)
            self.season_start_year += 1
            self.plan, self.earned, self.plan_ready = {}, {}, False
            self.rivals, retired = new_season(self.rivals, {e.id: e for e in load_events()}, self.season - 1, rng)
            known = sorted((r for r in retired if r.met >= 2), key=lambda r: -r.met)
            self.retired_rivals += known  # one-time opponents are forgotten
            if known:
                news.append(f"Retired: {', '.join(r.name for r in known[:3])}{' and others' if len(known) > 3 else ''}.")
            self.category_locked = False  # player chooses again at the new season boundary
            news.append(f"Season {self.season - 1} is over. {self.skater.name} is now {self.skater.age}.")
        roll_condition(self.skater, rules, rng)
        return news

    # -- saving

    def to_dict(self) -> dict:
        return {
            "version": SAVE_VERSION,
            "season": self.season,
            "week": self.week,
            "history": self.history,
            "category": self.category,
            "season_start_year": self.season_start_year,
            "category_locked": self.category_locked,
            "plan": self.plan,
            "earned": self.earned,
            "plan_ready": self.plan_ready,
            "sessions": self.sessions,
            "rivals": [rival_to_dict(r) for r in self.rivals],
            "retired_rivals": [rival_to_dict(r) for r in self.retired_rivals],
            "club": asdict(self.club),
            "skater": skater_to_dict(self.skater),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Career":
        data = migrate_save(data)
        return cls(skater=skater_from_dict(data["skater"]), season=data["season"], week=data["week"],
                   history=data["history"], category=data["category"],
                   season_start_year=data["season_start_year"], category_locked=data["category_locked"],
                   plan=data["plan"], earned=data["earned"], plan_ready=data["plan_ready"],
                   sessions=data["sessions"], club=Club(**data["club"]),
                   rivals=[Rival(**r) for r in data["rivals"]],
                   retired_rivals=[Rival(**r) for r in data["retired_rivals"]])


# ---------------------------------------------------------------- save upgrades


def migrate_save(data: dict) -> dict:
    """Upgrade a save to SAVE_VERSION, one version at a time. Returns a copy."""
    data = copy.deepcopy(data)
    version = data.get("version", 1)
    if version > SAVE_VERSION:
        raise ValueError(f"This save is from a newer version of the game (format {version}).")
    if version < 2:
        _v1_to_v2(data)
        version = 2
    if version < 3:
        _v2_to_v3(data)
        version = 3
    if version < 4:
        _v3_to_v4(data)
        version = 4
    if version < 5:
        _v4_to_v5(data)
        version = 5
    if version < 6:
        data.setdefault("rivals", [])  # rivals appear from her next competition on
        data.setdefault("retired_rivals", [])
        version = 6
    if version < 7:
        _v6_to_v7(data)
        version = 7
    if version < 8:  # her results so far count
        data["skater"]["reputation"] = from_history(data["history"], data["season"], {e.id: e for e in load_events()}, load_rules())
        version = 8
    if version < 9:  # an earlier career starts with a new club's funds
        data["club"] = asdict(new_club(data["skater"].get("club", "")))
    data["version"] = SAVE_VERSION
    return data


def _v1_to_v2(data: dict) -> None:
    """Fatigue becomes Energy (100 - fatigue). Potential is added: the old
    preset skater's potential if she is one of them, and never below her
    current attributes, so nothing she has is lowered."""
    skater = data["skater"]
    if "fatigue" in skater:
        skater["energy"] = 100 - skater.pop("fatigue")
    skater.setdefault("energy", 100)
    if not skater.get("potential"):
        start = LEGACY_POTENTIAL.get(skater["name"], {})
        skater["potential"] = {k: max(v, start.get(k, v)) for k, v in skater["stats"].items()}


def _v2_to_v3(data: dict) -> None:
    """Add season/category state without changing an existing skater."""
    age = int(data["skater"]["age"])
    data.setdefault("season_start_year", DEFAULT_SEASON_START_YEAR + int(data.get("season", 1)) - 1)
    data.setdefault("category", recommended_category(age))
    data.setdefault("category_locked", True)
    if data["category"] not in eligible_categories(age):
        data["category"] = recommended_category(age)



def _v3_to_v4(data: dict) -> None:
    """Add the AI-only decision-quality attribute to older skater saves."""
    data["skater"].setdefault("competitive_judgment", 50)


def _v4_to_v5(data: dict) -> None:
    """Add the season plan. The player chooses it when the save is opened. A
    season already under way keeps Nationals open, since there was no
    Regionals rule when it started."""
    data.setdefault("plan", {})
    data.setdefault("earned", {"nationals": True} if data["week"] > 1 else {})
    data.setdefault("plan_ready", False)


def _v6_to_v7(data: dict) -> None:
    """Skating becomes Skating Skills with the same value. Musicality starts
    equal to Artistry, so her Presentation marks stay the same, with at least
    10 points of room to train. Mentality
    starts at the neutral 50, so mistakes affect her as before, with an
    average recruit's potential. The new choreographic spin starts as trained
    as her choreographic sequence."""
    data.setdefault("sessions", [])
    skater = data["skater"]
    skills = skater.setdefault("consistency", {})
    skills.setdefault("ChSp1", skills.get("ChSq1", 0))
    people = [skater["stats"], skater["potential"]]
    people += [r["potential"] for r in data["rivals"] + data["retired_rivals"]]
    for values in people:
        if "skating" in values:
            values["skating_skills"] = values.pop("skating")
        values.setdefault("musicality", values.get("artistry", 50))
        values.setdefault("mentality", 50 if values is skater["stats"] else 70)
    room = min(99, skater["stats"]["musicality"] + 10)  # older skaters are at their potential elsewhere
    skater["potential"]["musicality"] = max(skater["potential"]["musicality"], room)


def new_career(skater: Skater, rules: Rules, rng: random.Random, category: str | None = None) -> Career:
    chosen = validate_category_choice(category or recommended_category(skater.age), skater.age)
    career = Career(skater, category=chosen)
    roll_condition(skater, rules, rng)
    return career


def save_career(career: Career, path: Path = SAVE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(career.to_dict(), indent=2), encoding="utf-8")


def load_career(path: Path = SAVE_PATH) -> Career | None:
    if not path.exists():
        return None
    return Career.from_dict(json.loads(path.read_text(encoding="utf-8")))
