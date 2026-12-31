"""Checks on a program: the (simplified) senior layout rules, and elements
beyond what the skater has learned."""

from __future__ import annotations

from collections import Counter
from itertools import combinations, permutations, product

from .capability import skill
from .engine import parse_element
from .judging import LANDING, judge_program
from .models import ElementDef, ElementType, Program, Rules, Skater


def jump_repetition_problems(jump_elements: list[list[str]], catalog: dict[str, ElementDef]) -> list[str]:
    """Free skating repetition rules (ISU Technical Panel Handbook, Single Skating 2026-27).

    No jump more than twice, only two different triples/quads may be repeated,
    and one type of jump (any number of rotations) at most three times.
    """
    codes = Counter(code for element in jump_elements for code in element)
    types = Counter(catalog[code].family for element in jump_elements for code in element)
    problems = [f"{code} is used {n} times (max 2)" for code, n in codes.items() if n > 2]
    repeated = [code for code, n in codes.items() if n > 1 and catalog[code].rank >= 3]
    if len(repeated) > 2:
        problems.append(f"only two different triple or quadruple jumps may be repeated, has {', '.join(repeated)}")
    problems += [f"{family} jumps are used {n} times (max 3, any rotations)" for family, n in types.items() if n > 3]
    return problems


def validate_program(program: Program, catalog: dict[str, ElementDef], rules: Rules) -> list[str]:
    """Return a list of problems; an empty list means the program is legal."""
    spec = rules.program_rules[program.segment]
    problems: list[str] = []
    counts: Counter[ElementType] = Counter()
    combos = 0
    three_jump_combos = 0
    jump_uses: Counter[str] = Counter()
    has_axel = False
    spin_families: list[str] = []

    for code in program.elements:
        try:
            parts = parse_element(code, catalog)
        except ValueError as err:
            problems.append(str(err))
            continue
        counts[parts[0].type] += 1
        if parts[0].type is ElementType.SPIN:
            spin_families.append(parts[0].family)
        if parts[0].is_jump:
            if len(parts) > spec.get("max_combo_jumps", len(parts)):
                problems.append(f"{code}: at most {spec['max_combo_jumps']} jumps in a combination here")
            if len(parts) > 1:
                combos += 1
            if len(parts) == 3:
                three_jump_combos += 1
            for p in parts:
                jump_uses[p.code] += 1
                if p.family == "A":
                    has_axel = True

    expected = {
        ElementType.JUMP: spec["jumps"],
        ElementType.SPIN: spec["spins"],
        ElementType.STEP: spec["steps"],
        ElementType.CHOREO: spec["choreo"],
    }
    for kind, want in expected.items():
        if counts[kind] != want:
            problems.append(f"{program.segment} program needs {want} {kind.value} element(s), has {counts[kind]}")
    if combos > spec["max_combos"]:
        problems.append(f"At most {spec['max_combos']} jump combination(s) allowed, has {combos}")
    if three_jump_combos > spec.get("max_three_jump_combos", three_jump_combos):
        problems.append(f"Only {spec['max_three_jump_combos']} three-jump combination allowed, has {three_jump_combos}")
    groups = spec.get("spin_groups")
    if groups and len(spin_families) == len(groups) and not spins_fill_groups(spin_families, groups):
        problems.append(f"{program.segment} program spins must be " + ", ".join(g["name"] for g in groups)
                        + f" (has {', '.join(spin_families)})")
    if spec.get("needs_axel") and not has_axel:
        problems.append("Short program needs an Axel jump")
    max_repeats = spec.get("max_repeats")
    if max_repeats:
        for code, uses in jump_uses.items():
            if uses > max_repeats:
                problems.append(f"{code} is used {uses} times (max {max_repeats})")
    return problems


def spins_fill_groups(families: list[str], groups: list[dict]) -> bool:
    """True if each spin can fill a different group (e.g. a flying spin, a
    layback, a combination). Families must also all be different."""
    if len(set(families)) != len(families):
        return False
    return any(all(f in g["families"] for f, g in zip(order, groups)) for order in permutations(families))


