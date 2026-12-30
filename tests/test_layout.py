"""The fixed places of a program (layout.py)."""

import random

import pytest

from skaterrpg.competition_categories import get_segment_rules, program_problems, programs_for_category, segments_for_category, season_id
from skaterrpg.data_loader import load_catalog, load_rules, skater_from_dict, skater_to_dict
from skaterrpg.layout import accepts, choices, most_jumps, move_row, places, program_rows, set_row
from skaterrpg.models import Program
from skaterrpg.recruitment import generate_skater

CATALOG, RULES = load_catalog(), load_rules()
SPEC = {(c, s): get_segment_rules(c, "2026-27", s) for c in ("novice", "junior", "senior") for s in segments_for_category(c)}
SENIOR_SHORT = ["2A", "3Lz+3T", "3F", "FCSp4", "LSp4", "CCoSp4", "StSq4"]


def ids(segment, category="senior"):
    return [p.id for p in places(SPEC[category, segment], segment)]


def test_places_follow_the_category():
    assert ids("short") == ["axel", "combination", "solo", "spin_flying", "spin_combination", "spin_one_position", "step"]
    assert ids("free").count("jump") == 6 and ids("free")[-2:] == ["step", "choreo"]
    assert "step" not in ids("free", "junior") and "choreo" in ids("free", "junior")
    assert ids("free", "novice").count("jump") == 5 and len(ids("free", "novice")) == 8


@pytest.mark.parametrize("category", ["novice", "junior", "senior"])
def test_built_programs_fill_every_place(category):
    for seed in range(6):
        for year in (2026, 2027, 2029):
            rng = random.Random(seed)
            skater = generate_skater({"novice": 12, "junior": 14, "senior": 18}[category], rng)
            for segment, program in programs_for_category(skater, CATALOG, RULES, category, season_id(year)).items():
                spec = get_segment_rules(category, season_id(year), segment)
                for row in program_rows(program, CATALOG, spec) if spec else []:
                    assert row.place and row.code and accepts(row.place, row.code.split("+"), CATALOG), (row, program)


def test_a_place_refuses_another_kind_of_element():
    program = Program("short", list(SENIOR_SHORT))
    for index, code in ((3, "3Lo"), (0, "3Lo"), (1, "3Lz"), (1, "2T+2T"), (2, "2F"), (3, "CCoSp4"), (4, "StSq4")):
        with pytest.raises(ValueError, match="does not fit"):
            set_row(program, index, code, CATALOG, SPEC["senior", "short"])
    assert program.elements == SENIOR_SHORT


def test_an_emptied_place_stays_where_it_is_and_moves():
    spec, program = SPEC["senior", "short"], Program("short", list(SENIOR_SHORT))
    set_row(program, 3, None, CATALOG, spec)
    rows = program_rows(program, CATALOG, spec)
    assert len(program.elements) == 6 and rows[3].place.id == "spin_flying" and rows[3].code is None
    assert any("flying spin" in p for p in program_problems(program, CATALOG, RULES, "senior", "2026-27"))
    move_row(program, 3, 0, CATALOG, spec)
    set_row(program, 0, "FSSp3", CATALOG, spec)
    assert program.elements == ["FSSp3", *SENIOR_SHORT[:3], *SENIOR_SHORT[4:]] and program.gaps == []


def test_rule_notes_use_the_listed_numbers():
    program = Program("short", ["3F", *SENIOR_SHORT[1:]])  # no Axel, and a second solo jump
    set_row(program, 0, None, CATALOG, SPEC["senior", "short"])
    program.elements[1] = "2F"
    assert any(p.startswith("3. 2F") for p in program_problems(program, CATALOG, RULES, "senior", "2026-27"))


def test_empty_places_are_saved():
    skater = generate_skater(18, random.Random(1))
    skater.programs = {"short": Program("short", list(SENIOR_SHORT))}
    set_row(skater.programs["short"], 0, None, CATALOG, SPEC["senior", "short"])
    again = skater_from_dict(skater_to_dict(skater)).programs["short"]
    assert again.gaps == [[0, "axel"]]


def test_older_programs_show_what_has_no_place():
    program = Program("free", ["2A", "3Lz", "3F", "3Lo", "3S", "3T", "2Lz", "CCoSp4", "StSq4", "ChSq1"])
    rows = program_rows(program, CATALOG, SPEC["senior", "free"])
    assert [r.code for r in rows if r.place is None] == ["2Lz"]
    assert [r.place.id for r in rows if r.code is None] == ["spin_flying", "spin_choreographic"]
    index = next(i for i, r in enumerate(rows) if r.place is None)
    set_row(program, index, None, CATALOG, SPEC["senior", "free"])
    assert "2Lz" not in program.elements
    assert all(r.place for r in program_rows(program, CATALOG, SPEC["senior", "free"]))


def test_combinations_are_offered_only_while_allowed():
    spec = SPEC["senior", "free"]
    program = Program("free", ["3Lz+3T", "3F+2T+2Lo", "2A", "3Lo"])
    rows = program_rows(program, CATALOG, spec)
    assert [most_jumps(rows, i, spec) for i in range(4)] == [2, 3, 1, 1]
    with pytest.raises(ValueError):
        set_row(program, 2, "2A+2T", CATALOG, spec)


def test_choices_match_the_place():
    short = {p.id: p for p in places(SPEC["senior", "short"], "short")}
    assert {e.code for e in choices(short["axel"], CATALOG)} == {"2A", "3A"}
    assert {e.family for e in choices(short["spin_flying"], CATALOG)} == {"FCSp", "FSSp"}
    assert all(e.rank == 3 for e in choices(short["combination"], CATALOG, ["2A"]))  # one of the two must be a triple
    novice = {p.id: p for p in places(SPEC["novice", "free"], "free")}
    assert max(e.rank for e in choices(novice["jump"], CATALOG)) == 2
    assert max(e.rank for e in choices(novice["step"], CATALOG)) == 2
