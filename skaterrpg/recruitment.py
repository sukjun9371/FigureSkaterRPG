"""Random skaters: roll her talent, then simulate her childhood.

    generate_skater(age, rng) -> Skater

1. Talent: each attribute's potential is drawn around an average (70 by
   default). A more reputable club raises that average, which shifts the odds
   toward talented recruits but never guarantees one. Strengths, weaknesses,
   composure and traits are rolled too.
2. Start age: when she began skating (mostly around 6).
3. Childhood: every week from her start age to today is played with the real
   training rules (training.py), following a sensible coaching plan: lower
   rotations and levels first, about two jump weeks for every spin/step week,
   rest when energy runs low, competition weeks without training. So what she
   can do matches the game's pacing (design decision D9), and her talent,
   strengths and weaknesses show in it.
4. Programs: a legal short and free program from what she can do.

Numbers live in data/rules.json under "recruitment" (provisional).

For now her current attributes equal her potential: attributes only start to
grow through training in the next development step, and the pacing (D9) was
tuned for attributes at full value. Stamina is the one trainable attribute
already, so it starts a little lower.
"""

from __future__ import annotations

import random

from .capability import can_train, ladder, training
from .condition import roll_condition
from .data_loader import load_calendar, load_catalog, load_names, load_rules
from .models import ElementDef, ElementType, Rules, Skater
from .programs import build_programs
from .training import competition_energy, rest, train_element, weekly_recovery

ATTRIBUTES = ["skating", "jumping", "spinning", "footwork", "artistry", "stamina"]
JUMP_FAMILIES = ["T", "S", "Lo", "F", "Lz", "A"]
# The coach first builds what the standard programs need (D9): triples and
# the 2A, the four standard spins (plus any spin she is strong at), steps and
# the choreo sequence. Everything else (3A, quads, other spins) comes after.
CORE_SPINS = ["LSp", "FCSp", "CCoSp", "FCCoSp"]
CORE_TOP_RANK = {"A": 2}  # Axel ladder stops at 2A in the first phase; other jumps at triples
CORE_JUMP_RANK = 3


# ---------------------------------------------------------------- talent


def mean_potential(rules: Rules, reputation: float = 0) -> float:
    """Average potential of a recruit; club reputation (0-100) raises it."""
    r = rules.recruitment
    return r["mean_potential"] + r["reputation_bonus"] * max(0, min(100, reputation)) / 100


def roll_potential(rng: random.Random, rules: Rules, reputation: float = 0) -> dict[str, int]:
    r = rules.recruitment
    mean = mean_potential(rules, reputation)
    return {a: int(max(r["min_potential"], min(r["max_potential"], round(rng.gauss(mean, r["spread"]))))) for a in ATTRIBUTES}


def roll_affinities(rng: random.Random, catalog: dict[str, ElementDef], rules: Rules) -> tuple[list[str], list[str]]:
    """0-2 strengths and 0-2 weaknesses among jump, spin and step families, never both."""
    r = rules.recruitment
    families = JUMP_FAMILIES + sorted({e.family for e in catalog.values() if e.type is ElementType.SPIN}) + ["StSq"]
    picks = rng.sample(families, r["max_strengths"] + r["max_weaknesses"])
    strengths = picks[: rng.randint(0, r["max_strengths"])]
    weaknesses = picks[r["max_strengths"]:][: rng.randint(0, r["max_weaknesses"])]
    return strengths, weaknesses


def roll_start_age(rng: random.Random, rules: Rules) -> int:
    weights = rules.recruitment["start_age_weights"]
    return int(rng.choices(list(weights), weights=list(weights.values()))[0])


# ---------------------------------------------------------------- childhood


def _ladder_targets(catalog: dict[str, ElementDef], skater: Skater, core: bool) -> list[ElementDef]:
    """The top rung to aim for on each ladder (jump family, spin family, steps, choreo).

    core=True: only what the standard programs need; core=False: everything.
    """
    tops: dict[tuple, ElementDef] = {}
    for e in catalog.values():
        if core:
            if e.is_jump and e.rank > CORE_TOP_RANK.get(e.family, CORE_JUMP_RANK):
                continue
            if e.type is ElementType.SPIN and e.family not in CORE_SPINS + skater.strengths:
                continue
        key = (e.type, e.family)
        if key not in tops or e.rank > tops[key].rank:
            tops[key] = e
    return list(tops.values())


