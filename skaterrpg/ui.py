"""Terminal helpers shared by the menus: asking, picking elements, showing
capabilities, and running a competition. Only printing and asking here; the
rules are in the other modules.
"""

from __future__ import annotations

import random

from . import spins
from .capability import (LEARNED, LEARNING, LOCKED, MASTERED, NEW, can_practise, can_train_combo, ceiling, combo_status, combo_training, ladder, shown_training, spin_ceiling,
                         status, training)
from .competition import Competition
from .competition_categories import CATEGORY_LABELS, eligible_categories
from .condition import condition_modifier
from .engine import parse_element
from .minigame import AutoExecutor, KeyPressExecutor, LiveKeyExecutor
from .models import clean_name, ATTRIBUTES, ElementDef, ElementType, Event, Rules, Skater
from .rivals import record_event
from .day import feeling
from .pressure import mentality_needed
from .scoresheet import SEGMENT_NAMES, format_segment, format_standings
from .terminal import live_keys_supported

MARKS = {MASTERED: "M", LEARNED: "L", LEARNING: "~", NEW: "-", LOCKED: "x"}
LEGEND = "M mastered (85+)   L learned (50+)   ~ learning   - not started   x locked   (n) her natural limit"
FAMILY_NAMES = {
    "T": "Toe loop", "S": "Salchow", "Lo": "Loop", "F": "Flip", "Lz": "Lutz", "A": "Axel",
    "ChSp": "Choreographic", "LSp": "Layback", "CSp": "Camel", "SSp": "Sit", "FCSp": "Flying camel", "FSSp": "Flying sit",
    "CCoSp": "Combination", "FCCoSp": "Flying combo", "StSq": "Step sequence", "ChSq": "Choreo seq.",
}


# ---------------------------------------------------------------- asking


