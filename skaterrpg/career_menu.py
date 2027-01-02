"""Career screens: the week menu, training choices and the program editor.

Only asking and printing; the rules live in career.py, training.py,
capability.py and programs.py.
"""

from __future__ import annotations

import random

from . import season_plan
from .capability import can_practise, can_train_combo
from .career import Career, save_career
from . import choreography, scouting, season_programs
from .club import buy_upgrade, can_enter, club_view, entry_fee, money, training_boost
from .competition_categories import (CATEGORY_LABELS, get_segment_rules, program_problems,
                                     planned_base, season_id, segments_for_category)
from .data_loader import load_calendar, load_catalog, load_names, load_rules, skater_from_dict
from .injuries import REST, attribute_kind, blocked, injury_view, risk_warning
from .layout import Row, choices, most_jumps, move_row, program_rows, set_row
from .models import ElementDef, Program, Rules, Skater
from .programs import program_warnings
from .records import career_record
from .rivals import rivals_view
from .scoresheet import SEGMENT_NAMES
from .scoring import bonus_positions
from .training import can_train_attribute, competition_energy, edit_familiarity, rest, run_through, train_attribute, train_combo, train_element
from .ui import (
    ask_name,
    choose,
    choose_category,
    describe_planned,
    pause,
    pick_combo_jump,
    pick_element,
    pick_executor,
    pick_from,
    run_competition,
    show_capabilities,
)


def _change(points: float | None) -> str:
    return "" if points is None else f" ({points:+.1f})"


