"""Category eligibility and season-aware competition rule data.

The values here are the game's documented design baseline, not a claim that
all ISU-derived details have been officially verified. Unverified fields are
marked explicitly and must not be treated as scoring authority.
"""
from __future__ import annotations

import copy
from typing import Any

# Same as rules.json capability.learned: below this an element is not in her repertoire yet.
LEARNED = 50

CATEGORIES = ("novice", "junior", "senior")
CATEGORY_LABELS = {"novice": "Novice", "junior": "Junior", "senior": "Senior"}
DEFAULT_SEASON_START_YEAR = 2026
BASELINE_SEASON = "2026-27"  # first season with a complete rule table


def season_id(start_year: int) -> str:
    return f"{int(start_year)}-{str(int(start_year) + 1)[-2:]}"


def eligible_categories(age_on_july_1: int) -> list[str]:
    """Return eligible categories in progression order for age on July 1."""
    age = int(age_on_july_1)
    result = []
    if age < 16:
        result.append("novice")
    if 13 <= age < 19:
        result.append("junior")
    if age >= 17:
        result.append("senior")
    return result


def recommended_category(age_on_july_1: int) -> str:
    """Conservative default only; player choice always takes precedence."""
    eligible = eligible_categories(age_on_july_1)
    if not eligible:
        raise ValueError("No eligible competition category for this age.")
    # Keep younger skaters in Novice; at overlap ages prefer the lower category.
    return eligible[0]


def validate_category_choice(category: str, age_on_july_1: int) -> str:
    value = str(category).lower()
    if value not in CATEGORIES:
        raise ValueError(f"Unknown category: {category}")
    if value not in eligible_categories(age_on_july_1):
        raise ValueError(f"{CATEGORY_LABELS[value]} is not age-eligible at age {age_on_july_1}.")
    return value


# Second-half jump bonus, ISU Sports Rules 2026, Rule 353 1.h)iii): base value
# (never GOE) x 1.1 for the last jump element(s) started in the second half.
# Novice has no entry: its own rule is not verified yet.
BONUS_SHORT = {"factor": 1.1, "jump_elements": 1}
BONUS_FREE = {"factor": 1.1, "jump_elements": 3}
# Junior and Senior free skating, ISU Technical Panel Handbook, Single Skating
# 2026-27: up to two combinations, or one combination and one sequence; one of
# them may have three jumps, the other two. A sequence is a group in which a
# later jump is an Axel. (Eulers are not in elements.csv, so none can occur.)
FREE_JUMP_GROUPS = {"max_combinations": 2, "max_sequences": 1, "max_jumps_per_combination": 3,
                    "max_three_jump_combinations": 1, "jump_repetition": True}

