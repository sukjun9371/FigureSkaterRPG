"""What each element of a program counts for under the season's rules.

    judge_program(entries, catalog, spec, segment) -> one Call per element

The technical panel of the game. It never changes what the skater did, only
what it is worth: full value, "+REP" (80%: a repeated solo triple, or the first
jump of a combination too many) or "*" (no value). The program editor runs it
on the plan, the engine on what was skated, and the program builder uses it to
keep her programs legal, so all three always agree.

The limits are data: competition_categories.SEASON_RULES (`spec`). Sources: ISU
Technical Panel Handbook Single Skating 2026-27 and ISU Communication 2770
(Novice); see docs/COMPETITION_CATEGORIES_SPEC.md section 5.5.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from .models import ElementDef, ElementType

FULL, NONE = 1.0, 0.0
ROTATIONS = {1: "single", 2: "double", 3: "triple", 4: "quadruple"}
# A flying spin's landing position; the one-position spin must be another one.
LANDING = {"FCSp": "CSp", "FSSp": "SSp"}


@dataclass
class Call:
    codes: list[str]  # as called: a level above the category's maximum comes down
    values: list[float]  # share of the base value that counts, per jump
    mark: str = ""  # "+REP" or "+COMBO"; no value shows as "*" behind the jump
    notes: list[str] = field(default_factory=list)  # why, in words

    @property
    def full(self) -> bool:
        return all(v == FULL for v in self.values)

    def void(self, why: str, parts: range | list[int] | None = None) -> None:
        for i in range(len(self.values)) if parts is None else parts:
            self.values[i] = NONE
        self.mark = ""
        self.notes.append(f"{why}: no value")


def judge_program(entries: list[list[str]], catalog: dict[str, ElementDef], spec: dict | None, segment: str) -> list[Call]:
    """`entries`: one list of codes per element, in the order skated."""
    calls = [Call(list(codes), [FULL] * len(codes)) for codes in entries]
    if not spec:
        return calls
    of = lambda kind: [c for c in calls if catalog[c.codes[0]].type is kind]  # noqa: E731
    (_short_jumps if segment == "short" else _free_jumps)(of(ElementType.JUMP), catalog, spec)
    _spins(of(ElementType.SPIN), catalog, spec)
    for kind, key, name in ((ElementType.STEP, "max_step_sequences", "step sequence"),
                            (ElementType.CHOREO, "max_choreographic_sequences", "choreographic sequence")):
        allowed = spec.get(key)
        for call in of(kind)[allowed:] if allowed is not None else []:
            call.void(f"at most {allowed} {name} here" if allowed else f"no {name} in this program")
    if spec.get("max_element_level"):
        for call in calls:
            _cap_level(call, catalog, spec["max_element_level"])
    return calls


def _cap_level(call: Call, catalog: dict[str, ElementDef], top: int) -> None:
    element = catalog[call.codes[0]]
    if element.is_jump or element.rank <= top:
        return
    capped = next(e.code for e in catalog.values() if e.type is element.type and e.family == element.family and e.rank == top)
    call.notes.append(f"{element.code} counts as {capped}: level {top} is the highest here")
    call.codes = [capped]


# ---------------------------------------------------------------- free skate


def _free_jumps(calls: list[Call], catalog: dict[str, ElementDef], spec: dict) -> None:
    most = spec.get("max_jump_elements") or len(calls)
    groups = sequences = long_groups = 0
    uses: Counter[str] = Counter()
    types: Counter[str] = Counter()
    solo_only: dict[str, bool] = {}
    axel = lambda c: catalog[c].family == "A"  # noqa: E731
    for n, call in enumerate(calls, 1):
        if n > most:
            call.void(f"at most {most} jump elements")
            continue
        if n == most and spec.get("requires_axel") and not any(axel(c) for x in calls[:most] for c in x.codes):
            call.void("no Axel in the program, so the last jump element is lost")
            continue
        size = len(call.codes)
        if size > 1:
            sequence = any(axel(c) for c in call.codes[1:])
            if groups >= spec.get("max_combinations", size) or (sequence and sequences >= spec.get("max_sequences", 1)):
                call.void(f"at most {spec['max_combinations']} combinations, or one with one sequence; only the first jump counts",
                          range(1, size))
                call.values[0], call.mark, size = spec["repeat_factor"], "+REP", 1
                call.notes = [f"at most {spec['max_combinations']} combinations, or one combination and one sequence: "
                              f"only {call.codes[0]} counts, at {spec['repeat_factor']:.0%}"]
            else:
                groups += 1
                sequences += sequence
                allowed = spec.get("max_jumps_per_combination", size)
                if long_groups >= spec.get("max_three_jump_combinations", size):
                    allowed = min(allowed, 2)
                if size > allowed:
                    call.void(f"at most {allowed} jumps in this combination", range(allowed, size))
                    size = allowed
                long_groups += size > 2
        for i, code in enumerate(call.codes):
            if call.values[i] == NONE:
                continue
            jump = catalog[code]
            why = _not_allowed_again(jump, uses, types, catalog, spec)
            if why:
                call.void(why, [i])
                continue
            if uses[code] and jump.rank >= 3 and len(call.codes) == 1 and solo_only[code]:
                call.values[i], call.mark = spec["repeat_factor"], "+REP"
                call.notes.append(f"second solo {code}: counts {spec['repeat_factor']:.0%}, since neither is in a combination")
            uses[code] += 1
            types[jump.family] += 1
            solo_only[code] = solo_only.get(code, True) and len(call.codes) == 1


def _not_allowed_again(jump: ElementDef, uses: Counter, types: Counter, catalog: dict[str, ElementDef], spec: dict) -> str:
    top = spec.get("max_jump_rotations")
    if top and jump.rank > top:
        return f"{jump.code}: at most {ROTATIONS[top]} jumps in this category"
    if types[jump.family] >= spec.get("max_same_type", 99):
        return f"{jump.code}: at most {spec['max_same_type']} {jump.family} jumps, any rotations"
    if uses[jump.code] >= 2 and jump.rank >= spec.get("max_twice_from_rank", 1):
        return f"{jump.code}: at most twice in a program"
    if uses[jump.code] == 1:
        for limit in spec.get("repeat_limits", []):
            repeated = [c for c, n in uses.items() if n > 1 and catalog[c].rank in limit["ranks"]]
            if jump.rank in limit["ranks"] and len(repeated) >= limit["max"]:
                kinds = " or ".join(ROTATIONS[r] for r in limit["ranks"])
                return f"{jump.code}: only {limit['max']} different {kinds} jump{'s' if limit['max'] > 1 else ''} may be repeated"
    return ""


# ---------------------------------------------------------------- short program


def _short_jumps(calls: list[Call], catalog: dict[str, ElementDef], spec: dict) -> None:
    """One solo Axel, one solo jump, one combination of two jumps."""
    if "solo_ranks" not in spec:
        return
    names = lambda ranks: " or ".join(ROTATIONS[r] for r in ranks)  # noqa: E731
    wanted = f"{names(spec['solo_ranks'])} {spec.get('solo_jump') or 'jump'}"
    combination = next((c for c in calls if len(c.codes) > 1), None)
    has_axel = solo = None
    left: list[Call] = []
    for call in calls:
        jump = catalog[call.codes[0]]
        if call is combination:
            continue
        if len(call.codes) > 1:
            call.void("only one combination in the Short Program")
        elif jump.family == "A" and has_axel is None:
            has_axel = call
            if jump.rank not in spec["axel_ranks"]:
                call.void(f"{jump.code}: the Axel has to be a {names(spec['axel_ranks'])}")
        elif (solo is None and jump.rank in spec["solo_ranks"] and spec.get("solo_jump") in (None, jump.family)
              and jump.code not in (has_axel.codes if has_axel else [])):
            solo = call
        else:
            left.append(call)
    if combination is None and left:  # a missed combination: this jump stands for it
        good = next((c for c in left if catalog[c.codes[0]].rank in spec["combination_ranks"]
                     and c.codes[0] not in [x.codes[0] for x in (has_axel, solo) if x]), None)
        if good:
            left.remove(good)
            good.mark = "+COMBO"
            good.notes.append("counts as the combination, without its second jump")
            combination = good
    for call in left:
        call.void(f"{call.codes[0]}: the solo jump has to be a {wanted}" if solo is None
                  else f"{call.codes[0]}: not one of the three required jump elements")
    if combination and len(combination.codes) > 1:
        _short_combination(combination, [c.codes[0] for c in (has_axel, solo) if c], catalog, spec, names)


def _short_combination(call: Call, solos: list[str], catalog: dict[str, ElementDef], spec: dict, names) -> None:
    if len(call.codes) > 2:
        call.void("only two jumps in the Short Program combination", range(2, len(call.codes)))
    for i, code in enumerate(call.codes[:2]):
        if catalog[code].rank not in spec["combination_ranks"]:
            call.void(f"{code}: the combination takes {names(spec['combination_ranks'])} jumps", [i])
        elif code in solos:
            call.void(f"{code} is also the solo jump and may not be repeated in the combination", [i])
    good = [i for i, v in enumerate(call.values) if v]
    if len(good) == 2 and sum(catalog[call.codes[i]].rank >= 3 for i in good) < spec["combination_min_triples"]:
        worst = min(reversed(good), key=lambda i: catalog[call.codes[i]].base_value)
        call.void(f"{call.codes[worst]}: the combination needs a triple jump", [worst])


# ---------------------------------------------------------------- spins


def _spins(calls: list[Call], catalog: dict[str, ElementDef], spec: dict) -> None:
    """Each spin fills one of the segment's places (spec "spin_places"). In the
    free skate a spin that fits nowhere else counts as the choreographic spin."""
    places = {name: list(families) for name, families in spec.get("spin_places", {}).items()}
    if not places:
        return
    family = lambda call: catalog[call.codes[0]].family  # noqa: E731
    seen: list[str] = []
    left = []
    for call in calls:
        f = family(call)
        place = next((p for p, families in places.items() if f in families), None)
        clash = spec.get("different_positions") and any(LANDING.get(f) == s or LANDING.get(s) == f for s in seen)
        if f in seen:
            call.void(f"a second {f}")
        elif place and not clash:
            del places[place]
            seen.append(f)
        else:
            left.append((call, clash))
    for call, clash in left:
        if places.pop("choreographic", None):
            call.notes.append(f"{call.codes[0]} counts as the choreographic spin")
            call.codes = [next(e.code for e in catalog.values() if e.family == "ChSp")]
        elif clash:
            call.void(f"{call.codes[0]}: same position as the flying spin")
        else:
            call.void(f"{call.codes[0]}: no place for this spin ({', '.join(p.replace('_', ' ') for p in places) + ' still open' if places else 'all spins done'})")
