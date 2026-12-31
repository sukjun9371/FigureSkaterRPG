"""The season plan: which competitions she enters, and how she earns the big ones.

Rules only; the front ends show season_view() and call set_entry(),
answer_invitation(), after_competition() and advance(). The numbers are in
data/calendar.json ("qualification"), the events in data/events.json.

Career.plan maps event id -> state. An event that isn't in the plan is one she
hasn't chosen, or hasn't been offered. The states stay separate on purpose:

    planned     a goal (Nationals, Worlds, the Olympics): chosen, not yet earned
    registered  signed up directly
    assigned    a Junior Grand Prix event earned at the national qualifier
    invited     a Senior Grand Prix invitation waiting for an answer
    accepted    an accepted invitation
    declined    an invitation turned down, or not answered in time
    qualified   earned by results (Nationals, a Grand Prix Final)
    selected    sent to a World Championships by the federation
    missed      a goal she did not earn this season
    withdrawn   entered, then did not compete
    done        skated

Career.earned holds what results have given her this season: "nationals",
"worlds", "olympics" and the other championships (True/False) and "jgp" (number of events).
"""

from __future__ import annotations

import random

from .career import ENTERED, Career
from .club import entry_fee, money, prizes
from .data_loader import load_rules
from .models import Event
from .pressure import mentality_needed, shortfall
from .records import counts_for_best
from .schedule import seasons_until

DIRECT = ("open", "regional", "jgp_qualifier", "challenger", "junior_open")  # she can simply register
GOALS = ("nationals", "worlds")  # she can aim for it; results decide. "worlds": every championship filled from Nationals
STATE_TEXT = {
    "planned": "goal", "registered": "entered", "assigned": "assigned", "invited": "invited", "accepted": "entered",
    "declined": "declined", "qualified": "qualified", "selected": "selected", "missed": "not qualified",
    "withdrawn": "withdrew", "done": "done",
}


# ---------------------------------------------------------------- lookups


def season_events(category: str, calendar: dict, events: dict[str, Event]) -> list[tuple[int, Event]]:
    """(week, event) for every event of the season open to this category."""
    rows = [(c["week"], events[c["event"]]) for c in calendar["competitions"]]
    return sorted([(w, e) for w, e in rows if category in e.categories], key=lambda r: r[0])


def _week_of(event_id: str, calendar: dict) -> int:
    return next(c["week"] for c in calendar["competitions"] if c["event"] == event_id)


def _with_entry(career: Career, calendar: dict, events: dict[str, Event], entry: str) -> list[tuple[int, Event]]:
    return [(w, e) for w, e in season_events(career.category, calendar, events) if e.entry == entry]


def how_to_enter(event: Event, calendar: dict) -> str:
    """One line on what it takes, for the plan screen."""
    q = calendar["qualification"]
    if event.entry == "jgp_qualifier":
        places = ", ".join(f"top {place}: {n} event{'s' if n > 1 else ''}" for place, n in q["jgp_assignments"])
        return f"Open entry. Earns Junior Grand Prix events ({places})"
    register = "Open entry" + (". A podium here replaces Regionals" if event.recognized else "")
    return {
        "open": register, "challenger": register, "junior_open": register,
        "regional": f"Open entry. Top {q['nationals_from_regionals']} go to Nationals",
        "nationals": f"Goal. Needs a top {q['nationals_from_regionals']} at Regionals, or a podium at a recognized event or last season's Nationals",
        "worlds": f"Goal. The federation sends the top {q['selection_quota'].get(event.id, 0)} from Nationals",
        "jgp": "Earned at the Junior Grand Prix National Qualifier",
        "gp": f"By invitation: {q['gp_invitations']['min_total']}+ at an international event this season or last (by week {q['gp_invitations']['week']}), "
              f"or top {q['gp_invitations']['worlds_place']} at last season's Worlds",
        "jgp_final": f"Top {q['final_size']} of the Junior Grand Prix standings",
        "gp_final": f"Top {q['final_size']} of the Grand Prix standings",
    }[event.entry]


# ---------------------------------------------------------------- choosing


def can_change(career: Career, week: int, event: Event) -> bool:
    """Registrations and goals can change until the week before the event."""
    if event.entry not in DIRECT + GOALS or career.week >= week:
        return False
    if career.plan.get(event.id) == "missed":
        return False
    return event.entry in DIRECT or career.earned.get(event.id) is not False


