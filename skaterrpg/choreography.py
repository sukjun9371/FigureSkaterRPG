"""Getting a program ready besides its elements: choreography and costumes.

Each program (short, free) has its own choreography: a quality that shapes
Composition, and a limit it can still grow to through practice, competitions
and one refresh a season. New choreography starts unfamiliar. Costumes belong
to the skater and either program can wear any of them.

Numbers and prices are in data/club.json ("choreography", "costumes").
"""

from __future__ import annotations

import random

from .club import Club, money
from .data_loader import load_club_rules
from .models import SEGMENT_NAMES, Program, Rules, Skater


def _rules() -> dict:
    return load_club_rules()["choreography"]


def quality_limit(program: Program) -> int:
    """How good this choreography can still become (programs from before limits get one here)."""
    r = _rules()
    if not program.choreo_limit:
        program.choreo_limit = min(r["best_quality"], program.choreo_quality + r["growth_room"])
    return max(program.choreo_limit, program.choreo_quality)


def carry_over(old: Program, new: Program) -> None:
    """The same program with other elements: everything but the elements stays."""
    for name in ("familiarity", "choreo_quality", "choreo_limit", "choreo_tier", "refreshed", "costume", "seasons", "buttons"):
        setattr(new, name, getattr(old, name))


def growth(program: Program) -> float:
    """1 in the first season of a choreography, a small share once it is repeated."""
    return _rules()["repeat_share"] if program.seasons else 1.0


def freshness(programs: list[Program]) -> float:
    """How much the attributes behind the components can grow with these programs: their average."""
    return sum(map(growth, programs)) / len(programs) if programs else 1.0


# ---------------------------------------------------------------- choreography


def commission_cost(tier: str, preseason: bool) -> int:
    r = _rules()
    return round(r["tiers"][tier]["cost"] * (1 if preseason else r["mid_season_factor"]))


def commission(club: Club, program: Program, tier: str, season: int, week: int, preseason: bool, rng: random.Random) -> str:
    """Buy new choreography for one program. Raises ValueError if the club can't pay."""
    r, t = _rules(), _rules()["tiers"][tier]
    club.book(season, week, f"{t['label']} choreography, {SEGMENT_NAMES[program.segment].lower()}", -commission_cost(tier, preseason))
    quality = rng.randint(*t["quality"])
    special = rng.random() < r["exceptional_chance"]
    if special:
        quality += r["exceptional_bonus"]
    program.choreo_quality = min(r["best_quality"], quality)
    program.choreo_limit = min(r["best_quality"], program.choreo_quality + r["growth_room"])
    program.choreo_tier, program.refreshed, program.seasons = tier, 0, 0
    program.familiarity = r["new_familiarity"]
    program.buttons += 1
    return (f"New {SEGMENT_NAMES[program.segment].lower()}: choreography quality {program.choreo_quality}"
            + (", an exceptional piece of work!" if special else ".") + f" Familiarity starts at {program.familiarity}.")


def refresh(club: Club, program: Program, season: int, week: int) -> str:
    """Rework the choreography she already has, once a season: cheaper, and it stays familiar."""
    r = _rules()
    if program.refreshed == season:
        raise ValueError("This program has already been refreshed this season.")
    room = quality_limit(program) - program.choreo_quality
    if room <= 0:
        raise ValueError("This choreography is as good as it can get. Only a new program can be better.")
    club.book(season, week, f"Choreography refresh, {SEGMENT_NAMES[program.segment].lower()}", -r["refresh_cost"])
    before = program.choreo_quality
    program.choreo_quality += max(1, round(room * r["refresh_share"] * growth(program)))
    program.refreshed = season
    return f"{SEGMENT_NAMES[program.segment].capitalize()} refreshed: choreography quality {before} -> {program.choreo_quality}."


def develop(program: Program, rng: random.Random) -> int:
    """Skating a program polishes it a little, less and less toward its limit,
    and hardly at all once it is repeated."""
    exact = (quality_limit(program) - program.choreo_quality) * _rules()["growth_share"] * growth(program)
    gain = int(exact) + (rng.random() < exact % 1)
    program.choreo_quality += gain
    return gain