def program_warnings(program: Program, skater: Skater, catalog: dict[str, ElementDef], rules: Rules) -> list[str]:
    """Elements she has not learned yet. Allowed, but they rarely hold even
    when typed perfectly (see minigame.hold_chance)."""
    learned = rules.capability["learned"]
    warnings = []
    seen = set()
    for code in program.elements:
        try:
            parts = parse_element(code, catalog)
        except ValueError:
            continue
        for n, part in enumerate(parts):
            value, name = skill(skater, part, n > 0), ("+" if n else "") + part.code
            if value < learned and name not in seen:
                seen.add(name)
                warnings.append(f"{name} is only {value}% trained (under {learned}%): beyond her, it will rarely land")
    return warnings


# ---------------------------------------------------------------- building programs automatically
#
# Used for generated skaters. Picks the most valuable legal layout from what
# she can do: an element counts if she has learned it (training >= learned);
# if she has learned nothing of a kind, her best-trained element of that kind
# is used. Jumps: value = base value x (training %)^2, so a reliable jump beats
# a harder one she rarely lands (a miss is a fall). Spins and steps: the
# highest learned level wins, since a miss only costs a level.

FOLLOW_UP_FAMILIES = ("T", "Lo")  # second/third jumps of a combination
# Realism rules for generated layouts: no jump twice inside one combination,
# a three-jump combination ends with doubles in the usual order (toe loop
# before loop, e.g. 3Lz+2T+2Lo), no element appears twice (so a
# repeated jump shows up once solo and once in a combination, or in two
# different combinations).


def _value(element: ElementDef, skater: Skater, after_jump: bool = False) -> float:
    return element.base_value * (skill(skater, element, after_jump) / 100) ** 2


def _follow_ups(jumps: list[ElementDef], skater: Skater, learned: int, top_rank: int = 9) -> list[ElementDef]:
    """The three best jumps she can put behind another one, the most valuable
    first. If she has learned none in combination, the one that comes closest."""
    options = [j for j in jumps if j.family in FOLLOW_UP_FAMILIES and j.rank <= top_rank]
    good = [j for j in options if skill(skater, j, True) >= learned]
    if not good:
        return sorted(options, key=lambda e: (-skill(skater, e, True), e.difficulty))[:1]
    return sorted(good, key=lambda e: _value(e, skater, True), reverse=True)[:3]


def _usable(elements: list[ElementDef], skater: Skater, learned: int) -> list[ElementDef]:
    good = [e for e in elements if skater.consistency.get(e.code, 0) >= learned]
    if good:
        return good
    best = max(skater.consistency.get(e.code, 0) for e in elements)
    return [e for e in elements if skater.consistency.get(e.code, 0) == best]


def _level_key(element: ElementDef, skater: Skater) -> tuple:
    """Spins/steps: highest level first, then the better trained."""
    return (element.rank, skater.consistency.get(element.code, 0))


