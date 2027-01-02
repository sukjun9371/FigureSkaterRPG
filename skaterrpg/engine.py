"""The performance engine: skate a whole program and get a scored result.

    perform_program(skater, program, ...) -> SegmentResult

It is the single entry point for skating a program. Competitions call it
today; practice runs can call it later with the same arguments and simply
use the result to grow consistency instead of to rank skaters.

For each planned element:
  1. look up its data (base value, key count) in the element catalog
  2. work out the skater's effective consistency right now
  3. ask the executor (key mini-game or dice) how it went -> Outcome.
     A jump combination is one attempt per jump, and a fall ends it:
     the jumps after the fall are never done and score nothing.
  4. turn the outcomes into an executed element with base value and GOE
Then add components and deductions.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable, Protocol

from . import scoring
from .capability import skill
from .condition import condition_modifier
from .day import Day
from .judging import Call, judge_program
from .minigame import ADD, ADD_DOUBLE, DOUBLE, GO, NO, SKIP, Attempt, ElementTask, default_choice, jump_pace, time_limit
from .jump_execution import resolve_jump_execution
from .models import ElementDef, ExecutedElement, Outcome, Program, Rules, SegmentResult, Skater
from .pressure import consistency_loss, nerves


class Executor(Protocol):
    def attempt(self, task: ElementTask) -> Attempt: ...


# ---------------------------------------------------------------- lookups


def parse_element(code: str, catalog: dict[str, ElementDef]) -> list[ElementDef]:
    """'3Lz+3T' -> [3Lz, 3T]. Raises ValueError for unknown codes."""
    parts = []
    for part in code.split("+"):
        if part not in catalog:
            raise ValueError(f"Unknown element '{part}' in '{code}'. Add it to data/elements.csv.")
        parts.append(catalog[part])
    return parts


def level_down(defn: ElementDef, catalog: dict[str, ElementDef]) -> ElementDef:
    """CCoSp4 -> CCoSp3, StSq1 -> StSqB. Unchanged if already base or no levels."""
    if defn.level is None or defn.level == 0:
        return defn
    for other in catalog.values():
        if other.family == defn.family and other.level == defn.level - 1:
            return other
    return defn


# ---------------------------------------------------------------- difficulty


def effective_consistency(
    skater: Skater,
    parts: list[ElementDef],
    program: Program,
    position: int,
    n_elements: int,
    rules: Rules,
    after_jump: bool = False,
    pressure: float = 0,
    form: float = 0,
) -> float:
    """Chance (0-100) to do this element cleanly right now.

    Starts from the skater's practised consistency, then: low familiarity,
    low Energy and poor composure lower it, and in the second half of the free
    program low stamina lowers it too. A jump done straight after another
    jump in a combination (after_jump) is harder than the same jump alone, and
    counts her training for it in combination (capability.skill).
    `pressure` is the mentality she is short of for this event (pressure.py),
    `form` how the day goes for her (day.py).
    Her strengths and weaknesses, and her condition this week, shift it.
    """
    base = min(skill(skater, p, after_jump) for p in parts)
    if after_jump:
        base *= rules.combo_consistency_factor
    value = base * (0.75 + 0.25 * program.familiarity / 100)
    if any(p.family in skater.strengths for p in parts):
        value += rules.strength_bonus
    if any(p.family in skater.weaknesses for p in parts):
        value -= rules.weakness_penalty
    value += condition_modifier(skater.condition, rules)
    value -= (100 - skater.energy) * 0.1
    value -= (50 - skater.composure) * 0.1
    value += form - consistency_loss(pressure, rules)
    if program.segment == "free" and position >= n_elements / 2:
        value -= (100 - skater.stat("stamina")) * 0.15
    return max(5.0, min(99.0, value))


# ---------------------------------------------------------------- buttons


def buttons_key(skater: Skater, program: Program, position: int, j: int, code: str, catalog: dict[str, ElementDef]) -> str:
    """What fixes the buttons of jump j of an element, so that they stay the same
    from competition to competition and can be learned. They belong to the element
    in this choreography: moving it keeps them, another element or a new
    choreography (program.buttons) brings new ones. A spin keeps them when its
    level rises. "" for an element outside the program."""
    if position >= len(program.elements):
        return ""

    def name(entry: str) -> str:
        defn = catalog.get(entry)
        return defn.family if defn is not None and defn.is_leveled_spin else entry

    entry = name(program.elements[position])
    twin = sum(name(e) == entry for e in program.elements[:position])  # the same element earlier in the program
    return "|".join(map(str, (skater.name, program.segment, program.buttons, entry, twin, j, name(code))))


# ---------------------------------------------------------------- GOE


def speed_term(speed_ratio: float) -> float:
    """+1 for typing in 10% of the time allowed, 0 at half, -1 at 90%."""
    return (0.5 - speed_ratio) * 2.5


def decide_goe(
    outcome: Outcome,
    quality: float,
    speed_ratio: float,
    consistency: float,
    skater: Skater,
    rules: Rules,
    rng: random.Random,
    jump: bool = False,
    lean: float = 0,
) -> int:
    """GOE (-5..+5) for one element.

    Clean elements build their GOE from:
      effective consistency  training, strengths/weaknesses, condition of the week
                             (50% -> 0, 80% -> +2, 95% -> +3)
      typing speed           fast and confident looks better (up to about +-2)
      quality                the skater's stat for the element and artistry
      jump quality           on jumps: a chance of one step more, or even two
      small judge variation  up to one step either way
    Then the judges' strictness (rules "goe"): a little off every clean element,
    and the steps above +2 are harder to get, so +5 stays rare. `lean` is how
    generous (+) or strict (-) this event's panel is.
    A clean element never goes below 0. Shaky and under-rotated elements
    start at -2 and -3 and typing speed moves them one step either way.
    A fall is always -5.
    """
    if outcome is Outcome.FALL:
        return rules.goe_min
    if outcome is Outcome.UNDER_ROTATED:
        goe = max(-4, min(-2, -3 + round(speed_term(speed_ratio))))
    elif outcome is Outcome.SHAKY:
        goe = max(-3, min(-1, -2 + round(speed_term(speed_ratio))))
    else:  # clean
        raw = (consistency - 50) / 15 + speed_term(speed_ratio) * 1.6 + (quality - 60) / 20
        if "Perfectionist" in skater.traits:
            raw += 1
        if jump:
            extra = max(0, skater.stat("jump_quality") - rules.jump_quality["from"]) / rules.jump_quality["per_step"]
            raw += int(extra) + (rng.random() < extra % 1)
        strict = rules.goe
        raw -= strict["strictness"]
        raw -= max(0, raw - strict["high_from"]) * (1 - strict["high_share"])
        raw += lean + rng.uniform(-1, 1)
        goe = max(0, round(raw))
    return max(rules.goe_min, min(rules.goe_max, goe))


# ---------------------------------------------------------------- one element

# Worst outcome last: the element as a whole counts as its worst jump.
OUTCOME_ORDER = [Outcome.CLEAN, Outcome.SHAKY, Outcome.UNDER_ROTATED, Outcome.FALL]


BAD_LANDINGS = (Outcome.SHAKY, Outcome.UNDER_ROTATED)


class ComboPlan:
    """The jumps of one element, built one at a time, and able to change.

    `parts` / `planned`: the jumps as they stand now (planned tasks have no
    landing effect). next_task(j, previous) builds jump j for real: how the
    previous jump landed changes its effective consistency (rules
    "combo_flow"), and with it its time and landing chance. `used` records
    the tasks actually skated.

    Plan B: options_after(j, outcome) says what the player may choose before
    the next jump, and apply(choice, j) changes the plan:
      - after a shaky or under-rotated jump with more jumps to come:
        go for it / double it (one rotation less) / skip the rest;
      - after a clean last jump, when `makeup` is set (a jump owed from an
        earlier combination that ended short): add it / add it doubled / no.
    """

    def __init__(self, number, planned, parts, skater, program, position, n_elements, rules, catalog=None,
                 makeup: list[ElementDef] | None = None, rng: random.Random | None = None, pressure: float = 0, form: float = 0):
        self.number, self.label = number, planned
        self.skater, self.program, self.position, self.n_elements, self.rules = skater, program, position, n_elements, rules
        self.catalog = catalog or {}
        self.pressure, self.form = pressure, form
        self.rng = rng or random.Random(0)
        self.parts: list[ElementDef] = list(parts)
        self.makeup = list(makeup or [])  # allowed tag-ons, best first (e.g. [3T, 2T])
        self.used: list[ElementDef] = []
        self.used_tasks: list[ElementTask] = []
        self.tagged_on = False
        self.unplanned: set[int] = set()  # jumps Plan B put in: less consistent than planned ones
        self.bonus = False  # counts for the second-half factor
        self.planned = [self._task(j, 0) for j in range(len(self.parts))]

    # -- building tasks

    def _task(self, j: int, flow: float) -> ElementTask:
        part = self.parts[j]
        consistency = effective_consistency(
            self.skater, [part], self.program, self.position, self.n_elements, self.rules, after_jump=j > 0,
            pressure=self.pressure, form=self.form,
        )
        consistency = max(5.0, min(99.0, consistency + flow - self.unplanned_loss(j)))
        if self.tagged_on and j == len(self.parts) - 1:
            label = f"tag-on: {part.code}"
        else:
            label = f"jump {j + 1} of {len(self.parts)}: {part.code}" if len(self.parts) > 1 else ""
        return ElementTask(
            number=self.number,
            label=self.label,
            kind=part.type,
            layout=part.layout,
            n_keys=part.keys,
            time_limit=time_limit(part.keys, consistency, self.skater.composure, self.rules,
                                  jump_pace(part.base_value, j > 0, self.rules) if part.is_jump else 1.0),
            consistency=consistency,
            part=label,
            code=part.code,
            hands=self.rules.jump_patterns.get(part.code, ""),
            buttons=buttons_key(self.skater, self.program, self.position, j, part.code, self.catalog),
            nerves=nerves(self.skater.composure, self.pressure, self.rules),
        )

    def unplanned_loss(self, j: int) -> float:
        return self.rules.plan_b["unplanned"] if j in self.unplanned else 0

    def flow_after(self, previous: Outcome | None, speed_ratio: float = 0) -> float:
        """What the previous jump does to this one's consistency. speed_ratio: the share of its time
        that jump took; a clean one that was late is a tight landing."""
        flow = self.rules.combo_flow.get(previous.value, 0) if previous is not None else 0
        tight = self.rules.tight_landing
        if previous is Outcome.CLEAN and speed_ratio > tight["from"]:
            flow += (tight["worst"] - flow) * min(1, (speed_ratio - tight["from"]) / (1 - tight["from"]))
        if flow < 0:  # mentality: how well she shakes off a mistake
            m = self.rules.mentality
            flow *= 1 - (self.skater.stats.get("mentality", m["neutral"]) - m["neutral"]) * m["combo_relief"]
        return flow

    def next_task(self, j: int, previous: Outcome | None, speed_ratio: float = 0) -> ElementTask:
        task = self._task(j, self.flow_after(previous, speed_ratio))
        self.used.append(self.parts[j])
        self.used_tasks.append(task)
        return task

    def preview(self, j: int, previous: Outcome | None, speed_ratio: float = 0) -> ElementTask:
        """What jump j would look like after `previous`, without skating it."""
        return self._task(j, self.flow_after(previous, speed_ratio))

    # -- Plan B

    def _lower(self, part: ElementDef) -> ElementDef | None:
        """The same jump with one rotation less (3T -> 2T), or None for singles."""
        return next((e for e in self.catalog.values() if e.is_jump and e.family == part.family
                     and e.rank == part.rank - 1), None)

    def options_after(self, j: int, outcome: Outcome) -> list[str]:
        if outcome is Outcome.FALL:
            return []
        if j + 1 < len(self.parts) and outcome in BAD_LANDINGS:
            lower = self._lower(self.parts[j + 1])
            return [GO, DOUBLE, SKIP] if lower is not None else [GO, SKIP]
        if j + 1 == len(self.parts) and self.makeup and not self.tagged_on and outcome is Outcome.CLEAN:
            return [ADD, ADD_DOUBLE, NO] if len(self.makeup) > 1 else [ADD, NO]
        return []

    def apply(self, choice: str, j: int) -> float:
        """Change the plan after jump j. Returns the change in planned time
        (seconds), so a live timer can move its deadline."""
        before = sum(t.time_limit for t in self.planned)
        if choice == DOUBLE:
            self.parts[j + 1] = self._lower(self.parts[j + 1])
            self.unplanned.add(j + 1)
        elif choice == SKIP:
            self.parts = self.parts[: j + 1]
        elif choice in (ADD, ADD_DOUBLE):
            self.parts.append(self.makeup[0] if choice == ADD else self.makeup[1])
            self.tagged_on = True
            self.unplanned.add(len(self.parts) - 1)
        self.planned = [self._task(k, 0) for k in range(len(self.parts))]
        return sum(t.time_limit for t in self.planned) - before

    def option_text(self, j: int, choice: str) -> str:
        """Short screen text for a choice, e.g. 'double it (2T)'."""
        if choice == GO:
            return f"go ({self.parts[j + 1].code})"
        if choice == DOUBLE:
            return f"double ({self._lower(self.parts[j + 1]).code})"
        if choice == SKIP:
            return "skip"
        if choice == ADD:
            return f"add +{self.makeup[0].code}"
        if choice == ADD_DOUBLE:
            return f"add +{self.makeup[1].code}"
        return "no"


# ---------------------------------------------------------------- step by step
#
# The engine never waits for the player itself. It *yields* requests and is
# sent the answers, so any front end can drive it: the terminal answers at
# once (drive() below, with an executor), a web page answers when the player
# has played. The requests:
#
#   ElementStart(plan)            an element begins. Answer None to go jump by
#                                 jump, or a list of Attempts if the front end
#                                 skated the whole element itself.
#   AttemptRequest(plan, j, task) skate jump/element j. Answer an Attempt.
#   DecideRequest(plan, j, ...)   Plan B or tag-on choice. Answer a choice id.
#   ElementDone(executed, plan)   an element was scored. Answer None.


@dataclass
class ElementStart:
    plan: "ComboPlan"


@dataclass
class AttemptRequest:
    plan: "ComboPlan"
    j: int
    task: ElementTask


@dataclass
class DecideRequest:
    plan: "ComboPlan"
    j: int
    outcome: Outcome
    options: list[str]


@dataclass
class ElementDone:
    executed: ExecutedElement
    plan: "ComboPlan"


def element_steps(plan: "ComboPlan"):
    """Skate one element, step by step (a generator). Returns its attempts.

    A single element is one attempt. A jump combination is one attempt per
    jump; how each jump lands changes the next one, the player may change the
    plan in between (Plan B: go / double / skip), and after a fall the
    combination is over. A clean solo jump may get a missing jump tagged on
    (plan.makeup). plan.used lists the jumps actually skated.
    """
    def resolve_attempt(j: int, attempt: Attempt) -> Attempt:
        if j >= len(plan.used) or not plan.used[j].is_jump:
            return attempt
        planned_parts = parse_element(plan.label, plan.catalog)
        intended = planned_parts[j].code if j < len(planned_parts) else plan.used[j].code
        detail = resolve_jump_execution(
            intended, plan.used[j].code, attempt.outcome, plan.skater, plan.catalog,
            plan.rng, condition_modifier(plan.skater.condition, plan.rules), after_jump=j > 0,
        )
        return Attempt(detail.summary_outcome, attempt.speed_ratio, attempt.note, detail.to_dict())

    whole = yield ElementStart(plan)
    if whole is not None:
        return [resolve_attempt(j, attempt) for j, attempt in enumerate(whole)]
    attempts: list[Attempt] = []
    j = 0
    while j < len(plan.parts):
        task = plan.next_task(j, attempts[-1].outcome, attempts[-1].speed_ratio) if attempts else plan.next_task(j, None)
        attempt = resolve_attempt(j, (yield AttemptRequest(plan, j, task)))
        attempts.append(attempt)
        options = plan.options_after(j, attempt.outcome)
        if options:
            plan.apply((yield DecideRequest(plan, j, attempt.outcome, options)), j)
        if attempt.outcome is Outcome.FALL:
            break
        j += 1
    return attempts


def answer_with(executor: Executor, request):
    """How an executor (terminal, auto, test) answers one request."""
    if isinstance(request, ElementStart):
        plan = request.plan
        if (len(plan.parts) > 1 or plan.makeup) and hasattr(executor, "attempt_combination"):
            return executor.attempt_combination(plan)  # the live screen shows a whole combination at once
        return None
    if isinstance(request, AttemptRequest):
        return executor.attempt(request.task)
    if isinstance(request, DecideRequest):
        decide = getattr(executor, "decide", None)
        return decide(request.options, request.plan, request.j, request.outcome) if decide else default_choice(request.options)
    return None


def drive(steps, executor: Executor):
    """Run a step-by-step generator to the end, answering with an executor."""
    try:
        request = next(steps)
        while True:
            request = steps.send(answer_with(executor, request))
    except StopIteration as done:
        return done.value


def attempt_element(
    number: int,
    planned: str,
    parts: list[ElementDef],
    skater: Skater,
    program: Program,
    position: int,
    n_elements: int,
    rules: Rules,
    executor: Executor,
    catalog: dict[str, ElementDef] | None = None,
    makeup: list[ElementDef] | None = None,
) -> tuple["ComboPlan", list[Attempt]]:
    """Ask the executor how the element went. Returns (plan, attempts)."""
    plan = ComboPlan(number, planned, parts, skater, program, position, n_elements, rules, catalog, makeup)
    return plan, drive(element_steps(plan), executor)


# ---------------------------------------------------------------- make-up (tag-on) rules


def skated_code(executed: str) -> str:
    """'3Lz<+3Tq' -> '3Lz+3T' (rotation calls and '*' removed, for rule checks). Only
    marks at the end of a code: the q in StSq4 is part of its name."""
    return "+".join(part.rstrip("*").rstrip("<").removesuffix("q") for part in executed.split("+"))


def makeup_options(
    owed: ElementDef,
    solo: ElementDef,
    done: list[str],
    remaining: list[str],
    segment: str,
    catalog: dict[str, ElementDef],
    rules: Rules,
) -> list[ElementDef]:
    """Return physically possible make-up jumps without legality filtering.

    Program legality is evaluated after the executed segment. The player may
    choose a technically feasible add-on even if it creates a rule violation.
    """
    lower = next((e for e in catalog.values() if e.is_jump and e.family == owed.family and e.rank == owed.rank - 1), None)
    return [jump for jump in (owed, lower) if jump is not None]


def score_element(
    number: int,
    planned: str,
    parts: list[ElementDef],
    attempts: list[Attempt],
    consistency: float,
    skater: Skater,
    catalog: dict[str, ElementDef],
    rules: Rules,
    rng: random.Random,
    factor: float = 1.0,
    lean: float = 0,
) -> ExecutedElement:
    """Turn the attempts into a score sheet line.

    In a combination each jump keeps its own mark: an under-rotated or fallen
    jump gets "<" and loses base value. Jumps never reached after a fall are
    left out. GOE follows the worst jump. `factor` is the second-half bonus: it
    multiplies the base value of what was actually performed and called.
    """
    outcome = max((a.outcome for a in attempts), key=OUTCOME_ORDER.index)
    speed_ratio = sum(a.speed_ratio for a in attempts) / len(attempts)
    info_parts = []
    execution_details = []

    if parts[0].is_jump:
        base_values, codes = [], []
        planned_parts = parse_element(planned, catalog)
        for index, (part, attempt) in enumerate(zip(parts, attempts)):
            detail = attempt.execution or resolve_jump_execution(
                planned_parts[index].code if index < len(planned_parts) else part.code,
                part.code, attempt.outcome, skater, catalog, rng,
                condition_modifier(skater.condition, rules), after_jump=index > 0,
            ).to_dict()
            attempted_code = detail["attempted"]
            performed_code = detail["performed"]
            call = detail["rotation_call"]
            popped = detail["popped"]
            fell = detail["fell"]
            if popped:
                bv = catalog[performed_code].base_value
                info_parts.append("POP")
            elif call == "<<":
                lower = next((e for e in catalog.values() if e.is_jump and e.family == part.family and e.rank == part.rank - 1), None)
                bv = lower.base_value if lower else part.base_value
                info_parts.append("<<")
            elif call == "<":
                bv = scoring.reduced_base_value(part.base_value, rules.under_rotation_factor)
                info_parts.append("<")
            else:
                bv = part.base_value
                if call == "q":
                    info_parts.append("q")
            if fell:
                info_parts.append("F")
            base_values.append(bv)
            codes.append(performed_code + (call or ""))
            execution_details.append(detail)
        executed = "+".join(codes)
        info = " ".join(dict.fromkeys(info_parts))
    else:
        defn = parts[0]
        if outcome in (Outcome.UNDER_ROTATED, Outcome.FALL):
            defn = level_down(defn, catalog)
        base_values = [defn.base_value]
        executed = defn.code
        info = "F" if outcome is Outcome.FALL else ""

    quality = (skater.stat(parts[0].stat) + skater.stat("artistry")) / 2
    goe = decide_goe(outcome, quality, speed_ratio, consistency, skater, rules, rng, parts[0].is_jump, lean)
    element = ExecutedElement(number, planned, executed, info, outcome, 0, goe, 0, 0, execution=execution_details,
                              raw={"codes": executed.split("+"), "bases": base_values, "goe": goe, "factor": factor})
    call = Call([skated_code(c) for c in element.raw["codes"]], [1.0] * len(base_values))
    return apply_call(element, call, catalog, rules)


def apply_call(element: ExecutedElement, call: Call, catalog: dict[str, ElementDef], rules: Rules) -> ExecutedElement:
    """Work out what an element is worth, given the panel's call (judging.py)."""
    raw = element.raw
    first = catalog[call.codes[0]]
    if first.is_jump:
        bases, shown = raw["bases"], [c + ("" if v else "*") for c, v in zip(raw["codes"], call.values)]
    else:  # a spin can be called as something else, with that base value
        bases, shown = [first.base_value], [first.code + ("" if call.values[0] else "*")]
    element.executed, element.marks, element.notes = "+".join(shown), call.mark, list(call.notes)
    element.goe = raw["goe"] if any(call.values) else 0
    element.base_value, element.goe_value, element.score = scoring.element_score(
        bases, raw["goe"], rules.goe_step, raw["factor"], call.values,
        rules.choreo_goe_points if first.family in ("ChSq", "ChSp") else None)
    return element


