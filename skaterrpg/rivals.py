"""Rivals: opponents with their own talent, careers and memory of meeting you.

They are never built from the player's skater. A field takes suitable rivals
she has met before and fills up with new ones around the strength of the event
(data/events.json "strength" and "tier"). Everyone who skates then joins the
pool (Career.rivals) and can come back in later events and seasons.

Kept light on purpose: a rival's skills aren't stored but worked out from her
talent and her weeks of training (quick_training), and between events nothing
is simulated. Once a year (new_season) she trains, may move up a level or a
category, or retires. In an event she skates through the same engine as
everyone else. The numbers are in data/rivals.json.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass, field
from functools import lru_cache

from . import spins
from .capability import can_train, ceiling, combo_ceiling, combo_training, spin_ceiling, training
from .competition_categories import eligible_categories, programs_for_category
from .data_loader import load_rival_rules
from .models import ATTRIBUTES, ElementDef, ElementType, Event, Rules, Skater
from .recruitment import CORE_JUMP_RANK, CORE_SPINS, CORE_TOP_RANK, roll_affinities, roll_start_age
from .training import combo_gain, element_gain

LEVELS = ("Local", "Regional", "National", "International")


@dataclass
class Rival:
    id: int
    name: str
    club: str
    age: int
    category: str
    level: int  # 0-3, see LEVELS: the events she normally enters
    potential: dict[str, int]  # how far she can go
    rate: float  # how fast she develops (1 = average)
    weeks: float  # training weeks behind her
    composure: int
    judgment: int
    strengths: list[str] = field(default_factory=list)
    weaknesses: list[str] = field(default_factory=list)
    choreo: int = 50
    results: list[dict] = field(default_factory=list)  # events she shared with the player
    wins: int = 0  # finished ahead of the player
    losses: int = 0

    @property
    def met(self) -> int:
        return self.wins + self.losses


# ---------------------------------------------------------------- skills from talent and training


class _Average:
    """Stands in for the dice, so the same rival always works out the same."""

    @staticmethod
    def uniform(low: float, high: float) -> float:
        return (low + high) / 2


@lru_cache(maxsize=None)
def _ladders(codes: tuple[str, ...]) -> tuple:
    from .data_loader import load_catalog

    rows: dict[tuple, list[ElementDef]] = {}
    for code in codes:
        e = load_catalog()[code]
        rows.setdefault((e.type, e.family), []).append(e)
    return tuple(tuple(sorted(r, key=lambda e: e.rank)) for r in rows.values())


def _stage(skater: Skater, element: ElementDef) -> float:
    """The coach does the easiest first; an Axel comes after the other jumps of its rotation."""
    if element.is_leveled_spin:
        return spins.level_of(spins.mastery(skater, element.family))
    return element.rank + (0.5 if element.family == "A" else 0)


def quick_training(skater: Skater, weeks: float, catalog: dict[str, ElementDef], rules: Rules) -> None:
    """Her element training after this many training weeks: the childhood
    simulation (recruitment.py) without energy, conditions and dice."""
    learned, share = rules.capability["learned"], rules.recruitment["jump_share"]
    core, extra = [], []
    for rungs in _ladders(tuple(catalog)):
        first = rungs[0]
        if first.is_jump:
            top = CORE_TOP_RANK.get(first.family, CORE_JUMP_RANK)
            core.append([r for r in rungs if r.rank <= top])
            extra.append([r for r in rungs if r.rank > top])
        elif first.type is ElementType.SPIN and first.family not in CORE_SPINS + skater.strengths:
            extra.append(list(rungs))
        else:
            core.append(list(rungs))
    sessions = weeks * rules.training["sessions_per_week"] * (1 - rules.recruitment["attribute_share"])
    left, jumps_done, done = int(sessions), 0, 0
    for phase in (core, extra):
        queues = [q for q in phase if q]
        while left > 0 and queues:
            jumps = [q for q in queues if q[0].is_jump]
            others = [q for q in queues if not q[0].is_jump]
            pool = jumps if jumps and (not others or jumps_done <= share * done) else others
            # A spin may have to wait for her basic spins.
            pool = [q for q in pool if not q[0].is_leveled_spin or can_train(skater, q[0], catalog, rules)[0]] or jumps
            if not pool:
                break
            queue = min(pool, key=lambda q: _stage(skater, q[0]))
            rung = queue[0]
            if rung.is_leveled_spin:
                gain = round(element_gain(skater, rung, rules, _Average) * rules.recruitment["childhood_spin_boost"])
                spins.set_mastery(skater, rung.family, min(spin_ceiling(skater, rung, rules), spins.mastery(skater, rung.family) + gain), catalog)
                left, done = left - 1, done + 1
                if spins.mastery(skater, rung.family) >= spin_ceiling(skater, rung, rules, natural=True):
                    queue.clear()
                queues = [q for q in queues if q]
                continue
            goal = 100 if (rung.is_jump or len(queue) == 1) else learned
            top = ceiling(skater, rung, rules)
            gain = element_gain(skater, rung, rules, _Average)
            skater.consistency[rung.code] = training(skater, rung) + gain
            left, done, jumps_done = left - 1, done + 1, jumps_done + rung.is_jump
            while left > 0 and rung.code in rules.combo_jumps["coach"] and (  # as in the childhood, next to the solo jump
                    combo_training(skater, rung) < min(rules.combo_jumps["coach_goal"], combo_ceiling(skater, rung, rules))):
                skater.combo[rung.code] = combo_training(skater, rung) + combo_gain(skater, rung, rules, _Average)
                left, done, jumps_done = left - 1, done + 1, jumps_done + 1
            if skater.consistency[rung.code] >= min(goal, top):
                queue.pop(0)
                if top < learned:  # she will never learn this one, so nothing above it either
                    queue.clear()
            queues = [q for q in queues if q]


def current_attributes(rival: Rival) -> dict[str, int]:
    """How far her attributes have grown toward their potential by now."""
    r = load_rival_rules()
    share = r["attribute_start"] + r["attribute_per_week"] * rival.weeks
    return {a: round(v * min(1.0, share * r["attribute_lead"].get(a, 1))) for a, v in rival.potential.items()}


def to_skater(rival: Rival, catalog: dict[str, ElementDef], rules: Rules, category: str, season: str, week: int,
              rng: random.Random) -> Skater:
    """The rival as the engine sees her at this point of the season."""
    r = load_rival_rules()
    skater = Skater(
        name=rival.name, age=rival.age, club=rival.club, stats=current_attributes(rival), potential=dict(rival.potential),
        composure=rival.composure, competitive_judgment=rival.judgment, energy=rng.randint(75, 100),
        strengths=rival.strengths, weaknesses=rival.weaknesses, reputation=reputation(rival, category, rules),
    )
    quick_training(skater, rival.weeks, catalog, rules)
    skater.programs = programs_for_category(skater, catalog, rules, category, season)
    for program in skater.programs.values():
        program.choreo_quality = rival.choreo + r["choreo_by_level"][rival.level]
        program.familiarity = min(100, round(r["familiarity_start"] + r["familiarity_per_week"] * week))
    return skater


def reputation(rival: Rival, category: str, rules: Rules) -> int:
    """How well judges know her: her level, and how strong she is for it."""
    r = load_rival_rules()
    value = r["reputation_by_level"][rival.level] + r["reputation_per_ability"] * (ability(rival) - r["level_strength"][rival.level])
    return round(max(0, min(rules.reputation["category_limit"][category], value)))


def ability(rival: Rival) -> float:
    """One number on the scale of an event's strength: talent, less what is still untrained."""
    r = load_rival_rules()
    talent = (sum(rival.potential.values()) + rival.potential["jumping"]) / (len(rival.potential) + 1)
    return talent - r["untrained_penalty"] * max(0.0, 1 - rival.weeks / r["fully_trained_weeks"])


