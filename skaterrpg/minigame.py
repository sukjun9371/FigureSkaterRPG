"""The key-sequence mini-game played for each element.

The game shows a random sequence such as  J K D F  and the player types it and
presses Enter before the timer runs out. Fewer mistakes and a faster answer
mean a better outcome:

    0 errors           -> clean (faster = higher GOE)
    1 error            -> shaky
    2 errors           -> under-rotated (jumps) / lost a level (spins, steps)
    3+ errors or late  -> fall

Each element uses a key layout (its "layout" column in elements.csv, keys
in rules.json): spins and steps use comfortable rows, jumps take turns between
the far left and far right of the keyboard, with wider reaches for harder
jumps. In a jump combination every jump is its own attempt.

The functions here are pure so they can be tested; KeyPressExecutor is the
small piece that actually talks to the keyboard.
"""

from __future__ import annotations

import random
import re
import shutil
import sys
import time
from dataclasses import dataclass
from typing import Callable

from .capability import skill
from .models import ElementType, Outcome, Rules


@dataclass(frozen=True)
class ElementTask:
    """Everything an executor needs to attempt one element."""

    number: int
    label: str  # "3Lz+3T"
    kind: ElementType
    layout: str  # key layout name, e.g. "jump_hard"
    n_keys: int
    time_limit: float  # seconds
    consistency: float  # 0-100, effective chance to do it cleanly
    part: str = ""  # for combinations, e.g. "jump 1 of 2: 3Lz"
    code: str = ""  # this element or jump on its own, e.g. "3Lz"
    hands: str = ""  # hand pattern of a jump, e.g. "LRRLLB", see pad.py
    nerves: float = 1.0  # how much more often keys change on her, see nerves_factor
    buttons: str = ""  # what fixes its buttons, see engine.buttons_key ("": new ones every time)


@dataclass(frozen=True)
class Attempt:
    outcome: Outcome
    speed_ratio: float  # time used / time allowed (0-1, lower is faster)
    note: str = ""
    execution: dict | None = None  # populated for jump attempts by the performance engine


# ---------------------------------------------------------------- pure helpers


def buttons_rng(task: ElementTask, rng: random.Random) -> random.Random:
    """What draws the buttons of an element: always the same draw for the same program."""
    return random.Random(task.buttons) if task.buttons else rng


def make_sequence(n_keys: int, groups: list[list[str]], rng: random.Random, hands: str = "") -> list[str]:
    """Random keys, never the same key twice in a row (easier to read).

    With several key groups the sequence takes turns between them, starting
    from a random group: two groups on opposite sides of the keyboard make
    the hands jump back and forth (Q . W ; ...). A jump's hand pattern (`hands`)
    says which side each key is on instead; a terminal can't see two keys at
    once, so B (both hands) is one key on the other side than the last.
    """
    start = rng.randrange(len(groups))
    sides = [(start + i) % len(groups) for i in range(n_keys)]
    if hands and len(groups) == 2:
        for i, hand in enumerate(hands[:n_keys]):
            sides[i] = "LR".index(hand) if hand in "LR" else 1 - sides[i - 1]
    seq: list[str] = []
    for side in sides:
        group = groups[side]
        choices = [k for k in group if not seq or k != seq[-1]]
        seq.append(rng.choice(choices))
    return seq


def jump_pace(base_value: float, after_jump: bool, rules: Rules) -> float:
    """Share of the normal time per key: the more a jump is worth, the less time."""
    p = rules.jump_pace
    return (1 - p["per_point"] * base_value) * (p["after_jump"] if after_jump else 1)


def nerves_factor(composure: float, rules: Rules) -> float:
    """How much more (or less) often keys change on her than on an average skater."""
    n = rules.nerves
    return max(n["least"], 1 + (n["neutral"] - composure) * n["per_point"])


