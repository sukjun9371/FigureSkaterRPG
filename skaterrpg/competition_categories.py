"""Category eligibility and season-aware competition rule data.

The values here are the game's documented design baseline, not a claim that
all ISU-derived details have been officially verified. Unverified fields are
marked explicitly and must not be treated as scoring authority.
"""
from __future__ import annotations

from typing import Any

# Same as rules.json capability.learned: below this an element is not in her repertoire yet.
LEARNED = 50

CATEGORIES = ("novice", "junior", "senior")
CATEGORY_LABELS = {"novice": "Novice", "junior": "Junior", "senior": "Senior"}
DEFAULT_SEASON_START_YEAR = 2026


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
                "required_element_count": 7, "solo_jump": "Lz",
                "flying_spin": "FCSp", "one_position_spin_alternatives": ["LSp", "SSp"],
                "validation_status": "season baseline; confirm full required-element list",
                "unverified": ["complete_required_element_list", "one_position_spin_alternatives"],
            },
            "free": {
                "duration_seconds": 210, "duration_tolerance_seconds": 10,
                "max_jump_elements": 6, "requires_axel": True, "max_spins": 3,
                "spin_types": ["combination", "flying", "choreographic"],
                "max_choreographic_sequences": 1, "max_step_sequences": 0,
                "validation_status": "draft; detailed combination/repetition constraints require verification",
                "unverified": ["combination_limits", "jump_repetition", "spin_requirements"],
            },
        },
        "senior": {
            "short": {
                "duration_seconds": 160, "duration_tolerance_seconds": 10,
                "required_element_count": 7,
                "validation_status": "requires official season rule validation",
                "unverified": ["complete_required_element_list"],
            },
            "free": {
                "duration_seconds": 240, "duration_tolerance_seconds": 10,
                "max_jump_elements": 6, "requires_axel": True, "max_spins": 3,
                "max_step_sequences": 1, "max_choreographic_sequences": 1,
                "validation_status": "draft; detailed composition/repetition constraints require verification",
                "unverified": ["spin_composition", "combination_limits", "jump_repetition"],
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
    return SEASON_RULES.get(season, {}).get(value, {}).get(segment)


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
                short.elements[solo_indexes[-1]] = replacement
        # The three spins are filled by role: the prescribed flying spin, the
        # one-position spin, and the change-foot combination spin.
        spin_indexes = [i for i, entry in enumerate(short.elements) if kind(entry) is ElementType.SPIN]
        current = [short.elements[i] for i in spin_indexes]
        family_of = lambda code: catalog[code].family  # noqa: E731
        combo = next((c for c in current if family_of(c) in COMBINATION_SPIN_FAMILIES), None) \
            or _first_best(catalog, skater, COMBINATION_SPIN_FAMILIES)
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
ONE_POSITION_SPIN_FAMILIES = ("LSp", "CSp", "SSp")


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
    """Validate category-specific structural rules that are currently specified."""
    from .models import ElementType

    value = validate_category_name(category)
    if program.segment not in segments_for_category(value):
        return [f"{CATEGORY_LABELS[value]} does not contest the {program.segment} segment."]
    counts = {kind: 0 for kind in ElementType}
    jump_parts = []
    combinations = 0
    spin_families = []
    solo_jump_families = []
    for entry in program.elements:
        parts = entry.split("+")
        first = catalog[parts[0]]
        counts[first.type] += 1
        if first.type is ElementType.JUMP:
            if len(parts) > 1:
                combinations += 1
            jump_parts.extend(parts)
            if len(parts) == 1:
                solo_jump_families.append(first.family)
            if value == "novice" and len(parts) > 2:
                return [f"{entry}: Novice combinations may contain at most two jumps."]
        elif first.type is ElementType.SPIN:
            spin_families.append(first.family)

    issues = []
    if value == "novice" and program.segment == "free":
        if counts[ElementType.JUMP] > 5:
            issues.append("Novice Free Skate allows at most 5 jump elements.")
        if not any(catalog[c].family == "A" for c in jump_parts):
            issues.append("Novice Free Skate requires an Axel-type jump.")
        if any(catalog[c].rank > 2 for c in jump_parts):
            issues.append("Novice Free Skate does not allow triple or quadruple jumps.")
        if combinations > 2:
            issues.append("Novice Free Skate allows at most 2 jump combinations/sequences.")
        if counts[ElementType.SPIN] != 2:
            issues.append("Novice Free Skate requires 2 spins.")
        if counts[ElementType.STEP] > 1:
            issues.append("Novice Free Skate allows at most 1 step sequence.")
    elif value == "junior" and program.segment == "short":
        if len(program.elements) != 7:
            issues.append("Junior Short Program requires 7 elements.")
        rules = get_segment_rules(value, season, "short") or {}
        required_jump = rules.get("solo_jump")
        if required_jump and required_jump not in solo_jump_families:
            issues.append(f"Junior Short Program requires a solo {required_jump} jump.")
        flying = rules.get("flying_spin")
        if flying and flying not in spin_families:
            issues.append(f"Junior Short Program requires a {flying} flying spin.")
        if not any(f in ("CCoSp", "FCCoSp") for f in spin_families):
            issues.append("Junior Short Program requires a change-foot combination spin.")
        alternatives = rules.get("one_position_spin_alternatives", [])
        if alternatives and not any(f in alternatives for f in spin_families):
            issues.append("Junior Short Program is missing its required one-position spin.")
    elif value == "junior" and program.segment == "free":
        if counts[ElementType.JUMP] > 6:
            issues.append("Junior Free Skate allows at most 6 jump elements.")
        if counts[ElementType.SPIN] > 3:
            issues.append("Junior Free Skate allows at most 3 spins.")
        if counts[ElementType.STEP] > 0:
            issues.append("The 2026-27 Junior Free Skate baseline has no step sequence.")
        if counts[ElementType.CHOREO] > 1:
            issues.append("Junior Free Skate allows at most 1 choreographic sequence.")
    elif value == "senior" and program.segment == "free":
        if counts[ElementType.JUMP] > 6:
            issues.append("Senior Free Skate allows at most 6 jump elements.")
        if counts[ElementType.SPIN] > 3:
            issues.append("Senior Free Skate allows at most 3 spins.")
        if counts[ElementType.STEP] > 1 or counts[ElementType.CHOREO] > 1:
            issues.append("Senior Free Skate allows at most one step and one choreographic sequence.")
    return issues



def validate_executed_program(executed_elements: list, catalog: dict, category: str, season: str, segment: str) -> list[str]:
    """Evaluate the elements actually performed after a segment is complete.

    This is deliberately post-performance and advisory: it never rewrites the
    score or prevents a player from choosing a physically possible Plan B.
    """
    from .models import ElementType

    value = validate_category_name(category)
    if not executed_elements:
        return []
    counts = {kind: 0 for kind in ElementType}
    jump_entries: list[list[str]] = []
    solo_jump_families: list[str] = []
    spin_families: list[str] = []
    combos = 0

    def strip_call(code: str) -> str:
        return code.replace("<<", "").replace("<", "").replace("q", "")

    for element in executed_elements:
        parts = [strip_call(part) for part in element.executed.split("+")]
        parts = [part for part in parts if part in catalog]
        if not parts:
            continue
        first = catalog[parts[0]]
        counts[first.type] += 1
        if first.type is ElementType.JUMP:
            jump_entries.append(parts)
            if len(parts) > 1:
                combos += 1
            else:
                solo_jump_families.append(first.family)
        elif first.type is ElementType.SPIN:
            spin_families.append(first.family)

    segment_name = segment
    if segment_name not in segments_for_category(value):
        return [f"{CATEGORY_LABELS[value]} does not contest the {segment_name} segment."]

    issues = []
    if value == "novice" and segment_name == "free":
        if counts[ElementType.JUMP] > 5:
            issues.append("Executed Novice Free Skate exceeds 5 jump elements.")
        if not any(catalog[p].family == "A" for entry in jump_entries for p in entry):
            issues.append("Executed Novice Free Skate is missing an Axel-type jump.")
        if any(catalog[p].rank > 2 for entry in jump_entries for p in entry):
            issues.append("Executed Novice Free Skate contains a triple or quadruple jump.")
        if combos > 2:
            issues.append("Executed Novice Free Skate exceeds 2 jump combinations/sequences.")
        if any(len(entry) > 2 for entry in jump_entries):
            issues.append("An executed Novice combination contains more than two jumps.")
        if counts[ElementType.SPIN] != 2:
            issues.append("Executed Novice Free Skate must contain 2 spins.")
        if counts[ElementType.STEP] > 1:
            issues.append("Executed Novice Free Skate exceeds 1 step sequence.")
    elif value == "junior" and segment_name == "short":
        if len(executed_elements) != 7:
            issues.append("Executed Junior Short Program does not contain 7 elements.")
        rules = get_segment_rules(value, season, "short") or {}
        required_jump = rules.get("solo_jump")
        if required_jump and required_jump not in solo_jump_families:
            issues.append(f"Executed Junior Short Program is missing its solo {required_jump}.")
        flying = rules.get("flying_spin")
        if flying and flying not in spin_families:
            issues.append(f"Executed Junior Short Program is missing its {flying} flying spin.")
        alternatives = rules.get("one_position_spin_alternatives", [])
        if alternatives and not any(f in alternatives for f in spin_families):
            issues.append("Executed Junior Short Program is missing its one-position spin.")
        if not any(f in ("CCoSp", "FCCoSp") for f in spin_families):
            issues.append("Executed Junior Short Program is missing its change-foot combination spin.")
    elif value == "junior" and segment_name == "free":
        if counts[ElementType.JUMP] > 6:
            issues.append("Executed Junior Free Skate exceeds 6 jump elements.")
        if counts[ElementType.SPIN] > 3:
            issues.append("Executed Junior Free Skate exceeds 3 spins.")
        if counts[ElementType.STEP] > 0:
            issues.append("Executed Junior Free Skate contains a step sequence.")
        if counts[ElementType.CHOREO] > 1:
            issues.append("Executed Junior Free Skate exceeds 1 choreographic sequence.")
    elif value == "senior" and segment_name == "free":
        if counts[ElementType.JUMP] > 6:
            issues.append("Executed Senior Free Skate exceeds 6 jump elements.")
        if counts[ElementType.SPIN] > 3:
            issues.append("Executed Senior Free Skate exceeds 3 spins.")
        if counts[ElementType.STEP] > 1 or counts[ElementType.CHOREO] > 1:
            issues.append("Executed Senior Free Skate exceeds its step/choreographic sequence limits.")
    return issues