# ---------------------------------------------------------------- new rivals


def new_rival(rival_id: int, event: Event, category: str, taken: set[str], names: dict[str, list[str]],
              catalog: dict[str, ElementDef], rules: Rules, rng: random.Random) -> Rival:
    """A new opponent, drawn around the strength of the event she turns up at."""
    r = load_rival_rules()
    for _ in range(200):
        name = f"{rng.choice(names['first'])} {rng.choice(names['last'])}"
        if name not in taken:
            break
    low, high = r["ages"][category]
    age = rng.randint(low, high)
    rate = max(0.7, min(1.4, rng.gauss(1, r["rate_spread"])))
    overall = rng.gauss(event.strength, r["skater_spread"])  # how good she is; the attributes vary around it
    potential = {a: int(max(35, min(97, round(rng.gauss(overall, r["attribute_spread"]))))) for a in ATTRIBUTES}
    strengths, weaknesses = roll_affinities(rng, catalog, rules)
    return Rival(
        id=rival_id, name=name, club=rng.choice(names["clubs"]), age=age, category=category, level=event.tier,
        potential=potential, rate=round(rate, 2),
        weeks=round(max(1, age - roll_start_age(rng, rules)) * r["weeks_per_season"] * rate, 1),
        composure=int(max(25, min(90, round(rng.gauss(50, 10))))), judgment=int(max(20, min(90, round(rng.gauss(50, 12))))),
        strengths=strengths, weaknesses=weaknesses, choreo=rng.randint(40, 60),
    )


# ---------------------------------------------------------------- the field of an event


def _return_chance(rival: Rival, event: Event, r: dict) -> float:
    step = rival.level - event.tier
    if step < 0 and ability(rival) < event.strength - r["guest_margin"]:
        return 0  # not ready for a bigger event yet
    return r["return_chance"].get(str(step), 0)


