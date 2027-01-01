"""The six-button pad of the web version: which buttons to press, and which change.

Three buttons per thumb: L1 L2 L3 (blue) and R1 R2 R3 (red), top to bottom.

    jumps           a fixed hand pattern per jump (rules.json "jump_patterns"),
                    e.g. 3T = L R R L L B; B = both thumbs at once. Which of the
                    thumb's three buttons depends on the program
    spins           one thumb
    step sequences  zigzag over both thumbs, the hard ones with some B

Surprises: while she skates, a button a little ahead can change (never the
hand, so the jump's pattern holds). A nervous skater has more of them.

Hidden buttons: now and then a run of buttons is marked and goes dark after the
first press (memorize), or one button never shows at all, only its thumb (guess).
A guess only comes when her mentality is far too low for the event (pressure.overwhelmed).
"""

from __future__ import annotations

import random

from .minigame import ElementTask, buttons_rng, surprise_probability
from .models import ElementType, Rules

SIDES = {"L": ("L1", "L2", "L3"), "R": ("R1", "R2", "R3")}


def _button(side: str, avoid: set[str], old: str | None, rng: random.Random) -> str:
    """A button of this thumb, not `old`, and if possible none of `avoid`."""
    free = [b for b in SIDES[side] if b != old]
    return rng.choice([b for b in free if b not in avoid] or free)


def hands_for(task: ElementTask, rules: Rules, rng: random.Random) -> str:
    """The hand pattern of an element, one letter per step."""
    if task.hands:
        return task.hands
    if task.kind is ElementType.SPIN:
        return rng.choice("LR") * task.n_keys
    hands = [rng.choice("LR") for _ in range(task.n_keys)]
    for i in rng.sample(range(1, task.n_keys), rules.step_chords.get(str(task.n_keys), 0)):
        hands[i] = "B"
    return "".join(hands)


def make_steps(task: ElementTask, rules: Rules, rng: random.Random) -> list[list[str]]:
    """The buttons of every step. No button twice in a row. The same every
    time she skates this element in this program (task.buttons)."""
    rng = buttons_rng(task, rng)
    steps: list[list[str]] = []
    for hand in hands_for(task, rules, rng):
        before = set(steps[-1]) if steps else set()
        steps.append([_button(side, before, None, rng) for side in ("LR" if hand == "B" else hand)])
    return steps


def surprises(steps: list[list[str]], task: ElementTask, rules: Rules, rng: random.Random) -> list[dict]:
    """Changes while she skates: once `after` steps are done, step `step` (the one
    after next, so it can be seen coming) becomes `btns`. At most two."""
    n, chance = len(steps), surprise_probability(task, rules.surprise_chance)
    if n < 3 or rng.random() >= chance:
        return []
    count = 2 if n >= 5 and rng.random() < chance * rules.nerves["second"] else 1
    steps, found = [list(s) for s in steps], []
    for k in sorted(rng.sample(range(2, n), count)):
        around = set(steps[k - 1]) | (set(steps[k + 1]) if k + 1 < n else set())
        i = rng.randrange(len(steps[k]))
        steps[k][i] = _button(steps[k][i][0], around, steps[k][i], rng)
        found.append({"after": k - 1, "step": k, "btns": list(steps[k])})
    return found


def hide(steps: list[list[str]], task: ElementTask, rules: Rules, rng: random.Random, guess: bool = False) -> dict | None:
    """Buttons she has to remember or guess: {"kind": "memorize" or "guess", "steps":
    their positions}, or None. `guess`: whether guesses may come. Never the first one, so there is time to look."""
    h, n = rules.hidden, len(steps)
    if n < h["min_steps"] or rng.random() >= surprise_probability(task, h["chance"]):
        return None
    single = [i for i in range(1, n) if len(steps[i]) == 1]
    if guess and single and rng.random() < h["guess_share"]:
        return {"kind": "guess", "steps": [rng.choice(single)]}
    count = min(rng.choice(h["lengths"]), n - 1)
    start = rng.randint(1, n - count)
    return {"kind": "memorize", "steps": list(range(start, start + count))}
