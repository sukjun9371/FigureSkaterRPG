"""Random skaters: roll her talent, then simulate her childhood.

    generate_skater(age, rng) -> Skater

1. Talent: each attribute's potential is drawn around an average (70 by
   default). A more reputable club raises that average, which shifts the odds
   toward talented recruits but never guarantees one. Strengths, weaknesses,
   composure and traits are rolled too.
2. Start age: when she began skating (mostly around 6).
3. Childhood: every week from her start age to today is played with the real
   training rules (training.py), following a sensible coaching plan: lower
   rotations and levels first, about two jump sessions for every spin/step
   session, regular attribute sessions, rest when energy runs low, competition
   weeks without training. So what she
   can do matches the game's pacing (design decision D9), and her talent,
   strengths and weaknesses show in it.
4. Programs: a legal short and free program from what she can do.

Numbers live in data/rules.json under "recruitment" (provisional).

Her attributes start at a share of their potential and grow through the same
training, so a young recruit still has a lot of room.
"""

from __future__ import annotations

import random

from . import spins
from .capability import can_train, can_train_combo, combo_training, ladder, shown_training, training
from .choreography import quality_limit
from .condition import update_condition
from .data_loader import load_calendar, load_catalog, load_club_rules, load_names, load_rules
from .models import ATTRIBUTES, ElementDef, ElementType, Rules, Skater
from .programs import build_programs
from .training import competition_energy, rest, train_attribute, train_combo, train_element, weekly_recovery

JUMP_FAMILIES = ["T", "S", "Lo", "F", "Lz", "A"]
# The coach first builds what the standard programs need (D9): triples and
# the 2A, the three basic spins with the flying camel and the combination that
# need them (plus any spin she is strong at), steps and
# the choreo sequence. Everything else (3A, quads, other spins) comes after.
CORE_SPINS = ["CSp", "SSp", "LSp", "FCSp", "CCoSp", "ChSp"]
CORE_TOP_RANK = {"A": 2}  # Axel ladder stops at 2A in the first phase; other jumps at triples
CORE_JUMP_RANK = 3


# ---------------------------------------------------------------- talent


def mean_potential(rules: Rules, reputation: float = 0) -> float:
    """Average potential of a recruit; club reputation (0-100) raises it."""
    r = rules.recruitment
    return r["mean_potential"] + r["reputation_bonus"] * max(0, min(100, reputation)) / 100


def roll_potential(rng: random.Random, rules: Rules, reputation: float = 0, shift: float = 0) -> dict[str, int]:
    r = rules.recruitment
    mean = mean_potential(rules, reputation) + shift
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

    Jumps: each rung to 100% before the next (design decision D1). A spin: the
    level she is at, while its mastery can still grow. Steps: lower levels to 'learned' (they open the next level), the top level
    to 100%.
    """
    learned = rules.capability["learned"]
    rungs = ladder(top, catalog)
    if top.is_leveled_spin:
        return rungs[spins.level_of(spins.mastery(skater, top.family))] if can_train(skater, top, catalog, rules)[0] else None
    for rung in rungs:
        goal = 100 if (rung.is_jump or rung is rungs[-1]) else learned
        if training(skater, rung) < goal:
            return rung if can_train(skater, rung, catalog, rules)[0] else None
    return None


def _coach_pick(skater: Skater, catalog: dict[str, ElementDef], rules: Rules, rng: random.Random) -> ElementDef | None:
    """This session's element: about jump_share of them on jumps, easiest rungs first."""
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


def _combo_pick(skater: Skater, catalog: dict[str, ElementDef], rules: Rules) -> ElementDef | None:
    """The next jump to learn in combination: as soon as the solo jump allows it."""
    goal = rules.combo_jumps["coach_goal"]
    return next((catalog[c] for c in rules.combo_jumps["coach"]
                 if combo_training(skater, catalog[c]) < goal and can_train_combo(skater, catalog[c], rules)[0]), None)


def _attribute_pick(skater: Skater, rules: Rules) -> str | None:
    """The trainable attribute furthest behind its potential, or None."""
    share = {a: skater.stat(a) / max(1, skater.potential_of(a)) for a, x in rules.training["attributes"].items()
             if "limit_chance" not in x}  # jumping, spinning and footwork grow with their elements
    name = min(share, key=share.get)
    return name if share[name] < 1 else None


