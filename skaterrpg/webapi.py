"""The game as a web page sees it: plain JSON-ready values in and out.

The page (web/app.js) runs this package inside the browser with Pyodide and
talks to one WebGame object. Every method takes and returns plain values
(dicts, lists, strings, numbers), so the page never handles Python objects.

Competitions run step by step (engine.skate_program): start_competition()
returns the first request, the page plays it and calls answer(...) with what
the player did, and gets the next request back:

    {"type": "element", ...}       an element begins: show it, hidden until Ready
    {"type": "attempt", ...}       play this jump/element on the pad, answer
                                   {"errors": n, "elapsed": s, "timed_out": bool}
    {"type": "decide", ...}        Plan B or tag-on choice, answer {"choice": id}
    {"type": "element_done", ...}  the element's score line, answer {}
    {"type": "segment_done", ...}  score sheet and standings, call next_segment()
    {"type": "competition_done", ...}

After an attempt, the next request carries "last": how that jump landed
(the typing result, then the skater's landing roll).

Saving: save() returns a JSON string the page keeps in localStorage;
load(text) restores the career.
"""

from __future__ import annotations

import json
import random

from . import spins
from .capability import (can_practise, can_train_combo, ceiling, combo_ceiling, combo_status, combo_training, ladder, shown_training, spin_ceiling, status,
                         training)
from .career import Career, new_career
from . import choreography, scouting, season_programs
from .choreography import carry_over
from .club import buy_upgrade, can_enter, club_view, entry_fee, money, training_boost
from .competition import Competition
from .competition_categories import (
    CATEGORY_LABELS, DEFAULT_SEASON_START_YEAR,
    category_view, get_segment_rules, program_problems, programs_for_category, recommended_category, season_id,
    segments_for_category, validate_category_choice, missing_elements, planned_base, program_calls,
)
from .condition import condition_modifier, update_condition
from .day import feeling
from .hosts import season_events
from .injuries import REST, attribute_kind, blocked, ends_career, injury_view, risk_warning
from .data_loader import load_calendar, load_catalog, load_names, load_rules, skater_from_dict
from .engine import AttemptRequest, DecideRequest, ElementDone, ElementStart, parse_element
from .layout import choices, most_jumps, move_row, program_rows, set_row
from .minigame import (
    ADD, ADD_DOUBLE, CHOICE_KEYS, Attempt, ElementTask, default_choice, errors_note, landing_check, nerves_factor, outcome_for_errors,
    outcome_label,
)
from .models import clean_name, ATTRIBUTES, ElementType, Outcome, Program, Skater
from .pad import hide, make_steps, surprises
from .pressure import mentality_needed, nerves_boost, overwhelmed
from .programs import program_warnings
from .recruitment import first_candidates, generate_skater
from .records import career_record
from .reputation import component_bonus
from .rivals import record_event, rivals_view
from .scoresheet import SEGMENT_NAMES
from . import season_plan
from .scoring import bonus_positions
from .training import can_train_attribute, limit_room, competition_energy, edit_familiarity, rest, run_through, train_attribute, train_combo, train_element

KINDS = {"jump": ElementType.JUMP, "spin": ElementType.SPIN, "step": ElementType.STEP, "choreo": ElementType.CHOREO}


