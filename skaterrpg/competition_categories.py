"""Category eligibility and season-aware competition rule data.

The values here are the game's documented design baseline, not a claim that
all ISU-derived details have been officially verified. Unverified fields are
marked explicitly and must not be treated as scoring authority.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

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
