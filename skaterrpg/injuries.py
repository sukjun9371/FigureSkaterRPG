"""Injuries: the price of training a tired skater.

Any training session can injure her, but it is rare while she is rested. Under
a safe level of Energy it becomes much more likely, the lower the Energy and
the harder the session. An injured skater can't train her elements or compete
until it has healed, only rest and do light sessions off the ice. A severe
injury also costs her some of her jumps and spins, and now and then one
ends her career.

Skater.injury is {} or {"name", "severity", "weeks"}: the weeks she is still
out, this one included. Numbers are in data/injuries.json.
"""

from __future__ import annotations

import random

from . import spins
from .data_loader import load_injury_rules
from .models import ElementDef, Rules, Skater

REST = "rest"


def attribute_kind(name: str, rules: Rules) -> str:
    """The kind of session (for session_chance) that trains this attribute."""
    if name in load_injury_rules()["safe_attributes"]:
        return REST
    return rules.training["attributes"][name].get("energy", "attribute")


def session_chance(energy: int, kind: str) -> float:
    """How likely a session of this kind injures her if it leaves her at this Energy."""
    r = load_injury_rules()
    return (r["always"] + max(0, r["safe_energy"] - energy) * r["per_point"]) * r["session_risk"].get(kind, 0)


def blocked(skater: Skater, attribute: str = "") -> str:
    """Why she can't do this session now, or "". `attribute`: the one the session is aimed at."""
    if not skater.injury or attribute in load_injury_rules()["light_sessions"]:
        return ""
    return f"She is injured ({skater.injury['name']}): only rest and light sessions until she has recovered"


def weeks_left(weeks: int) -> str:
    """How long `weeks` (this one included) is, in words."""
    more = weeks - 1
    return "out for the rest of this week" if not more else f"out this week and {more} more week{'s' if more > 1 else ''}"


def maybe_injure(skater: Skater, kind: str, catalog: dict[str, ElementDef], rng: random.Random) -> str:
    """After a training session: the news if she got hurt, else ""."""
    chance = session_chance(skater.energy, kind)
    if skater.injury or not chance or rng.random() >= chance:
        return ""
    severities = load_injury_rules()["severities"]
    how = rng.choices(severities, [s["weight"] for s in severities])[0]
    weeks = rng.randint(*how["weeks"])
    skater.injury = {"name": rng.choice(how["injuries"]), "severity": how["name"], "weeks": weeks + 1}
    cause = "She trained too hard while tired" if skater.energy < load_injury_rules()["safe_energy"] else "A bad fall in practice"
    if how.get("ends_career"):
        return f"INJURY! {cause}: {skater.injury['name']}. She can never compete again and has to retire."
    news = f"INJURY! {cause}: {skater.injury['name']} ({how['name']}), {weeks_left(weeks + 1)}."
    if how["setback"]:
        _setback(skater, weeks, catalog)
        news += " It costs her some of her jumps and spins."
    return news


def _setback(skater: Skater, weeks: int, catalog: dict[str, ElementDef]) -> None:
    """Harder jumps lose more, so a jump never ends up behind the one above it on
    its ladder, and nothing she had started is lost altogether."""
    loss = load_injury_rules()["setback_per_week"]

    def lower(value: int, per_week: float) -> int:
        return max(min(1, value), value - round(per_week * weeks))

    for table in (skater.consistency, skater.combo):
        for code, value in table.items():
            if code in catalog and catalog[code].is_jump:
                table[code] = lower(value, loss["jumps"][str(catalog[code].rank)])
    for family, value in list(skater.spins.items()):
        spins.set_mastery(skater, family, lower(value, loss["spins"]), catalog)


def heal(skater: Skater, weeks: int = 1) -> list[str]:
    """`weeks` go by. Returns the news when she has recovered."""
    if not skater.injury:
        return []
    skater.injury["weeks"] -= weeks
    if skater.injury["weeks"] > 0:
        return []
    name, skater.injury = skater.injury["name"], {}
    return [f"She has recovered from her injury ({name}) and can train and compete again."]


def ends_career(skater: Skater) -> bool:
    return any(s.get("ends_career") and s["name"] == skater.injury.get("severity") for s in load_injury_rules()["severities"])


def injury_view(skater: Skater) -> dict | None:
    return {**skater.injury, "text": weeks_left(skater.injury["weeks"])} if skater.injury else None


def risk_warning(skater: Skater, rules: Rules) -> str:
    """For the week screen, before she trains: what one jump session now would risk."""
    after = max(0, skater.energy - rules.training["energy"]["jump"])
    if skater.injury or after >= load_injury_rules()["safe_energy"]:
        return ""
    chance = session_chance(after, "jump")
    return f"She is tired, so training is risky: about {max(1, round(chance * 100))}% for a jump session now, more the lower her energy gets. Some injuries end a career."
