"""Category eligibility and season-aware competition rule data.

The values here are the game's documented design baseline, not a claim that
all ISU-derived details have been officially verified. Unverified fields are
marked explicitly and must not be treated as scoring authority.
"""
from __future__ import annotations

import copy
from typing import Any

from .judging import judge_program
from .layout import program_rows
from .scoring import bonus_positions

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
# (never GOE) x 1.1. Simplified by design: always the last jump element of the
# short program and the last three of the free skate, whenever they start.
# Novice has no entry: its own rule is not verified yet.
BONUS_SHORT = {"factor": 1.1, "jump_elements": 1}
BONUS_FREE = {"factor": 1.1, "jump_elements": 3}
# Junior and Senior free skating, ISU Technical Panel Handbook, Single Skating
# 2026-27: up to two combinations, or one combination and one sequence; one of
# them may have three jumps, the other two. A sequence is a group in which a
# later jump is an Axel. (Eulers are not in elements.csv, so none can occur.)
FREE_JUMP_GROUPS = {"max_combinations": 2, "max_sequences": 1, "max_jumps_per_combination": 3,
                    "max_three_jump_combinations": 1,
                    # Repeats: no double, triple or quad more than twice; only two different triples or
                    # quads, one of them a quad; one type of jump at most three times. A second solo triple
                    # or quad ("+REP"), or the first jump of an extra combination, counts repeat_factor.
                    "max_twice_from_rank": 2, "max_same_type": 3, "repeat_factor": 0.8,
                    "repeat_limits": [{"ranks": [3, 4], "max": 2}, {"ranks": [4], "max": 1}]}
FREE_SPINS = {"combination": ["CCoSp", "FCCoSp"], "flying": ["FCSp", "FSSp"], "choreographic": ["ChSp"]}
# Short program: jump rotations allowed as Axel, solo jump and in the combination.
SHORT_SENIOR = {"axel_ranks": [2, 3], "solo_ranks": [3], "combination_ranks": [2, 3], "combination_min_triples": 1}
SHORT_JUNIOR = {"axel_ranks": [2], "solo_ranks": [2, 3], "combination_ranks": [2, 3], "combination_min_triples": 0}
JUNIOR_FALLS = [1.0]  # every fall; the Senior scale is in rules.json (ISU Sports Rules 2026, Rule 353)

