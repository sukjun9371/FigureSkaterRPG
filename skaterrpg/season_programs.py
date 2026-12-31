"""The programs at the start of a season: keep the old one, or make a new one.

Keeping is free and leaves the layout alone, unless her new category or this
season's rules no longer allow it. For a new program the player first designs
the layout on a draft (nothing is paid or changed yet), then picks how much
choreography to buy, which decides its quality (choreography.commission).
"""

from __future__ import annotations

import copy
import random

from . import choreography
from .career import Career
from .competition_categories import get_segment_rules, program_problems, programs_for_category, season_id, segments_for_category
from .models import SEGMENT_NAMES, ElementDef, Program, Rules


def suggested(career: Career, segment: str, catalog: dict[str, ElementDef], rules: Rules) -> Program:
    """The best layout from what she can do now."""
    return programs_for_category(career.skater, catalog, rules, career.category, season_id(career.season_start_year))[segment]


def open_programs(career: Career, catalog: dict[str, ElementDef], rules: Rules) -> list[str]:
    """Once her category is chosen: carry last season's programs over. A layout
    is only replaced if she changes category or the rules did. Returns news lines."""
    season, before = season_id(career.season_start_year), season_id(career.season_start_year - 1)
    fresh = programs_for_category(career.skater, catalog, rules, career.category, season)
    same = career.levels.get(career.season - 1) == career.category
    problems = lambda p, s: set(program_problems(p, catalog, rules, career.category, s))  # noqa: E731
    news = []
    for segment, new in fresh.items():
        old = career.skater.programs.get(segment)
        if old is None:
            career.skater.programs[segment] = new
        elif not same or problems(old, season) - problems(old, before):
            choreography.carry_over(old, new)
            career.skater.programs[segment] = new
            if segment in segments_for_category(career.category) and career.levels:
                news.append(f"{SEGMENT_NAMES[segment]}: new elements, to fit this season's rules.")
    career.match_spin_levels()  # season limits on levels may have changed
    spec = get_segment_rules(career.category, season, "short") or {}
    if spec.get("solo_jump"):  # Junior: prescribed, and different every season
        news.append(f"Short program this season: solo {spec['solo_jump']}, flying spin {spec['flying_spin']}, "
                    f"spin in one position {' or '.join(spec['one_position_spin_alternatives'])}.")
    career.programs_ready = False
    return news


def draft(career: Career, segment: str, catalog: dict[str, ElementDef], rules: Rules, layout: str = "current") -> Program:
    """A new program to design, from the "current" layout or the "suggested" one."""
    old = career.skater.programs[segment]
    new = suggested(career, segment, catalog, rules) if layout == "suggested" else Program(segment, list(old.elements), gaps=copy.deepcopy(old.gaps))
    choreography.carry_over(old, new)
    return new


def adopt(career: Career, new: Program, tier: str, preseason: bool, rng: random.Random) -> str:
    """Pay for the choreography; the draft becomes her program. Raises
    ValueError, and changes nothing, if the club can't pay."""
    text = choreography.commission(career.club, new, tier, career.season, career.week, preseason, rng)
    career.skater.programs[new.segment] = new
    return text
