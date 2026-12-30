"""Her career record: medals, best scores, achievements and every season's results.

Worked out from the career's history, so it also covers seasons played before
this screen existed. Achievements are listed in data/milestones.json.
"""

from __future__ import annotations

from .competition_categories import CATEGORIES, CATEGORY_LABELS, season_id
from .data_loader import load_milestones
from .models import Event


def _reached(m: dict, h: dict, events: dict[str, Event]) -> bool:
    event = events.get(h["event"])
    return (("events" not in m or h["event"] in m["events"]) and ("category" not in m or h.get("category") == m["category"])
            and h["place"] <= m.get("place", h["place"]) and h["total"] >= m.get("total", h["total"])
            and ("tier" not in m or (event is not None and event.tier >= m["tier"])))


def career_record(history: list[dict], season: int, start_year: int, events: dict[str, Event]) -> dict:
    """Everything the record screens show. `season` and `start_year` are the current ones."""
    label = lambda n: season_id(start_year - season + n)  # noqa: E731
    name = lambda h: events[h["event"]].name if h["event"] in events else h["event"]  # noqa: E731
    best: dict[str, dict] = {}
    seasons: dict[int, dict] = {}
    for h in history:
        category = h.get("category", "senior")
        personal_best = category not in best or h["total"] > best[category]["total"]
        row = {"event": name(h), "week": h["week"], "place": h["place"], "of": h["of"], "total": round(h["total"], 2),
               "personal_best": personal_best}
        if personal_best:
            best[category] = {"category": CATEGORY_LABELS[category], "total": row["total"], "event": name(h), "season": label(h["season"])}
        block = seasons.setdefault(h["season"], {"season": h["season"], "label": label(h["season"]),
                                                 "category": CATEGORY_LABELS[category], "results": []})
        block["results"].append(row)
    achievements = []
    for m in load_milestones():
        first = next(((i, h) for i, h in enumerate(history) if _reached(m, h, events)), None)
        if first:
            i, h = first
            achievements.append((i, {"label": m["label"], "event": name(h), "season": label(h["season"]), "place": h["place"]}))
    achievements = sorted(reversed(achievements), key=lambda a: -a[0])  # newest first
    return {
        "competitions": len(history),
        "medals": [sum(h["place"] == p for h in history) for p in (1, 2, 3)],
        "best": [best[c] for c in reversed(CATEGORIES) if c in best],
        "achievements": [a for _, a in achievements],
        "seasons": [seasons[n] for n in sorted(seasons, reverse=True)],
    }