def build_programs(skater: Skater, catalog: dict[str, ElementDef], rules: Rules) -> dict[str, Program]:
    """A legal short and free program from the skater's current abilities."""
    learned = rules.capability["learned"]
    of_type = lambda kind: [e for e in catalog.values() if e.type is kind]  # noqa: E731
    jumps = _usable(of_type(ElementType.JUMP), skater, learned)
    step = max(_usable(of_type(ElementType.STEP), skater, learned), key=lambda e: _level_key(e, skater))
    choreo = of_type(ElementType.CHOREO)[0]

    # Spins: her best level in every spin family, then the most valuable set
    # that fills the segment's spin groups (e.g. a flying spin, a layback, a
    # combination in the short program).
    spin_families = sorted({e.family for e in of_type(ElementType.SPIN)})
    best_spin = {f: max(_usable([e for e in of_type(ElementType.SPIN) if e.family == f], skater, learned),
                        key=lambda e: _level_key(e, skater)) for f in spin_families}
    spin_score = lambda e: e.base_value * (1 if skater.consistency.get(e.code, 0) >= learned else 0.3)  # noqa: E731

    def pick_spins(segment: str) -> list[str]:
        groups = rules.program_rules[segment].get("spin_groups")
        n = rules.program_rules[segment]["spins"]
        sets = [c for c in combinations(spin_families, n) if not groups or spins_fill_groups(list(c), groups)]
        chosen = max(sets, key=lambda c: sum(spin_score(best_spin[f]) for f in c))
        return [best_spin[f].code for f in sorted(chosen, key=lambda f: spin_score(best_spin[f]), reverse=True)]

    value = lambda codes: sum(_value(catalog[c], skater, n > 0) for n, c in enumerate(codes))  # noqa: E731
    axels = [j for j in jumps if j.family == "A"] or [catalog["1A"]]
    by_value = lambda js: sorted(js, key=lambda e: _value(e, skater), reverse=True)  # noqa: E731
    follow = _follow_ups(of_type(ElementType.JUMP), skater, learned)
    follow_doubles = _follow_ups(of_type(ElementType.JUMP), skater, learned, 2)
    firsts = by_value(jumps)[:6]
    combos = [[a.code, b.code] for a in firsts for b in follow if a.code != b.code]
    combos += [[a.code, b.code, c.code] for a in firsts for b in follow_doubles for c in follow_doubles
               if len({a.code, b.code, c.code}) == 3 and not (b.family == "Lo" and c.family == "T")]

    # Short: an Axel, a two-jump combination, a different solo jump.
    axel = max(axels, key=lambda e: _value(e, skater))
    sp_combo = max((c for c in combos if len(c) == 2 and axel.code not in c), key=value, default=None)
    if sp_combo is None:
        sp_combo = [firsts[0].code, catalog["1T"].code]
    used = {axel.code, *sp_combo}
    solos = sorted(jumps, key=lambda e: _value(e, skater), reverse=True)
    solo = next((j for j in solos if j.code not in used and j.family != "A"), solos[0])
    spec = rules.program_rules
    short = [axel.code, "+".join(sp_combo), solo.code] + pick_spins("short") + [step.code]

    # Free: jump elements and combinations up to the season limits, an Axel included.
    max_uses, n_jumps, max_combos = spec["free"].get("max_repeats", 2), spec["free"]["jumps"], spec["free"]["max_combos"]
    candidates = [[j.code] for j in jumps] + combos
    candidates.sort(key=value, reverse=True)
    chosen: list[list[str]] = [[axel.code]]
    uses = {axel.code: 1}

    max_three = spec["free"].get("max_three_jump_combos", 3)

    def fits(codes: list[str]) -> bool:
        if len(codes) > 1 and sum(len(c) > 1 for c in chosen) >= max_combos:
            return False
        if len(codes) == 3 and sum(len(c) == 3 for c in chosen) >= max_three:
            return False
        if sorted(codes) in [sorted(c) for c in chosen]:  # the same element twice, or the same jumps reordered
            return False
        counts = {c: uses.get(c, 0) for c in codes}
        for c in codes:
            counts[c] += 1
        if any(n > max_uses for n in counts.values()):
            return False
        return not jump_repetition_problems([c for c in chosen] + [codes], catalog)

    while len(chosen) < n_jumps:
        pick = next((c for c in candidates if fits(c)), None)
        if pick is None:  # nothing fits (very few jumps learned): fall back to unused singles and doubles
            pick = next([j.code] for j in sorted(of_type(ElementType.JUMP), key=lambda e: e.base_value)
                        if uses.get(j.code, 0) == 0)
        chosen.append(pick)
        for c in pick:
            uses[c] = uses.get(c, 0) + 1
    free_jumps = ["+".join(c) for c in sorted(chosen, key=value, reverse=True)]
    free = free_jumps + pick_spins("free") + [step.code, choreo.code]
    return {"short": Program("short", short), "free": Program("free", free)}


# -- for a category and season (competition_categories.get_segment_rules)


def _best_level(skater: Skater, family: str, catalog: dict[str, ElementDef], rules: Rules, top: int = 9) -> ElementDef:
    """Her highest learned level of a spin or step family, at most `top`."""
    rungs = [e for e in catalog.values() if not e.is_jump and e.family == family and e.rank <= top]
    if not any(skater.consistency.get(e.code, 0) for e in rungs):
        return min(rungs, key=lambda e: e.rank)  # never trained: the easiest one to start with
    return max(_usable(rungs, skater, rules.capability["learned"]), key=lambda e: _level_key(e, skater))


def _best_jump(skater: Skater, options: list[ElementDef]) -> ElementDef:
    """The most valuable jump for her; if she can do none of them, the easiest."""
    return max(options, key=lambda e: (_value(e, skater), -e.difficulty))