def surprise_probability(task: ElementTask, chances: dict[str, float]) -> float:
    return min(1.0, chances.get(task.layout, 0.0) * task.nerves)


def time_limit(n_keys: int, consistency: float, composure: float, rules: Rules, pace: float = 1.0) -> float:
    """Seconds allowed. A skater who knows the element well, and stays calm,
    gets more time (the element "feels slower" to them)."""
    skill = 0.6 + 0.6 * (consistency / 100) + 0.2 * (composure / 100)  # 0.6 .. 1.4
    return round(rules.reaction_seconds + n_keys * rules.seconds_per_key * skill * pace, 1)


def normalise(text: str) -> str:
    return "".join(text.split()).upper()


def count_errors(target: list[str], typed: str) -> int:
    """Edit distance between the target keys and what was typed.

    A missed, extra or wrong key each count as one error, so one slip early on
    does not make every later key wrong.
    """
    a, b = "".join(target).upper(), normalise(typed)
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ca != cb)))
        previous = current
    return previous[-1]


def outcome_for_errors(errors: int) -> Outcome:
    return {0: Outcome.CLEAN, 1: Outcome.SHAKY, 2: Outcome.UNDER_ROTATED}.get(errors, Outcome.FALL)


def errors_note(errors: int) -> str:
    return f"{errors} error{'s' if errors != 1 else ''}"


def judge(errors: int, elapsed: float, limit: float) -> Attempt:
    """Turn errors and time into an outcome."""
    if elapsed > limit:
        return Attempt(Outcome.FALL, 1.0, "too late")
    return Attempt(outcome_for_errors(errors), elapsed / limit, errors_note(errors))


def outcome_label(outcome: Outcome, kind: ElementType) -> str:
    """What the screen calls an outcome. Spins and steps can't be
    under-rotated: for them that outcome means the element lost a level."""
    if outcome is Outcome.UNDER_ROTATED and kind is not ElementType.JUMP:
        return "LOST LEVEL"
    return outcome.value.upper()


# One step worse, and what the commentator says when the landing roll fails.
SLIP = {Outcome.CLEAN: Outcome.SHAKY, Outcome.SHAKY: Outcome.UNDER_ROTATED, Outcome.UNDER_ROTATED: Outcome.FALL}
SLIP_NOTES = {
    ElementType.JUMP: {
        Outcome.SHAKY: "she steps out of the landing",
        Outcome.UNDER_ROTATED: "the jump is short of rotation",
        Outcome.FALL: "she can't hold the landing and falls",
    },
    ElementType.SPIN: {
        Outcome.SHAKY: "the spin travels",
        Outcome.UNDER_ROTATED: "she loses a position and a level",
        Outcome.FALL: "she stumbles out of the spin",
    },
    ElementType.STEP: {
        Outcome.SHAKY: "a wobble on a turn",
        Outcome.UNDER_ROTATED: "she misses a turn and loses a level",
        Outcome.FALL: "she catches an edge and falls",
    },
}
SLIP_NOTES[ElementType.CHOREO] = SLIP_NOTES[ElementType.STEP]


def hold_chance(consistency: float, luck_scale: float, learned_at: float = 0, floor: float = 0.05) -> float:
    """Chance (0-1) that a perfectly typed element is also landed.

    From `learned_at` up:  1 - (100 - consistency)% x luck_scale
                           (80% -> 93%, 99% -> 99.65% with luck_scale 0.35)
    Below `learned_at`:    falls in a straight line to `floor` at 0%, so an
                           element she has barely trained almost never holds
                           (10% -> about 20%, 0% -> 5%).
    """
    if luck_scale <= 0:
        return 1.0
    if consistency >= learned_at:
        return 1 - (100 - consistency) / 100 * luck_scale
    at_learned = 1 - (100 - learned_at) / 100 * luck_scale
    return floor + (at_learned - floor) * max(0.0, consistency) / learned_at