# The current baseline is for the 2026-27 game season. Unknown detailed
# constraints remain None and are surfaced as validation-required metadata.
SEASON_RULES: dict[str, dict[str, Any]] = {
    "2026-27": {
        "novice": {
            "short": None,
            "free": {
                "duration_seconds": 150, "duration_tolerance_seconds": 10,
                "max_jump_elements": 5, "requires_axel": True,
                "max_jump_rotations": 2, "max_combinations": 2,
                "max_jumps_per_combination": 2, "spin_count": 2,
                "spin_types": ["combination", "one_position"],
                "max_step_sequences": 1, "max_element_level": 2,
                "validation_status": "draft; detailed ISU constraints require verification",
                "unverified": ["jump_repetition", "spin_revolutions", "flying_entry", "sequence_definition"],
            },
        },
        "junior": {
            "short": {
                "duration_seconds": 160, "duration_tolerance_seconds": 10,
                "required_element_count": 7, "second_half_bonus": BONUS_SHORT, "solo_jump": "Lz",
                "flying_spin": "FCSp", "one_position_spin_alternatives": ["LSp", "SSp"],
                "validation_status": "2026-27 solo jump and spins checked against the ISU handbook",
                "unverified": ["minimum_jump_rotations"],
            },
            "free": {
                "duration_seconds": 210, "duration_tolerance_seconds": 10,
                "max_jump_elements": 6, "requires_axel": True, "max_spins": 3,
                "second_half_bonus": BONUS_FREE, **FREE_JUMP_GROUPS,
                "spin_types": ["combination", "flying", "choreographic"],
                "max_choreographic_sequences": 1, "max_step_sequences": 0,
                "validation_status": "jump limits checked against the ISU handbook; spin details still open",
                "unverified": ["spin_requirements"],
            },
        },
        "senior": {
            "short": {
                "duration_seconds": 160, "duration_tolerance_seconds": 10,
                "required_element_count": 7, "second_half_bonus": BONUS_SHORT,
                "validation_status": "requires official season rule validation",
                "unverified": ["complete_required_element_list"],
            },
            "free": {
                "duration_seconds": 240, "duration_tolerance_seconds": 10,
                "max_jump_elements": 6, "requires_axel": True, "max_spins": 3,
                "second_half_bonus": BONUS_FREE, **FREE_JUMP_GROUPS,
                "max_step_sequences": 1, "max_choreographic_sequences": 1,
                "validation_status": "jump limits checked against the ISU handbook; spin details still open",
                "unverified": ["spin_composition"],
            },
        },
    },
    "2029-30": {
        "junior": {"short": {"duration_seconds": 160, "duration_tolerance_seconds": 10,
            "required_element_count": 7, "solo_jump": "Lz", "flying_spin": "FSSp",
            "one_position_spin_alternatives": [],
            "validation_status": "extrapolated from the documented rotation; not an official published rule",
            "unverified": ["all_future_season_requirements"]}}
    },
    "2028-29": {
        "junior": {"short": {"duration_seconds": 160, "duration_tolerance_seconds": 10,
            "required_element_count": 7, "solo_jump": "Lo", "flying_spin": "FCSp",
            "one_position_spin_alternatives": [],
            "validation_status": "extrapolated from the documented rotation; not an official published rule",
            "unverified": ["all_future_season_requirements"]}}
    },
    "2027-28": {
        "junior": {"short": {"duration_seconds": 160, "duration_tolerance_seconds": 10,
            "required_element_count": 7, "solo_jump": "F", "flying_spin": "FSSp",
            "one_position_spin_alternatives": [],
            "validation_status": "extrapolated from the documented rotation; not an official published rule",
            "unverified": ["all_future_season_requirements"]}}
    },
    "2025-26": {
        "junior": {
            "short": {
                "duration_seconds": 160, "duration_tolerance_seconds": 10,
                "required_element_count": 7, "solo_jump": "Lo",
                "flying_spin": "FSSp", "one_position_spin_alternatives": ["LSp", "CSp"],
                "validation_status": "historical baseline; verify before using for official simulation",
                "unverified": ["complete_required_element_list"],
            }
        }
    },
    "2024-25": {
        "junior": {
            "short": {
                "duration_seconds": 160, "duration_tolerance_seconds": 10,
                "required_element_count": 7, "solo_jump": "F",
                "flying_spin": "FCSp", "one_position_spin_alternatives": ["LSp", "SSp"],
                "validation_status": "historical baseline; verify before using for official simulation",
                "unverified": ["complete_required_element_list"],
            }
        }
    },
}


def segments_for_category(category: str) -> tuple[str, ...]:
    value = validate_category_name(category)
    return ("free",) if value == "novice" else ("short", "free")


def validate_category_name(category: str) -> str:
    value = str(category).lower()
    if value not in CATEGORIES:
        raise ValueError(f"Unknown category: {category}")
    return value


