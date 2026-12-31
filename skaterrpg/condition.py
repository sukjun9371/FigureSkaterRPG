"""Condition: how the skater feels, decided by her Energy alone (no chance).

Tiers, the Energy each one needs and their consistency modifiers live in
data/rules.json ("conditions"). It is set again whenever a week starts and
after every training session (update_condition).
"""

from __future__ import annotations

from .models import Rules, Skater


def update_condition(skater: Skater, rules: Rules) -> str:
    """Set her condition from her Energy. Returns its name."""
    skater.condition = next(t["name"] for t in rules.conditions if skater.energy >= t["min_energy"])
    return skater.condition


def condition_modifier(name: str, rules: Rules) -> int:
    """Consistency points added (or taken away) by a condition."""
    for tier in rules.conditions:
        if tier["name"] == name:
            return tier["modifier"]
    return 0