def set_entry(career: Career, event_id: str, wanted: bool, calendar: dict, events: dict[str, Event]) -> None:
    """Add an event to her plan or take it out. Raises ValueError if that isn't allowed."""
    event = events[event_id]
    if career.category not in event.categories:
        raise ValueError(f"{event.name} is not open to her category.")
    week = _week_of(event_id, calendar)
    if not can_change(career, week, event):
        raise ValueError(f"Entry for {event.name} can't be changed now.")
    if not wanted:
        career.plan.pop(event_id, None)
        return
    _check_conflict(career, event_id, week, calendar, events)
    if event.entry in DIRECT:
        career.plan[event_id] = "registered"
    elif career.earned.get(event_id):
        career.plan[event_id] = "qualified" if event.entry == "nationals" else "selected"
    else:
        career.plan[event_id] = "planned"


def _check_conflict(career: Career, event_id: str, week: int, calendar: dict, events: dict[str, Event]) -> None:
    for comp in calendar["competitions"]:
        if comp["week"] == week and comp["event"] != event_id and career.plan.get(comp["event"]) in ENTERED:
            raise ValueError(f"She is already entered in {events[comp['event']].name} that week.")


def answer_invitation(career: Career, event_id: str, accept: bool, calendar: dict, events: dict[str, Event]) -> None:
    """Accept or decline a Senior Grand Prix invitation. Other entries are untouched."""
    if career.plan.get(event_id) != "invited":
        raise ValueError(f"There is no open invitation to {events[event_id].name}.")
    if career.week >= _week_of(event_id, calendar):
        raise ValueError("It is too late to answer this invitation.")
    if accept:
        _check_conflict(career, event_id, _week_of(event_id, calendar), calendar, events)
    career.plan[event_id] = "accepted" if accept else "declined"


# ---------------------------------------------------------------- results decide


def after_competition(career: Career, event_id: str, calendar: dict, events: dict[str, Event]) -> list[str]:
    """What the result she just recorded earns her. Returns news lines."""
    result, event, q = career.history[-1], events[event_id], calendar["qualification"]
    place = result["place"]
    career.plan[event_id] = "done"
    news = []
    if event.entry == "jgp_qualifier":
        count = next((n for worst, n in q["jgp_assignments"] if place <= worst), 0)
        career.earned["jgp"] = count
        given = [e for w, e in _with_entry(career, calendar, events, "jgp") if w > career.week][:count]
        for e in given:
            career.plan[e.id] = "assigned"
        news.append(f"She earned {count} Junior Grand Prix event{'s' if count > 1 else ''}: {', '.join(e.name for e in given)}."
                    if given else "No Junior Grand Prix events this season.")
    if event.entry == "regional" and not career.earned.get("nationals"):
        if place <= q["nationals_from_regionals"]:
            news += _earn(career, "nationals", "qualified", "She qualified for the National Championships.")
        else:
            news += _miss(career, "nationals", "She did not qualify for the National Championships.")
    if event.recognized and place <= 3 and not career.earned.get("nationals") and career.week < _week_of("nationals", calendar):
        news += _earn_nationals(career, f"Her podium at the {event.name} replaces Regionals: she may enter the National Championships.")
    if event.entry == "nationals":
        for _, worlds in _with_entry(career, calendar, events, "worlds"):
            if place <= q["selection_quota"][worlds.id]:
                news += _earn(career, worlds.id, "selected", f"The federation selected her for the {worlds.name}!")
            else:
                news += _miss(career, worlds.id, f"She was not selected for the {worlds.name}.")
    return news


def _earn_nationals(career: Career, text: str) -> list[str]:
    if career.plan.get("nationals") == "missed":
        career.plan["nationals"] = "planned"  # the door is open again
    return _earn(career, "nationals", "qualified", text)


def _returning_medalist(career: Career, calendar: dict) -> list[str]:
    """A podium at last season's Nationals, at the same level, is a place at this season's."""
    if career.earned.get("nationals") or career.week >= _week_of("nationals", calendar):
        return []
    worst = calendar["qualification"]["nationals_from_last_nationals"]
    if not any(h["event"] == "nationals" and h["season"] == career.season - 1 and h["place"] <= worst
               and h.get("category", "senior") == career.category for h in career.history):
        return []
    return _earn_nationals(career, "Her podium at last season's National Championships earns her a place at this season's.")


def _earn(career: Career, event_id: str, state: str, text: str) -> list[str]:
    career.earned[event_id] = True
    if career.plan.get(event_id) == "planned":
        career.plan[event_id] = state
        return [text]
    return [text + " Add it in the season plan if you want her to go."]