def landing_check(
    outcome: Outcome,
    consistency: float,
    kind: ElementType,
    luck_scale: float,
    rng: random.Random,
    learned_at: float = 0,
    floor: float = 0.05,
) -> tuple[Outcome, str]:
    """The skater's own luck after the player has typed the element.

    Even perfect typing is not a guaranteed landing (see hold_chance).
    Consistency already holds her training, strengths/weaknesses and
    condition, so a well-trained element on a good week rarely slips.
    A slip costs one step; below `learned_at` (an element beyond what she
    has learned) it costs two. A fall cannot get worse.
    Returns (outcome, note); note is "" when nothing slipped.
    """
    if outcome not in SLIP:
        return outcome, ""
    if rng.random() < hold_chance(consistency, luck_scale, learned_at, floor):
        return outcome, ""
    worse = SLIP[outcome]
    if consistency < learned_at:
        worse = SLIP.get(worse, worse)
    return worse, SLIP_NOTES[kind][worse]


def surprise_key(seq: list[str], pos: int, groups: list[list[str]], rng: random.Random) -> str:
    """A different key for position `pos`, from the same key group (so a
    left-hand key stays left-hand) and not equal to its neighbours."""
    group = next((g for g in groups if seq[pos] in g), groups[0])
    neighbours = {seq[pos]} | ({seq[pos - 1]} if pos > 0 else set()) | ({seq[pos + 1]} if pos + 1 < len(seq) else set())
    choices = [k for k in group if k not in neighbours] or [k for k in group if k != seq[pos]]
    return rng.choice(choices) if choices else seq[pos]


# Plan B choices (live screen keys: Space = the first option, D, S or N)
GO, DOUBLE, SKIP = "go", "double", "skip"          # after a shaky/under-rotated jump in a combination
ADD, ADD_DOUBLE, NO = "add", "add double", "no"    # make-up offer after a clean solo jump
CHOICE_KEYS = {DOUBLE: "d", ADD_DOUBLE: "d", SKIP: "s", NO: "n"}


def default_choice(options: list[str]) -> str:
    """No answer: go for the planned jump; never tag on by surprise."""
    return GO if GO in options else NO


class FixedPlan:
    """A combination whose jumps are known up front and never change.

    The engine passes a richer plan (engine.ComboPlan) that rebuilds each next
    jump from how the previous one landed; executors only call next_task().
    """

    def __init__(self, tasks: list[ElementTask]):
        self.planned = list(tasks)

    def next_task(self, j: int, previous: Outcome | None, speed_ratio: float = 0) -> ElementTask:
        return self.planned[j]

    def options_after(self, j: int, outcome: Outcome) -> list[str]:
        return []


# ---------------------------------------------------------------- executors
#
# An "executor" decides how an element went. The engine does not care which
# one it gets, so practice mode, auto-play and (later) a Pygame screen can all
# plug in here.