def get_segment_rules(category: str, season: str, segment: str) -> dict[str, Any] | None:
    value = validate_category_name(category)
    if segment not in segments_for_category(value):
        return None
    # Published (or extrapolated) details for a later season are laid over the
    # latest earlier season that has rules, so a long career never runs out.
    known = {s: SEASON_RULES[s].get(value, {}).get(segment) for s in sorted(SEASON_RULES) if s <= season}
    known = {s: r for s, r in known.items() if r}
    if not known:
        return None
    if season < BASELINE_SEASON:
        return copy.deepcopy(known.get(season))
    merged: dict[str, Any] = {}
    for rules_season, rules in known.items():
        if rules_season >= BASELINE_SEASON:
            merged.update(copy.deepcopy(rules))
    latest = max(known)
    if latest != season:
        merged["validation_status"] = f"carried over from {latest}; {season} rules are not published or not checked yet"
    return merged


def category_view(age: int, start_year: int = DEFAULT_SEASON_START_YEAR) -> dict[str, Any]:
    eligible = eligible_categories(age)
    season = season_id(start_year)
    return {
        "age_on_july_1": int(age),
        "season": season,
        "eligible": [{"id": c, "label": CATEGORY_LABELS[c]} for c in eligible],
        "recommended": recommended_category(age),
        "segments": {c: list(segments_for_category(c)) for c in eligible},
    }



def adapt_programs_for_category(programs: dict, skater, catalog: dict, category: str, season: str) -> dict:
    """Build a category-appropriate layout from the skater's generated programs.

    Only confirmed structural limits are applied. The season rule table keeps
    unresolved official requirements visible for the editor and validator.
    """
    from .models import ElementType

    value = validate_category_name(category)
    adapted = dict(programs)

    def kind(code: str):
        return catalog[code.split("+", 1)[0]].type

    def keep_segment(source, *, jumps=None, spins=None, steps=None, choreo=None):
        selected = []
        counts = {ElementType.JUMP: 0, ElementType.SPIN: 0, ElementType.STEP: 0, ElementType.CHOREO: 0}
        limits = {ElementType.JUMP: jumps, ElementType.SPIN: spins, ElementType.STEP: steps, ElementType.CHOREO: choreo}
        for code in source.elements:
            element_type = kind(code)
            limit = limits[element_type]
            if limit is None or counts[element_type] < limit:
                selected.append(code)
                counts[element_type] += 1
        return type(source)(source.segment, selected, source.choreo_quality, source.familiarity)

    free = adapted["free"]
    if value == "novice":
        free = keep_segment(free, jumps=5, spins=2, steps=1, choreo=0)
        combo_count = 0
        for i, entry in enumerate(free.elements):
            if kind(entry) is ElementType.JUMP:
                parts = entry.split("+")
                if len(parts) > 1:
                    combo_count += 1
                    if combo_count > 2:
                        parts = parts[:1]
                    else:
                        parts = parts[:2]
                free.elements[i] = "+".join(parts)
        jump_codes = [part for entry in free.elements if kind(entry) is ElementType.JUMP for part in entry.split("+")]
        if not any(catalog[c].family == "A" for c in jump_codes):
            axel = _best_code(catalog, skater, "A", ElementType.JUMP, max_rank=2)
            if axel:
                jump_indexes = [i for i, entry in enumerate(free.elements) if kind(entry) is ElementType.JUMP]
                if jump_indexes:
                    free.elements[jump_indexes[-1]] = axel
        free.elements = [_reduce_jump_parts(code, catalog) for code in free.elements]
        spin_indexes = [i for i, entry in enumerate(free.elements) if kind(entry) is ElementType.SPIN]
        if len(spin_indexes) == 2:
            combo = _first_best(catalog, skater, COMBINATION_SPIN_FAMILIES)
            one_position = _first_best(catalog, skater, ONE_POSITION_SPIN_FAMILIES)
            if combo:
                free.elements[spin_indexes[0]] = combo
            if one_position:
                free.elements[spin_indexes[1]] = one_position
    elif value == "junior":
        free = keep_segment(free, jumps=6, spins=3, steps=0, choreo=1)
    else:
        free = keep_segment(free, jumps=6, spins=3, steps=1, choreo=1)
    adapted["free"] = free

    if value == "junior":
        short = adapted["short"]
        short = type(short)(short.segment, list(short.elements), short.choreo_quality, short.familiarity)
        rules = get_segment_rules(value, season, "short") or {}
        prescribed = rules.get("solo_jump")
        if prescribed:
            solo_indexes = [
                i for i, entry in enumerate(short.elements)
                if kind(entry) is ElementType.JUMP and "+" not in entry
                and catalog[entry].family != "A"
            ]
            replacement = _best_code(catalog, skater, prescribed, ElementType.JUMP)
            if solo_indexes and replacement:
                previous = short.elements[solo_indexes[-1]]
                short.elements[solo_indexes[-1]] = replacement
                _keep_solo_out_of_combination(short.elements, replacement, previous, skater, catalog)
        # The three spins are filled by role: the prescribed flying spin, the
        # one-position spin, and the change-foot combination spin.
        spin_indexes = [i for i, entry in enumerate(short.elements) if kind(entry) is ElementType.SPIN]
        current = [short.elements[i] for i in spin_indexes]
        family_of = lambda code: catalog[code].family  # noqa: E731
        combo = next((c for c in current if family_of(c) in SHORT_COMBINATION_SPINS), None) \
            or _first_best(catalog, skater, SHORT_COMBINATION_SPINS)
        flying = _best_code(catalog, skater, rules["flying_spin"], ElementType.SPIN) if rules.get("flying_spin") \
            else next((c for c in current if family_of(c) in ("FCSp", "FSSp")), None)
        alternatives = rules.get("one_position_spin_alternatives") or ONE_POSITION_SPIN_FAMILIES
        one_position = _first_best(catalog, skater, alternatives)
        wanted = [c for c in (flying, one_position, combo) if c]
        for i, code in zip(spin_indexes, wanted):
            short.elements[i] = code
        adapted["short"] = short
    return adapted