class CareerScreens:
    def __init__(self, career: Career, rng: random.Random, auto: bool | None = None, no_live: bool = False):
        self.career = career
        self.rng = rng
        self.auto = auto
        self.no_live = no_live
        self.rules: Rules = load_rules()
        self.catalog: dict[str, ElementDef] = load_catalog()
        self.base_calendar = load_calendar()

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
        self.career.choose_category(choose_category(self.skater))
        news = season_programs.open_programs(self.career, self.catalog, self.rules)
        for line in news + season_plan.open_season(self.career, self.calendar, self.events):
            print(f"\n*** {line} ***")

    def season_programs(self) -> None:
        """Keep each program, or design a new one and pay for its choreography."""
        c = self.career
        for segment in segments_for_category(c.category):
            self.show_program(self.skater.programs[segment])
            pick = choose(f"Her {SEGMENT_NAMES[segment].lower()} this season", ["Keep it", "New program, starting from this layout",
                                                                               "New program, starting from a suggested layout"])
            if pick == 0:
                continue
            new = season_programs.draft(c, segment, self.catalog, self.rules, "suggested" if pick == 2 else "current")
            self.edit_program(segment, new)
            while True:
                preseason = c.is_off_season(self.calendar)
                tiers = choreography.preparation_view(c.club, self.skater, new, c.season, preseason)["tiers"]
                pick = choose(f"Choreography (funds {money(c.club.funds)})",
                              [f"{t['label']}: {t['cost']}, quality {t['low']}-{t['high']}" for t in tiers] + ["Keep the old program after all"])
                if pick == len(tiers):
                    break
                try:
                    print("  " + season_programs.adopt(c, new, tiers[pick]["id"], preseason, self.rng))
                    break
                except ValueError as problem:
                    print(f"  ! {problem}")

    @property
    def calendar(self) -> dict:
        return self.career.calendar(self.base_calendar)

    @property
    def events(self) -> dict:
        return self.career.events()

    # ------------------------------------------------------------ main loop

    def run(self) -> None:
        while True:
            if self.career.retired:
                try:
                    self.recruit_menu()
                except ValueError as problem:  # too expensive: choose again
                    print(f"  ! {problem}")
                continue
            if not self.career.category_locked:
                self.new_season_category()
            if not self.career.programs_ready:
                self.season_programs()
                self.career.programs_ready = True
                save_career(self.career)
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
        print(f"  {c.season_label()}  -  WEEK {c.week} of {self.calendar['season_weeks']}   {phase}")
        print(f"  {s.name}   Energy {s.energy}   Stamina {s.stat('stamina')}   Condition {s.condition}   Club {money(c.club.funds)}")
        nxt = c.next_competition(self.calendar)
        if nxt:
            week, event_id = nxt
            when = "THIS WEEK" if week == c.week else f"in week {week} ({week - c.week} weeks away)"
            print(f"  Next competition: {self.events[event_id].name} {when}")
        print("=" * 68)
        if injury := injury_view(s):
            print(f"  ! Injured: {injury['name']} ({injury['severity']}), {injury['text']}. She can only rest or do light sessions.")
        if risk := risk_warning(s, self.rules):
            print(f"  ! {risk}")
        if s.energy <= 30:
            print("  ! She is low on energy: her condition is poor and she skates worse. Consider resting.")

    # ------------------------------------------------------------ weeks

    def training_week(self) -> bool | None:
        """True when the week is used up, None to save and quit."""
        t = self.rules.training
        options = [
            "Train an element",
            "Train an attribute (jumping, spinning, footwork, skating skills, musicality, performance, mental, jump quality, fitness)",
            f"Program run-through (familiarity about +{t['run_through_familiarity']})",
            f"Rest (energy about +{t['energy']['rest']})",
            "Edit programs",
            "View capabilities",
            "Season plan and results",
            "Rivals",
            "Career record",
            "Club: money, upgrades, recruiting",
            "Choreography and costumes",
            "Save and quit",
        ]
        done, total = len(self.career.sessions), t["sessions_per_week"]
        print(f"Training session {done + 1} of {total} this week. What will she do?")
        pick = choose("Choice", options)
        if pick in (0, 2) and self.is_blocked():
            return False
        if pick == 0:
            return self.train_menu()
        if pick == 1:
            return self.attribute_menu()
        if pick == 2:
            segment = self.pick_segment("Which program?")
            return self.session_done(run_through(self.skater, self.skater.programs[segment], self.rules, self.rng), "run_through")
        if pick == 3:
            return self.session_done(rest(self.skater, self.rules, self.rng), REST)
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
            self.club_menu()
        elif pick == 10:
            self.prepare_program()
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
            if self.is_blocked():
                return False
            if not can_enter(self.career.club, event_id):
                print(f"\nThe club has {money(self.career.club.funds)} and can't pay the entry fee of {money(fee)}.")
                pause()
                return False
            if not self.programs_ready():
                return False
            executor = pick_executor(self.rules, self.rng, self.auto, self.no_live)
            place, size, total, marks, results = run_competition(self.skater, event, self.catalog, self.rules, executor, load_names(), self.rng,
                                                 self.career.category, self.season, self.career.rivals,
                                                 self.career.week, self.career.season, self.adjust_free)
            mileage = self.career.program_mileage(place, self.rules, self.rng)
            learned = self.career.learn_from(event_id, place, total, results, self.rules, self.rng)
            news = self.career.record(event_id, place, size, total, marks)
            competition_energy(self.skater, self.rules)
            for line in learned + news + mileage + season_plan.after_competition(self.career, event_id, self.calendar, self.events):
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
        if choose("What kind of session?", ["An element", "A jump in combination (+2T, +3T...)"]) == 1:
            jump = pick_combo_jump(self.skater, self.catalog, self.rules, "Which jump, behind another one?")
            ok, why = can_train_combo(self.skater, jump, self.rules)
            if not ok:
                print(f"\nShe can't train +{jump.code} now: {why}.")
                pause()
                return False
            return self.session_done(train_combo(self.skater, jump, self.catalog, self.rules, self.rng,
                                                 training_boost(self.career.club, jump.stat)), "jump")
        element = pick_element(self.skater, self.catalog, self.rules, "Train which element?")
        ok, why = can_practise(self.skater, element, self.catalog, self.rules)
        if not ok:
            print(f"\nShe can't train {element.code} now: {why}.")
            pause()
            return False
        return self.session_done(train_element(self.skater, element, self.catalog, self.rules, self.rng,
                                               training_boost(self.career.club, element.stat), fresh=self.career.program_freshness()),
                                 "jump" if element.is_jump else "element")

    def attribute_menu(self) -> bool:
        s, sessions = self.skater, self.rules.training["attributes"]
        names = list(sessions)
        held_back = self.rules.training["program_attributes"] if self.career.program_freshness() < 1 else []
        pick = choose("Which one?", [f"{sessions[n]['label']:<16}{s.stat(n)}/{s.potential_of(n)}   {sessions[n]['about']}"
                                      + ("  (grows less: she repeats a program)" if n in held_back else "") for n in names]
                      + ["Back"])
        if pick == len(names):
            return False
        if self.is_blocked(names[pick]):
            return False
        if not can_train_attribute(s, names[pick], self.rules):
            print("\nShe has gone as far as she can there.")
            return False
        return self.session_done(train_attribute(s, names[pick], self.rules, self.rng,
                                                 training_boost(self.career.club, names[pick]), self.career.program_freshness()),
                                 attribute_kind(names[pick], self.rules))

    def is_blocked(self, attribute: str = "") -> bool:
        """Say so if an injury keeps her from this."""
        why = blocked(self.skater, attribute)
        if why:
            print(f"\n{why}.")
            pause()
        return bool(why)

    def session_done(self, report: str, kind: str) -> bool:
        """Note and show a training session. True when the week is used up."""
        done = self.career.finish_session(report, self.rules, kind, self.rng)
        print(f"\n{self.career.sessions[-1]}   (energy now {self.skater.energy})")
        return done

    # ------------------------------------------------------------ calendar

    def plan_season(self) -> None:
        """Season calendar: enter events, set goals, answer invitations, see results."""
        c = self.career
        while True:
            rows = season_plan.season_view(c, self.calendar, self.events)
            print(f"\nSEASON PLAN   {c.season_label()}")
            if note := season_plan.olympic_note(c, self.calendar):
                print(f"  {note}")
            for r in rows:
                line = f"  Week {r['week']:>2}: {r['name']:<40}"
                if r["place"]:
                    line += f"placed {r['place']} of {r['of']}  ({r['total']:.2f})"
                else:
                    line += r["state_text"] or "-"
                print(line + ("   <- this week" if r["now"] else ""))
                if not r["past"] and not r["place"]:
                    print(f"           {r['how']}. {r['money']}. Asks for mentality {r['mentality']}" + (" (she is short)" if r['mentality_short'] else ""))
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
        r = career_record(c.history, c.season_label, self.events)
        gold, silver, bronze = r["medals"]
        print(f"\nCAREER RECORD   {r['competitions']} competitions   gold {gold}, silver {silver}, bronze {bronze}"
              f"   reputation {self.skater.reputation}")
        for m in r["majors"]:
            g, s, b = m["medals"]
            print(f"  {m['label']:<28}" + (f"best {m['best']:>2}   {m['starts']}x   gold {g}, silver {s}, bronze {b}" if m["starts"] else "-"))
        for b in r["best"]:
            print(f"  Personal best, {b['category']}: {b['total']:.2f} at {b['event']} ({b['season']})")
        if r["competitions"]:
            print("  Only international events count for personal and season bests.")
        if r["achievements"]:
            print("\n  Achievements")
        for a in r["achievements"]:
            print(f"    {a['label']:<32} {a['event']} ({a['season']})")
        for s in r["seasons"]:
            print(f"\n  {s['label']}" + (f"   season best {s['season_best']:.2f}" if s["season_best"] is not None else ""))
            for m in s["marks"]:
                print(f"    average {m['label']}  TES {m['tes']:.2f}{_change(m['tes_change'])}, PCS {m['pcs']:.2f}{_change(m['pcs_change'])}")
            for x in s["results"]:
                print(f"    week {x['week']:>2}  {x['place']:>2}/{x['of']:<3} {x['total']:>7.2f}{' PB' if x['personal_best'] else '   '}  {x['event']}"
                      + "".join(f"   {m['label']} TES {m['tes']:.2f}, PCS {m['pcs']:.2f}" for m in x["marks"]))
        pause()

    # ------------------------------------------------------------ club

    def club_menu(self) -> None:
        """Money, training upgrades and the search for the next skater."""
        c = self.career
        while True:
            print(f"\n{c.club.name.upper()}   funds {money(c.club.funds)}   club reputation {c.club.reputation} of 100")
            pick = choose("Club", ["Income and expenses", "Training upgrades", "Look for a new skater", "Former skaters", f"Retire {self.skater.name}", "Back"])
            try:
                if pick == 0:
                    self.show_club()
                elif pick == 1:
                    self.upgrade_menu()
                elif pick == 2:
                    if self.recruit_menu():
                        return
                elif pick == 3:
                    self.show_alumni()
                elif pick == 4:
                    if self.retire_menu():
                        return
                else:
                    return
            except ValueError as problem:
                print(f"  ! {problem}")

    def upgrade_menu(self) -> None:
        c = self.career
        while True:
            rows = club_view(c.club)["upgrades"]
            options = [f"{r['label']:<22} {r['level_name']} (+{r['bonus']}%)" + (f"   next: {r['next_name']} (+{r['next_bonus']}%) for {r['cost']}"
                       if r["cost"] else "   top level") for r in rows]
            print(f"\nTraining upgrades   funds {money(c.club.funds)}")
            pick = choose("Buy", options + ["Back"])
            if pick == len(rows):
                return
            print("  " + buy_upgrade(c.club, rows[pick]["id"], c.season, c.week))

    def retire_menu(self) -> bool:
        """True when she has retired."""
        c = self.career
        if choose(f"{self.skater.name}'s career will end for good, and the club signs its next skater"
                  f"{'' if c.is_off_season(self.calendar) else ', who starts next season'}. Sure?", ["Yes, retire her", "No"]) == 1:
            return False
        print(f"\n*** {scouting.retire(c)} Thank you for everything! ***")
        save_career(c)
        self.show_record()
        return True

    def recruit_menu(self) -> bool:
        """True when a new skater was signed."""
        c = self.career
        found = scouting.candidates(c, self.catalog, self.rules, self.calendar, load_names(), self.rng)
        for i, x in enumerate(found, 1):
            s = skater_from_dict(x["skater"])
            print(f"\n  {i}. {s.name}, {s.age}   signing fee {money(x['fee'])}\n     {s.blurb}")
            print("     " + "  ".join(f"{k.replace('_', ' ')} {s.stat(k)}/{s.potential_of(k)}" for k in s.stats))
        pick = choose("Sign", [x["skater"]["name"] for x in found] + ([f"See three others ({money(scouting.refresh_cost())})"] if c.retired else ["Nobody"]))
        if pick == len(found):
            if c.retired:
                print("  " + scouting.refresh(c, self.catalog, self.rules, self.calendar, load_names(), self.rng))
                save_career(c)
            return False
        if not c.retired and choose(f"{self.skater.name} will retire for good. Sure?", ["Yes, sign her", "No"]) == 1:
            return False
        name = ask_name("Her name", found[pick]["skater"]["name"])
        for line in scouting.sign(c, pick, self.calendar, self.rules, self.rng, name):
            print(f"\n*** {line} ***")
        save_career(c)
        return True

    def show_alumni(self) -> None:
        rows = scouting.alumni_view(self.career)
        print("\nFORMER SKATERS" if rows else "\nNo former skaters yet.")
        for a in rows:
            gold, silver, bronze = a["record"]["medals"]
            best = ", ".join(f"{b['category']} {b['total']:.2f}" for b in a["record"]["best"])
            print(f"  {a['name']}, retired at {a['age']}   gold {gold}, silver {silver}, bronze {bronze}   best: {best or '-'}")
        pause()

    def prepare_program(self) -> None:
        """Choreography and costume of one program."""
        c, s = self.career, self.skater
        program = s.programs[self.pick_segment("Which program?")]
        while True:
            v = choreography.preparation_view(c.club, s, program, c.season, c.is_off_season(self.calendar))
            worn = next((w["text"] for w in v["wardrobe"] if w["index"] == v["costume"]), "practice dress")
            print(f"\n{v['name'].upper()}   choreography {v['quality']} (can grow to {v['limit']})   familiarity {v['familiarity']}"
                  f"   costume: {worn}   funds {v['funds']}")
            if not v["preseason"]:
                print("  New choreography costs more during the season.")
            options = [f"New {t['label']} choreography (quality {t['low']}-{t['high']}, familiarity starts over): {t['cost']}" for t in v["tiers"]]
            pick = choose("Choice", options + [f"Refresh this choreography: {v['refresh']['cost']} {v['refresh']['why']}", "Buy a costume",
                                               "Change costume", "Back"])
            n = len(options)
            try:
                if pick < n:
                    print("  " + choreography.commission(c.club, program, v["tiers"][pick]["id"], c.season, c.week, v["preseason"], self.rng))
                elif pick == n:
                    print("  " + choreography.refresh(c.club, program, c.season, c.week))
                elif pick == n + 1:
                    tier = v["costume_tiers"][choose("Costume", [f"{t['label']}: {t['cost']}" for t in v["costume_tiers"]])]["id"]
                    colour = v["colours"][choose("Colour", [x["name"] for x in v["colours"]])]["name"]
                    print("  " + choreography.buy_costume(c.club, s, program, tier, colour, c.season, c.week))
                elif pick == n + 2:
                    index = choose("Wear", [w["text"] for w in v["wardrobe"]] + ["Practice dress"])
                    choreography.wear(s, program, index if index < len(v["wardrobe"]) else None)
                else:
                    return
            except ValueError as problem:
                print(f"  ! {problem}")

    def show_club(self) -> None:
        v = club_view(self.career.club)
        print(f"\nINCOME AND EXPENSES   funds {v['funds']}")
        if not v["seasons"]:
            print("  No income or expenses yet.")
        for s in v["seasons"]:
            print(f"\n  {self.career.season_label(s['season'])}: income {s['income']}, expenses {s['expenses']}, balance {s['balance']}")
            for r in s["rows"]:
                print(f"    week {r['week']:>2}  {r['amount']:>8}  {r['text']}")
        pause()

    # ------------------------------------------------------------ program editor

    def edit_programs(self) -> None:
        self.edit_program(self.pick_segment("Edit which program?"))

    def adjust_free(self, competition) -> None:
        """Between the segments she can still change what she does in the free, for this event only."""
        print(f"\n{competition.situation()}")
        self.show_program(self.skater.programs["free"])
        if choose("Her free skate", ["Keep it as planned", "Change it for this competition"]) == 1:
            self.edit_program("free")

    def edit_program(self, segment: str, draft: Program | None = None) -> None:
        """Her program, or a new one being designed (`draft`)."""
        program = draft or self.skater.programs[segment]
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
            if draft is not None:
                continue
            edit_familiarity(program, self.rules)
            print(f"  Familiarity is now {program.familiarity} (a run-through session brings it back up).")

    @staticmethod
    def row_name(row: Row) -> str:
        return f"{row.place.label if row.place else 'No place for this':<24} {row.code or '(empty)'}"

    def show_program(self, program: Program) -> None:
        print(f"\n{SEGMENT_NAMES[program.segment].upper()}   familiarity {program.familiarity}   "
              f"choreography {program.choreo_quality}   " + ("REPEATED: her components hardly grow with it   " if program.seasons else "") +
              f"planned base value {planned_base(program, self.catalog, self.career.category, self.season):.2f}")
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
            if picked:
                picked.append(pick_combo_jump(self.skater, self.catalog, self.rules, prompt, options).code)
                continue
            picked.append(pick_from(place.kind, self.skater, self.catalog, self.rules, prompt, options).code)
        return "+".join(picked)