def _pick_spins(skater: Skater, catalog: dict[str, ElementDef], rules: Rules, spec: dict) -> list[str]:
    """The best spin for each required place, highest value first."""
    top = spec.get("max_element_level", 9)
    best = {f: _best_level(skater, f, catalog, rules, top) for families in spec["spin_places"].values() for f in families}
    learned = rules.capability["learned"]
    worth = lambda f: best[f].base_value * (1 if skater.consistency.get(best[f].code, 0) >= learned else 0.3)  # noqa: E731
    sets = [c for c in product(*spec["spin_places"].values())
            if not (spec.get("different_positions") and any(LANDING.get(a) == b for a in c for b in c))]
    chosen = max(sets, key=lambda c: sum(map(worth, c)))
    return [best[f].code for f in sorted(chosen, key=worth, reverse=True)]


def build_short(skater: Skater, catalog: dict[str, ElementDef], rules: Rules, spec: dict) -> Program:
    """Solo Axel, two-jump combination, solo jump, three spins and steps."""
    jumps = [e for e in catalog.values() if e.is_jump]
    axel = _best_jump(skater, [e for e in jumps if e.family == "A" and e.rank in spec["axel_ranks"]])
    solos = [e for e in jumps if e.family != "A" and e.rank in spec["solo_ranks"] and spec.get("solo_jump") in (None, e.family)]
    pool = [e for e in jumps if e.family != "A" and e.rank in spec["combination_ranks"]]

    def worth(layout: tuple[ElementDef, ...]) -> tuple:
        return sum(_value(e, skater, n == 2) for n, e in enumerate(layout)), -sum(e.difficulty for e in layout)

    options = [(solo, a, b) for solo in solos for a in pool for b in pool
               if b.family in FOLLOW_UP_FAMILIES and len({solo.code, a.code, b.code}) == 3
               and (a.rank >= 3) + (b.rank >= 3) >= spec["combination_min_triples"]]
    solo, first, second = max(options, key=worth)
    step = _best_level(skater, "StSq", catalog, rules)
    return Program("short", [axel.code, f"{first.code}+{second.code}", solo.code,
                             *_pick_spins(skater, catalog, rules, spec), step.code])


def build_free(skater: Skater, catalog: dict[str, ElementDef], rules: Rules, spec: dict) -> Program:
    """The most valuable jump elements the panel would count in full, an Axel
    among them, then spins, steps and the choreographic sequence."""
    top = spec.get("max_jump_rotations", 9)
    all_jumps = [e for e in catalog.values() if e.is_jump and e.rank <= top]
    jumps = _usable(all_jumps, skater, rules.capability["learned"])
    by_value = lambda js: sorted(js, key=lambda e: _value(e, skater), reverse=True)  # noqa: E731
    value = lambda codes: sum(_value(catalog[c], skater, n > 0) for n, c in enumerate(codes))  # noqa: E731
    follow = _follow_ups(all_jumps, skater, rules.capability["learned"])
    doubles = _follow_ups(all_jumps, skater, rules.capability["learned"], 2)
    firsts = by_value(jumps)[:6]
    candidates = [[j.code] for j in jumps] + [[a.code, b.code] for a in firsts for b in follow if a.code != b.code]
    if spec["max_jumps_per_combination"] > 2:
        candidates += [[a.code, b.code, c.code] for a in firsts for b in doubles for c in doubles
                       if len({a.code, b.code, c.code}) == 3 and not (b.family == "Lo" and c.family == "T")]
    candidates.sort(key=value, reverse=True)
    candidates += [[j.code] for j in sorted(all_jumps, key=lambda e: e.difficulty)]  # if she has learned very few
    chosen = [[_best_jump(skater, [j for j in jumps if j.family == "A"] or [catalog["1A"]]).code]]

    def fits(codes: list[str]) -> bool:
        if sorted(codes) in [sorted(c) for c in chosen]:  # the same element twice, or the same jumps reordered
            return False
        return all(call.full for call in judge_program([*chosen, codes], catalog, spec, "free"))

    while len(chosen) < spec["max_jump_elements"]:
        chosen.append(next(c for c in candidates if fits(c)))
    elements = ["+".join(c) for c in sorted(chosen, key=value, reverse=True)] + _pick_spins(skater, catalog, rules, spec)
    if spec.get("max_step_sequences"):
        elements.append(_best_level(skater, "StSq", catalog, rules, spec.get("max_element_level", 9)).code)
    if spec.get("max_choreographic_sequences"):
        elements.append("ChSq1")
    return Program("free", elements)