# The current baseline is for the 2026-27 game season. Unknown detailed
# constraints remain None and are surfaced as validation-required metadata.
SEASON_RULES: dict[str, dict[str, Any]] = {
    "2026-27": {
        "novice": {
            "short": None,
            "free": {
                "duration_seconds": 150, "duration_tolerance_seconds": 10,
                "max_jump_elements": 5, "requires_axel": True,
                "max_jump_rotations": 2, "max_combinations": 2, "max_sequences": 1,
                "max_jumps_per_combination": 2, "spin_count": 2,
                "max_twice_from_rank": 1, "repeat_factor": 0.8,
                "repeat_limits": [{"ranks": [1], "max": 1}, {"ranks": [2], "max": 1}],
                "spin_places": {"combination": ["CCoSp"], "one_position": ["LSp", "CSp", "SSp", "FCSp", "FSSp"]},
                "max_step_sequences": 1, "max_choreographic_sequences": 0, "max_element_level": 2,
                "pcs_factor": 1.7, "fall_deductions": [], "all_jump_types_bonus": 2.0,
                "validation_status": "checked against ISU Communication 2770 (Intermediate Novice, girls)",
                "unverified": [],
            },
        },
        "junior": {
            "short": {
                "duration_seconds": 160, "duration_tolerance_seconds": 10,
                "required_element_count": 7, "second_half_bonus": BONUS_SHORT, "solo_jump": "Lz", **SHORT_JUNIOR,
                "max_step_sequences": 1, "max_choreographic_sequences": 0, "fall_deductions": JUNIOR_FALLS,
                "flying_spin": "FCSp", "one_position_spin_alternatives": ["LSp", "SSp"],
                "validation_status": "checked against the ISU handbook 2026-27",
                "unverified": [],
            },
            "free": {
                "duration_seconds": 210, "duration_tolerance_seconds": 10,
                "max_jump_elements": 6, "requires_axel": True, "max_spins": 3,
                "second_half_bonus": BONUS_FREE, **FREE_JUMP_GROUPS,
                "spin_places": FREE_SPINS, "fall_deductions": JUNIOR_FALLS,
                "max_choreographic_sequences": 1, "max_step_sequences": 0,
                "validation_status": "checked against the ISU handbook 2026-27",
                "unverified": [],
            },
        },
        "senior": {
            "short": {
                "duration_seconds": 160, "duration_tolerance_seconds": 10,
                "required_element_count": 7, "second_half_bonus": BONUS_SHORT, **SHORT_SENIOR,
                "max_step_sequences": 1, "max_choreographic_sequences": 0,
                "validation_status": "checked against the ISU handbook 2026-27",
                "unverified": [],
            },
            "free": {
                "duration_seconds": 240, "duration_tolerance_seconds": 10,
                "max_jump_elements": 6, "requires_axel": True, "max_spins": 3,
                "second_half_bonus": BONUS_FREE, **FREE_JUMP_GROUPS, "spin_places": FREE_SPINS,
                "max_step_sequences": 1, "max_choreographic_sequences": 1,
                "validation_status": "checked against the ISU handbook 2026-27",
                "unverified": [],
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
    if segment == "short":
        flying = [merged["flying_spin"]] if merged.get("flying_spin") else ["FCSp", "FSSp"]
        merged["spin_places"] = {"flying": flying, "combination": list(SHORT_COMBINATION_SPINS),
                                 "one_position": merged.get("one_position_spin_alternatives") or list(ONE_POSITION_SPIN_FAMILIES)}
        merged["different_positions"] = True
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



SHORT_COMBINATION_SPINS = ("CCoSp",)  # no flying entry in the short program (decision D17)
ONE_POSITION_SPIN_FAMILIES = ("LSp", "CSp", "SSp")


def programs_for_category(skater, catalog: dict, rules, category: str, season: str) -> dict:
    """Fresh short and free programs for a category and season from what she can
    do now. Novice skates no short program; it gets the generic one."""
    from .programs import build_free, build_programs, build_short

    value = validate_category_name(category)
    programs = build_programs(skater, catalog, rules) if value == "novice" else {}
    if value != "novice":
        programs["short"] = build_short(skater, catalog, rules, get_segment_rules(value, season, "short"))
    programs["free"] = build_free(skater, catalog, rules, get_segment_rules(value, season, "free"))
    return programs


def program_calls(program, catalog: dict, category: str, season: str) -> list:
    """What the panel would call for each planned element if all goes well."""
    if program.segment not in segments_for_category(category):
        return []
    entries = [entry.split("+") for entry in program.elements]
    return judge_program(entries, catalog, get_segment_rules(category, season, program.segment), program.segment)


def planned_base(program, catalog, category: str, season: str) -> float:
    """What the program is worth in base value if every element comes off as
    planned: after the calls of judging.py, with the second-half bonus."""
    spec = get_segment_rules(category, season, program.segment)
    bonus = bonus_positions(program.elements, catalog, spec)
    factor = ((spec or {}).get("second_half_bonus") or {}).get("factor", 1)
    return round(sum(sum(catalog[code].base_value * share for code, share in zip(call.codes, call.values)) * (factor if i in bonus else 1)
                     for i, call in enumerate(program_calls(program, catalog, category, season))), 2)


def program_problems(program, catalog: dict, rules, category: str, season: str) -> list[str]:
    """Every rule problem of a planned program in her category and season:
    what is missing, and which elements would not count in full."""
    entries = [entry.split("+") for entry in program.elements]
    found = _missing(entries, catalog, category, season, program.segment)
    rows = program_rows(program, catalog, get_segment_rules(category, season, program.segment))
    numbers = [n for n, row in enumerate(rows, 1) if row.code]  # as listed, empty places counted
    for i, call in zip(numbers, program_calls(program, catalog, category, season)):
        found += [f"{i}. {note}." for note in call.notes if not call.full]
    return found


def missing_elements(executed_elements: list, catalog: dict, category: str, season: str, segment: str) -> list[str]:
    """Required elements that the skated program did not have. What an element
    lost under the rules is on its own line of the score sheet."""
    from .engine import skated_code

    entries = [[skated_code(part) for part in element.executed.split("+")] for element in executed_elements]
    return _missing(entries, catalog, category, season, segment) if entries else []


def _missing(entries: list[list[str]], catalog: dict, category: str, season: str, segment: str) -> list[str]:
    from .models import ElementType

    value = validate_category_name(category)
    if segment not in segments_for_category(value):
        return [f"{CATEGORY_LABELS[value]} does not contest the {segment} segment."]
    rules = get_segment_rules(value, season, segment)
    if not rules:
        return []
    name = f"{CATEGORY_LABELS[value]} {'Short Program' if segment == 'short' else 'Free Skate'}"
    of_kind = lambda kind: [e for e in entries if catalog[e[0]].type is kind]  # noqa: E731
    jumps, spins = of_kind(ElementType.JUMP), [catalog[e[0]].family for e in of_kind(ElementType.SPIN)]
    short = segment == "short"
    wanted = 3 if short else rules["max_jump_elements"]
    issues = []
    if len(jumps) < wanted:
        issues.append(f"{name} has room for {wanted} jump elements, has {len(jumps)}.")
    if not any(catalog[c].family == "A" for e in jumps for c in e if not short or len(e) == 1):
        issues.append(f"{name} requires {'a solo' if short else 'an'} Axel jump.")
    if short and not any(len(e) > 1 for e in jumps):
        issues.append(f"{name} requires one combination of two jumps.")
    solo = rules.get("solo_jump")
    if short and solo and not any(len(e) == 1 and catalog[e[0]].family == solo for e in jumps):
        issues.append(f"{name} requires a solo {solo} jump.")
    for place, families in rules["spin_places"].items():
        stands_in = place == "choreographic" and len(spins) >= len(rules["spin_places"])  # the spare spin is called as it
        if not any(f in families for f in spins) and not stands_in:
            what = {"flying": "flying spin", "combination": "combination spin", "one_position": "spin in one position",
                    "choreographic": "choreographic spin"}[place]
            issues.append(f"{name} requires a {what} ({' or '.join(families)}).")
    if rules.get("max_step_sequences") and not of_kind(ElementType.STEP):
        issues.append(f"{name} has room for a step sequence.")
    if rules.get("max_choreographic_sequences") and not of_kind(ElementType.CHOREO):
        issues.append(f"{name} has room for a choreographic sequence.")
    return issues
