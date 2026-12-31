"""The club: what stays when a skater leaves: money, training upgrades, reputation.

A competition costs an entry fee and pays the top six (data/club.json). Both
are booked when it is over, but she can only start if the club can pay the fee.
Free competitions mean a club without money can always earn some again.

Upgrades make training sessions more effective, area by area. Reputation (not
the skater's own, see reputation.py) follows from her whole season and brings
better recruits, see scouting.py.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .data_loader import load_club_rules
from .models import Event


@dataclass
class Club:
    name: str
    funds: int
    ledger: list[dict] = field(default_factory=list)  # {"season", "week", "text", "amount"}, oldest first
    upgrades: dict[str, int] = field(default_factory=dict)  # training area -> level (1 if missing)
    reputation: int = 0  # 0-100
    alumni: list[dict] = field(default_factory=list)  # former skaters, see scouting.py
    candidates: list[dict] = field(default_factory=list)  # this season's recruits on offer
    scouted: int = 0  # the season they belong to

    def book(self, season: int, week: int, text: str, amount: int) -> None:
        if self.funds + amount < 0:
            raise ValueError(f"The club can't pay {money(-amount)}: it has {money(self.funds)}.")
        self.funds += amount
        self.ledger.append({"season": season, "week": week, "text": text, "amount": amount})


def new_club(name: str) -> Club:
    return Club(name, load_club_rules()["starting_funds"])


def money(amount: int) -> str:
    """1500 -> "$1,500"."""
    return f"{'-' if amount < 0 else ''}{load_club_rules()['currency']}{abs(amount):,}"


def entry_fee(event_id: str) -> int:
    return load_club_rules()["events"].get(event_id, {}).get("fee", 0)


def prizes(event_id: str) -> list[int]:
    """Prize money by place, best first; places beyond the list get nothing."""
    rules = load_club_rules()
    return rules["prizes"].get(rules["events"].get(event_id, {}).get("prize"), [])


def windfall(club: Club, fame: int, season: int, week: int, rng: random.Random) -> list[str]:
    """Now and then money comes in on its own: a donation, or for a known
    skater (fame: her reputation) an advertisement. Returns news lines."""
    rules = load_club_rules()["windfalls"]
    if rng.random() >= rules["chance"]:
        return []
    open_now = [e for e in rules["events"] if fame >= e.get("skater_reputation", 0) and club.reputation >= e.get("club_reputation", 0)]
    event = rng.choices(open_now, [e["weight"] for e in open_now])[0]
    low, high = event["amount"]
    amount = rng.randrange(low, high + 1, 50)
    club.book(season, week, event["label"], amount)
    return [f"{event['text']} (+{money(amount)})"]


def can_pay(club: Club, amount: int) -> bool:
    return club.funds >= amount


def can_enter(club: Club, event_id: str) -> bool:
    return club.funds >= entry_fee(event_id)


def settle(club: Club, event_id: str, event_name: str, place: int, season: int, week: int) -> list[str]:
    """Book the fee and the prize of a competition she has skated. Returns news lines."""
    fee, table = entry_fee(event_id), prizes(event_id)
    prize = table[place - 1] if place <= len(table) else 0
    if fee:
        club.book(season, week, f"Entry fee: {event_name}", -fee)
    if prize:
        club.book(season, week, f"Prize money: {event_name}, place {place}", prize)
    if not fee and not prize:
        return []
    parts = [f"prize money {money(prize)}" if prize else "no prize money", f"entry fee {money(fee)}" if fee else "free entry"]
    return [f"{parts[0].capitalize()}, {parts[1]}. The club has {money(club.funds)}."]


# ---------------------------------------------------------------- training upgrades


def area_of(attribute: str) -> str:
    """The training area a session belongs to, by the attribute it works on."""
    return next(k for k, a in load_club_rules()["upgrades"]["areas"].items() if attribute in a["attributes"])


def training_boost(club: Club, attribute: str) -> float:
    """Multiplier on what a session working on this attribute gives."""
    return load_club_rules()["upgrades"]["multipliers"][club.upgrades.get(area_of(attribute), 1) - 1]


def upgrade_cost(club: Club, area: str) -> int | None:
    """Price of the next level, None at the top."""
    r, level = load_club_rules()["upgrades"], club.upgrades.get(area, 1)
    if level >= len(r["multipliers"]):
        return None
    return int(round(r["costs"][level - 1] * r["areas"][area]["price"] / 50) * 50)


def buy_upgrade(club: Club, area: str, season: int, week: int) -> str:
    r, cost = load_club_rules()["upgrades"], upgrade_cost(club, area)
    if cost is None:
        raise ValueError("This area is already at the top level.")
    level = club.upgrades.get(area, 1) + 1
    label = f"{r['areas'][area]['label']}: {r['levels'][level - 1]}"
    club.book(season, week, label, -cost)
    club.upgrades[area] = level
    return f"{label}. Training gains there are now x{r['multipliers'][level - 1]:.2f}."


def upgrades_view(club: Club) -> list[dict]:
    r, rows = load_club_rules()["upgrades"], []
    for key, a in r["areas"].items():
        level, cost = club.upgrades.get(key, 1), upgrade_cost(club, key)
        rows.append({"id": key, "label": a["label"], "about": a["about"], "level": level, "levels": len(r["levels"]),
                     "level_name": r["levels"][level - 1], "bonus": round((r["multipliers"][level - 1] - 1) * 100),
                     "next_name": r["levels"][level] if cost is not None else "",
                     "next_bonus": round((r["multipliers"][level] - 1) * 100) if cost is not None else 0,
                     "cost": money(cost) if cost is not None else "", "affordable": cost is not None and can_pay(club, cost)})
    return rows


# ---------------------------------------------------------------- club reputation


def season_reputation(reputation: int, results: list[dict], milestones: int, moved_up: bool, events: dict[str, Event]) -> int:
    """The club's reputation after a season: first the old one fades, then the
    whole season adds to it. The best result counts most, further ones less and
    less; steady seasons, new achievements and a step up in category add a little."""
    r = load_club_rules()["reputation"]
    kept = reputation * r["season_keep"]
    worth, good = [], 0
    for h in results:
        if h["event"] not in events:
            continue
        place, upper = h["place"], h["place"] <= h["of"] / 2
        share = r["podium"][place - 1] if place <= len(r["podium"]) else r["top_half"] if upper else 0
        good += upper
        event = events[h["event"]]
        worth.append(r["level_points"][event.tier] * event.prestige * share * r["category_factor"][h.get("category", "senior")])
    weights = r["result_weights"]
    gain = sum(v * w for v, w in zip(sorted(worth, reverse=True), weights))
    if len(worth) >= r["steady_results"] and good / len(worth) >= r["steady_share"]:
        gain += r["steady_bonus"]
    if gain:
        gain += min(r["milestone_most"], milestones * r["milestone_bonus"]) + (r["category_bonus"] if moved_up else 0)
    return max(0, min(100, round(kept + gain * (1 - kept / 100))))


# ---------------------------------------------------------------- for the screens


def season_totals(club: Club) -> list[dict]:
    """Income and expenses per season, newest first."""
    seasons: dict[int, dict] = {}
    for row in club.ledger:
        total = seasons.setdefault(row["season"], {"season": row["season"], "income": 0, "expenses": 0, "rows": []})
        total["income" if row["amount"] > 0 else "expenses"] += abs(row["amount"])
        total["rows"].append(row)
    return [seasons[n] for n in sorted(seasons, reverse=True)]


def club_view(club: Club) -> dict:
    """The club screen, with amounts ready to show."""
    return {"name": club.name, "funds": money(club.funds), "reputation": club.reputation, "upgrades": upgrades_view(club),
            "seasons": [{"season": s["season"], "income": money(s["income"]), "expenses": money(s["expenses"]),
                         "balance": money(s["income"] - s["expenses"]), "gain": s["income"] >= s["expenses"],
                         "rows": [{**r, "amount": ("+" if r["amount"] > 0 else "") + money(r["amount"]), "gain": r["amount"] > 0}
                                  for r in reversed(s["rows"])]} for s in season_totals(club)]}