def _childhood_session(skater: Skater, catalog: dict[str, ElementDef], rules: Rules, rng: random.Random) -> None:
    if rng.random() < rules.recruitment["idle_share"]:
        return
    if skater.energy - rules.training["energy"]["jump"] < rules.recruitment["rest_below_energy"]:
        rest(skater, rules, rng)
        return
    attribute = _attribute_pick(skater, rules)
    element = None if attribute and rng.random() < rules.recruitment["attribute_share"] else _coach_pick(skater, catalog, rules, rng)
    combo = _combo_pick(skater, catalog, rules) if element is not None and element.is_jump else None
    if combo is not None:
        train_combo(skater, combo, catalog, rules, rng, can_overcome=False)
    elif element is not None:
        boost = rules.recruitment["childhood_spin_boost"] if element.is_leveled_spin else 1.0
        train_element(skater, element, catalog, rules, rng, boost, can_overcome=False)
    elif attribute:
        boost = rules.recruitment["childhood_program_boost"] if attribute in rules.training["program_attributes"] else 1.0
        train_attribute(skater, attribute, rules, rng, boost)
    else:
        rest(skater, rules, rng)


def simulate_childhood(
    skater: Skater, seasons: int, catalog: dict[str, ElementDef], rules: Rules, calendar: dict, rng: random.Random
) -> None:
    """Play `seasons` years of weekly training on the real calendar."""
    skater.condition = rules.recruitment["childhood_condition"]
    competition_weeks = set(calendar["childhood_competition_weeks"])
    for _ in range(seasons):
        for week in range(1, calendar["season_weeks"] + 1):
            if week in competition_weeks:
                competition_energy(skater, rules)
            else:
                for _ in range(rules.training["sessions_per_week"]):
                    _childhood_session(skater, catalog, rules, rng)
            weekly_recovery(skater, rules)


# ---------------------------------------------------------------- the whole skater


def describe(skater: Skater, start_age: int, catalog: dict[str, ElementDef]) -> str:
    """One line for the picker, e.g. 'Started at 6. Best jump 3Lz (92%), best spin CCoSp4 (100%).'"""
    def best(kind: ElementType) -> str:
        trained = [catalog[c] for c, v in skater.consistency.items() if v > 0 and catalog[c].type is kind]
        if not trained:
            return "none yet"
        top = max(trained, key=lambda e: (training(skater, e) >= 50, e.base_value))
        return f"{top.code} ({shown_training(skater, top)}%)"

    return f"Started skating at {start_age}. Best jump {best(ElementType.JUMP)}, best spin {best(ElementType.SPIN)}."


def generate_skater(
    age: int,
    rng: random.Random,
    reputation: float = 0,
    catalog: dict[str, ElementDef] | None = None,
    rules: Rules | None = None,
    calendar: dict | None = None,
    names: dict[str, list[str]] | None = None,
    talent_shift: float = 0,
) -> Skater:
    """A random skater of this age, with a childhood of training behind her."""
    catalog = catalog or load_catalog()
    rules = rules or load_rules()
    calendar = calendar or load_calendar()
    names = names or load_names()
    r = rules.recruitment

    potential = roll_potential(rng, rules, reputation, talent_shift)
    stats = {a: round(v * r["start_share"]) for a, v in potential.items()}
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
    update_condition(skater, rules)
    skater.programs = build_programs(skater, catalog, rules)
    for program in skater.programs.values():
        program.choreo_quality = rng.randint(40, 60)
        program.familiarity = 50
        quality_limit(program)
    skater.blurb = describe(skater, start_age, catalog)
    return skater


def first_candidates(rng: random.Random, catalog: dict[str, ElementDef] | None = None, rules: Rules | None = None,
                     calendar: dict | None = None, names: dict[str, list[str]] | None = None) -> list[Skater]:
    """The skaters to choose from for a new career, as many as the club's
    off-season search shows, each of a random age, mostly 10-14 (first_age_weights);
    no two are the same age."""
    rules, r = rules or load_rules(), load_club_rules()["scouting"]
    weights = {int(age): w for age, w in rules.recruitment["first_age_weights"].items()}
    ages: list[int] = []
    while len(ages) < r["candidates"]:
        ages.append(rng.choices(list(weights), list(weights.values()))[0])
        del weights[ages[-1]]
    found: list[Skater] = []
    for one in sorted(ages):
        skater = generate_skater(one, rng, catalog=catalog, rules=rules, calendar=calendar, names=names)
        while any(skater.name == x.name for x in found):
            skater = generate_skater(one, rng, catalog=catalog, rules=rules, calendar=calendar, names=names)
        found.append(skater)
    return found
