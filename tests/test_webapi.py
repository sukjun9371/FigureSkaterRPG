"""The web page's view of the game: drive WebGame the way web/app.js does,
through plain JSON values only."""

import json

import pytest

from skaterrpg.webapi import WebGame


def j(value):
    """Everything the page receives must survive JSON (the page only sees JSON)."""
    return json.loads(json.dumps(value))


def career_game(age=15, seed=1):
    game = WebGame(seed)
    j(game.roll_recruit(age))
    return game, j(game.take_recruit("career"))


def play(game, first, errors_for=lambda req: 0, choose=lambda req: None, limit=500):
    """A pretend player: answers every request until the competition ends."""
    seen = []
    view = first
    for _ in range(limit):
        view = j(view)
        seen.append(view)
        kind = view["type"]
        if kind == "competition_done":
            return view, seen
        if kind == "segment_done":
            view = game.next_segment()
        elif kind == "attempt":
            t = view["task"]
            view = game.answer({"errors": errors_for(view), "elapsed": t["time_limit"] * 0.4, "timed_out": False})
        elif kind == "decide":
            view = game.answer({"choice": choose(view)})
        else:
            view = game.answer({})
    raise AssertionError("competition never ended")


def test_recruit_and_start_a_career():
    game = WebGame(3)
    recruit = j(game.roll_recruit(12))
    assert recruit["age"] == 12 and len(recruit["stats"]) == 9
    week = j(game.take_recruit("career"))
    assert (week["season"], week["week"]) == (1, 1) and week["skater"]["name"] == recruit["name"]
    assert week["next"] is None and not week["plan_ready"]  # nothing entered until she has a season plan
    plan = j(game.plan_set("club_cup", True))
    assert plan["competitions"] == 1
    week = j(game.plan_confirm())
    assert week["plan_ready"] and week["next"]["week"] > week["week"]


def test_a_training_week_moves_time_on():
    game, week = career_game()
    rows = j(game.elements("jump"))
    code = next(r["code"] for r in rows if r["trainable"])
    after = j(game.train(code))
    assert after["week"] == 1 and after["sessions"]["done"] == 1 and code in after["sessions"]["reports"][0]
    after = j(game.train(code))  # the same twice is allowed
    assert after["week"] == 2 and after["sessions"]["done"] == 0 and len(after["reports"]) == 2
    locked = next((r for r in rows if not r["trainable"]), None)
    if locked:
        assert "error" in game.train(locked["code"])
    for action in (lambda: game.train_attribute("stamina"), lambda: game.train_attribute("musicality"), game.rest, lambda: game.run_through("free")):
        assert "error" not in j(action())
    assert game.career.week == 4


def test_views_for_capabilities_calendar_and_programs():
    game, week = career_game()
    caps = j(game.capabilities())
    assert len(caps["jumps"]) == 6 and all(len(r["cells"]) == 4 for r in caps["jumps"])
    assert {r["id"] for r in j(game.calendar_view())} >= {"club_cup", "regional", "nationals"}
    segment = "free" if week["category"] == "novice" else "short"
    prog = j(game.program(segment))
    assert prog["problems"] == []
    assert len(prog["elements"]) == len(game.skater.programs[segment].elements)


def test_program_edits_and_familiarity():
    game, _ = career_game()
    before = game.program("free")["familiarity"]
    view = j(game.program_edit("free", "move", index=0, to=2))
    assert view["familiarity"] == before  # moving doesn't cost familiarity
    view = j(game.program_edit("free", "set", index=0, code="2T"))
    assert view["elements"][0]["code"] == "2T" and view["familiarity"] < before
    with pytest.raises(ValueError):
        game.program_edit("free", "set", index=0, code="9Q")


def test_a_whole_career_competition_through_json():
    game, _ = career_game()
    game.plan_set("club_cup", True)
    game.career.week = next(c["week"] for c in game.calendar["competitions"] if c["event"] == "club_cup")
    done, seen = play(game, game.start_competition())
    assert seen[0]["type"] == "element" and "segment_start" in seen[0]
    assert {"element", "attempt", "element_done", "segment_done"} <= {v["type"] for v in seen}
    assert done["place"] >= 1 and done["week"]["week"] == game.career.week
    assert game.career.history[-1]["place"] == done["place"]
    marks = game.career.history[-1]["marks"]
    assert marks and all(m["tes"] > 0 and m["pcs"] > 0 for m in marks.values())
    assert all("last" in v for v in seen if v["type"] == "element_done")  # every element reports how it landed