class KeyPressExecutor:
    """Play the element yourself in the terminal."""

    def __init__(
        self,
        keys: dict[str, list[list[str]]],
        rng: random.Random,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
        clock: Callable[[], float] = time.monotonic,
        luck_scale: float = 0.0,
        learned_at: float = 0,
        floor: float = 0.05,
    ):
        self.learned_at, self.floor = learned_at, floor
        self.keys = keys
        self.rng = rng
        self.input = input_fn
        self.output = output_fn
        self.clock = clock
        self.luck_scale = luck_scale

    def attempt(self, task: ElementTask) -> Attempt:
        seq = make_sequence(task.n_keys, self.keys[task.layout], buttons_rng(task, self.rng), task.hands)
        part = f"  -  {task.part}" if task.part else ""
        self.output(
            f"\n[{task.number}] {task.kind.value.upper()}  {task.label}{part}"
            f"   ({task.n_keys} keys, {task.time_limit:.1f}s, {task.consistency:.0f}% consistency)"
        )
        self.input("    Press Enter when ready...")
        self.output("    " + "  ".join(seq))
        start = self.clock()
        typed = self.input("    > ")
        elapsed = self.clock() - start
        result = judge(count_errors(seq, typed), elapsed, task.time_limit)
        self.output(f"    {outcome_label(result.outcome, task.kind)}  ({elapsed:.1f}s, {result.note})")
        outcome, slip = landing_check(
            result.outcome, task.consistency, task.kind, self.luck_scale, self.rng, self.learned_at, self.floor
        )
        if slip:
            self.output(f"    ...but {slip}!  -> {outcome_label(outcome, task.kind)}")
            result = Attempt(outcome, result.speed_ratio, f"{result.note}; {slip}")
        return result

    def decide(self, options: list[str], plan, j: int, outcome: Outcome) -> str:
        """Plan B, asked as a prompt (no timer in this mode)."""
        keys = ["Enter"] + [CHOICE_KEYS[o] for o in options[1:]]
        self.output("    Plan B: " + "   ".join(f"[{k}] {plan.option_text(j, o)}" for k, o in zip(keys, options)))
        answer = self.input("    > ").strip().lower()
        for option in options[1:]:
            if answer == CHOICE_KEYS[option]:
                return option
        return options[0]  # Enter (or anything else) picks the first option


GREEN, RED, YELLOW, MAGENTA = "\x1b[32m", "\x1b[31m", "\x1b[33m", "\x1b[35m"
BOLD, RESET = "\x1b[1m", "\x1b[0m"
CLEAR_LINE = "\r\x1b[K"  # back to the start of the line and wipe it
_ANSI = re.compile(r"(\x1b\[[0-9;]*m)")


def visible_len(text: str) -> int:
    """Length on screen (colour codes take no space)."""
    return len(_ANSI.sub("", text))


def fit_line(line: str, columns: int) -> str:
    """Make a redrawn line fit the terminal width.

    A line wider than the window wraps onto a second row, and redrawing with
    '\r' then only goes back to the start of that second row, so the screen
    fills up with repeated rows. So: first tighten the spacing, then cut the
    line short with '...' (colour codes kept intact).
    """
    limit = max(10, columns - 1)
    if visible_len(line) <= limit:
        return line
    line = re.sub(r" {2,}", " ", line)
    if visible_len(line) <= limit:
        return line
    out, shown = [], 0
    for piece in _ANSI.split(line):
        if _ANSI.fullmatch(piece or ""):
            out.append(piece)
            continue
        room = limit - 1 - shown
        if room <= 0:
            break
        out.append(piece[:room])
        shown += len(piece[:room])
    return "".join(out) + RESET + "…"


def render_keys(seq: list[str], typed: list[str], changed: int | None = None, active: bool = True) -> str:
    """Keys of one element or jump: typed keys green (right) or red (wrong),
    the next key bold in [brackets] when active, a surprise key magenta with "!"."""
    shown = []
    for i, key in enumerate(seq):
        if i < len(typed):
            shown.append((GREEN if typed[i] == key else RED) + key + RESET)
        elif i == changed:
            shown.append(MAGENTA + BOLD + ("[" + key + "!]" if active and i == len(typed) else key + "!") + RESET)
        elif active and i == len(typed):
            shown.append(BOLD + "[" + key + "]" + RESET)
        else:
            shown.append(key)
    return "  ".join(shown)


