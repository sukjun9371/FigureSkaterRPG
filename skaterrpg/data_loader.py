"""Read the files in skaterrpg/data/ into model objects."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

from .models import ElementDef, ElementType, Event, Program, Rules, Skater

DATA_DIR = Path(__file__).parent / "data"


def _read_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def load_catalog(path: Path | None = None) -> dict[str, ElementDef]:
    """elements.csv -> {code: ElementDef}. Read once, then shared (treat as read-only)."""
    return _load_catalog(path or DATA_DIR / "elements.csv")


@lru_cache(maxsize=None)
def _load_catalog(path: Path) -> dict[str, ElementDef]:
    catalog: dict[str, ElementDef] = {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            catalog[row["code"]] = ElementDef(
                code=row["code"],
                name=row["name"],
                type=ElementType(row["type"]),
                family=row["family"],
                level=int(row["level"]) if row["level"] else None,
                base_value=float(row["base_value"]),
                keys=int(row["keys"]),
                stat=row["stat"],
                layout=row["layout"],
                difficulty=int(row["difficulty"]),
            )
    return catalog


def load_rules(path: Path | None = None) -> Rules:
    data = _read_json(path or DATA_DIR / "rules.json")
    for key in [k for k in data if k.startswith("_")]:
        data.pop(key)
    return Rules(**data)


def load_events(path: Path | None = None) -> list[Event]:
    data = _read_json(path or DATA_DIR / "events.json")
    return [Event(**{**e, "categories": tuple(e.get("categories", ("novice", "junior", "senior")))}) for e in data["events"]]


def load_hosts() -> dict[str, list[str]]:
    """Names a series can draw from, by the entry of its events ("gp", "jgp", "challenger", ...)."""
    return _read_json(DATA_DIR / "events.json")["hosts"]


def load_hosts_in_order() -> list[str]:
    """The series whose names keep the order of the list through a season."""
    return _read_json(DATA_DIR / "events.json")["hosts_in_order"]


def load_names(path: Path | None = None) -> dict[str, list[str]]:
    data = _read_json(path or DATA_DIR / "names.json")
    for key in [k for k in data if k.startswith("_")]:
        data.pop(key)
    return data


def load_week_events(path: Path | None = None) -> dict:
    return _read_json(path or DATA_DIR / "week_events.json")


@lru_cache(maxsize=1)
def load_injury_rules() -> dict:
    """Shared, so don't change it."""
    return _read_json(DATA_DIR / "injuries.json")


def load_milestones(path: Path | None = None) -> list[dict]:
    return _read_json(path or DATA_DIR / "milestones.json")["milestones"]


@lru_cache(maxsize=1)
def load_club_rules() -> dict:
    """Shared, so don't change it."""
    return _read_json(DATA_DIR / "club.json")


def skater_from_dict(data: dict) -> Skater:
    data = dict(data)
    programs = {}
    for seg, p in data.pop("programs", {}).items():
        p = {k: v for k, v in p.items() if k != "segment"}
        programs[seg] = Program(segment=seg, **p)
    return Skater(programs=programs, **data)


def skater_to_dict(skater: Skater) -> dict:
    """The opposite of skater_from_dict, for save files."""
    return asdict(skater)


def load_skaters(path: Path) -> list[Skater]:
    """Skaters from a JSON file ({"skaters": [...]}), with lower rotations/levels
    filled in. The game itself has no preset skaters (see recruitment.py); this
    reads test fixtures and similar files."""
    from .capability import fill_ladders, known_combos
    from .spins import from_levels

    catalog, rules = load_catalog(), load_rules()
    skaters = [skater_from_dict(s) for s in _read_json(path)["skaters"]]
    for skater in skaters:
        fill_ladders(skater, catalog)
        from_levels(skater, catalog)
        known_combos(skater, catalog, rules)
    return skaters


def load_calendar(path: Path | None = None) -> dict:
    data = _read_json(path or DATA_DIR / "calendar.json")
    for key in [k for k in data if k.startswith("_")]:
        data.pop(key)
    return data


@lru_cache(maxsize=None)
def load_rival_rules() -> dict:
    """rivals.json. Read once, then shared (treat as read-only)."""
    data = _read_json(DATA_DIR / "rivals.json")
    return {k: v for k, v in data.items() if not k.startswith("_")}
