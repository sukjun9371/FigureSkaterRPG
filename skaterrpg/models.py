"""Plain data classes for the game. No game rules live here, only data shapes."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class ElementType(str, Enum):
    JUMP = "jump"
    SPIN = "spin"
    STEP = "step"
    CHOREO = "choreo"


class Outcome(str, Enum):
    """How one element went. For spins and steps, UNDER_ROTATED means
    'messy, lost a level' because they cannot be under-rotated."""

    CLEAN = "clean"
    SHAKY = "shaky"
    UNDER_ROTATED = "under-rotated"
    FALL = "fall"


@dataclass(frozen=True)
class ElementDef:
    """One row of data/elements.csv, e.g. 3Lz or CCoSp4."""

    code: str
    name: str
    type: ElementType
    family: str  # "Lz" for jumps, "CCoSp" for spins, "StSq" for steps
    level: int | None  # None for jumps, 0 (= Base) to 4 for spins/steps
    base_value: float
    keys: int  # length of the key sequence in the mini-game
    stat: str  # skater stat that drives quality (jumping, spinning, ...)
    layout: str  # which key layout from rules.json, e.g. "jump_hard"
    difficulty: int  # 0-100; talent below this lowers how far she can train it

    @property
    def rank(self) -> int:
        """Place on its ladder: rotations for jumps (3 for 3Lz), level for spins/steps (0 = Base)."""
        return int(self.code[0]) if self.is_jump else (self.level or 0)

    @property
    def is_jump(self) -> bool:
        return self.type is ElementType.JUMP

    @property
    def is_leveled_spin(self) -> bool:
        """A spin with levels, trained as one skill (spins.py). The choreographic spin has none."""
        return self.type is ElementType.SPIN and self.family != "ChSp"


@dataclass(frozen=True)
class Rules:
    """Tunable numbers from data/rules.json."""

    keys: dict[str, list[list[str]]]  # layout name -> key groups, see rules.json
    jump_patterns: dict[str, str]  # jump code -> hands, see pad.py
    step_chords: dict[str, int]  # length of a step sequence -> two-thumb steps
    jump_pace: dict[str, float]  # harder jumps leave less time per key
    goe_step: float
    goe_min: int
    goe_max: int
    under_rotation_factor: float
    choreo_goe_points: float  # points per GOE step of the choreographic sequence and spin
    fall_deductions: list[float]
    pcs_factor: dict[str, float]
    seconds_per_key: float
    reaction_seconds: float
    combo_consistency_factor: float
    spins: dict  # one mastery per spin, see spins.py
    combo_jumps: dict  # second and third jumps as their own training, see capability.py
    jump_quality: dict  # what the attribute adds to GOE, see engine.decide_goe
    goe: dict  # how strict the judges are with clean elements, see engine.decide_goe
    combo_flow: dict[str, int]  # landing outcome -> change to the next jump's consistency in a combination
    tight_landing: dict  # a clean but late jump in a combination helps the next one less, or hurts it
    mentality: dict  # how mentality softens combo_flow penalties
    composition: dict[str, float]  # shares of the Composition component
    presentation: dict[str, float]  # shares of the Presentation component
    reputation: dict  # how it is earned and what it adds, see reputation.py
    plan_b: dict  # mid-combination choices and make-up, see engine.ComboPlan
    luck_scale: float  # landing roll strength, see minigame.landing_check
    surprise_chance: dict[str, float]  # layout -> chance one key changes mid-element
    short_to_free: dict  # how her place in the short moves the free skate's components, see scoring.short_to_free
    day: dict  # small swings per competition, see day.py
    hidden: dict  # buttons to memorize or guess, see pad.py
    experience: dict  # what she learns from a competition, see experience.py
    pressure: dict  # what bigger events ask of her mentality, see pressure.py
    nerves: dict  # how often keys change on a nervous or calm skater, see pressure.nerves
    strength_bonus: int
    weakness_penalty: int
    conditions: list[dict]  # condition of the week tiers, best first
    capability: dict  # learned / mastered thresholds, ceiling slope, see capability.py
    landing_floor: float  # chance a 0% element holds when typed perfectly
    training: dict  # training session numbers, see training.py
    recruitment: dict  # random skater generation, see recruitment.py
    program_rules: dict[str, dict]


# The eight core attributes (D18) and jump quality (D42), in the order the screens show them.
ATTRIBUTES = ("jumping", "jump_quality", "spinning", "skating_skills", "footwork", "musicality", "artistry", "stamina", "mentality")


LONGEST_NAME = 24


def clean_name(text: str | None, otherwise: str) -> str:
    """A name the player typed, tidied up; `otherwise` if nothing is left of it."""
    printable = "".join(c if c.isprintable() else " " for c in text or "")
    return " ".join(printable.split())[:LONGEST_NAME].strip() or otherwise


SEGMENT_NAMES = {"short": "Short Program", "free": "Free Skating"}


@dataclass
class Program:
    segment: str  # "short" or "free"
    elements: list[str]  # planned element codes, combos joined by "+"
    choreo_quality: int = 50  # 0-100, who built the program
    familiarity: int = 50  # 0-100, how well the skater knows it
    gaps: list = field(default_factory=list)  # empty places, [row, place id]; see layout.py
    choreo_limit: int = 0  # how far the quality can still grow, see choreography.py (0: not set yet)
    choreo_tier: str = ""  # commissioning tier, "" for the program she came with
    refreshed: int = 0  # season of the last refresh
    buttons: int = 0  # goes up with every new choreography, which brings new buttons, see engine.buttons_key
    costume: int | None = None  # index into Skater.costumes
    seasons: int = 0  # finished seasons she has competed with this choreography; from 1 on it is a repeated program


@dataclass
class Skater:
    name: str
    age: int
    club: str
    stats: dict[str, int]  # CURRENT value of each attribute in ATTRIBUTES
    potential: dict[str, int] = field(default_factory=dict)  # per-attribute development ceiling
    limit_raised: dict[str, float] = field(default_factory=dict)  # how much training has raised each potential
    reputation: int = 0  # 0-100, see reputation.py
    costumes: list[dict] = field(default_factory=list)  # {"tier", "colour"}
    composure: int = 50  # "Nerves" in the design doc: higher = calmer
    competitive_judgment: int = 50  # AI decision quality; never changes execution or interactive choices
    energy: int = 100  # 0-100 readiness to train/compete; training uses it, rest restores it
    traits: list[str] = field(default_factory=list)
    strengths: list[str] = field(default_factory=list)  # element families, e.g. "Lz", "LSp"
    weaknesses: list[str] = field(default_factory=list)
    condition: str = "Normal"  # condition of the week, see condition.py
    injury: dict = field(default_factory=dict)  # {} or {"name", "severity", "weeks"}, see injuries.py
    blurb: str = ""  # one line for the skater picker
    consistency: dict[str, int] = field(default_factory=dict)  # element code -> %; for a spin's levels it follows from spins
    spins: dict[str, int] = field(default_factory=dict)  # spin family -> mastery 0-100, see spins.py
    combo: dict[str, int] = field(default_factory=dict)  # jump code -> % as the 2nd or 3rd jump of a combination
    programs: dict[str, Program] = field(default_factory=dict)

    def stat(self, name: str) -> int:
        return self.stats.get(name, 0)

    def potential_of(self, name: str) -> int:
        """Development ceiling for an attribute (no potential given = its current value)."""
        return self.potential.get(name, self.stat(name))


@dataclass(frozen=True)
class Event:
    id: str
    name: str
    level: str
    field_size: int
    tier: int = 0  # 0 Local, 1 Regional, 2 National, 3 International
    strength: float = 66  # average talent of new opponents, see rivals.py
    categories: tuple[str, ...] = ("novice", "junior", "senior")
    entry: str = "open"  # how she gets in, see season_plan.py
    recognized: bool = False  # a podium here replaces Regionals
    mentality: int = 0  # what it asks for, on the Senior scale, see pressure.py
    prestige: float = 1.0  # worth of a placing for reputation, next to others of its tier


@dataclass
class ExecutedElement:
    """One line of the score sheet."""

    number: int
    planned: str  # what the program said, e.g. "3Lz+3T"
    executed: str  # what was called, e.g. "3Lz+3T<" or "CCoSp3"
    info: str  # "<" under-rotated, "F" fall, "" otherwise
    outcome: Outcome
    base_value: float
    goe: int
    goe_value: float
    score: float
    execution: list[dict] = field(default_factory=list)  # per-jump execution detail for jump elements
    marks: str = ""  # "+REP", "+COMBO" (judging.py); jumps without value show "*" in `executed`
    notes: list[str] = field(default_factory=list)  # why it does not count in full
    raw: dict = field(default_factory=dict, repr=False)  # what the panel needs to work out its value
    bonus: bool = False  # base value includes the second-half factor ("x" on the score sheet)


@dataclass
class SegmentResult:
    skater_name: str
    segment: str
    elements: list[ExecutedElement]
    components: dict[str, float]  # component name -> mark (0.25-10)
    pcs_factor: float
    tes: float
    pcs: float
    deductions: dict[str, float]  # reason -> positive number to subtract
    total: float
    bonuses: dict[str, float] = field(default_factory=dict)  # reason -> points added (Novice)

    @property
    def falls(self) -> int:
        return sum(1 for e in self.elements if e.outcome is Outcome.FALL)