def render_timer_line(
    seq: list[str],
    typed: list[str],
    remaining: float,
    limit: float,
    width: int = 24,
    changed: int | None = None,
    before: str = "",
    after: str = "",
    tag_change: bool = True,
) -> str:
    """One line of the live mini-game, e.g.

        ██████████████░░░░░░░░░░  3.1s     Q  .  W  ;  Z

    The bar shrinks as time runs out (green, then yellow, then red). Keys
    already typed turn green if right and red if wrong; the next key is bold.
    A surprise key (position `changed`) shows in magenta with a "!" until typed.
    `before` and `after` hold the other jumps of a combination, so the whole
    combination sits on one line:

        ████████░░░░  6.0s     3Lz: 1  .  Q  /  Z + 3T: [P]  Z  P  W
    """
    fraction = max(0.0, min(1.0, remaining / limit)) if limit > 0 else 0.0
    filled = round(width * fraction)
    colour = GREEN if fraction > 0.5 else YELLOW if fraction > 0.25 else RED
    bar = colour + "█" * filled + RESET + "░" * (width - filled)
    line = f"    {bar} {max(0.0, remaining):4.1f}s     {before}{render_keys(seq, typed, changed)}{after}"
    if tag_change and changed is not None and changed >= len(typed):
        line += f"   {MAGENTA}{BOLD}<- change!{RESET}"
    return line


