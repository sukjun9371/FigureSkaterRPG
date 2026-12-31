"""Her career record: medals, best scores, achievements and every season's results.

Worked out from the career's history, so it also covers seasons played before
this screen existed. Achievements are listed in data/milestones.json.

Personal and season bests only count international events, as the ISU does: a
domestic score (club, regional, national) is a result, never a best.
"""

from __future__ import annotations

from collections.abc import Callable

from .competition_categories import CATEGORIES, CATEGORY_LABELS
from .data_loader import load_milestones
from .models import Event


def season_label(age: int, season: int, levels: dict[int, str], number: int) -> str:
    """How seasons are named on screen: her age and how many seasons she has been
    at that level, "Age 18 · Senior season 3". Never a calendar year. `age` and
    `season` are the current ones; levels is the category of each season."""
    then = f"Age {age - (season - number)}"
    level = levels.get(number)
    if level is None:
        return then
    return f"{then} · {CATEGORY_LABELS[level]} season {sum(n <= number and x == level for n, x in levels.items())}"


INTERNATIONAL_TIER = 3  # models.Event.tier


def counts_for_best(event: Event | None) -> bool:
    return event is not None and event.tier >= INTERNATIONAL_TIER


def _reached(m: dict, h: dict, events: dict[str, Event]) -> bool:
    event = events.get(h["event"])
    return (("events" not in m or h["event"] in m["events"]) and ("category" not in m or h.get("category") == m["category"])
            and h["place"] <= m.get("place", h["place"]) and h["total"] >= m.get("total", h["total"])
            and ("tier" not in m or (event is not None and event.tier >= m["tier"])))


def _marks(h: dict) -> dict:
    """TES and PCS of one result, all segments together. None: from before they were kept."""
    marks = list(h.get("marks", {}).values())
    return {k: round(sum(m[k] for m in marks), 2) if marks else None for k in ("tes", "pcs")}


def _add_averages(seasons: dict[int, dict]) -> None:
    """Average TES and PCS of each season, to see her grow, and the change since the
    season before (None if that was at another level, where programs differ)."""
    before = None
    for n in sorted(seasons):
        s = seasons[n]
        for k in ("tes", "pcs"):
            scores = [r[k] for r in s["results"] if r[k] is not None]
            s[k] = round(sum(scores) / len(scores), 2) if scores else None
            same = before and before["category"] == s["category"] and before[k] is not None and scores
            s[f"{k}_change"] = round(s[k] - before[k], 2) if same else None
        before = s


def career_record(history: list[dict], label: Callable[[int], str], events: dict[str, Event]) -> dict:
    """Everything the record screens show. label: names a season by its number."""
    name = lambda h: h.get("name") or (events[h["event"]].name if h["event"] in events else h["event"])  # noqa: E731
    best: dict[str, dict] = {}
    seasons: dict[int, dict] = {}
    for h in history:
        category = h.get("category", "senior")
        counts = counts_for_best(events.get(h["event"]))
        personal_best = counts and (category not in best or h["total"] > best[category]["total"])
        row = {"event": name(h), "week": h["week"], "place": h["place"], "of": h["of"], "total": round(h["total"], 2),
               "personal_best": personal_best, **_marks(h)}
        if personal_best:
            best[category] = {"category": CATEGORY_LABELS[category], "total": row["total"], "event": name(h), "season": label(h["season"])}
        block = seasons.setdefault(h["season"], {"season": h["season"], "label": label(h["season"]),
                                                 "category": CATEGORY_LABELS[category], "season_best": None, "results": []})  # the averages: _add_averages
        if counts:
            block["season_best"] = max(row["total"], block["season_best"] or 0)
        block["results"].append(row)
    _add_averages(seasons)
    achievements = []
    for m in load_milestones():
        first = next(((i, h) for i, h in enumerate(history) if _reached(m, h, events)), None)
        if first:
            i, h = first
            achievements.append((i, {"label": m["label"], "event": name(h), "season": label(h["season"]), "season_number": h["season"], "place": h["place"]}))
    achievements = sorted(reversed(achievements), key=lambda a: -a[0])  # newest first
    return {
        "competitions": len(history),
        "medals": [sum(h["place"] == p for h in history) for p in (1, 2, 3)],
        "best": [best[c] for c in reversed(CATEGORIES) if c in best],
        "achievements": [a for _, a in achievements],
        "seasons": [seasons[n] for n in sorted(seasons, reverse=True)],
    }