def choose(prompt: str, options: list[str]) -> int:
    width = len(str(len(options)))
    for i, opt in enumerate(options, 1):
        print(f"  {i:>{width}}. {opt}")
    while True:
        answer = input(f"{prompt} [1-{len(options)}]: ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return int(answer) - 1
        print("  Please type one of the numbers above.")


def ask_name(what: str, now: str) -> str:
    return clean_name(input(f"{what} [Enter keeps {now}]: "), now)


def confirm(prompt: str) -> bool:
    return input(f"{prompt} [y/n]: ").strip().lower().startswith("y")


def pause() -> None:
    input("\nPress Enter to continue...")


def choose_category(skater: Skater) -> str:
    """One of the categories she is old enough for; no question if there is only one."""
    options = eligible_categories(skater.age)
    if len(options) == 1:
        print(f"\nAt {skater.age} she competes in {CATEGORY_LABELS[options[0]]}.")
        return options[0]
    print(f"\nAt {skater.age} she can choose her category for the season:")
    return options[choose("Category", [CATEGORY_LABELS[c] for c in options])]


# ---------------------------------------------------------------- skater


def show_skater(skater: Skater, rules: Rules | None = None) -> None:
    print(f"\n{skater.name}, {skater.age}  ({skater.club})")
    if skater.blurb:
        print(f"  {skater.blurb}")
    print("  " + "  ".join(f"{k.replace('_', ' ').capitalize()} {skater.stat(k)}/{skater.potential_of(k)}" for k in ATTRIBUTES)
          + "   (current/potential)")
    condition = skater.condition
    if rules:
        condition += f" ({condition_modifier(skater.condition, rules):+d})"
    print(f"  Reputation {skater.reputation}  Composure {skater.composure}  Energy {skater.energy}  Condition {condition}"
          f"  Traits: {', '.join(skater.traits) or '-'}")
    print(f"  Strengths: {', '.join(skater.strengths) or '-'}   Weaknesses: {', '.join(skater.weaknesses) or '-'}")
    for seg, prog in skater.programs.items():
        print(f"  {SEGMENT_NAMES[seg]}: {', '.join(prog.elements)}")


def element_line(skater: Skater, element: ElementDef, catalog: dict[str, ElementDef], rules: Rules) -> str:
    """'3Lz  Triple Lutz            68%  learned    limit 100'"""
    if element.is_leveled_spin:
        value = spins.mastery(skater, element.family)
        return (f"{element.family:<7}{element.name.split(' Level')[0].replace(' (Base)', ''):<38}{value:>3}%  {spins.level_name(value):<10} "
                f"limit {spin_ceiling(skater, element, rules, natural=True)}%  {can_practise(skater, element, catalog, rules)[1]}")
    st = status(skater, element, catalog, rules)
    return (f"{element.code:<7}{element.name:<38}{training(skater, element):>3}%  {st:<10}"
            f"limit {ceiling(skater, element, rules)}%")


def element_cell(skater: Skater, element: ElementDef, catalog: dict[str, ElementDef], rules: Rules) -> str:
    st = status(skater, element, catalog, rules)
    cell = f"{training(skater, element):>3} {MARKS[st]}"
    top = ceiling(skater, element, rules)
    if 0 < top < 100:
        cell += f"({top})"
    return f"{cell:<11}"


def show_capabilities(skater: Skater, catalog: dict[str, ElementDef], rules: Rules) -> None:
    """Every element ladder as a table of training %."""
    print(f"\nCAPABILITIES  -  {skater.name}")
    print("  " + LEGEND)
    families: dict[tuple[ElementType, str], ElementDef] = {}
    for e in catalog.values():
        families.setdefault((e.type, e.family), e)

    print(f"\n  {'JUMPS':<16}" + "".join(f"{h:<11}" for h in ("single", "double", "triple", "quad")))
    for (kind, family), e in families.items():
        if kind is ElementType.JUMP:
            row = {r.rank: r for r in ladder(e, catalog)}
            cells = [element_cell(skater, row[k], catalog, rules) if k in row else " " * 11 for k in (1, 2, 3, 4)]
            print(f"  {FAMILY_NAMES.get(family, family):<16}" + "".join(cells))
    print(f"\n  {'IN COMBINATION':<16}(as the second or third jump; opens at {rules.combo_jumps['unlock_at']}% of the solo jump)")
    for (kind, family), e in families.items():
        if kind is ElementType.JUMP:
            cells = [f"{f'{combo_training(skater, r):>3} {MARKS[combo_status(skater, r, rules)]}':<11}" for r in ladder(e, catalog)]
            print(f"  {'+' + FAMILY_NAMES.get(family, family):<16}" + "".join(cells))

    print("\n  SPINS (one mastery each, a level every 20%)")
    for e in spins.one_per_spin(skater, [e for e in catalog.values() if e.is_leveled_spin], catalog):
        print("  " + element_line(skater, e, catalog, rules))
    print(f"\n  {'STEPS / CHOREO':<22}" + "".join(f"{h:<11}" for h in ("base", "level 1", "level 2", "level 3", "level 4")))
    for (kind, family), e in families.items():
        if kind is not ElementType.JUMP and not e.is_leveled_spin:
            row = {r.rank: r for r in ladder(e, catalog)}
            cells = [element_cell(skater, row[k], catalog, rules) if k in row else " " * 11 for k in range(5)]
            print(f"  {FAMILY_NAMES.get(family, family) + ' (' + family + ')':<22}"[:24] + "".join(cells))


# ---------------------------------------------------------------- picking elements

CATEGORIES = [
    ("Jump", ElementType.JUMP),
    ("Spin", ElementType.SPIN),
    ("Step sequence", ElementType.STEP),
    ("Choreographic sequence", ElementType.CHOREO),
]


def pick_from(kind: ElementType, skater: Skater, catalog: dict[str, ElementDef], rules: Rules, prompt: str,
              elements: list[ElementDef] | None = None) -> ElementDef:
    """One element of a kind, or of the given `elements`."""
    elements = elements or [e for e in catalog.values() if e.type is kind]
    if kind is ElementType.SPIN:
        elements = spins.one_per_spin(skater, elements, catalog)
    print(f"\n        {'Element':<38}{'trained':>8}  {'status':<9}")
    return elements[choose(prompt, [element_line(skater, e, catalog, rules) for e in elements])]


def pick_element(skater: Skater, catalog: dict[str, ElementDef], rules: Rules, prompt: str = "Element") -> ElementDef:
    """Category, then element. Shows training %, status and limit for each."""
    print("\nWhich kind?")
    kind = CATEGORIES[choose("Kind", [name for name, _ in CATEGORIES])][1]
    return pick_from(kind, skater, catalog, rules, prompt)


def pick_combo_jump(skater: Skater, catalog: dict[str, ElementDef], rules: Rules, prompt: str,
                    elements: list[ElementDef] | None = None) -> ElementDef:
    """A jump to do behind another one, with her training for it in combination."""
    elements = elements or [e for e in catalog.values() if e.is_jump]
    return elements[choose(prompt, [f"+{e.code:<6}{e.name:<38}{combo_training(skater, e):>3}%  {combo_status(skater, e, rules):<10}"
                                    f"{can_train_combo(skater, e, rules)[1]}" for e in elements])]


def describe_planned(code: str, skater: Skater, catalog: dict[str, ElementDef], rules: Rules) -> str:
    """'3Lz+3T   68/85%   learned/mastered' for a program line."""
    parts = parse_element(code, catalog)
    pct = "/".join(str(shown_training(skater, p, n > 0)) for n, p in enumerate(parts)) + "%"
    statuses = "/".join(combo_status(skater, p, rules) if n else status(skater, p, catalog, rules) for n, p in enumerate(parts))
    return f"{code:<12}{pct:<10}{statuses}"


# ---------------------------------------------------------------- competing


def pick_executor(rules: Rules, rng: random.Random, auto: bool | None = None, no_live: bool = False):
    if auto is None:
        print("\nHow do you want to skate?")
        auto = choose("Mode", ["Play each element (type the keys)", "Auto (dice roll)"]) == 1
    learned = rules.capability["learned"]
    if auto:
        return AutoExecutor(rng, learned)
    live = live_keys_supported() and not no_live
    if live:
        executor = LiveKeyExecutor(
            rules.keys, rng, luck_scale=rules.luck_scale, surprise_chance=rules.surprise_chance,
            learned_at=learned, floor=rules.landing_floor, decide_seconds=rules.plan_b["decide_seconds"],
        )
    else:
        executor = KeyPressExecutor(rules.keys, rng, luck_scale=rules.luck_scale, learned_at=learned, floor=rules.landing_floor)
    print("\nFor each element you'll see keys to type, e.g.")
    print("  SPIN  A  S  D  F      STEP  E  R  T  Y      JUMP  Q  P  1  0  (left, right, left...)")
    print("Every jump has its own left/right pattern; a toe loop always goes left right right left left ...")
    print("Harder jumps reach further: easy Q W / O P, mid adds Z X / . ,  hard adds 1 2 / 9 0 /")
    if live:
        print("Press Space when ready, then type the keys before the bar runs out (no Enter needed).")
        print("Watch out: sometimes a key ahead of you changes (magenta with '!'), more often when she is nervous (less mentality than the event asks for).")
    else:
        print("Type them (spaces optional) and press Enter before time runs out.")
    print("A combination is one element; a fall ends it. A clean landing helps the next jump, a bad one hurts.")
    print("Plan B: after a shaky landing in a combination, quickly press Space (go), D (double it) or S (skip).")
    print("Skipped or fell? Land a later solo jump clean and you'll be offered to tag the missing jump on.")
    print("Even typed right, she can slip. Elements she hasn't learned (under 50%) rarely hold.")
    return executor


def run_competition(
    skater: Skater,
    event: Event,
    catalog: dict[str, ElementDef],
    rules: Rules,
    executor,
    names: dict[str, list[str]],
    rng: random.Random,
    category: str = "senior",
    season: str = "2026-27",
    pool: list | None = None,
    week: int = 14,
    season_number: int = 1,
    before_free=None,  # called with the competition between the short and the free
) -> tuple[int, int, float, dict, dict]:
    """Skate the category's programs. Returns (place, field size, total, TES and PCS by segment, results by segment)."""
    print(f"\n{'=' * 68}\n  {event.name.upper()}  ({event.level}, {CATEGORY_LABELS[category]})\n{'=' * 68}")
    print(f"Condition: {skater.condition}  (consistency {condition_modifier(skater.condition, rules):+d})")
    competition = Competition(event, skater, catalog, rules, executor, names, rng, category, season, pool, week)
    print(f"Mentality: {skater.stat('mentality')}, this event asks for {mentality_needed(event, category, rules)}"
          + (" (less consistent, more nerves)" if competition.pressure > 0 else ""))
    for segment in competition.segments:
        if before_free and segment == "free" and "short" in competition.results:
            before_free(competition)
        input(f"\nPress Enter to start the {SEGMENT_NAMES[segment]}...")
        if mood := feeling(competition.days[segment], rules):
            print(f"She feels {'sharp' if mood == 'sharp' else 'a little off'} today.")
        if competition.carried(segment):
            print(f"{'Better' if competition.carried(segment) > 0 else 'Worse'} than expected in the short program: {competition.carried(segment):+.2f} on each component.")
        result = competition.skate(segment)
        print("\n" + format_segment(result, event.name))
        print("\n" + format_standings(competition.standings(segment), segment, competition.segment_place))
    if competition.restore_programs():
        print("\nHer free skate is back to the program she came with.")
    final = competition.standings("free")
    place = [e.is_player for e in final].index(True) + 1
    if pool is not None:
        record_event(pool, [e.rival for e in final], event, season_number)
    print(f"\n{skater.name} finishes {place} of {len(final)} at the {event.name}.")
    return place, len(final), competition.player.total, competition.marks(), competition.results