class LiveKeyExecutor:
    """Play the element yourself, one key at a time, with a live timer bar.

    No Enter needed: the element ends when you have typed as many keys as
    shown, or when time runs out (a fall). Backspace fixes a key but costs time.

    A jump combination is played as one element: one "ready", one timer bar
    holding the time of all its jumps, and all jumps on the same line. Time
    saved on the first jump carries over to the next. A fall ends it there.

    Surprise: with a chance per layout (rules.json "surprise_chance"), one key
    a little ahead of you changes while you type. Then the landing roll
    (landing_check) decides if the skater holds what you typed.
    """

    SEP = " + "

    def __init__(
        self,
        keys: dict[str, list[list[str]]],
        rng: random.Random,
        reader_factory: Callable | None = None,
        write: Callable[[str], None] | None = None,
        clock: Callable[[], float] = time.monotonic,
        tick: float = 0.05,
        luck_scale: float = 0.0,
        surprise_chance: dict[str, float] | None = None,
        learned_at: float = 0,
        floor: float = 0.05,
        decide_seconds: float = 1.0,
        columns: int | None = None,
    ):
        self.learned_at, self.floor = learned_at, floor
        self.decide_seconds = decide_seconds
        self.columns = columns  # None = ask the terminal each time (the window can be resized)
        if reader_factory is None:
            from .terminal import KeyReader, enable_ansi

            enable_ansi()
            reader_factory = KeyReader
        self.keys = keys
        self.rng = rng
        self.reader_factory = reader_factory
        self.write = write or self._stdout_write
        self.clock = clock
        self.tick = tick
        self.luck_scale = luck_scale
        self.surprise_chance = surprise_chance or {}

    def _draw(self, line: str) -> None:
        """Redraw the live line in place, never wider than the window."""
        columns = self.columns or shutil.get_terminal_size((80, 24)).columns
        self.write(CLEAR_LINE + fit_line(line, columns))

    @staticmethod
    def _stdout_write(text: str) -> None:
        sys.stdout.write(text)
        sys.stdout.flush()

    # -- the two entry points the engine calls

    def attempt(self, task: ElementTask) -> Attempt:
        return self._perform(FixedPlan([task]))[0]

    def attempt_combination(self, plan) -> list[Attempt]:
        """All jumps of a combination on one line. Stops after a fall, so it
        can return fewer attempts than jumps. `plan` has the planned jumps and
        rebuilds each next jump from how the previous one landed (a list of
        tasks also works: then nothing changes between jumps)."""
        return self._perform(plan if hasattr(plan, "next_task") else FixedPlan(plan))

    # -- the work

    def _perform(self, plan) -> list[Attempt]:
        first = plan.planned[0]
        makeup = bool(getattr(plan, "makeup", None))
        combo = len(plan.planned) > 1 or makeup
        seqs = [make_sequence(t.n_keys, self.keys[t.layout], buttons_rng(t, self.rng), t.hands) for t in plan.planned]
        seq_codes = [t.code for t in plan.planned]
        triggers = [self._surprise_trigger(t, len(seq)) for t, seq in zip(plan.planned, seqs)]
        total = sum(t.time_limit for t in plan.planned)
        width = 12 if combo else 24

        n_keys = "+".join(str(t.n_keys) for t in plan.planned)
        consistency = "/".join(f"{t.consistency:.0f}" for t in plan.planned)
        self.write(
            f"\n[{first.number}] {BOLD}{first.kind.value.upper()}{RESET}  {first.label}"
            f"   ({n_keys} keys, {total:.1f}s, {consistency}% consistency)\n"
        )
        if makeup:
            self.write(f"    {MAGENTA}Land it clean and you can tag on the missing jump.{RESET}\n")

        done: list[str] = []  # finished jumps, drawn
        skated: list[ElementTask] = []
        typed_results: list[Attempt] = []  # what the typing earned
        results: list[Attempt] = []  # after the landing roll
        slips: list[tuple[ElementTask, Outcome, str]] = []
        notes: list[str] = []
        with self.reader_factory() as reader:
            self.write("    Press Space or Enter when ready...")
            while reader.read(None) not in (" ", "\r", "\n"):
                pass
            start = self.clock()
            deadline = start + total
            j = 0
            while j < len(plan.planned):
                # The next jump depends on how the last one landed: rebuild it,
                # and move the shared deadline by the change in its time.
                planned_j = plan.planned[j]
                task = plan.next_task(j, results[-1].outcome, results[-1].speed_ratio) if results else plan.next_task(j, None)
                flow = task.consistency - planned_j.consistency
                deadline += task.time_limit - planned_j.time_limit
                total += task.time_limit - planned_j.time_limit
                label = f"{task.code}: " if combo else ""
                before = "".join(d + self.SEP for d in done) + label
                after = "".join(self.SEP + f"{plan.planned[k].code}: " + "  ".join(seqs[k])
                                for k in range(j + 1, len(plan.planned)))
                jump_start = self.clock()
                typed, changed, timed_out = self._type(reader, seqs[j], triggers[j], task, deadline, total, width,
                                                       before, after, not combo)
                used = self.clock() - jump_start
                if timed_out:
                    result = Attempt(Outcome.FALL, 1.0, "time ran out")
                else:
                    errors = count_errors(seqs[j], "".join(typed))
                    result = Attempt(outcome_for_errors(errors), min(1.0, used / task.time_limit), errors_note(errors))
                if j > 0 and round(flow):
                    result = Attempt(result.outcome, result.speed_ratio, f"{result.note}, flow {flow:+.0f}")
                typed_results.append(result)
                outcome, slip = landing_check(
                    result.outcome, task.consistency, task.kind, self.luck_scale, self.rng, self.learned_at, self.floor
                )
                if slip:
                    slips.append((task, outcome, slip))
                    result = Attempt(outcome, result.speed_ratio, f"{result.note}; {slip}")
                results.append(result)
                skated.append(task)
                done.append(label + render_keys(seqs[j], typed, changed, active=False))
                if result.outcome is Outcome.FALL:
                    break
                options = plan.options_after(j, result.outcome)
                if options:
                    choice = self._decide_live(reader, options, plan, j, deadline, total, width, done)
                    notes.append(self._choice_note(plan, j, choice))
                    shift = plan.apply(choice, j)
                    deadline += shift
                    total += shift
                    # new sequences for jumps that changed or were added
                    seqs, seq_codes, triggers = seqs[: len(plan.planned)], seq_codes[: len(plan.planned)], triggers[: len(plan.planned)]
                    for k in range(j + 1, len(plan.planned)):
                        if k >= len(seqs) or seq_codes[k] != plan.planned[k].code:
                            t = plan.planned[k]
                            seq = make_sequence(t.n_keys, self.keys[t.layout], buttons_rng(t, self.rng), t.hands)
                            if k >= len(seqs):
                                seqs.append(seq), seq_codes.append(t.code), triggers.append(self._surprise_trigger(t, len(seq)))
                            else:
                                seqs[k], seq_codes[k], triggers[k] = seq, t.code, self._surprise_trigger(t, len(seq))
                j += 1
            elapsed = self.clock() - start

        not_done = "".join(self.SEP + f"{plan.planned[k].code}: (not done)" for k in range(len(results), len(plan.planned)))
        self._draw(render_timer_line([], [], total - elapsed, total, width, before=self.SEP.join(done), after=not_done))
        self.write("\n")
        if len(skated) > 1:
            summary = self.SEP.join(f"{t.code} {self._coloured(r.outcome, t.kind)} ({r.note})" for t, r in zip(skated, typed_results))
            self.write(f"    {summary}   {elapsed:.1f}s\n")
        else:
            self.write(f"    {self._coloured(typed_results[0].outcome, first.kind)}  ({elapsed:.1f}s, {typed_results[0].note})\n")
        for task, outcome, slip in slips:
            where = f"on the {task.code} " if len(skated) > 1 else ""
            self.write(f"    ...but {where}{slip}!  -> {self._coloured(outcome, task.kind)}\n")
        for note in notes:
            if note:
                self.write(f"    {MAGENTA}{note}{RESET}\n")
        if len(results) < len(plan.planned):
            self.write("    The fall ends the combination. The missing jump can be tagged on to a later clean solo jump.\n")
        return results

    def _decide_live(self, reader, options, plan, j, deadline, total, width, done) -> str:
        """Plan B on the same line, with a short window; the timer keeps running."""
        keys = {" ": options[0], "\r": options[0], "\n": options[0]}
        labels = ["Space"]
        for option in options[1:]:
            keys[CHOICE_KEYS[option]] = option
            labels.append(CHOICE_KEYS[option].upper())
        prompt = "  ".join(f"[{k}] {plan.option_text(j, o)}" for k, o in zip(labels, options))
        window_end = min(deadline, self.clock() + self.decide_seconds)
        # Only the jump just landed is shown, so the choice fits on the line.
        shown = ("… + " if len(done) > 1 else "") + plan.parts[j].code
        while self.clock() < window_end:
            remaining = deadline - self.clock()
            before = shown + self.SEP + f"{MAGENTA}{BOLD}?{RESET}  "
            self._draw(render_timer_line([], [], remaining, total, width, before=before, after=prompt, tag_change=False))
            key = reader.read(min(self.tick, max(0.0, window_end - self.clock())))
            if key and key.lower() in keys:
                return keys[key.lower()]
        return default_choice(options)

    @staticmethod
    def _choice_note(plan, j, choice) -> str:
        if choice == GO:
            return f"Plan B: went for the {plan.parts[j + 1].code}."
        if choice == DOUBLE:
            return f"Plan B: doubled to {plan._lower(plan.parts[j + 1]).code}."
        if choice == SKIP:
            return "Plan B: skipped the rest. Tag the missing jump on to a later clean solo jump to make it up."
        if choice in (ADD, ADD_DOUBLE):
            return f"Tag-on: {plan.option_text(j, choice)}!"
        return ""

    def _surprise_trigger(self, task: ElementTask, n: int) -> int | None:
        """How many keys in the surprise happens (None = no surprise)."""
        if n >= 3 and self.rng.random() < surprise_probability(task, self.surprise_chance):
            return self.rng.randint(1, n - 2)
        return None

    def _type(self, reader, seq, trigger, task, deadline, total, width, before, after, tag_change):
        """Read keys for one sequence. Returns (typed, changed position, timed out)."""
        typed: list[str] = []
        changed: int | None = None
        while len(typed) < len(seq):
            remaining = deadline - self.clock()
            if remaining <= 0:
                return typed, changed, True
            if trigger is not None and changed is None and len(typed) >= trigger:
                # The key after the next one changes, so you can see it coming.
                changed = min(trigger + 1, len(seq) - 1)
                seq[changed] = surprise_key(seq, changed, self.keys[task.layout], self.rng)
            self._draw(render_timer_line(seq, typed, remaining, total, width, changed, before, after, tag_change))
            key = reader.read(min(self.tick, remaining))
            if key in ("\x7f", "\x08"):  # Backspace
                if typed:
                    typed.pop()
            elif key and key.strip():
                typed.append(key.upper())
        return typed, changed, False

    @staticmethod
    def _coloured(outcome: Outcome, kind: ElementType) -> str:
        colour = {Outcome.CLEAN: GREEN, Outcome.FALL: RED}.get(outcome, YELLOW)
        return f"{colour}{BOLD}{outcome_label(outcome, kind)}{RESET}"