def test_plan_b_and_tag_on_through_json():
    game, _ = career_game(age=17, seed=4)
    game.plan_set("club_cup", True)
    game.career.week = next(c["week"] for c in game.calendar["competitions"] if c["event"] == "club_cup")
    # one mistake on the first jump of every combination, skip the rest, tag on whenever offered
    first_jump = lambda req: 1 if req["j"] == 0 and len(state["planned"]) > 1 and not req["tag_on"] else 0
    state = {"planned": []}

    def errors_for(req):
        return first_jump(req)

    def choose(req):
        return "skip" if req["kind"] == "rescue" else "add"

    view, seen = None, []
    view = game.start_competition()
    for _ in range(500):
        view = j(view)
        seen.append(view)
        if view["type"] == "element":
            state["planned"] = view["planned"]
        if view["type"] == "competition_done":
            break
        if view["type"] == "segment_done":
            view = game.next_segment()
        elif view["type"] == "attempt":
            view = game.answer({"errors": errors_for(view), "elapsed": 1.0, "timed_out": False})
        elif view["type"] == "decide":
            view = game.answer({"choice": choose(view)})
        else:
            view = game.answer({})
    decides = [v for v in seen if v["type"] == "decide"]
    assert any(d["kind"] == "rescue" for d in decides)
    assert all(d["options"][0]["key"] == "Space" and d["seconds"] == 3.0 for d in decides)
    executed = [v["executed"] for v in seen if v["type"] == "element_done"]
    planned = [v["planned"] for v in seen if v["type"] == "element_done"]
    if any(d["kind"] == "makeup" for d in decides):
        assert any(e != p and "+" in e and "+" not in p for e, p in zip(executed, planned))  # a solo jump got a tag-on


def test_save_and_load_round_trip():
    game, week = career_game()
    for _ in range(3):  # a week and a half
        game.rest()
    text = game.save()
    other = WebGame(9)
    restored = j(other.load(text))
    assert restored["week"] == 2 and restored["sessions"]["done"] == 1 and restored["skater"]["name"] == week["skater"]["name"]
    assert other.summary(text)["week"] == 2 and other.summary("not json") is None


def test_quick_competition_doesnt_touch_a_career():
    game = WebGame(5)
    game.roll_recruit(16)
    events = j(game.take_recruit("quick"))["events"]
    done, _ = play(game, game.start_competition(events[0]["id"]))
    assert "week" not in done and game.career is None


def test_final_results_show_the_place_in_each_segment():
    game = WebGame(4)
    game.roll_recruit(18)
    game.take_recruit("quick")
    view, _ = play(game, game.start_competition("worlds"))
    rows = view["standings"]
    for segment in ("short", "free"):
        for r in rows:
            assert r[f"{segment}_place"] == 1 + sum(o[segment] > r[segment] for o in rows)


def test_the_place_in_a_segment_not_skated_is_empty_and_ties_share_it():
    from skaterrpg.competition import Competition, Entry

    comp = Competition.__new__(Competition)
    a, b, c = Entry("A", "", 60.0), Entry("B", "", 60.0), Entry("C", "", 50.0)
    comp.entries = [a, b, c]
    assert [comp.segment_place(e, "short") for e in (a, b, c)] == [1, 1, 3]
    assert comp.segment_place(a, "free") is None


def test_a_short_program_worse_than_expected_follows_her_into_the_free_skate():
    game = WebGame(4)
    game.roll_recruit(18)
    game.take_recruit("quick")
    bad = lambda req: 1 if game.segment == "short" else 0  # noqa: E731
    _, seen = play(game, game.start_competition("club_cup"), errors_for=bad)
    free = [v for v in seen if v["type"] == "segment_done" and v["segment"] == "free"][0]
    start = [v["segment_start"] for v in seen if v.get("segment_start")][1]
    assert free["carried"] == start["carried"] <= 0


def test_rivals_skate_the_free_after_everyones_short():
    from skaterrpg.competition import Entry, short_shift

    game = WebGame(4)
    game.roll_recruit(18)
    game.take_recruit("quick")
    game.start_competition("worlds")
    rivals = [e for e in game.comp.entries if not e.is_player]
    assert all(e.short and e.short_pcs and e.free is None for e in rivals)
    field = [Entry(str(i), "", short=60 - i, short_pcs=30 - i) for i in range(11)] + [Entry("x", "", short=70, short_pcs=10)]
    assert short_shift(field[-1], field, game.rules) == 0.5 and short_shift(field[0], field, game.rules) == 0
    assert short_shift(Entry("n", ""), field, game.rules) == 0  # Novice


def test_the_same_program_has_the_same_buttons_at_the_next_competition():
    game = WebGame(4)
    game.roll_recruit(18)
    game.take_recruit("quick")

    def shown():
        _, seen = play(game, game.start_competition("club_cup"))
        return [[t["steps"] for t in v["planned"]] for v in seen if v["type"] == "element"]

    assert shown() == shown()