def familiarity_gain(program: Program, base: float, rules: Rules) -> float:
    """base points, fewer once she is within familiarity_room of 100."""
    return base * min(1.0, (100 - program.familiarity) / rules.training["familiarity_room"])


def after_competition(program: Program, podium: bool, rules: Rules, rng: random.Random) -> int:
    """Competing makes a program more familiar, whatever the place. Returns the gain."""
    t = rules.training
    gain = familiarity_gain(program, t["competition_familiarity"] + (t["podium_familiarity"] if podium else 0), rules)
    before = program.familiarity
    program.familiarity = min(100, before + max(1, round(gain)))
    develop(program, rng)
    return program.familiarity - before


# ---------------------------------------------------------------- costumes


def costume_of(skater: Skater, program: Program) -> dict | None:
    return skater.costumes[program.costume] if program.costume is not None and program.costume < len(skater.costumes) else None


def costume_bonus(skater: Skater, program: Program) -> float:
    """What the costume adds to Presentation: very little, on purpose."""
    worn = costume_of(skater, program)
    return load_club_rules()["costumes"]["tiers"][worn["tier"]]["presentation"] if worn else 0.0


def buy_costume(club: Club, skater: Skater, program: Program, tier: str, colour: str, season: int, week: int) -> str:
    r = load_club_rules()["costumes"]
    if colour not in r["colours"]:
        raise ValueError(f"There is no {colour} costume.")
    t = r["tiers"][tier]
    club.book(season, week, f"{t['label']} costume, {colour.lower()}", -t["cost"])
    skater.costumes.append({"tier": tier, "colour": colour})
    program.costume = len(skater.costumes) - 1
    return f"New {t['label'].lower()} costume in {colour.lower()} for the {SEGMENT_NAMES[program.segment].lower()}."


def wear(skater: Skater, program: Program, index: int | None) -> None:
    if index is not None and not 0 <= index < len(skater.costumes):
        raise ValueError("She does not have that costume.")
    program.costume = index


# ---------------------------------------------------------------- for the screens


def preparation_view(club: Club, skater: Skater, program: Program, season: int, preseason: bool) -> dict:
    r = load_club_rules()
    room = quality_limit(program) - program.choreo_quality
    tier = r["choreography"]["tiers"].get(program.choreo_tier)
    cost = r["choreography"]["refresh_cost"]
    costume_text = lambda c: f"{r['costumes']['tiers'][c['tier']]['label']}, {c['colour'].lower()}"  # noqa: E731
    return {
        "segment": program.segment, "name": SEGMENT_NAMES[program.segment], "funds": money(club.funds), "preseason": preseason,
        "quality": program.choreo_quality, "limit": quality_limit(program), "familiarity": program.familiarity,
        "tier": tier["label"] if tier else "Her own", "repeated": program.seasons,
        "refresh": {"cost": money(cost), "possible": room > 0 and program.refreshed != season, "affordable": club.funds >= cost,
                    "why": "Already done this season" if program.refreshed == season else "" if room > 0 else "As good as it can get"},
        "tiers": [{"id": k, "label": t["label"], "low": t["quality"][0], "high": t["quality"][1],
                   "cost": money(commission_cost(k, preseason)), "affordable": club.funds >= commission_cost(k, preseason)}
                  for k, t in r["choreography"]["tiers"].items()],
        "costume": program.costume if costume_of(skater, program) else None,
        "wardrobe": [{"index": i, "text": costume_text(c), "swatch": r["costumes"]["colours"][c["colour"]]} for i, c in enumerate(skater.costumes)],
        "costume_tiers": [{"id": k, "label": t["label"], "cost": money(t["cost"]), "affordable": club.funds >= t["cost"],
                           "bonus": t["presentation"]} for k, t in r["costumes"]["tiers"].items()],
        "colours": [{"name": n, "swatch": c} for n, c in r["costumes"]["colours"].items()],
    }