COMBINATION_SPIN_FAMILIES = ("CCoSp", "FCCoSp")
SHORT_COMBINATION_SPINS = ("CCoSp",)  # no flying entry in the short program (decision D17)
ONE_POSITION_SPIN_FAMILIES = ("LSp", "CSp", "SSp")


def programs_for_category(skater, catalog: dict, rules, category: str, season: str) -> dict:
    """Fresh short and free programs for a category and season from what she can
    do now, with the late jumps placed to earn the second-half bonus."""
    from .program_clock import arrange_for_bonus
    from .programs import build_programs

    programs = adapt_programs_for_category(build_programs(skater, catalog, rules), skater, catalog, category, season)
    for segment, program in programs.items():
        program.elements = arrange_for_bonus(program.elements, catalog, rules, get_segment_rules(category, season, segment))
    return programs


def program_problems(program, catalog: dict, rules, category: str, season: str) -> list[str]:
    """Every rule problem of a planned program in her category and season."""
    from .programs import validate_program

    layout = validate_program(program, catalog, rules) if (category, program.segment) == ("senior", "short") else []
    return layout + validate_category_program(program, catalog, category, season)


def _keep_solo_out_of_combination(elements: list[str], solo: str, previous: str, skater, catalog: dict) -> None:
    """The short program's solo jump may not appear in its combination too.
    Swap in the solo jump it replaced, or her best other toe loop or loop."""
    from .models import ElementType

    for i, entry in enumerate(elements):
        parts = entry.split("+")
        if len(parts) < 2 or solo not in parts:
            continue
        at = parts.index(solo)
        if at == 0 and previous not in parts:
            parts[0] = previous
        else:
            options = [_best_code(catalog, skater, f, ElementType.JUMP) for f in ("T", "Lo", "S")]
            parts[at] = next(c for c in options if c and c != solo and c not in parts)
        elements[i] = "+".join(parts)