def build_field(pool: list[Rival], event: Event, category: str, player_name: str, names: dict[str, list[str]],
                catalog: dict[str, ElementDef], rules: Rules, rng: random.Random) -> list[Rival]:
    """The opponents of one event: suitable rivals who come back, then new ones.
    Doesn't change the pool; record_event does, once the event is over."""
    r = load_rival_rules()
    size = event.field_size - 1
    chances = [(rival, _return_chance(rival, event, r)) for rival in pool if rival.category == category]
    expected = sum(chance for _, chance in chances)
    # In a long career the pool is large: keep room for new faces.
    scale = min(1.0, r["known_share"] * size / expected) if expected else 0
    field_ = [rival for rival, chance in chances if rng.random() < chance * scale]
    rng.shuffle(field_)
    field_ = field_[:size]
    taken = {x.name for x in pool} | {player_name}
    next_id = max([x.id for x in pool], default=0) + 1
    while len(field_) < size:
        rival = new_rival(next_id, event, category, taken, names, catalog, rules, rng)
        taken.add(rival.name)
        next_id += 1
        field_.append(rival)
    return field_


def record_event(pool: list[Rival], placed: list[Rival | None], event: Event, season: int) -> None:
    """After an event: `placed` is the final order, None for the player.
    New rivals join the pool, and everyone remembers the meeting."""
    mine = placed.index(None) + 1
    known = {rival.id for rival in pool}
    for place, rival in enumerate(placed, 1):
        if rival is None:
            continue
        if rival.id not in known:
            pool.append(rival)
        rival.results.append({"season": season, "event": event.id, "name": event.name, "place": place})
        if place < mine:
            rival.wins += 1
        else:
            rival.losses += 1


# ---------------------------------------------------------------- a year passes


def new_season(pool: list[Rival], events: dict[str, Event], season: int, rng: random.Random) -> tuple[list[Rival], list[Rival]]:
    """Every rival gets a year older: train, move up, or stop. `season` is the
    one that just ended. Returns (active, retired)."""
    r = load_rival_rules()
    active, retired = [], []
    for rival in pool:
        rival.age += 1
        rival.weeks = round(rival.weeks + r["weeks_per_season"] * rival.rate, 1)
        _move_up_a_level(rival, season, events, r, rng)
        _move_up_a_category(rival, r, rng)
        chance = r["retire_base"] + r["retire_per_year"] * max(0, rival.age - r["retire_from_age"])
        if rival.met <= 1:
            chance += r["retire_if_met_once"]
        (retired if rng.random() < chance else active).append(rival)
    return active, retired


def _move_up_a_level(rival: Rival, season: int, events: dict[str, Event], r: dict, rng: random.Random) -> None:
    """Needs both the ability for the next level and a podium at her own.
    Podiums at events the player didn't see are a quick draw."""
    if rival.level >= len(LEVELS) - 1:
        return
    here, above = r["level_strength"][rival.level], r["level_strength"][rival.level + 1]
    podium = any(x["place"] <= 3 for x in rival.results
                 if x["season"] == season and x["event"] in events and events[x["event"]].tier >= rival.level)
    if not podium:
        podium = rng.random() < max(0.05, min(0.9, 0.25 + 0.05 * (ability(rival) - here)))
    if podium and ability(rival) >= above - r["move_up_margin"]:
        rival.level += 1


def _move_up_a_category(rival: Rival, r: dict, rng: random.Random) -> None:
    options = eligible_categories(rival.age)
    if rival.category in options and (options[-1] == rival.category or rng.random() >= r["category_move_chance"]):
        return
    if options[-1] != rival.category:
        rival.category = options[-1]
        rival.level = max(0, rival.level - 1)  # she starts lower among older skaters


# ---------------------------------------------------------------- for the screens


def rival_view(rival: Rival, events: dict[str, Event], retired: bool = False) -> dict:
    """What the player knows about her: only the events they shared."""
    best = min(rival.results, key=lambda x: x["place"], default=None)
    last = rival.results[-1] if rival.results else None
    line = lambda x: {"event": x.get("name") or (events[x["event"]].name if x["event"] in events else x["event"]), "place": x["place"], "season": x["season"]}  # noqa: E731
    return {"id": rival.id, "name": rival.name, "club": rival.club, "age": rival.age, "category": rival.category,
            "met": rival.met, "ahead": rival.losses, "behind": rival.wins, "retired": retired,
            "best": line(best) if best else None, "last": line(last) if last else None}


def rivals_view(pool: list[Rival], retired: list[Rival], events: dict[str, Event]) -> list[dict]:
    """Rivals she has met at least twice, the most familiar first."""
    rows = [rival_view(x, events) for x in pool if x.met >= 2] + [rival_view(x, events, True) for x in retired if x.met >= 2]
    return sorted(rows, key=lambda v: (v["retired"], -v["met"], v["name"]))


def rival_to_dict(rival: Rival) -> dict:
    return asdict(rival)
