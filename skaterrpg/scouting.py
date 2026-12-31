"""Finding the club's next skater: three candidates.

A skater can retire at any time; the club then has to sign its next one, and
can pay to see three others (refresh). Looking around while she still skates is
free, but only possible in the off-season and once a season.

The candidates come from the same model as every recruit (recruitment.py): age,
talent and childhood. The club's reputation raises their talent and brings
now and then an older one. The club has one skater at a time, so signing
one ends the current career; the club keeps its money, upgrades and reputation.
"""

from __future__ import annotations

import random
from dataclasses import asdict

from .career import Career
from .club import Club, can_pay, money
from .competition_categories import recommended_category
from .condition import update_condition
from .data_loader import load_club_rules, load_events, skater_from_dict
from .models import ElementDef, Rules, Skater, clean_name
from .records import career_record, season_label
from .recruitment import generate_skater


def window_open(career: Career, calendar: dict) -> bool:
    """Skaters change clubs in the off-season."""
    return career.is_off_season(calendar)


def search_state(career: Career, calendar: dict) -> str:
    """Why the club can't look for a skater now, or "" when it can."""
    if career.retired:
        return ""
    if not window_open(career, calendar):
        return "Open in the off-season"
    if career.club.scouted == career.season and not career.club.candidates:
        return "Done for this season"
    return ""


def _ages(reputation: int, count: int, rng: random.Random) -> list[int]:
    """Different ages, nearly always 8 to 12 (age_weights); older ones only for a club with a name."""
    r = load_club_rules()["scouting"]
    oldest = max(age for needed, age in r["oldest_by_reputation"] if reputation >= needed)
    weights = {int(a): w for a, w in r["age_weights"].items() if int(a) <= oldest}
    ages: list[int] = []
    while len(ages) < count:
        ages.append(rng.choices(list(weights), list(weights.values()))[0])
        del weights[ages[-1]]
    return sorted(ages)


def signing_fee(skater: Skater) -> int:
    """More for talent, and for what she can already do."""
    r = load_club_rules()["scouting"]
    talent = sum(skater.potential.values()) / len(skater.potential)
    fee = r["base_fee"] + r["fee_per_talent"] * max(0, talent - r["talent_from"]) + r["fee_per_year"] * max(0, skater.age - r["fee_from_age"])
    return int(round(fee / 50) * 50)


def candidates(career: Career, catalog: dict[str, ElementDef], rules: Rules, calendar: dict, names: dict, rng: random.Random) -> list[dict]:
    """This season's three ({"skater", "fee"}). Looking again shows the same ones."""
    club, r = career.club, load_club_rules()["scouting"]
    closed = search_state(career, calendar)
    if closed:
        raise ValueError(f"Looking for a new skater: {closed.lower()}.")
    if club.scouted != career.season or not club.candidates:
        club.candidates = []
        for age in _ages(club.reputation, r["candidates"], rng):
            shift = -r["talent_per_year"] * max(0, age - r["talent_age"])  # late developers have less room left
            skater = generate_skater(age, rng, club.reputation, catalog, rules, calendar, names, shift)
            skater.club = club.name
            club.candidates.append({"skater": asdict(skater), "fee": signing_fee(skater)})
        club.scouted = career.season
    return _offers(club)


def refresh_cost() -> int:
    return load_club_rules()["scouting"]["refresh_cost"]


def refresh(career: Career, catalog: dict[str, ElementDef], rules: Rules, calendar: dict, names: dict, rng: random.Random) -> str:
    """Pay to see three others. Only once her predecessor has retired."""
    if not career.retired:
        raise ValueError("The club can only look for others after its skater has retired.")
    if not can_pay(career.club, refresh_cost()):
        raise ValueError(f"The club can't pay {money(refresh_cost())} for another search.")
    career.club.book(career.season, career.week, "Search for other skaters", -refresh_cost())
    career.club.candidates = []
    candidates(career, catalog, rules, calendar, names, rng)
    return "Three other skaters came to try out."


def _offers(club: Club) -> list[dict]:
    """The candidates at what they cost now: the cheapest one never asks for
    more than the club has, so a poor club can always go on."""
    cheapest = min(club.candidates, key=lambda x: x["fee"], default=None)
    return [{**x, "fee": max(0, min(x["fee"], club.funds)) if x is cheapest else x["fee"]} for x in club.candidates]


def retire(career: Career) -> str:
    """She stops for good, whenever the player decides. The club then has to sign its next skater."""
    career.retired = True
    return f"{career.skater.name} has retired."


def alumna(career: Career) -> dict:
    """What the club remembers of the skater who leaves."""
    s = career.skater
    return {"name": s.name, "age": s.age, "season": career.season, "levels": career.all_levels(), "reputation": s.reputation,
            "history": career.history}


def sign(career: Career, index: int, calendar: dict, rules: Rules, rng: random.Random, name: str = "") -> list[str]:
    """Sign a candidate: the current skater retires and the new career starts:
    in the off-season right away, later with the next season (the rest of this one passes).
    name: what the player calls her; empty keeps her own."""
    club = career.club
    if search_state(career, calendar) or club.scouted != career.season or not club.candidates:
        raise ValueError("There is nobody to sign now.")
    pick = _offers(club)[index]
    new, old = skater_from_dict(pick["skater"]), career.skater
    new.name = clean_name(name, new.name)
    if not can_pay(club, pick["fee"]):
        raise ValueError(f"The club can't pay the signing fee of {money(pick['fee'])}.")
    club.book(career.season, career.week, f"Signing fee: {new.name}", -pick["fee"])
    club.alumni.append(alumna(career))
    news = [] if window_open(career, calendar) else career.skip_to_next_season()  # her results still count for the club
    club.candidates = []
    career.skater, career.history, career.levels = new, [], {}
    already, career.retired = career.retired, False
    career.plan, career.earned, career.sessions, career.plan_ready = {}, {}, [], False
    career.programs_ready = False
    career.rivals, career.retired_rivals = [], []  # they were hers
    career.category, career.category_locked = recommended_category(new.age), False
    update_condition(new, rules)
    return [("" if already else f"{old.name} has retired. ") + f"{new.name} joins {club.name}."] + news


def alumni_view(career: Career) -> list[dict]:
    """Former skaters, latest first, each with her whole record."""
    events = {e.id: e for e in load_events()}

    def label(a: dict):
        levels = {int(n): x for n, x in a["levels"].items()}
        return lambda n: season_label(a["age"], a["season"], levels, n)

    return [{"name": a["name"], "age": a["age"], "reputation": a["reputation"],
             "record": {**career_record(a["history"], label(a), events), "reputation": a["reputation"]}}
            for a in reversed(career.club.alumni)]


