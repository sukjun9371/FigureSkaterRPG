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
    version 9  the club: money, upgrades, reputation; choreography limits and costumes
    version 10 jumps in combination as a skill of their own, jump quality, programs chosen at the start of a season
    version 11 the Junior short program keeps rotating after 2029-30; one mastery per spin
    version 12 injuries
    version 13 TES and PCS of every result (earlier results have none)
    version 14 buttons that stay the same for a program
"""

from __future__ import annotations

import copy
import json
import random
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import spins
from .capability import known_combos
from .choreography import after_competition, carry_over, freshness, quality_limit
from .club import Club, new_club, season_reputation, settle, windfall
from .condition import update_condition
from .competition_categories import (CATEGORIES, CATEGORY_LABELS, DEFAULT_SEASON_START_YEAR, eligible_categories, program_problems,
                                     get_segment_rules, programs_for_category, recommended_category, season_id, segments_for_category, validate_category_choice)
from .data_loader import load_catalog, load_events, load_rules, skater_from_dict, skater_to_dict
from .experience import learn_elements, learn_mentality, mentality_points, usual_score
from .hosts import season_events
from .injuries import REST, ends_career, heal, maybe_injure
from .models import Event, Rules, Skater
from .records import career_record, season_label
from .reputation import from_history, reputation_gain, season_end
from .rivals import Rival, new_season, rival_to_dict
from .schedule import season_calendar, standard_calendar
from .training import weekly_recovery
from .week_events import week_event

SAVE_PATH = Path(__file__).resolve().parent.parent / "saves" / "career.json"
SAVE_VERSION = 14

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
    levels: dict[int, str] = field(default_factory=dict)  # category of each season she has finished
    plan: dict[str, str] = field(default_factory=dict)  # event id -> state, see season_plan.py
    earned: dict = field(default_factory=dict)  # what results have given her this season
    sessions: list[str] = field(default_factory=list)  # report lines of this week's training sessions so far
    rivals: list[Rival] = field(default_factory=list)  # active opponents she has met
    retired_rivals: list[Rival] = field(default_factory=list)
    club: Club = None  # money and what else outlasts a skater; a new one if not given
    retired: bool = False  # she has stopped; the club has to sign its next skater now
    programs_ready: bool = False  # she keeps or has replaced her programs for this season, see season_programs.py
    standard_season: int = 0  # a season that keeps the old fixed weeks: the one under way when an older save was upgraded
    plan_ready: bool = False  # she has a season plan (chosen at the start of the season)

    def __post_init__(self) -> None:
        if self.club is None:
            self.club = new_club(self.skater.club)
        for program in self.skater.programs.values():
            quality_limit(program)  # older programs get their limit once, here
        self.match_spin_levels()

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
        self.match_spin_levels()

    def all_levels(self) -> dict[int, str]:
        return {**self.levels, self.season: self.category}

    def events(self) -> dict[str, Event]:
        """This season's events by id, with their hosts."""
        return season_events(self.skater.name, self.season)

    def calendar(self, calendar: dict) -> dict:
        """calendar.json with this season's competitions and their weeks."""
        if self.season == self.standard_season:
            return standard_calendar(calendar)
        return season_calendar(calendar, self.skater.name, self.season, self.season_start_year)

    def season_label(self, number: int | None = None) -> str:
        """Her age and season at her level; seasons before her carry the name of the skater who had them."""
        number = self.season if number is None else number
        levels = self.all_levels()
        if number not in levels:
            for a in self.club.alumni:
                hers = {int(n): x for n, x in a["levels"].items()}
                if number in hers:
                    return f"{a['name']} · {season_label(a['age'], a['season'], hers, number)}"
        return season_label(self.skater.age, self.season, levels, number)

    # -- progress

    def record(self, event_id: str, place: int, field_size: int, total: float, marks: dict | None = None) -> list[str]:
        """Note a result. `marks`: TES and PCS by segment (Competition.marks). Returns news lines."""
        # Competition experience improves decision quality with diminishing returns.
        if self.skater.competitive_judgment < 90:
            self.skater.competitive_judgment += max(1, (90 - self.skater.competitive_judgment) // 25)
        self.history.append(
            {"season": self.season, "week": self.week, "event": event_id, "place": place, "of": field_size, "total": total, "marks": marks or {},
             "category": self.category, "name": self.events()[event_id].name if event_id in self.events() else event_id}
        )
        event = self.events().get(event_id)
        gain = reputation_gain(self.skater.reputation, event, self.category, place, field_size, load_rules()) if event else 0
        self.skater.reputation += gain
        news = [f"Reputation +{gain}, now {self.skater.reputation}."] if gain else []
        return news + (settle(self.club, event_id, event.name, place, self.season, self.week) if event else [])

    def learn_from(self, event_id: str, place: int, total: float, results: dict, rules: Rules, rng: random.Random) -> list[str]:
        """What the competition taught her (experience.py). Call it before record(), which adds
        this result to the ones it is compared with. Returns news lines."""
        points = mentality_points(total, usual_score(self.history, self.category, rules), place, self.events()[event_id], rules)
        return learn_mentality(self.skater, points, rules, rng) + learn_elements(self.skater, results, load_catalog(), rules, rng)

    def program_mileage(self, place: int, rules: Rules, rng: random.Random) -> list[str]:
        """The programs she just competed with are more familiar now."""
        gains = [(s, after_competition(self.skater.programs[s], place <= 3, rules, rng)) for s in segments_for_category(self.category)]
        return ["Familiarity from competing: " + ", ".join(f"{s} +{g}" for s, g in gains) + "."] if any(g for _, g in gains) else []

    def skip_to_next_season(self) -> list[str]:
        """The rest of the season passes without a skater. Returns news lines."""
        news = self._club_season()
        self.season += 1
        self.week = 1
        self.season_start_year += 1
        return news

    def _club_season(self) -> list[str]:
        """The club's reputation after the season that ends now. Returns news lines."""
        before = self.club.reputation
        self.club.reputation = club_reputation(before, self.history, self.season)
        return [f"{self.club.name}: club reputation {before} -> {self.club.reputation}."]

    def season_results(self, season: int | None = None) -> list[dict]:
        season = self.season if season is None else season
        return [h for h in self.history if h["season"] == season]

    def program_freshness(self) -> float:
        """How much the attributes behind her components can grow this season."""
        return freshness([self.skater.programs[s] for s in segments_for_category(self.category)])

    def match_spin_levels(self) -> None:
        """The spins in her programs always have the level she can do now."""
        catalog, season = load_catalog(), season_id(self.season_start_year)
        for segment in segments_for_category(self.category):
            top = (get_segment_rules(self.category, season, segment) or {}).get("max_element_level") or spins.TOP_LEVEL
            spins.update_program(self.skater, self.skater.programs[segment], catalog, top)

    def finish_session(self, report: str, rules: Rules, kind: str = REST, rng: random.Random | None = None) -> bool:
        """Note a training session, after which she may be injured (`kind`: see
        injuries.session_chance) and even have to retire. True when the week's sessions are used up."""
        hurt = maybe_injure(self.skater, kind, load_catalog(), rng or random.Random())
        self.sessions.append(f"{report}  {hurt}" if hurt else report)
        self.match_spin_levels()
        update_condition(self.skater, rules)
        if ends_career(self.skater):
            self.retired = True
            return False  # this week waits for the club's next skater
        return len(self.sessions) >= rules.training["sessions_per_week"]

    def finish_week(self, calendar: dict, rules: Rules, rng: random.Random) -> list[str]:
        """End the week: a little Energy comes back, move on, set her
        condition. Starts a new season after the last week. Returns news lines."""
        weekly_recovery(self.skater, rules)
        new_season_starts = self.week >= calendar["season_weeks"]
        known = self.skater.reputation
        news = [] if new_season_starts else week_event(self.skater, rng) + windfall(self.club, self.skater.reputation, self.season, self.week, rng)
        if self.skater.reputation > known:  # a surprise can't take her past what her level allows either
            self.skater.reputation = max(known, min(self.skater.reputation, rules.reputation["category_limit"][self.category]))
        news += heal(self.skater, self.skater.injury.get("weeks", 0) if new_season_starts else 1)  # the break heals everything
        self.sessions = []
        self.week += 1
        if new_season_starts:
            self.skater.energy = 100  # after the break between seasons
            news += self._club_season()
            over = f"{CATEGORY_LABELS[self.category]} season {self.season_label().rsplit(' ', 1)[1]}"
            self.levels[self.season] = self.category
            for segment in segments_for_category(self.category):
                self.skater.programs[segment].seasons += 1
            self.season += 1
            self.week = 1
            self.skater.age += 1
            finished = [h for h in self.history if h["season"] == self.season - 1]
            self.skater.reputation, note = season_end(self.skater.reputation, finished, self.events(), rules)
            news += [note] if note else []
            self.season_start_year += 1
            self.plan, self.earned, self.plan_ready, self.programs_ready = {}, {}, False, False
            self.rivals, retired = new_season(self.rivals, {e.id: e for e in load_events()}, self.season - 1, rng)
            known = sorted((r for r in retired if r.met >= 2), key=lambda r: -r.met)
            self.retired_rivals += known  # one-time opponents are forgotten
            if known:
                news.append(f"Retired: {', '.join(r.name for r in known[:3])}{' and others' if len(known) > 3 else ''}.")
            self.category_locked = False  # player chooses again at the new season boundary
            news.append(f"Her {over} is over. {self.skater.name} is now {self.skater.age}.")
        update_condition(self.skater, rules)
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
            "levels": self.levels,
            "plan": self.plan,
            "earned": self.earned,
            "plan_ready": self.plan_ready,
            "programs_ready": self.programs_ready,
            "standard_season": self.standard_season,
            "sessions": self.sessions,
            "retired": self.retired,
            "rivals": [rival_to_dict(r) for r in self.rivals],
            "retired_rivals": [rival_to_dict(r) for r in self.retired_rivals],
            "club": asdict(self.club),
            "skater": skater_to_dict(self.skater),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Career":
        data = migrate_save(data)
        career = cls(skater=skater_from_dict(data["skater"]), season=data["season"], week=data["week"],
                   history=data["history"], category=data["category"],
                   season_start_year=data["season_start_year"], category_locked=data["category_locked"],
                   levels={int(n): x for n, x in data["levels"].items()},
                   plan=data["plan"], earned=data["earned"], plan_ready=data["plan_ready"],
                   programs_ready=data["programs_ready"], standard_season=data["standard_season"],
                   sessions=data["sessions"], retired=data.get("retired", False), club=Club(**data["club"]),
                   rivals=[Rival(**r) for r in data["rivals"]],
                   retired_rivals=[Rival(**r) for r in data["retired_rivals"]])
        update_condition(career.skater, load_rules())  # saves from before it followed Energy
        return career


def club_reputation(reputation: int, history: list[dict], season: int) -> int:
    """The club's reputation after `season` of this career."""
    events = {e.id: e for e in load_events()}
    done = [h for h in history if h["season"] <= season]
    results = [h for h in done if h["season"] == season]
    rank = lambda n: max((CATEGORIES.index(h.get("category", "senior")) for h in done if h["season"] == n), default=None)  # noqa: E731
    now, last = rank(season), rank(season - 1)
    achieved = career_record(done, str, events)["achievements"]
    milestones = sum(a["season_number"] == season for a in achieved)
    return season_reputation(reputation, results, milestones, now is not None and last is not None and now > last, events)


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
        club = new_club(data["skater"].get("club", ""))
        for season in range(1, data["season"]):  # her finished seasons count for its reputation
            club.reputation = club_reputation(club.reputation, data["history"], season)
        data["club"] = asdict(club)
        data["levels"] = {}  # from her results; a season without any was at the same level as the one before
        level = next((h["category"] for h in data["history"] if h.get("category")), data["category"])
        for season in range(1, data["season"]):
            level = next((h["category"] for h in data["history"] if h["season"] == season and h.get("category")), level)
            data["levels"][season] = level
        version = 9
    if version < 10:
        _v9_to_v10(data)
        version = 10
    if version < 11:
        _v10_to_v11(data)
        version = 11
    if version < 12:
        data["skater"].setdefault("injury", {})
        version = 12
    if version < 13:  # results from before only have a total
        for h in data["history"]:
            h.setdefault("marks", {})
        version = 13
    if version < 14:
        for p in data["skater"].get("programs", {}).values():
            p.setdefault("buttons", 0)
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


def _v9_to_v10(data: dict) -> None:
    """Jump quality starts where it changes nothing. In combination she can do
    what she could before (capability.known_combos), the club's candidates too.
    A season under way goes on with its programs and its calendar."""
    catalog, rules = load_catalog(), load_rules()
    neutral = rules.jump_quality["from"]
    for skater in [data["skater"]] + [x["skater"] for x in data["club"].get("candidates", [])]:
        skater["stats"].setdefault("jump_quality", neutral)
        skater["potential"].setdefault("jump_quality", max(neutral + 10, skater["potential"].get("jumping", 0)))
        known = skater_from_dict(skater)
        known_combos(known, catalog, rules)
        skater["combo"] = known.combo
    for rival in data["rivals"] + data["retired_rivals"]:
        rival["potential"].setdefault("jump_quality", rival["potential"].get("jumping", neutral))
    data.setdefault("programs_ready", bool(data.get("plan_ready")) or data["week"] > 1)
    data["standard_season"] = data["season"] if data.get("plan_ready") or data["week"] > 1 else 0


def _v10_to_v11(data: dict) -> None:
    """From 2030-31 on the Junior short program used to stay at the 2029-30
    requirements. A Junior season under way gets a short program that fits the
    corrected ones, so she loses no element; the work put into it carries over.
    Spins had a training % per level; now each has one mastery (spins.py)."""
    catalog, rules = load_catalog(), load_rules()
    for holder in [data, *data["club"].get("candidates", [])]:
        skater = skater_from_dict(holder["skater"])
        spins.from_levels(skater, catalog)
        holder["skater"] = skater_to_dict(skater)
    if data["category"] != "junior" or not data["category_locked"] or data["season_start_year"] < 2030:
        return
    skater, season = skater_from_dict(data["skater"]), season_id(data["season_start_year"])
    old = skater.programs["short"]
    if program_problems(old, catalog, rules, "junior", season):
        new = programs_for_category(skater, catalog, rules, "junior", season)["short"]
        carry_over(old, new)
        skater.programs["short"] = new
        data["skater"] = skater_to_dict(skater)


def new_career(skater: Skater, rules: Rules, rng: random.Random, category: str | None = None) -> Career:
    chosen = validate_category_choice(category or recommended_category(skater.age), skater.age)
    career = Career(skater, category=chosen)
    update_condition(skater, rules)
    return career


def save_career(career: Career, path: Path = SAVE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(career.to_dict(), indent=2), encoding="utf-8")


def load_career(path: Path = SAVE_PATH) -> Career | None:
    if not path.exists():
        return None
    return Career.from_dict(json.loads(path.read_text(encoding="utf-8")))