# ---------------------------------------------------------------- whole program


def skate_program(
    skater: Skater,
    program: Program,
    catalog: dict[str, ElementDef],
    rules: Rules,
    rng: random.Random,
    segment_rules: dict | None = None,
    pressure: float = 0,
    carried: float = 0,
    day: Day = Day(),
):
    """Skate every element of the program, step by step (a generator; see
    the requests above). Returns the scored SegmentResult.

    segment_rules (competition_categories.get_segment_rules) gives the
    second-half bonus; without it there is no bonus. `carried` is what the
    short program adds to each component (scoring.short_to_free)."""
    bonus = scoring.bonus_positions(program.elements, catalog, segment_rules)
    elements: list[ExecutedElement] = []
    n = len(program.elements)
    owed: list[ElementDef] = []  # jumps missed from combinations that ended short, one per combination
    for i, planned in enumerate(program.elements):
        parts = parse_element(planned, catalog)
        makeup, offered = [], None
        if owed and len(parts) == 1 and parts[0].is_jump:
            # Offer the most valuable missed jump that can still legally be tagged on.
            done = [skated_code(e.executed) for e in elements]
            for jump in sorted(owed, key=lambda e: e.base_value, reverse=True):
                makeup = makeup_options(jump, parts[0], done, program.elements[i + 1:], program.segment, catalog, rules)
                if makeup:
                    offered = jump
                    break
        plan = ComboPlan(i + 1, planned, parts, skater, program, i, n, rules, catalog, makeup, rng, pressure, day.form)
        plan.bonus = i in bonus
        attempts = yield from element_steps(plan)
        done_parts = plan.used[: len(attempts)]
        consistency = min(t.consistency for t in plan.used_tasks[: len(attempts)])  # of the jumps actually done
        executed = score_element(i + 1, planned, done_parts, attempts, consistency, skater, catalog, rules, rng,
                                 segment_rules["second_half_bonus"]["factor"] if plan.bonus else 1.0, day.goe)
        executed.bonus = plan.bonus
        elements.append(executed)
        # The panel's view so far, taking the rest of the program as planned.
        entries = [[skated_code(c) for c in e.raw["codes"]] for e in elements]
        to_come = [entry.split("+") for entry in program.elements[i + 1:]]
        apply_call(executed, judge_program(entries + to_come, catalog, segment_rules, program.segment)[i], catalog, rules)
        if plan.tagged_on and len(attempts) == len(plan.parts):
            owed.remove(offered)  # made up
        elif len(parts) > 1 and len(attempts) < len(parts):
            owed.append(parts[len(attempts)])  # ended short (skip or fall): owe the first jump not done
        yield ElementDone(executed, plan)

    # Now that everything has been skated, the calls are final.
    spec = segment_rules or {}
    calls = judge_program([[skated_code(c) for c in e.raw["codes"]] for e in elements], catalog, segment_rules, program.segment)
    for element, call in zip(elements, calls):
        apply_call(element, call, catalog, rules)

    falls = sum(1 for e in elements if e.outcome is Outcome.FALL)
    components = scoring.program_components(skater, program, falls, rules, carried, day.marks)
    factor = spec.get("pcs_factor", rules.pcs_factor[program.segment])
    tes = scoring.total_element_score(e.score for e in elements)
    pcs = scoring.program_component_score(components, factor)
    deductions = {}
    lost = scoring.fall_deduction(falls, spec.get("fall_deductions", rules.fall_deductions))
    if lost:
        deductions[f"Falls ({falls})"] = lost
    bonuses = {}
    types = {catalog[c].family for call in calls for c, v in zip(call.codes, call.values) if v and catalog[c].is_jump}
    if spec.get("all_jump_types_bonus") and len(types) == 6:
        bonuses["All six jump types"] = spec["all_jump_types_bonus"]
    total = scoring.round2(scoring.segment_score(tes, pcs, sum(deductions.values())) + sum(bonuses.values()))
    return SegmentResult(skater.name, program.segment, elements, components, factor, tes, pcs, deductions, total, bonuses)


def perform_program(
    skater: Skater,
    program: Program,
    catalog: dict[str, ElementDef],
    rules: Rules,
    executor: Executor,
    rng: random.Random,
    on_element: Callable[[ExecutedElement], None] | None = None,
    segment_rules: dict | None = None,
    pressure: float = 0,
    carried: float = 0,
    day: Day = Day(),
) -> SegmentResult:
    """Skate every element of the program with an executor and return the scored segment."""
    steps = skate_program(skater, program, catalog, rules, rng, segment_rules, pressure, carried, day)
    try:
        request = next(steps)
        while True:
            if isinstance(request, ElementDone) and on_element:
                on_element(request.executed)
            request = steps.send(answer_with(executor, request))
    except StopIteration as done:
        return done.value
