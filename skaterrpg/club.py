"""The club: what stays when a skater leaves. For now its name and its money.

A competition costs an entry fee and pays the top six (data/club.json). Both
are booked when it is over, but she can only start if the club can pay the fee.
Free competitions mean a club without money can always earn some again.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .data_loader import load_club_rules


@dataclass
class Club:
    name: str
    funds: int
    ledger: list[dict] = field(default_factory=list)  # {"season", "week", "text", "amount"}, oldest first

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
    return {"name": club.name, "funds": money(club.funds),
            "seasons": [{"season": s["season"], "income": money(s["income"]), "expenses": money(s["expenses"]),
                         "balance": money(s["income"] - s["expenses"]), "gain": s["income"] >= s["expenses"],
                         "rows": [{**r, "amount": ("+" if r["amount"] > 0 else "") + money(r["amount"]), "gain": r["amount"] > 0}
                                  for r in reversed(s["rows"])]} for s in season_totals(club)]}