def _next_rung(skater: Skater, top: ElementDef, catalog: dict[str, ElementDef], rules: Rules) -> ElementDef | None:
    """The lowest rung of this ladder she should work on now, or None.

    Jumps: each rung to 100% before the next (design decision D1). Spins and
    steps: lower levels to 'learned' (they open the next level), the top level
    to 100%.
    """
    learned = rules.capability["learned"]
    rungs = ladder(top, catalog)
    for rung in rungs:
        goal = 100 if (rung.is_jump or rung is rungs[-1]) else learned
        if training(skater, rung) < goal:
            return rung if can_train(skater, rung, catalog, rules)[0] else None
    return None


def _coach_pick(skater: Skater, catalog: dict[str, ElementDef], rules: Rules, rng: random.Random) -> ElementDef | None:
    """This week's element: about jump_share of weeks on jumps, easiest rungs first."""
    options = []
    for core in (True, False):  # the standard-program ladders first, then everything else
        options = [r for r in (_next_rung(skater, t, catalog, rules) for t in _ladder_targets(catalog, skater, core)) if r]
        if options:
            break
    if not options:
        return None
    jumps = [o for o in options if o.is_jump]
    others = [o for o in options if not o.is_jump]
    pool = jumps if jumps and (not others or rng.random() < rules.recruitment["jump_share"]) else others
    # Easiest first; an Axel comes after the other jumps of its rotation.
    key = lambda e: (e.rank + (0.5 if e.family == "A" else 0), rng.random())  # noqa: E731
    return min(pool, key=key)


def simulate_childhood(
    skater: Skater, seasons: int, catalog: dict[str, ElementDef], rules: Rules, calendar: dict, rng: random.Random
) -> None:
    """Play `seasons` years of weekly training on the real calendar."""
    competition_weeks = {c["week"] for c in calendar["competitions"]}
    floor = rules.recruitment["rest_below_energy"]
    costs = rules.training["energy"]
    for _ in range(seasons):
        for week in range(1, calendar["season_weeks"] + 1):
            roll_condition(skater, rules, rng)
            if week in competition_weeks:
                competition_energy(skater, rules)
            else:
                element = _coach_pick(skater, catalog, rules, rng)
                cost = costs["jump"] if element is not None and element.is_jump else costs["element"]
                if element is None or skater.energy - cost < floor:
                    rest(skater, rules)
                else:
                    train_element(skater, element, catalog, rules, rng)
            weekly_recovery(skater, rules)


# ---------------------------------------------------------------- the whole skater


def describe(skater: Skater, start_age: int, catalog: dict[str, ElementDef]) -> str:
    """One line for the picker, e.g. 'Started at 6. Best jump 3Lz (92%), best spin CCoSp4 (100%).'"""
    def best(kind: ElementType) -> str:
        trained = [catalog[c] for c, v in skater.consistency.items() if v > 0 and catalog[c].type is kind]
        if not trained:
            return "none yet"
        top = max(trained, key=lambda e: (training(skater, e) >= 50, e.base_value))
        return f"{top.code} ({training(skater, top)}%)"

    return f"Started skating at {start_age}. Best jump {best(ElementType.JUMP)}, best spin {best(ElementType.SPIN)}."


def generate_skater(
    age: int,
    rng: random.Random,
    reputation: float = 0,
    catalog: dict[str, ElementDef] | None = None,
    rules: Rules | None = None,
    calendar: dict | None = None,
    names: dict[str, list[str]] | None = None,
) -> Skater:
    """A random skater of this age, with a childhood of training behind her."""
    catalog = catalog or load_catalog()
    rules = rules or load_rules()
    calendar = calendar or load_calendar()
    names = names or load_names()
    r = rules.recruitment

    potential = roll_potential(rng, rules, reputation)
    stats = dict(potential)
    stats["stamina"] = max(r["min_potential"], potential["stamina"] - rng.randint(5, 15))
    strengths, weaknesses = roll_affinities(rng, catalog, rules)
    skater = Skater(
        name=f"{rng.choice(names['first'])} {rng.choice(names['last'])}",
        age=age,
        club=rng.choice(names["clubs"]),
        stats=stats,
        potential=potential,
        competitive_judgment=int(max(20, min(90, round(rng.gauss(50, 12))))),
        composure=int(max(25, min(80, round(rng.gauss(50, 8))))),
        energy=100,
        traits=["Perfectionist"] if rng.random() < r["perfectionist_chance"] else [],
        strengths=strengths,
        weaknesses=weaknesses,
    )
    start_age = min(age, roll_start_age(rng, rules))
    simulate_childhood(skater, age - start_age, catalog, rules, calendar, rng)
    skater.energy = 100
    skater.condition = "Normal"
    skater.programs = build_programs(skater, catalog, rules)
    for program in skater.programs.values():
        program.choreo_quality = rng.randint(40, 60)
        program.familiarity = 50
    skater.blurb = describe(skater, start_age, catalog)
    return skater
