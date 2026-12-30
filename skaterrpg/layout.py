"""The fixed places of a program: "Axel jump", "Flying spin", "Step sequence"...

A program has exactly the places its category and season allow, and a place only
takes elements that belong there, so nobody plans a jump too many and a spin too
few. The places come from competition_categories.SEASON_RULES (`spec`).

`Program.elements` stays the plain list that is skated. `Program.gaps` remembers
where the empty places are: [row, place id], row counting all places in order.
Older programs may hold elements that fit no place; those rows have place None.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import ElementDef, ElementType, Program


@dataclass(frozen=True)
class Place:
    id: str
    label: str
    kind: ElementType
    families: tuple[str, ...] | None = None  # None: any
    ranks: tuple[int, ...] | None = None
    min_jumps: int = 1
    max_jumps: int = 1
    min_triples: int = 0


@dataclass
class Row:
    place: Place | None
    code: str | None  # None: still empty


SPIN_LABELS = {"combination": "Combination spin", "flying": "Flying spin", "one_position": "Spin in one position",
               "choreographic": "Choreographic spin"}


def places(spec: dict | None, segment: str) -> list[Place]:
    """Every place of the program, in the usual order."""
    if not spec:
        return []
    found: list[Place] = []
    if segment == "short":
        if "solo_ranks" not in spec:
            return []
        solo = spec.get("solo_jump")
        found += [Place("axel", "Axel jump", ElementType.JUMP, ("A",), tuple(spec["axel_ranks"])),
                  Place("combination", "Jump combination", ElementType.JUMP, None, tuple(spec["combination_ranks"]), 2, 2,
                        spec["combination_min_triples"]),
                  Place("solo", f"Solo jump ({solo})" if solo else "Solo jump", ElementType.JUMP, (solo,) if solo else None,
                        tuple(spec["solo_ranks"]))]
    else:
        ranks = tuple(range(1, spec.get("max_jump_rotations", 4) + 1))
        found += [Place("jump", "Jump element", ElementType.JUMP, None, ranks, 1, spec["max_jumps_per_combination"])
                  ] * spec["max_jump_elements"]
    levels = tuple(range(spec["max_element_level"] + 1)) if spec.get("max_element_level") else None
    found += [Place(f"spin_{name}", SPIN_LABELS[name], ElementType.SPIN, tuple(families), levels)
              for name, families in spec.get("spin_places", {}).items()]
    found += [Place("step", "Step sequence", ElementType.STEP, None, levels)] * (spec.get("max_step_sequences") or 0)
    found += [Place("choreo", "Choreographic sequence", ElementType.CHOREO)] * (spec.get("max_choreographic_sequences") or 0)
    return found


def _allowed(place: Place, element: ElementDef) -> bool:
    return (element.type is place.kind and (place.families is None or element.family in place.families)
            and (place.ranks is None or element.rank in place.ranks))


def accepts(place: Place, codes: list[str], catalog: dict[str, ElementDef]) -> bool:
    return (place.min_jumps <= len(codes) <= place.max_jumps and all(_allowed(place, catalog[c]) for c in codes)
            and sum(catalog[c].rank >= 3 for c in codes) >= place.min_triples)


def program_rows(program: Program, catalog: dict[str, ElementDef], spec: dict | None) -> list[Row]:
    """The program as its places, in skating order, empty ones included."""
    free = places(spec, program.segment)
    entries = [code.split("+") for code in program.elements]
    given: list[Place | None] = [None] * len(entries)
    # Exact fits first. What is left takes an open place of its own kind, where
    # the rule note tells the player what is wrong with it.
    for fits in (lambda p, e: accepts(p, e, catalog), lambda p, e: catalog[e[0]].type is p.kind):
        for i, entry in enumerate(entries):
            if given[i] is None:
                given[i] = next((p for p in free if fits(p, entry)), None)
                if given[i]:
                    free.remove(given[i])
    rows = [Row(place, code) for place, code in zip(given, program.elements)]
    for at, name in sorted(program.gaps):
        place = next((p for p in free if p.id == name), None)
        if place:
            free.remove(place)
            rows.insert(at, Row(place, None))
    return rows + [Row(place, None) for place in free]


def store_rows(program: Program, rows: list[Row]) -> None:
    program.elements = [r.code for r in rows if r.code]
    program.gaps = [[i, r.place.id] for i, r in enumerate(rows) if not r.code and r.place]


def most_jumps(rows: list[Row], index: int, spec: dict) -> int:
    """How many jumps this place can take, given the combinations elsewhere."""
    place = rows[index].place
    if place.id != "jump":
        return place.max_jumps
    sizes = [r.code.count("+") + 1 for i, r in enumerate(rows) if i != index and r.code]
    if sum(n > 1 for n in sizes) >= spec["max_combinations"]:
        return 1
    if sum(n > 2 for n in sizes) >= spec.get("max_three_jump_combinations", len(rows)):
        return min(2, place.max_jumps)
    return place.max_jumps


def choices(place: Place, catalog: dict[str, ElementDef], picked: list[str] | None = None) -> list[ElementDef]:
    """What may go in this place, after the jumps of a combination `picked` so far."""
    picked = picked or []
    need = place.min_triples - sum(catalog[c].rank >= 3 for c in picked)
    last = len(picked) == place.max_jumps - 1
    return [e for e in catalog.values() if _allowed(place, e) and not (last and need > 0 and e.rank < 3)]


def set_row(program: Program, index: int, code: str | None, catalog: dict[str, ElementDef], spec: dict) -> None:
    """Fill a place, or empty it (code None). Raises ValueError if it does not belong there."""
    rows = program_rows(program, catalog, spec)
    row = rows[index]
    if code is None:
        row.code = None
    else:
        codes = code.split("+")
        if row.place is None:
            raise ValueError(f"There is no place for {row.code} in this program; it can only be removed.")
        if not accepts(row.place, codes, catalog) or len(codes) > most_jumps(rows, index, spec):
            raise ValueError(f"{code} does not fit here: {row.place.label}.")
        row.code = code
    store_rows(program, rows)


def move_row(program: Program, index: int, to: int, catalog: dict[str, ElementDef], spec: dict | None) -> None:
    rows = program_rows(program, catalog, spec)
    rows.insert(to, rows.pop(index))
    store_rows(program, rows)