def _best_code(catalog: dict, skater, family: str, element_type, max_rank: int | None = None,
               learned: int = LEARNED) -> str | None:
    """Her best version of a family, the way the program builder chooses.

    Only versions she has learned (or, if none, her best-trained ones) count.
    Jumps: the most valuable for her (base value x consistency squared), so a
    79% 3Lz beats a 100% 2Lz. Spins/steps: the highest level she has learned.
    """
    from .programs import _level_key, _usable, _value

    candidates = [e for e in catalog.values() if e.type is element_type and e.family == family
                  and (max_rank is None or e.rank <= max_rank)]
    if not candidates:
        return None
    usable = _usable(candidates, skater, learned)
    if not any(skater.consistency.get(e.code, 0) >= learned for e in usable):
        # Nothing learned yet: the easiest version is the one to start on.
        return min(usable, key=lambda e: e.rank).code
    key = (lambda e: _value(e, skater)) if candidates[0].is_jump else (lambda e: _level_key(e, skater))
    return max(usable, key=key).code


def _first_best(catalog: dict, skater, families, learned: int = LEARNED) -> str | None:
    """Her best spin among several families: a learned one at the highest level."""
    from .models import ElementType
    from .programs import _level_key

    codes = [c for c in (_best_code(catalog, skater, f, ElementType.SPIN, learned=learned) for f in families) if c]
    if not codes:
        return None
    return max(codes, key=lambda c: (skater.consistency.get(c, 0) >= learned, _level_key(catalog[c], skater)))


def _reduce_jump_parts(code: str, catalog: dict) -> str:
    """Reduce any Novice jump above double to the same family's double/single."""
    reduced = []
    for part in code.split("+"):
        element = catalog[part]
        if element.is_jump and element.rank > 2:
            choices = [e for e in catalog.values() if e.is_jump and e.family == element.family and e.rank <= 2]
            if choices:
                element = max(choices, key=lambda e: e.rank)
        reduced.append(element.code)
    return "+".join(reduced)


def validate_category_program(program, catalog: dict, category: str, season: str) -> list[str]:
    """Rule problems of a planned program."""
    entries = [entry.split("+") for entry in program.elements]
    return _structure_problems(entries, catalog, category, season, program.segment)


def validate_executed_program(executed_elements: list, catalog: dict, category: str, season: str, segment: str) -> list[str]:
    """Evaluate the elements actually performed after a segment is complete.

    This is deliberately post-performance and advisory: it never rewrites the
    score or prevents a player from choosing a physically possible Plan B.
    """
    from .engine import skated_code

    entries = []
    for element in executed_elements:
        codes = [skated_code(part) for part in element.executed.split("+")]
        entries.append([code for code in codes if code in catalog])
    entries = [entry for entry in entries if entry]
    if not entries:
        return []
    if segment not in segments_for_category(category):
        return _structure_problems(entries, catalog, category, season, segment)
    return [f"As skated: {problem}" for problem in _structure_problems(entries, catalog, category, season, segment)]


