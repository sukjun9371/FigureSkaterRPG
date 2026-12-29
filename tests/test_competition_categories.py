import pytest

from skaterrpg.competition_categories import (
    category_view,
    eligible_categories,
    get_segment_rules,
    segments_for_category,
    season_id,
    validate_category_choice,
)


@pytest.mark.parametrize(
    ("age", "expected"),
    [
        (12, ["novice"]),
        (13, ["novice", "junior"]),
        (15, ["novice", "junior"]),
        (16, ["junior"]),
        (17, ["junior", "senior"]),
        (18, ["junior", "senior"]),
        (19, ["senior"]),
    ],
)
def test_age_eligibility_on_july_first(age, expected):
    assert eligible_categories(age) == expected


def test_category_choice_must_be_age_eligible():
    assert validate_category_choice("junior", 17) == "junior"
    with pytest.raises(ValueError):
        validate_category_choice("senior", 16)


def test_category_segment_formats():
    assert segments_for_category("novice") == ("free",)
    assert segments_for_category("junior") == ("short", "free")
    assert segments_for_category("senior") == ("short", "free")


def test_season_ids_and_category_view():
    assert season_id(2026) == "2026-27"
    view = category_view(14, 2026)
    assert view["season"] == "2026-27"
    assert [x["id"] for x in view["eligible"]] == ["novice", "junior"]


def test_junior_short_program_rotation_is_season_data():
    assert get_segment_rules("junior", "2024-25", "short")["solo_jump"] == "F"
    assert get_segment_rules("junior", "2025-26", "short")["solo_jump"] == "Lo"
    assert get_segment_rules("junior", "2026-27", "short")["solo_jump"] == "Lz"


def test_novice_has_no_short_program_rule():
    assert get_segment_rules("novice", "2026-27", "short") is None
    assert get_segment_rules("novice", "2026-27", "free")["max_jump_elements"] == 5
