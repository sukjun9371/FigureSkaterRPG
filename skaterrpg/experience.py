"""What a skater learns from a competition (athlete spec D58).

Mentality: competing makes her stronger, about as much as a session of mental
training; a podium or a score well above her usual one as much as a whole week of
it or more. A score well below it, without a podium, shakes her. Bigger events count more.
Elements: at some competitions, by luck, it clicks: everything she lands cleanly
gets more secure, like part of a training session, never past her limits.
Numbers in rules.json "experience".
"""

from __future__ import annotations

import random

from . import spins
from .capability import (can_train, can_train_combo, combo_ceiling, combo_training, fill_combos, fill_ladders, spin_ceiling, training)
from .models import ElementDef, Event, ExecutedElement, Outcome, Rules, SegmentResult, Skater
from .training import _scaled, combo_gain, element_gain


def usual_score(history: list[dict], category: str, rules: Rules) -> float | None:
    """Her average total at her last few competitions at this level. None before her first."""
    totals = [h["total"] for h in history if h.get("category") == category][-rules.experience["recent"]:]
    return sum(totals) / len(totals) if totals else None


def mentality_points(total: float, usual: float | None, place: int, event: Event, rules: Rules) -> float:
    """Average points of mentality this result is worth, before her limit; below 0 for a failure."""
    x = rules.experience
    change = round(total / usual - 1, 4) if usual else 0
    if place <= 3 or change >= x["better"]:
        points = x["success"] + (x["both"] if place <= 3 and change >= x["better"] else 0)
    elif change <= -x["much_worse"]:
        points = -x["bad_failure"]
    elif change <= -x["worse"]:
        points = -x["failure"]
    else:
        points = x["usual"]
    return points * event.mentality / x["full_event"]


def learn_mentality(skater: Skater, points: float, rules: Rules, rng: random.Random) -> list[str]:
    """Change her mentality. Returns news lines."""
    now = skater.stats.get("mentality", rules.mentality["neutral"])
    if points > 0:
        # Slows down near her limit as a training session does (training.attribute_gain).
        room = skater.potential_of("mentality") - now
        gain = min(room, _scaled(points, min(1.0, room / rules.training["session_room"]), rng)) if room > 0 else 0
        skater.stats["mentality"] = now + gain
        return [f"Competing made her mentally stronger: mentality +{gain}, now {now + gain}."] if gain else []
    loss = min(_scaled(-points, 1, rng), max(0, now - rules.experience["lowest"]))
    if loss <= 0:
        return []
    skater.stats["mentality"] = now - loss
    return [f"Well below her usual score, and it shook her: mentality -{loss}, now {now - loss}."]


def landed(element: ExecutedElement) -> list[tuple[str, bool]]:
    """What she did cleanly in one element: (code, whether it was the second or third jump of a combination)."""
    if element.execution:
        return [(x["attempted"], i > 0) for i, x in enumerate(element.execution)
                if not (x["popped"] or x["fell"] or x["rotation_call"])]
    return [(element.executed, False)] if element.outcome is Outcome.CLEAN else []


def learn_elements(skater: Skater, results: dict[str, SegmentResult], catalog: dict[str, ElementDef], rules: Rules, rng: random.Random) -> list[str]:
    """Only now and then (breakthrough). Each thing she landed counts once per competition. Returns news lines."""
    if rng.random() >= rules.experience["breakthrough"]:
        return []
    share, gains = rules.experience["session_share"], []
    done = list(dict.fromkeys(x for r in results.values() for e in r.elements for x in landed(e)))
    for code, after_jump in done:
        element = catalog.get(code)
        if element is None:
            continue
        if after_jump:
            if not can_train_combo(skater, element, rules)[0]:
                continue
            before = combo_training(skater, element)
            after = min(combo_ceiling(skater, element, rules), before + _scaled(combo_gain(skater, element, rules, rng), share, rng))
            skater.combo[code] = after
            fill_combos(skater, catalog)
        elif not can_train(skater, element, catalog, rules)[0]:
            continue
        elif element.is_leveled_spin:
            before = spins.mastery(skater, element.family)
            after = min(spin_ceiling(skater, element, rules), before + _scaled(element_gain(skater, element, rules, rng), share, rng))
            spins.set_mastery(skater, element.family, after, catalog)
        else:
            before = training(skater, element)
            after = before + _scaled(element_gain(skater, element, rules, rng), share, rng)
            skater.consistency[code] = after
            fill_ladders(skater, catalog)
        if after > before:
            name = f"+{code}" if after_jump else element.family if element.is_leveled_spin else code
            gains.append(f"{name} +{after - before}%")
    return [f"It clicked in competition! More secure now: {', '.join(gains)}."] if gains else []