def _miss(career: Career, event_id: str, text: str) -> list[str]:
    career.earned[event_id] = False
    if career.plan.get(event_id) == "planned":
        career.plan[event_id] = "missed"
        return [text]
    return []


def advance(career: Career, calendar: dict, events: dict[str, Event], rng: random.Random) -> list[str]:
    """Call at the start of every new week: invitations, Final places and
    goals that can no longer be reached. Returns news lines."""
    news = _returning_medalist(career, calendar) if career.category_locked else []
    rows = season_events(career.category, calendar, events)
    for week, event in rows:
        if week >= career.week:
            continue
        if career.plan.get(event.id) in ENTERED:
            career.plan[event.id] = "withdrawn"
        if event.entry == "regional" and week == career.week - 1 and "nationals" not in career.earned:
            # Missing Regionals closes the door only until a podium at a recognized event reopens it.
            if career.plan.get("nationals") == "planned":
                news.append("She did not skate at Regionals: only a podium at a recognized event can still take her to Nationals.")
        if event.entry == "nationals" and week == career.week - 1:
            for _, worlds in _with_entry(career, calendar, events, "worlds"):
                if worlds.id not in career.earned:
                    news += _miss(career, worlds.id, f"Without a result at Nationals she can't be selected for the {worlds.name}.")
    for week, event in rows:
        if career.plan.get(event.id) == "invited" and week <= career.week:
            career.plan[event.id] = "declined"
            news.append(f"The invitation to {event.name} expired.")
        if week <= career.week and career.plan.get(event.id) == "planned":
            career.plan[event.id] = "missed"
            news.append(f"She did not qualify for the {event.name}.")
    if career.category_locked:  # at a new season she chooses her category first, see open_season
        news += _send_invitations(career, calendar, events)
    for series, final in (("jgp", "jgp_final"), ("gp", "gp_final")):
        news += _final_places(career, series, final, calendar, events, rng)
    return news


# ---------------------------------------------------------------- Senior Grand Prix invitations


def invitation_reason(career: Career, calendar: dict, events: dict[str, Event]) -> str | None:
    """Why she is invited to the Grand Prix, or None. One of the two is enough:
    a high enough international total this season or last, or a good place at last season's Worlds."""
    g = calendar["qualification"]["gp_invitations"]
    recent = [h for h in career.history if h["season"] >= career.season - 1]
    best = max((h["total"] for h in recent if counts_for_best(events.get(h["event"]))), default=0)
    if best >= g["min_total"]:
        return f"she has scored {best:.2f} internationally"
    place = next((h["place"] for h in recent if h["event"] == "worlds" and h["season"] == career.season - 1), None)
    if place is not None and place <= g["worlds_place"]:
        return f"she placed {place} at last season's Worlds"
    return None


def open_season(career: Career, calendar: dict, events: dict[str, Event]) -> list[str]:
    """Call once she has chosen her category: last season may already have
    earned her Grand Prix invitations or a place at Nationals, in time for the season plan."""
    return _returning_medalist(career, calendar) + _send_invitations(career, calendar, events)


def _send_invitations(career: Career, calendar: dict, events: dict[str, Event]) -> list[str]:
    """Invitations go out once a season, in the first week she meets the
    condition. The invitation week is the last chance."""
    g = calendar["qualification"]["gp_invitations"]
    if career.category != "senior" or career.week > g["week"] or any(e.id in career.plan for _, e in _with_entry(career, calendar, events, "gp")):
        return []
    reason = invitation_reason(career, calendar, events)
    if reason is None:
        return [] if career.week < g["week"] else [f"No Grand Prix invitation: she needs {g['min_total']} points at an international event or a top {g['worlds_place']} at Worlds."]
    offered = [e for w, e in _with_entry(career, calendar, events, "gp") if w > career.week]
    for e in offered:
        career.plan[e.id] = "invited"
    return [f"Grand Prix invitations, because {reason}: {', '.join(e.name for e in offered)}. Answer in the season plan."]


# ---------------------------------------------------------------- Grand Prix standings and Finals