def _structure_problems(entries: list[list[str]], catalog: dict, category: str, season: str, segment: str) -> list[str]:
    """The one rule check behind the program editor and the review after skating.
    Each entry is one element: a list of codes, more than one for a combination."""
    from .models import ElementType
    from .programs import jump_repetition_problems

    value = validate_category_name(category)
    if segment not in segments_for_category(value):
        return [f"{CATEGORY_LABELS[value]} does not contest the {segment} segment."]
    rules = get_segment_rules(value, season, segment)
    if not rules:
        return []
    name = f"{CATEGORY_LABELS[value]} {'Short Program' if segment == 'short' else 'Free Skate'}"
    of_kind = lambda kind: [e for e in entries if catalog[e[0]].type is kind]  # noqa: E731
    jumps, spins = of_kind(ElementType.JUMP), [catalog[e[0]].family for e in of_kind(ElementType.SPIN)]
    steps, choreo = len(of_kind(ElementType.STEP)), len(of_kind(ElementType.CHOREO))
    groups = [e for e in jumps if len(e) > 1]
    issues = []

    if segment == "short":
        if value == "junior":
            issues += _junior_short_problems(name, entries, jumps, groups, spins, steps, catalog, rules)
        return issues

    def at_most(count: int, key: str, what: str) -> None:
        if rules.get(key) is not None and count > rules[key]:
            issues.append(f"{name} allows at most {rules[key]} {what}, has {count}.")

    at_most(len(jumps), "max_jump_elements", "jump elements")
    if rules.get("requires_axel") and not any(catalog[c].family == "A" for e in jumps for c in e):
        issues.append(f"{name} requires an Axel-type jump.")
    if rules.get("max_jump_rotations") and any(catalog[c].rank > rules["max_jump_rotations"] for e in jumps for c in e):
        issues.append(f"{name} does not allow triple or quadruple jumps.")
    at_most(len(groups), "max_combinations", "jump combinations/sequences")
    at_most(sum(any(catalog[c].family == "A" for c in e[1:]) for e in groups), "max_sequences",
            "jump sequence (a later jump is an Axel)")
    for e in groups:
        if rules.get("max_jumps_per_combination") and len(e) > rules["max_jumps_per_combination"]:
            issues.append(f"{'+'.join(e)}: {name} combinations may contain at most {rules['max_jumps_per_combination']} jumps.")
    at_most(sum(len(e) > 2 for e in groups), "max_three_jump_combinations", "three-jump combination")
    if rules.get("jump_repetition"):
        issues += [f"{name}: {p}." for p in jump_repetition_problems(jumps, catalog)]
    if rules.get("spin_count") and len(spins) != rules["spin_count"]:
        issues.append(f"{name} requires {rules['spin_count']} spins, has {len(spins)}.")
    at_most(len(spins), "max_spins", "spins")
    if rules.get("max_step_sequences") == 0 and steps:
        issues.append(f"{name} has no step sequence in {season}.")
    else:
        at_most(steps, "max_step_sequences", "step sequence")
    at_most(choreo, "max_choreographic_sequences", "choreographic sequence")
    return issues


def _junior_short_problems(name, entries, jumps, groups, spins, steps, catalog, rules) -> list[str]:
    issues = []
    if len(entries) != rules["required_element_count"]:
        issues.append(f"{name} requires {rules['required_element_count']} elements, has {len(entries)}.")
    if (len(jumps), len(spins), steps) != (3, 3, 1):
        issues.append(f"{name} is made of 3 jump elements, 3 spins and 1 step sequence.")
    solos = [e[0] for e in jumps if len(e) == 1]
    if not any(catalog[c].family == "A" for c in solos):
        issues.append(f"{name} requires a solo Axel jump.")
    if len(groups) != 1 or any(len(e) != 2 for e in groups):
        issues.append(f"{name} requires one combination of two jumps.")
    jump = rules.get("solo_jump")
    if jump and jump not in [catalog[c].family for c in solos]:
        issues.append(f"{name} requires a solo {jump} jump.")
    for code in sorted({c for c in solos for e in groups if c in e}):
        issues.append(f"{name}: the solo {code} may not be repeated in the combination.")
    if rules.get("flying_spin") and rules["flying_spin"] not in spins:
        issues.append(f"{name} requires a {rules['flying_spin']} flying spin.")
    if not any(f in SHORT_COMBINATION_SPINS for f in spins):
        issues.append(f"{name} requires a change-foot combination spin (CCoSp).")
    alternatives = rules.get("one_position_spin_alternatives") or ONE_POSITION_SPIN_FAMILIES
    if not any(f in alternatives for f in spins):
        issues.append(f"{name} requires a one-position spin ({' or '.join(alternatives)}).")
    return issues
