from skaterrpg.webapi import WebGame


def test_ai_opponents_are_simulated_through_novice_free_skate_only():
    game = WebGame(seed=40)
    game.roll_recruit(14)
    game.take_recruit("quick", "novice")
    event_id = next(iter(game.events))
    game.start_competition(event_id)
    opponents = [entry for entry in game.comp.entries if not entry.is_player]
    assert opponents
    assert all(entry.short is None for entry in opponents)
    assert all(entry.free is not None and entry.free > 0 for entry in opponents)


def test_ai_opponents_are_simulated_for_both_junior_segments():
    game = WebGame(seed=41)
    game.roll_recruit(14)
    game.take_recruit("quick", "junior")
    event_id = next(iter(game.events))
    game.start_competition(event_id)
    opponents = [entry for entry in game.comp.entries if not entry.is_player]
    assert opponents
    assert all(entry.short is not None and entry.short > 0 for entry in opponents)
    assert all(entry.free is None for entry in opponents)  # they wait for everyone's short
    view = game.answer({})
    while view["type"] != "segment_done":
        view = game.answer({"errors": 0, "elapsed": 1.0, "timed_out": False} if view["type"] == "attempt" else {})
    game.next_segment()
    assert all(entry.free is not None and entry.free > 0 for entry in opponents)