def series_standings(places: dict[int, int], calendar: dict, rng: random.Random) -> list[tuple[int, int, bool]]:
    """Season standings of one Grand Prix series: (points, best place, is she), best first.

    places: series event number -> her placement there. Everyone else is
    simulated lightly: a strength and two events each. Only events she
    finished count for her. Ties go to the better best place.
    """
    q = calendar["qualification"]
    table, n_events, slots = q["series_points"], q["series_events"], q["series_slots"]
    free = [i for i in range(n_events) for _ in range(slots - (i in places))]
    rng.shuffle(free)
    fields: list[list[int]] = [[] for _ in range(n_events)]
    others = -(-len(free) // 2)
    for n, i in enumerate(free):
        skater = n % others
        if skater in fields[i]:  # drawn twice for the same event: she only goes once
            continue
        fields[i].append(skater)
    strength = [rng.gauss(0, 1) for _ in range(others)]
    points, best = [0] * others, [99] * others
    for i, field in enumerate(fields):
        order = sorted(field, key=lambda s: strength[s] + rng.gauss(0, 0.6), reverse=True)
        for k, skater in enumerate(order):
            place = k + 1 + (i in places and k + 1 >= places[i])
            points[skater] += table[place - 1] if place <= len(table) else 0
            best[skater] = min(best[skater], place)
    rows = [(p, b, False) for p, b in zip(points, best)]
    rows.append((sum(table[p - 1] if p <= len(table) else 0 for p in places.values()), min(places.values(), default=99), True))
    return sorted(rows, key=lambda r: (-r[0], r[1], rng.random()))


def _final_places(career: Career, series: str, final_entry: str, calendar: dict, events: dict[str, Event],
                  rng: random.Random) -> list[str]:
    """After the last event of the series: is she in the Final?"""
    legs = _with_entry(career, calendar, events, series)
    finals = _with_entry(career, calendar, events, final_entry)
    if not legs or not finals or career.week != legs[-1][0] + 1:
        return []
    final = finals[0][1]
    results = {h["event"]: h["place"] for h in career.season_results()}
    places = {i: results[e.id] for i, (_, e) in enumerate(legs) if e.id in results}
    if not places:
        return []
    standings = series_standings(places, calendar, rng)
    rank = next(i for i, row in enumerate(standings, 1) if row[2])
    text = f"Grand Prix standings: {rank}. with {standings[rank - 1][0]} points."
    if rank <= calendar["qualification"]["final_size"]:
        career.plan[final.id] = "qualified"
        return [f"{text} She is in the {final.name}!"]
    return [f"{text} The top {calendar['qualification']['final_size']} go to the {final.name}."]


# ---------------------------------------------------------------- for the screens


def olympic_note(career: Career, calendar: dict) -> str:
    """How far away the Olympics are, for the plan screen."""
    left = seasons_until("olympics", calendar, career.season_start_year)
    if left:
        return f"The next Olympics are {'next season' if left == 1 else f'in {left} seasons'}."
    if not any(c["event"] == "olympics" for c in calendar["competitions"]):
        return ""
    quota = calendar["qualification"]["selection_quota"]["olympics"]
    return "Olympic season! " + (f"The top {quota} at Nationals go to the Olympics." if career.category == "senior" else "Only Seniors can go.")


def _money_text(event_id: str) -> str:
    fee, table = entry_fee(event_id), prizes(event_id)
    return (f"Entry {money(fee)}" if fee else "Free entry") + (f", prizes {money(table[0])} to {money(table[-1])}" if table else "")


def planned_fees(career: Career, calendar: dict, events: dict[str, Event]) -> int:
    """Entry fees still to come for everything she has entered or is aiming for."""
    return sum(r["fee"] for r in season_view(career, calendar, events) if r["chosen"] and not r["past"])


def season_view(career: Career, calendar: dict, events: dict[str, Event]) -> list[dict]:
    """One row per event of her category, for the plan and calendar screens."""
    results = {h["event"]: h for h in career.season_results()}
    rows = []
    for week, event in season_events(career.category, calendar, events):
        state, r = career.plan.get(event.id), results.get(event.id)
        rows.append({
            "id": event.id, "week": week, "name": event.name, "level": event.level, "how": how_to_enter(event, calendar),
            "state": state, "state_text": STATE_TEXT.get(state, ""), "entered": state in ENTERED,
            "chosen": state in ENTERED + ("planned",), "can_change": can_change(career, week, event),
            "past": week < career.week, "now": week == career.week,
            "fee": entry_fee(event.id), "money": _money_text(event.id),
            "mentality": mentality_needed(event, career.category, load_rules()), "mentality_short": shortfall(career.skater, event, career.category, load_rules()) > 0,
            "place": r["place"] if r else None, "of": r["of"] if r else None, "total": r["total"] if r else None,
        })
    return rows
