"""Career screens: the week menu, training choices and the program editor.

Only asking and printing; the rules live in career.py, training.py,
capability.py and programs.py.
"""

from __future__ import annotations

import random

from . import season_plan
from .capability import can_practise
from .career import Career, save_career
from .club import can_enter, club_view, entry_fee, money
from .competition_categories import (CATEGORY_LABELS, get_segment_rules, program_problems, programs_for_category,
                                     season_id, segments_for_category)
from .data_loader import load_calendar, load_catalog, load_events, load_names, load_rules
from .layout import Row, choices, most_jumps, move_row, program_rows, set_row
from .models import ElementDef, Program, Rules, Skater
from .programs import program_warnings
from .records import career_record
from .rivals import rivals_view
from .scoresheet import SEGMENT_NAMES
from .scoring import bonus_positions
from .training import can_train_attribute, competition_energy, edit_familiarity, rest, run_through, train_attribute, train_element
from .ui import (
    choose,
    choose_category,
    describe_planned,
    pause,
    pick_element,
    pick_executor,
    pick_from,
    run_competition,
    show_capabilities,
)


class CareerScreens:
    def __init__(self, career: Career, rng: random.Random, auto: bool | None = None, no_live: bool = False):
        self.career = career
        self.rng = rng
        self.auto = auto
        self.no_live = no_live
        self.rules: Rules = load_rules()
        self.catalog: dict[str, ElementDef] = load_catalog()
        self.calendar = load_calendar()
        self.events = {e.id: e for e in load_events()}

    @property
    def skater(self) -> Skater:
        return self.career.skater

    @property
    def season(self) -> str:
        return season_id(self.career.season_start_year)

    def pick_segment(self, prompt: str) -> str:
        """Short or free; Novice only has the free skate."""
        segments = segments_for_category(self.career.category)
        return segments[choose(prompt, [SEGMENT_NAMES[s] for s in segments])] if len(segments) > 1 else segments[0]

    def new_season_category(self) -> None:
        """Choose a category at the season boundary and rebuild the programs for it."""
        s, old = self.skater, self.skater.programs
        self.career.choose_category(choose_category(s))
        s.programs = programs_for_category(s, self.catalog, self.rules, self.career.category, self.season)
        for segment, program in s.programs.items():
            program.familiarity, program.choreo_quality = old[segment].familiarity, old[segment].choreo_quality

    # ------------------------------------------------------------ main loop

    def run(self) -> None:
        while True:
            if not self.career.category_locked:
                self.new_season_category()
            if not self.career.plan_ready:
                self.plan_season()
                self.career.plan_ready = True
                save_career(self.career)
            self.header()
            event_id = self.career.competition_this_week(self.calendar)
            if event_id:
                done = self.competition_week(event_id)
            else:
                done = self.training_week()
            if done is None:  # save and quit
                save_career(self.career)
                print("\nSaved. See you next week!")
                return
            if done:
                news = self.career.finish_week(self.calendar, self.rules, self.rng)
                news += season_plan.advance(self.career, self.calendar, self.events, self.rng)
                for line in news:
                    print(f"\n*** {line} ***")
                save_career(self.career)

    def header(self) -> None:
        c, s = self.career, self.skater
        phase = "Off-season" if c.is_off_season(self.calendar) else "Season"
        print("\n" + "=" * 68)
        print(f"  SEASON {c.season}  -  WEEK {c.week} of {self.calendar['season_weeks']}   {phase}   {CATEGORY_LABELS[c.category]}")
        print(f"  {s.name}   Energy {s.energy}   Stamina {s.stat('stamina')}   Condition {s.condition}   Club {money(c.club.funds)}")
        nxt = c.next_competition(self.calendar)
        if nxt:
            week, event_id = nxt
            when = "THIS WEEK" if week == c.week else f"in week {week} ({week - c.week} weeks away)"
            print(f"  Next competition: {self.events[event_id].name} {when}")
        print("=" * 68)
        if s.energy <= 30:
            print("  ! She is low on energy: competition consistency is lower and a bad week is more likely. Consider resting.")

    # ------------------------------------------------------------ weeks

    def training_week(self) -> bool | None:
        """True when the week is used up, None to save and quit."""
        t = self.rules.training
        options = [
            "Train an element",
            "Train an attribute (skating skills, musicality, performance, mental, fitness)",
            f"Program run-through (familiarity about +{t['run_through_familiarity']})",
            f"Rest (energy about +{t['energy']['rest']})",
            "Edit programs",
            "View capabilities",
            "Season plan and results",
            "Rivals",
            "Career record",
            "Club money",
            "Save and quit",
        ]
        done, total = len(self.career.sessions), t["sessions_per_week"]
        print(f"Training session {done + 1} of {total} this week. What will she do?")
        pick = choose("Choice", options)
        if pick == 0:
            return self.train_menu()
        if pick == 1:
            return self.attribute_menu()
        if pick == 2:
            segment = self.pick_segment("Which program?")
            return self.session_done(run_through(self.skater, self.skater.programs[segment], self.rules, self.rng))
        if pick == 3:
            return self.session_done(rest(self.skater, self.rules, self.rng))
        if pick == 4:
            self.edit_programs()
        elif pick == 5:
            show_capabilities(self.skater, self.catalog, self.rules)
            pause()
        elif pick == 6:
            self.plan_season()
        elif pick == 7:
            self.show_rivals()
        elif pick == 8:
            self.show_record()
        elif pick == 9:
            self.show_club()
        else:
            return None
        return False

    def competition_week(self, event_id: str) -> bool | None:
        event = self.events[event_id]
        print(f"COMPETITION WEEK: {event.name}. No training this week.")
        fee = entry_fee(event_id)
        pick = choose("Choice", [
            f"Compete at the {event.name} ({'entry fee ' + money(fee) if fee else 'free entry'})",
            "Withdraw (she rests instead)",
            "Edit programs",
            "View capabilities",
            "Season plan and results",
            "Rivals",
            "Save and quit",
        ])
        if pick == 0:
            if not can_enter(self.career.club, event_id):
                print(f"\nThe club has {money(self.career.club.funds)} and can't pay the entry fee of {money(fee)}.")
                pause()
                return False
            if not self.programs_ready():
                return False
            executor = pick_executor(self.rules, self.rng, self.auto, self.no_live)
            place, size, total = run_competition(self.skater, event, self.catalog, self.rules, executor, load_names(), self.rng,
                                                 self.career.category, self.season, self.career.rivals,
                                                 self.career.week, self.career.season)
            news = self.career.record(event_id, place, size, total)
            competition_energy(self.skater, self.rules)
            for line in news + season_plan.after_competition(self.career, event_id, self.calendar, self.events):
                print(f"\n*** {line} ***")
            pause()
            return True
        if pick == 1:
            print("\nWithdrawn. " + rest(self.skater, self.rules, self.rng, self.rules.training["sessions_per_week"]))
            return True
        if pick == 2:
            self.edit_programs()
        elif pick == 3:
            show_capabilities(self.skater, self.catalog, self.rules)
            pause()
        elif pick == 4:
            self.plan_season()
        elif pick == 5:
            self.show_rivals()
        else:
            return None
        return False

    def programs_ready(self) -> bool:
        """Warn about rule problems and untrained elements; ask to go anyway."""
        issues = []
        for segment in segments_for_category(self.career.category):
            program = self.skater.programs[segment]
            issues += [f"{SEGMENT_NAMES[segment]}: {p}" for p in
                       program_problems(program, self.catalog, self.rules, self.career.category, self.season)]
            issues += [f"{SEGMENT_NAMES[segment]}: {w}" for w in program_warnings(program, self.skater, self.catalog, self.rules)]
        if not issues:
            return True
        print("\nBefore you go:")
        for issue in issues:
            print(f"  ! {issue}")
        return choose("Skate anyway?", ["Yes, skate these programs", "No, go back"]) == 0

    # ------------------------------------------------------------ training

    def train_menu(self) -> bool:
        element = pick_element(self.skater, self.catalog, self.rules, "Train which element?")
        ok, why = can_practise(self.skater, element, self.catalog, self.rules)
        if not ok:
            print(f"\nShe can't train {element.code} now: {why}.")
            pause()
            return False
        return self.session_done(train_element(self.skater, element, self.catalog, self.rules, self.rng))

    def attribute_menu(self) -> bool:
        s, sessions = self.skater, self.rules.training["attributes"]
        names = list(sessions)
        pick = choose("Which one?", [f"{sessions[n]['label']:<16}{s.stat(n)}/{s.potential_of(n)}   {sessions[n]['about']}" for n in names]
                      + ["Back"])
        if pick == len(names):
            return False
        if not can_train_attribute(s, names[pick], self.rules):
            print("\nShe has gone as far as she can there.")
            return False
        return self.session_done(train_attribute(s, names[pick], self.rules, self.rng))

    def session_done(self, report: str) -> bool:
        """Show and note a training session. True when the week is used up."""
        print(f"\n{report}   (energy now {self.skater.energy})")
        return self.career.finish_session(report, self.rules)

    # ------------------------------------------------------------ calendar

    def plan_season(self) -> None:
        """Season calendar: enter events, set goals, answer invitations, see results."""
        c = self.career
        while True:
            rows = season_plan.season_view(c, self.calendar, self.events)
            print(f"\nSEASON {c.season} PLAN   {self.season}   {CATEGORY_LABELS[c.category]}")
            for r in rows:
                line = f"  Week {r['week']:>2}: {r['name']:<40}"
                if r["place"]:
                    line += f"placed {r['place']} of {r['of']}  ({r['total']:.2f})"
                else:
                    line += r["state_text"] or "-"
                print(line + ("   <- this week" if r["now"] else ""))
                if not r["past"] and not r["place"]:
                    print(f"           {r['how']}. {r['money']}")
            print(f"  Club funds {money(c.club.funds)}, entry fees of this plan {money(season_plan.planned_fees(c, self.calendar, self.events))}")
            options, actions = [], []
            for r in rows:
                if r["state"] == "invited" and not r["now"]:
                    options += [f"Accept the invitation to {r['name']}", f"Decline the invitation to {r['name']}"]
                    actions += [(season_plan.answer_invitation, r["id"], True), (season_plan.answer_invitation, r["id"], False)]
                elif r["can_change"]:
                    goal = "goal " if self.events[r["id"]].entry in season_plan.GOALS else ""
                    options.append(f"{'Remove' if r['chosen'] else 'Add'} {goal}{r['name']}")
                    actions.append((season_plan.set_entry, r["id"], not r["chosen"]))
            pick = choose("Plan", options + ["Done"])
            if pick == len(options):
                return
            rule, event_id, yes = actions[pick]
            try:
                rule(c, event_id, yes, self.calendar, self.events)
            except ValueError as problem:
                print(f"  ! {problem}")

    # ------------------------------------------------------------ rivals

    def show_rivals(self) -> None:
        rows = rivals_view(self.career.rivals, self.career.retired_rivals, self.events)
        print("\nRIVALS")
        if not rows:
            print("  Nobody yet: skaters she meets a second time show up here.")
        for r in rows[:20]:
            state = "retired" if r["retired"] else f"{r['age']}, {CATEGORY_LABELS[r['category']]}"
            print(f"  {r['name']:<20}({state})  met {r['met']}x, you were ahead {r['ahead']}x"
                  f"   best: {r['best']['place']}. {r['best']['event']}")
        pause()

    # ------------------------------------------------------------ career record

    def show_record(self) -> None:
        c = self.career
        r = career_record(c.history, c.season, c.season_start_year, self.events)
        gold, silver, bronze = r["medals"]
        print(f"\nCAREER RECORD   {r['competitions']} competitions   gold {gold}, silver {silver}, bronze {bronze}"
              f"   reputation {self.skater.reputation}")
        for b in r["best"]:
            print(f"  Best {b['category']} score: {b['total']:.2f} at {b['event']} ({b['season']})")
        if r["achievements"]:
            print("\n  Achievements")
        for a in r["achievements"]:
            print(f"    {a['label']:<32} {a['event']} ({a['season']})")
        for s in r["seasons"]:
            print(f"\n  {s['label']}  {s['category']}")
            for x in s["results"]:
                print(f"    week {x['week']:>2}  {x['place']:>2}/{x['of']:<3} {x['total']:>7.2f}{' PB' if x['personal_best'] else '   '}  {x['event']}")
        pause()

    # ------------------------------------------------------------ club

    def show_club(self) -> None:
        v = club_view(self.career.club)
        print(f"\n{v['name'].upper()}   funds {v['funds']}")
        if not v["seasons"]:
            print("  No income or expenses yet.")
        for s in v["seasons"]:
            print(f"\n  Season {s['season']}: income {s['income']}, expenses {s['expenses']}, balance {s['balance']}")
            for r in s["rows"]:
                print(f"    week {r['week']:>2}  {r['amount']:>8}  {r['text']}")
        pause()

    # ------------------------------------------------------------ program editor

    def edit_programs(self) -> None:
        segment = self.pick_segment("Edit which program?")
        program = self.skater.programs[segment]
        spec = get_segment_rules(self.career.category, self.season, segment)
        while True:
            self.show_program(program)
            pick = choose("Change", ["Fill or change a place", "Empty a place", "Move an element", "Done"])
            if pick == 3:
                return
            rows = program_rows(program, self.catalog, spec)
            i = choose("Which place?", [self.row_name(r) for r in rows])
            if pick == 2:
                print("\nMove it to before which place?")
                rest_of = [r for k, r in enumerate(rows) if k != i]
                to = choose("Position", [self.row_name(r) for r in rest_of] + ["(the end)"])
                move_row(program, i, to, self.catalog, spec)
                continue
            if pick == 0 and rows[i].place is None:
                print("  There is no place for this element in the program. You can only empty it.")
                continue
            if pick == 1 and not rows[i].code:
                continue
            set_row(program, i, self.build_element(rows, i, spec) if pick == 0 else None, self.catalog, spec)
            edit_familiarity(program, self.rules)
            print(f"  Familiarity is now {program.familiarity} (a run-through session brings it back up).")

    @staticmethod
    def row_name(row: Row) -> str:
        return f"{row.place.label if row.place else 'No place for this':<24} {row.code or '(empty)'}"

    def show_program(self, program: Program) -> None:
        print(f"\n{SEGMENT_NAMES[program.segment].upper()}   familiarity {program.familiarity}   "
              f"choreography {program.choreo_quality}")
        bonus = bonus_positions(program.elements, self.catalog,
                                get_segment_rules(self.career.category, self.season, program.segment))
        skated = iter(range(len(program.elements)))
        spec = get_segment_rules(self.career.category, self.season, program.segment)
        for n, row in enumerate(program_rows(program, self.catalog, spec), 1):
            line = "(empty)"
            if row.code:
                line = describe_planned(row.code, self.skater, self.catalog, self.rules)
                line += "   x1.1 bonus" if next(skated) in bonus else ""
            print(f"  {n:>2}. {row.place.label if row.place else 'No place for this':<24} {line}")
        for problem in program_problems(program, self.catalog, self.rules, self.career.category, self.season):
            print(f"  ! Rule: {problem}")
        for warning in program_warnings(program, self.skater, self.catalog, self.rules):
            print(f"  ! {warning}")

    def build_element(self, rows: list[Row], index: int, spec: dict) -> str:
        """Pick what goes in one place; only elements that belong there are offered."""
        place = rows[index].place
        size = most_jumps(rows, index, spec)
        if size > place.min_jumps:
            size = place.min_jumps + choose("How many jumps?", ["One jump", "Two jumps", "Three jumps"][place.min_jumps - 1:size])
        picked: list[str] = []
        for n in range(size):
            prompt = place.label if size == 1 else f"Jump {n + 1} of {size}"
            options = choices(place, self.catalog, picked)
            picked.append(pick_from(place.kind, self.skater, self.catalog, self.rules, prompt, options).code)
        return "+".join(picked)