class WebGame:
    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)
        self.pad_rng = random.Random(seed)  # the buttons, so they never change how a skate goes
        self.draft: Program | None = None  # a new program being designed (season_programs.py)
        self.catalog = load_catalog()
        self.rules = load_rules()
        self.base_calendar = load_calendar()
        self.names = load_names()
        self.career: Career | None = None
        self.recruit: Skater | None = None
        self.recruits: list[Skater] = []
        self.quick: Skater | None = None  # skater of a quick competition (not saved)
        self.quick_category: str | None = None
        self.comp: Competition | None = None
        self.event_id: str | None = None
        self.segment: str | None = None
        self.steps = None
        self.request = None
        self.last: dict | None = None
        self.shift = 0.0

    # ------------------------------------------------------------ saving

    def save(self) -> str:
        return json.dumps(self.career.to_dict()) if self.career else ""

    def load(self, text: str) -> dict:
        self.career, self.draft = Career.from_dict(json.loads(text)), None
        return self.week()

    def summary(self, text: str) -> dict | None:
        """One line about a saved career, for the start screen."""
        try:
            data = json.loads(text)
            saved = Career.from_dict(data)
            return {"name": saved.skater.name, "season": saved.season_label(), "week": saved.week}
        except (ValueError, KeyError, TypeError):
            return None

    # ------------------------------------------------------------ recruiting

    def roll_recruit(self, age: int | None = None) -> dict:
        low, high = self.rules.recruitment["ages"]
        age = self.rng.randint(low, high) if age is None else max(low, min(high, int(age)))
        self.recruit = generate_skater(age, self.rng, catalog=self.catalog, rules=self.rules,
                                       calendar=self.calendar, names=self.names)
        return self._recruit_view()

    def roll_recruits(self) -> list[dict]:
        """The skaters to choose from before a career or a quick competition."""
        self.recruits = first_candidates(self.rng, self.catalog, self.rules, self.calendar, self.names)
        return [self.skater_view(s) for s in self.recruits]

    def show_recruit(self, index: int) -> dict:
        """One of them in detail; take_recruit takes the one shown last."""
        self.recruit = self.recruits[index]
        return self._recruit_view()

    def _recruit_view(self) -> dict:
        view = self.skater_view(self.recruit)
        view["category_options"] = category_view(self.recruit.age)
        view["programs_by_category"] = {
            c["id"]: {seg: p.elements for seg, p in self._programs_for(self.recruit, c["id"], view["category_options"]["season"]).items()}
            for c in view["category_options"]["eligible"]}
        return view

    def _programs_for(self, skater: Skater, category: str, season: str) -> dict:
        """Fresh programs for a category, built from what she can do now.

        Rebuilt rather than trimmed from last season's, so moving up from
        Novice brings back triples, the step sequence and the choreo sequence.
        Familiarity and choreography carry over from her current programs.
        """
        fresh = programs_for_category(skater, self.catalog, self.rules, category, season)
        for seg, program in fresh.items():
            old = skater.programs.get(seg)
            if old is not None:
                carry_over(old, program)
        return fresh

    def take_recruit(self, mode: str = "career", category: str | None = None, name: str = "", club: str = "") -> dict:
        """mode 'career': start a career with her; 'quick': one competition.
        name, club: what the player calls them; empty keeps what they are called."""
        self.recruit.name = clean_name(name, self.recruit.name)
        self.recruit.club = clean_name(club, self.recruit.club)
        if mode == "career":
            self.career = new_career(self.recruit, self.rules, self.rng, category)
            self.career.skater.programs = self._programs_for(self.career.skater, self.career.category, season_id(self.career.season_start_year))
            self.quick = None
            self.quick_category = None
            return self.week()
        self.quick = self.recruit
        self.quick_category = validate_category_choice(category or recommended_category(self.quick.age), self.quick.age)
        self.quick.programs = self._programs_for(self.quick, self.quick_category, "2026-27")
        return {"category": self.quick_category, "events": [{"id": e.id, "name": e.name, "level": e.level}
                                                               for e in self.events.values() if self.quick_category in e.categories]}

    # ------------------------------------------------------------ views

    @property
    def calendar(self) -> dict:
        """This season's calendar."""
        return self.career.calendar(self.base_calendar) if self.career else self.base_calendar

    @property
    def events(self) -> dict:
        """This season's events by id."""
        return self.career.events() if self.quick is None else season_events(self.quick.name, 0)

    @property
    def skater(self) -> Skater:
        return self.quick if self.quick is not None else self.career.skater

    @property
    def current_category(self) -> str:
        return self.quick_category if self.quick is not None else self.career.category

    @property
    def season(self) -> str:
        return season_id(self.career.season_start_year if self.quick is None else DEFAULT_SEASON_START_YEAR)

    def _rule_problems(self) -> list[str]:
        """Rule problems in the programs she competes with, for this category and season."""
        return [f"{SEGMENT_NAMES[segment]}: {x}" for segment in segments_for_category(self.current_category)
                for x in program_problems(self.skater.programs[segment], self.catalog, self.rules,
                                          self.current_category, self.season)]

    def skater_view(self, s: Skater | None = None) -> dict:
        s = s or self.skater
        return {
            "name": s.name, "age": s.age, "club": s.club, "blurb": s.blurb,
            "stats": [{"name": k.replace("_", " "), "current": s.stat(k), "potential": s.potential_of(k)} for k in ATTRIBUTES],
            "composure": s.composure, "energy": s.energy, "condition": s.condition,
            "condition_mod": condition_modifier(s.condition, self.rules),
            "strengths": s.strengths, "weaknesses": s.weaknesses, "traits": s.traits,
            "reputation": s.reputation, "reputation_bonus": round(component_bonus(s, self.rules), 2),
            "competitive_judgment": s.competitive_judgment,
            "programs": {seg: p.elements for seg, p in s.programs.items()},
            "category": self.current_category if (s is self.quick or (self.career and s is self.career.skater)) else None,
        }

    def week(self, news: list[str] | None = None, reports: list[str] | None = None) -> dict:
        c = self.career
        event_id = c.competition_this_week(self.calendar)
        nxt = c.next_competition(self.calendar)
        t = self.rules.training
        return {
            "retired": c.retired, "season": c.season, "season_label": c.season_label(), "week": c.week, "weeks": self.calendar["season_weeks"],
            "category": c.category, "category_locked": c.category_locked, "plan_ready": c.plan_ready, "programs_ready": c.programs_ready,
            "invitations": [self.events[e].name for e, state in c.plan.items() if state == "invited"],
            "category_options": category_view(c.skater.age, c.season_start_year)["eligible"],
            "segments": list(segments_for_category(c.category)),
            "off_season": c.is_off_season(self.calendar),
            "skater": self.skater_view(c.skater),
            "competition": self.events[event_id].name if event_id else None,
            "funds": money(c.club.funds),
            "entry_fee": money(entry_fee(event_id)) if event_id and entry_fee(event_id) else "",
            "can_enter": not event_id or can_enter(c.club, event_id),
            "next": {"name": self.events[nxt[1]].name, "week": nxt[0], "in": nxt[0] - c.week} if nxt else None,
            "low_energy": c.skater.energy <= 30,
            "injury": injury_view(c.skater), "injury_risk": risk_warning(c.skater, self.rules),
            "rule_problems": self._rule_problems() if c.category_locked else [],
            "rest_gain": t["energy"]["rest"], "run_through_gain": t["run_through_familiarity"],
            "sessions": {"done": len(c.sessions), "total": t["sessions_per_week"], "reports": c.sessions},
            "news": news or [], "reports": reports or [],
        }

    def set_category(self, category: str) -> dict:
        """Choose an eligible category at the start of a season."""
        if self.quick is not None or self.career is None:
            raise ValueError("Category selection is only available in career mode.")
        self.career.choose_category(category)
        news = season_programs.open_programs(self.career, self.catalog, self.rules)
        return self.week(news + season_plan.open_season(self.career, self.calendar, self.events))

    # -- programs at the start of a season

    def season_programs(self, message: str = "", ok: bool = True) -> dict:
        """Keep each program, or make a new one."""
        self.draft = None
        c, rows = self.career, []
        for segment in segments_for_category(c.category):
            v = self.program(segment)
            rows.append({**{k: v[k] for k in ("segment", "name", "base", "familiarity", "choreo", "problems")},
                         "elements": self.skater.programs[segment].elements, "tier": self.preparation(segment)["tier"],
                         "repeated": self.skater.programs[segment].seasons})
        return {"season": c.season_label(), "funds": money(c.club.funds), "programs": rows, "message": message, "ok": ok}

    def draft_program(self, segment: str, layout: str = "current") -> dict:
        """Start designing a new program; program() and program_edit() work on it until it is adopted or dropped."""
        self.draft = season_programs.draft(self.career, segment, self.catalog, self.rules, layout)
        return self.program(segment)

    def adopt_program(self, tier: str) -> dict:
        """The design is ready: buy the choreography, which decides its quality."""
        c = self.career
        try:
            message = season_programs.adopt(c, self.draft, tier, c.is_off_season(self.calendar), self.rng)
        except ValueError as problem:
            return {"message": str(problem), "ok": False}
        return self.season_programs(message)

    def confirm_programs(self) -> dict:
        self.draft, self.career.programs_ready = None, True
        return self.week()

    def _program(self, segment: str) -> Program:
        """Her program, or the new one being designed."""
        return self.draft if self.draft is not None and self.draft.segment == segment else self.skater.programs[segment]

    def elements(self, kind: str) -> list[dict]:
        """Every element of a kind with her training, status and limit (for pickers)."""
        s = self.skater
        rows = []
        if kind == "combo":  # jumps as the second or third of a combination
            return [self._combo_row(e) for e in self.catalog.values() if e.is_jump]
        found = [e for e in self.catalog.values() if e.type is KINDS[kind]]
        for e in spins.one_per_spin(s, found, self.catalog) if kind == "spin" else found:
            ok, why = can_practise(s, e, self.catalog, self.rules)
            if e.is_leveled_spin:
                rows.append(self._spin_row(e, ok, why))
                continue
            rows.append({"code": e.code, "name": e.name, "training": training(s, e), "base": e.base_value,
                         "status": status(s, e, self.catalog, self.rules), "limit": ceiling(s, e, self.rules),
                         "trainable": ok, "reason": why,
                         "hands": self.rules.jump_patterns.get(e.code, "")})
        return rows

    def _spin_row(self, e, ok: bool, why: str) -> dict:
        """A spin is one skill: its mastery, which gives the level."""
        value = spins.mastery(self.skater, e.family)
        return {"code": e.code, "label": e.family, "name": e.name.split(" Level")[0].replace(" (Base)", ""), "training": value, "base": e.base_value,
                "status": status(self.skater, e, self.catalog, self.rules) if value else "new" if ok else "locked",
                "status_text": spins.level_name(value) if value or ok else "Locked",
                "limit": spin_ceiling(self.skater, e, self.rules, natural=True), "trainable": ok, "reason": why, "hands": ""}

    def _combo_row(self, e) -> dict:
        ok, why = can_train_combo(self.skater, e, self.rules)
        return {"code": f"+{e.code}", "name": f"{e.name} after another jump", "training": combo_training(self.skater, e), "base": e.base_value,
                "status": combo_status(self.skater, e, self.rules), "limit": 100, "trainable": ok, "reason": why,
                "hands": self.rules.jump_patterns.get(e.code, "")}

    def capabilities(self) -> dict:
        """Every ladder as rows of cells, for the capability table."""
        s = self.skater
        families: dict[tuple, object] = {}
        for e in self.catalog.values():
            families.setdefault((e.type, e.family), e)
        jumps, others = [], []
        spin_rows = [r for r in self.elements("spin") if "status_text" in r]
        for (kind, family), e in families.items():
            if e.is_leveled_spin:
                continue
            cells = {r.rank: {"code": r.code, "training": training(s, r), "status": status(s, r, self.catalog, self.rules),
                              "limit": ceiling(s, r, self.rules)} for r in ladder(e, self.catalog)}
            row = {"family": family, "name": e.name.split(" Level")[0].replace(" (Base)", "").replace("Single ", ""),
                   "cells": [cells.get(k) for k in ((1, 2, 3, 4) if kind is ElementType.JUMP else range(5))]}
            (jumps if kind is ElementType.JUMP else others).append(row)
        combos = []
        for (kind, family), e in families.items():
            if kind is ElementType.JUMP:
                cells = {r.rank: {"code": f"+{r.code}", "training": combo_training(s, r), "status": combo_status(s, r, self.rules),
                                  "limit": combo_ceiling(s, r, self.rules)} for r in ladder(e, self.catalog)}
                combos.append({"family": f"+{family}", "cells": [cells.get(k) for k in (1, 2, 3, 4)]})
        return {"jumps": jumps, "others": others, "spins": spin_rows, "combos": combos}

    def calendar_view(self) -> list[dict]:
        """Every event of the season in her category, with her entry and result."""
        return season_plan.season_view(self.career, self.calendar, self.events)

    def plan_view(self, message: str = "") -> dict:
        c = self.career
        return {"season": c.season_label(), "category": c.category, "week": c.week, "ready": c.plan_ready, "message": message,
                "olympics": season_plan.olympic_note(c, self.calendar),
                "off_season_until": self.calendar["off_season_until"], "events": self.calendar_view(),
                "competitions": sum(row["entered"] for row in self.calendar_view()), **self._funds_view()}

    def _funds_view(self) -> dict:
        fees = season_plan.planned_fees(self.career, self.calendar, self.events)
        return {"funds": money(self.career.club.funds), "planned_fees": money(fees), "fees_too_high": fees > self.career.club.funds}

    def club(self) -> dict:
        """The club's money: funds, and income and expenses by season."""
        c = self.career
        view = club_view(c.club)
        for s in view["seasons"]:
            s["label"] = c.season_label(s["season"])
        return {**view, **self._funds_view(), "scouting_closed": scouting.search_state(c, self.calendar), "skater": self.skater.name,
                "alumni": scouting.alumni_view(c)}

    def buy_upgrade(self, area: str) -> dict:
        c = self.career
        return self._attempt(lambda: buy_upgrade(c.club, area, c.season, c.week), self.club)

    @staticmethod
    def _attempt(action, view) -> dict:
        """Do something the club may not be able to pay for, then show the screen again."""
        try:
            return {"message": action(), "ok": True, **view()}
        except ValueError as problem:
            return {"message": str(problem), "ok": False, **view()}

    # -- choreography and costumes

    def preparation(self, segment: str) -> dict:
        """One program's choreography, costume and what the club could buy for it."""
        c = self.career
        return choreography.preparation_view(c.club, self.skater, self.skater.programs[segment], c.season, c.is_off_season(self.calendar))

    def commission(self, segment: str, tier: str) -> dict:
        c = self.career
        return self._attempt(lambda: choreography.commission(c.club, self.skater.programs[segment], tier, c.season, c.week,
                                                             c.is_off_season(self.calendar), self.rng), lambda: self.preparation(segment))

    def refresh_program(self, segment: str) -> dict:
        c = self.career
        return self._attempt(lambda: choreography.refresh(c.club, self.skater.programs[segment], c.season, c.week),
                             lambda: self.preparation(segment))

    def buy_costume(self, segment: str, tier: str, colour: str) -> dict:
        c = self.career
        return self._attempt(lambda: choreography.buy_costume(c.club, self.skater, self.skater.programs[segment], tier, colour, c.season, c.week),
                             lambda: self.preparation(segment))

    def wear(self, segment: str, index: int | None) -> dict:
        choreography.wear(self.skater, self.skater.programs[segment], index)
        return self.preparation(segment)

    # -- the next skater

    def candidates(self) -> list[dict]:
        """This season's recruits, for the club's off-season search."""
        c, rows = self.career, []
        for x in scouting.candidates(c, self.catalog, self.rules, self.calendar, self.names, self.rng):
            skater = skater_from_dict(x["skater"])
            rows.append({**self.skater_view(skater), "category": recommended_category(skater.age), "fee": money(x["fee"]),
                         "affordable": c.club.funds >= x["fee"]})
        return rows

    def retire(self) -> dict:
        """Ends her career; the week screen then only leads to her farewell and the candidates."""
        scouting.retire(self.career)
        return self.farewell()

    def candidate_search(self) -> dict | None:
        """What three others would cost, once her predecessor has retired; None before that."""
        c, cost = self.career, scouting.refresh_cost()
        return {"cost": money(cost), "affordable": c.club.funds >= cost, "funds": money(c.club.funds)} if c.retired else None

    def refresh_candidates(self) -> dict:
        c = self.career
        return self._attempt(lambda: scouting.refresh(c, self.catalog, self.rules, self.calendar, self.names, self.rng), dict)

    def farewell(self) -> dict:
        """Her whole career in one view, also shown before she decides."""
        c, r = self.career, self.record()
        return {**r, "name": self.skater.name, "age": self.skater.age, "club": c.club.name, "retired": c.retired,
                "years": len(r["seasons"]), "off_season": c.is_off_season(self.calendar),
                "injury": self.skater.injury["name"] if ends_career(self.skater) else ""}

    def sign(self, index: int, name: str = "") -> dict:
        """She joins, and the current skater retires."""
        return self.week(scouting.sign(self.career, index, self.calendar, self.rules, self.rng, name))

    def plan_set(self, event_id: str, wanted: bool) -> dict:
        """Enter (or aim for) an event, or take it out of the plan."""
        try:
            season_plan.set_entry(self.career, event_id, wanted, self.calendar, self.events)
        except ValueError as problem:
            return self.plan_view(str(problem))
        return self.plan_view()

    def plan_answer(self, event_id: str, accept: bool) -> dict:
        """Answer a Grand Prix invitation."""
        try:
            season_plan.answer_invitation(self.career, event_id, accept, self.calendar, self.events)
        except ValueError as problem:
            return self.plan_view(str(problem))
        return self.plan_view()

    def plan_confirm(self) -> dict:
        self.career.plan_ready = True
        return self.week()

    def rivals(self) -> list[dict]:
        """Opponents she has met at least twice, from the events they shared."""
        return rivals_view(self.career.rivals, self.career.retired_rivals, self.events)

    def record(self) -> dict:
        """Medals, best scores, achievements and results of every season."""
        c = self.career
        return {**career_record(c.history, c.season_label, self.events), "reputation": self.skater.reputation,
                "reputation_limit": self.rules.reputation["category_limit"][c.category], "level": CATEGORY_LABELS[c.category]}

    # ------------------------------------------------------------ programs

    def program(self, segment: str) -> dict:
        s, p = self.skater, self._program(segment)
        rows = []
        spec = get_segment_rules(self.current_category, self.season, segment)
        bonus = bonus_positions(p.elements, self.catalog, spec)
        calls = program_calls(p, self.catalog, self.current_category, self.season)
        skated = iter(range(len(p.elements)))
        for row in program_rows(p, self.catalog, spec):
            place = {"place": row.place.label if row.place else "", "fits": self._fits(row.place)}
            if row.code is None:
                rows.append({**place, "code": None})
                continue
            i, code = next(skated), row.code
            parts = parse_element(code, self.catalog)
            rows.append({**place, "code": code, "training": [shown_training(s, x, n > 0) for n, x in enumerate(parts)],
                         "status": [combo_status(s, x, self.rules) if n else status(s, x, self.catalog, self.rules)
                                    for n, x in enumerate(parts)],
                         "bonus": i in bonus, "notes": calls[i].notes if calls else [], "full": calls[i].full if calls else True})
        return {"segment": segment, "name": SEGMENT_NAMES[segment], "elements": rows, "category": self.current_category,
                "available_segments": list(segments_for_category(self.current_category)),
                "season": self.season,
                "rule_spec": spec, "draft": p is self.draft,
                "base": planned_base(p, self.catalog, self.current_category, self.season),
                "familiarity": p.familiarity, "choreo": p.choreo_quality,
                "problems": program_problems(p, self.catalog, self.rules, self.current_category, self.season),
                "warnings": program_warnings(p, s, self.catalog, self.rules)}

    @staticmethod
    def _fits(place) -> str:
        """What an empty place takes, as codes: "FCSp or FSSp"."""
        return " or ".join(place.families) if place and place.families and place.kind is ElementType.SPIN else ""

    def program_choices(self, segment: str, index: int, picked: list | None = None) -> dict:
        """What may go in one place of the program (`index` counts empty places
        too), after the jumps of a combination `picked` so far."""
        spec = get_segment_rules(self.current_category, self.season, segment)
        rows = program_rows(self._program(segment), self.catalog, spec)
        place = rows[index].place
        options = choices(place, self.catalog, list(picked or []))
        if place.kind is ElementType.SPIN:  # one row per spin, at the level she has (or the highest that counts here)
            allowed = {e.family: e.code for e in spins.one_per_spin(self.skater, options, self.catalog)}
            return {"place": place.label, "min_jumps": 1, "max_jumps": 1, "place_max": 1,
                    "rows": [{**r, "code": allowed[f], "label": allowed[f]} for r in self.elements("spin")
                             if (f := self.catalog[r["code"]].family) in allowed]}
        allowed = {e.code for e in options}
        return {"place": place.label, "min_jumps": place.min_jumps, "max_jumps": most_jumps(rows, index, spec),
                "place_max": place.max_jumps,
                "rows": [{**self._combo_row(e), "code": e.code, "label": f"+{e.code}"} for e in self.catalog.values() if e.code in allowed]
                if picked else [r for r in self.elements(place.kind.value) if r["code"] in allowed]}

    def program_edit(self, segment: str, op: str, index: int, code: str | None = None, to: int | None = None) -> dict:
        """op: 'set' (index, code), 'clear' (index), 'move' (index, to). `index`
        counts empty places too. Changing elements costs familiarity; moving doesn't."""
        p = self._program(segment)
        spec = get_segment_rules(self.current_category, self.season, segment)
        if op == "move":
            move_row(p, index, to, self.catalog, spec)
        elif op in ("set", "clear"):
            if op == "set":
                parse_element(code, self.catalog)  # raises for unknown elements
            set_row(p, index, code if op == "set" else None, self.catalog, spec)
            if p is not self.draft:  # a new program starts unfamiliar anyway
                edit_familiarity(p, self.rules)
        else:
            raise ValueError(f"Unknown edit: {op}")
        return self.program(segment)

    def program_check(self) -> list[str]:
        """Rule problems and unlearned elements in both programs (before skating)."""
        issues = self._rule_problems()
        for segment in segments_for_category(self.current_category):
            issues += [f"{SEGMENT_NAMES[segment]}: {x}" for x in
                       program_warnings(self.skater.programs[segment], self.skater, self.catalog, self.rules)]
        return issues

    # ------------------------------------------------------------ the week

    def _end_week(self, reports: list[str]) -> dict:
        news = self.career.finish_week(self.calendar, self.rules, self.rng)
        news += season_plan.advance(self.career, self.calendar, self.events, self.rng)
        return self.week(news, reports)

    def _check_healthy(self, attribute: str = "") -> None:
        if why := blocked(self.skater, attribute):
            raise ValueError(f"{why}.")

    def _end_session(self, report: str, kind: str) -> dict:
        """A training session is over; after the last one the week is too."""
        if not self.career.can_train(self.calendar):
            raise ValueError("No training in a competition week.")
        if not self.career.finish_session(report, self.rules, kind, self.rng):
            return self.week()
        return self._end_week(self.career.sessions)

    def attributes(self) -> list[dict]:
        """The sessions aimed at an attribute, for the training screen."""
        s, rows, repeats = self.skater, [], self.career.program_freshness() < 1
        for name, x in self.rules.training["attributes"].items():
            rows.append({"id": name, "label": x["label"], "about": x["about"], "attribute": name.replace("_", " "),
                         "also": [k.replace("_", " ") for k in x["also"]],
                         "current": s.stat(name), "potential": s.potential_of(name), "trainable": can_train_attribute(s, name, self.rules) and not blocked(s, name), "injured": bool(blocked(s, name)),
                         "at_limit": s.stat(name) >= s.potential_of(name), "rare_limit": "limit_chance" in x,
                         "held_back": repeats and name in self.rules.training["program_attributes"],
                         "limit_left": int(limit_room(s, name, self.rules))})
        return rows

    def train(self, code: str) -> dict:
        """`code`: an element, or "+2T" for that jump in combination."""
        self._check_healthy()
        element = self.catalog[code.lstrip("+")]
        if code.startswith("+"):
            ok, why = can_train_combo(self.skater, element, self.rules)
            if not ok:
                return {"error": f"She can't train {code} now: {why}."}
            return self._end_session(train_combo(self.skater, element, self.catalog, self.rules, self.rng,
                                                 training_boost(self.career.club, element.stat)), "jump")
        ok, why = can_practise(self.skater, element, self.catalog, self.rules)
        if not ok:
            return {"error": f"She can't train {code} now: {why}."}
        return self._end_session(train_element(self.skater, element, self.catalog, self.rules, self.rng,
                                               training_boost(self.career.club, element.stat), fresh=self.career.program_freshness()),
                                 "jump" if element.is_jump else "element")

    def train_attribute(self, name: str) -> dict:
        self._check_healthy(name)
        if not can_train_attribute(self.skater, name, self.rules):
            return {"error": "She has gone as far as she can there."}
        return self._end_session(train_attribute(self.skater, name, self.rules, self.rng,
                                                 training_boost(self.career.club, name), self.career.program_freshness()),
                                 attribute_kind(name, self.rules))

    def run_through(self, segment: str) -> dict:
        self._check_healthy()
        return self._end_session(run_through(self.skater, self.skater.programs[segment], self.rules, self.rng), "run_through")

    def rest(self) -> dict:
        return self._end_session(rest(self.skater, self.rules, self.rng), REST)

    def withdraw(self) -> dict:
        return self._end_week(["Withdrawn. " + rest(self.skater, self.rules, self.rng, self.rules.training["sessions_per_week"])])

    # ------------------------------------------------------------ competition

    def start_competition(self, event_id: str | None = None) -> dict:
        if self.quick is None:
            self._check_healthy()
            event_id = self.career.competition_this_week(self.calendar)
            if not can_enter(self.career.club, event_id):
                raise ValueError("The club can't pay the entry fee.")
        else:
            update_condition(self.quick, self.rules)
        self.event_id = event_id
        event = self.events[event_id]
        self.comp = Competition(event, self.skater, self.catalog, self.rules, None, self.names, self.rng, self.current_category, self.season,
                                self.career.rivals if self.quick is None else None, self.career.week if self.quick is None else 14)
        if self.current_category == "novice":
            return self._start_segment("free")
        return self._start_segment("short")

    def _start_segment(self, segment: str) -> dict:
        self.segment = segment
        self.steps = self.comp.skate_steps(segment)
        self.last = None
        view = self._advance(lambda: next(self.steps))
        view["segment_start"] = {"segment": segment, "name": SEGMENT_NAMES[segment], "event": self.comp.event.name, "category": self.current_category,
                                 "condition": self.skater.condition, "nerves": self._nerves(), "carried": self.comp.carried(segment), "feeling": feeling(self.comp.days[segment], self.rules),
                                 "mentality": self.skater.stat("mentality"), "mentality_needed": mentality_needed(self.comp.event, self.current_category, self.rules),
                                 "condition_mod": condition_modifier(self.skater.condition, self.rules)}
        return view

    def _nerves(self) -> str:
        factor = nerves_factor(self.skater.composure, self.rules) * nerves_boost(self.comp.pressure, self.rules)
        return "nervous" if factor >= 1.25 else "calm" if factor <= 0.75 else ""

    def answer(self, payload: dict | None = None) -> dict:
        payload = payload or {}
        request = self.request
        if isinstance(request, AttemptRequest):
            response = self._attempt_from_page(request.task, payload)
        elif isinstance(request, DecideRequest):
            choice = payload.get("choice")
            response = choice if choice in request.options else default_choice(request.options)  # no answer: the default
            before = sum(t.time_limit for t in request.plan.planned)
            view = self._advance(lambda: self.steps.send(response))
            view["planned_shift"] = sum(t.time_limit for t in request.plan.planned) - before
            view["planned"] = [self._to_play(t) for t in request.plan.planned]
            view["choice"] = response
            return view
        else:
            response = None
        return self._advance(lambda: self.steps.send(response))

    def free_plan(self) -> dict:
        """The free skate between the segments, for the program editor (program_edit works as always)."""
        return {**self.program("free"), "situation": self.comp.situation()}

    def next_segment(self) -> dict:
        if self.segment == "short" and self.current_category != "novice":
            return self._start_segment("free")
        return self._finish_competition()

    def _finish_competition(self) -> dict:
        final = self.comp.standings("free")
        place = [e.is_player for e in final].index(True) + 1
        changed = self.comp.restore_programs()
        view = {"type": "competition_done", "event": self.comp.event.name, "place": place, "of": len(final),
                "total": self.comp.player.total, "standings": self._standings("free"),
                "earned": ["Her free skate is back to the program she came with."] if changed else []}
        if self.quick is None:
            record_event(self.career.rivals, [e.rival for e in final], self.comp.event, self.career.season)
            mileage = self.career.program_mileage(place, self.rules, self.rng)
            learned = self.career.learn_from(self.event_id, place, self.comp.player.total, self.comp.results, self.rules, self.rng)
            news = self.career.record(self.event_id, place, len(final), self.comp.player.total, self.comp.marks())
            competition_energy(self.skater, self.rules)
            earned = learned + news + mileage + season_plan.after_competition(self.career, self.event_id, self.calendar, self.events)
            view["earned"] += earned
            view["week"] = self._end_week([f"{self.comp.event.name}: placed {place} of {len(final)}.", *earned])
        self.comp = self.steps = self.request = None
        return view

    # -- turning requests into views and page answers into attempts

    def _advance(self, step) -> dict:
        try:
            self.request = step()
        except StopIteration as done:
            self.request = None
            return self._segment_done(done.value)
        view = self._view(self.request)
        if self.last is not None:
            view["last"], self.last = self.last, None
        return view

    def _task(self, t: ElementTask) -> dict:
        return {"code": t.code, "kind": t.kind.value, "layout": t.layout, "n_keys": t.n_keys,
                "time_limit": round(t.time_limit, 2), "consistency": round(t.consistency, 1), "part": t.part}

    def _to_play(self, t: ElementTask) -> dict:
        """A task with its buttons: "steps" to press, "changes" on the way and "hidden" ones (pad.py)."""
        steps = make_steps(t, self.rules, self.pad_rng)
        hidden = hide(steps, t, self.rules, self.pad_rng, overwhelmed(self.skater, self.comp.event, self.current_category, self.rules))  # never both: a change in the dark could not be seen
        return {**self._task(t), "steps": steps, "hidden": hidden,
                "changes": [] if hidden else surprises(steps, t, self.rules, self.pad_rng)}

    def _view(self, r) -> dict:
        if isinstance(r, ElementStart):
            return {"type": "element", "number": r.plan.number, "label": r.plan.label,
                    "kind": r.plan.parts[0].type.value, "planned": [self._to_play(t) for t in r.plan.planned],
                    "makeup": bool(r.plan.makeup), "bonus": r.plan.bonus}
        if isinstance(r, AttemptRequest):
            planned = r.plan.planned[r.j] if r.j < len(r.plan.planned) else None
            return {"type": "attempt", "j": r.j, "task": self._task(r.task),
                    "flow": round(r.task.consistency - planned.consistency, 1) if planned and r.j > 0 else 0,
                    "deadline_shift": round(r.task.time_limit - planned.time_limit, 2) if planned else r.task.time_limit,
                    "tag_on": r.plan.tagged_on and r.j == len(r.plan.parts) - 1}
        if isinstance(r, DecideRequest):
            labels = ["Space"] + [CHOICE_KEYS[o].upper() for o in r.options[1:]]
            kind = "makeup" if r.options[0] in (ADD, ADD_DOUBLE) else "rescue"
            return {"type": "decide", "j": r.j, "kind": kind, "seconds": self.rules.plan_b["decide_seconds"],
                    "landing": outcome_label(r.outcome, ElementType.JUMP),
                    "options": [{"id": o, "label": r.plan.option_text(r.j, o), "key": k} for o, k in zip(r.options, labels)]}
        if isinstance(r, ElementDone):
            e = r.executed
            return {"type": "element_done", "number": e.number, "planned": e.planned, "executed": e.executed,
                    "info": f"{e.info} {e.marks}".strip(), "notes": e.notes, "outcome": e.outcome.value, "base": e.base_value, "goe": e.goe,
                    "goe_value": e.goe_value, "score": e.score, "bonus": e.bonus}
        raise ValueError(f"unknown request {r!r}")

    def _attempt_from_page(self, task: ElementTask, data: dict) -> Attempt:
        """What the player did on the pad -> outcome, then the skater's landing roll."""
        if data.get("timed_out"):
            typed = Attempt(Outcome.FALL, 1.0, "time ran out")
        else:
            errors = int(data.get("errors", 0))
            used = float(data.get("elapsed", task.time_limit))
            typed = Attempt(outcome_for_errors(errors), min(1.0, used / task.time_limit), errors_note(errors))
        outcome, slip = landing_check(
            typed.outcome, task.consistency, task.kind, self.rules.luck_scale, self.rng,
            self.rules.capability["learned"], self.rules.landing_floor,
        )
        self.last = {"code": task.code, "typed": outcome_label(typed.outcome, task.kind), "typed_id": typed.outcome.value,
                     "outcome": outcome_label(outcome, task.kind), "outcome_id": outcome.value, "slip": slip,
                     "note": typed.note}
        return Attempt(outcome, typed.speed_ratio, f"{typed.note}; {slip}" if slip else typed.note)

    def _segment_done(self, result) -> dict:
        return {"type": "segment_done", "segment": result.segment, "name": SEGMENT_NAMES[result.segment], "category": self.current_category,
                "elements": [{"number": e.number, "executed": e.executed, "info": f"{e.info} {e.marks}".strip(), "notes": e.notes, "base": e.base_value,
                              "goe": e.goe, "goe_value": e.goe_value, "score": e.score, "bonus": e.bonus, "execution": e.execution} for e in result.elements],
                "components": result.components, "carried": self.comp.carried(result.segment), "pcs_factor": result.pcs_factor, "tes": result.tes, "pcs": result.pcs,
                "deductions": result.deductions, "bonuses": result.bonuses, "rule_violations": missing_elements(result.elements, self.catalog, self.current_category, self.season, result.segment), "total": result.total, "standings": self._standings(result.segment),
                "last": self.last}

    def _standings(self, after: str) -> list[dict]:
        rows = []
        for i, e in enumerate(self.comp.standings(after), 1):
            rows.append({"place": i, "name": e.name, "club": e.club, "short": e.short, "free": e.free,
                         "short_place": self.comp.segment_place(e, "short"), "free_place": self.comp.segment_place(e, "free"),
                         "total": e.total, "you": e.is_player,
                         "met": e.rival.met if e.rival else 0, "ahead": e.rival.losses if e.rival else 0})
        return rows