class AutoExecutor:
    """Dice roll from the skater's consistency: no typing needed.

    An element she has not learned (below `learned_at`) mostly ends in a
    fall when it misses, like the landing roll in the typed modes.
    """

    def __init__(self, rng: random.Random, learned_at: float = 0):
        self.rng = rng
        self.learned_at = learned_at

    def attempt(self, task: ElementTask) -> Attempt:
        p_clean = task.consistency / 100
        roll = self.rng.random()
        miss = 1 - p_clean
        shaky, under = (0.45, 0.70) if task.consistency >= self.learned_at else (0.10, 0.30)
        if roll < p_clean:
            outcome = Outcome.CLEAN
        elif roll < p_clean + miss * shaky:
            outcome = Outcome.SHAKY
        elif roll < p_clean + miss * under:
            outcome = Outcome.UNDER_ROTATED
        else:
            outcome = Outcome.FALL
        return Attempt(outcome, self.rng.uniform(0.35, 0.9), "auto")

    def _expected_value(self, element, consistency: float) -> float:
        """Expected scoring value, not a risk-preference setting."""
        probability = max(0.0, min(1.0, consistency / 100.0))
        base = element.base_value
        return probability * base + (1.0 - probability) * (base * 0.35 - 2.0)

    def decide(self, options: list[str], plan, j: int, outcome: Outcome) -> str:
        """Choose the highest expected-value action; Judgment controls accuracy.

        Competitive Judgment changes how reliably the AI identifies the best
        option. It does not alter execution, score, or a separate risk appetite.
        """
        values = {}
        if GO in options:
            next_task = plan.preview(j + 1, outcome)
            values[GO] = self._expected_value(plan.parts[j + 1], next_task.consistency)
        if DOUBLE in options:
            original = plan.parts[j + 1]
            lower = plan._lower(original)
            if lower is not None:
                base_consistency = plan.preview(j + 1, outcome).consistency
                mastery_delta = skill(plan.skater, lower, True) - skill(plan.skater, original, True)
                lower_consistency = max(0, min(100, base_consistency + mastery_delta))
                values[DOUBLE] = self._expected_value(lower, lower_consistency)
        if SKIP in options:
            values[SKIP] = 0.0
        if ADD in options or ADD_DOUBLE in options:
            owed = plan.makeup[0]
            if ADD in options:
                values[ADD] = self._expected_value(owed, skill(plan.skater, owed, True))
            lower = plan._lower(owed)
            if ADD_DOUBLE in options and lower is not None:
                values[ADD_DOUBLE] = self._expected_value(lower, skill(plan.skater, lower, True))
            if NO in options:
                values[NO] = 0.0
        if not values:
            return default_choice(options)
        best = max(values, key=values.get)
        judgment = max(0, min(100, plan.skater.competitive_judgment))
        accuracy = 0.20 + 0.80 * judgment / 100
        if self.rng.random() < accuracy or len(values) == 1:
            return best
        alternatives = [choice for choice in options if choice in values and choice != best]
        return self.rng.choice(alternatives) if alternatives else best
