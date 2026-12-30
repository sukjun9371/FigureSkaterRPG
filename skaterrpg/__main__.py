"""Terminal front end:  python -m skaterrpg

    New career        recruit a random skater (pick her age or leave it to
                      chance), then go week by week: train, rest, edit
                      programs and compete through the season
    Continue career   load saves/career.json
    Quick competition one event with a starting skater, no saving

Only menus here (with ui.py and career_menu.py). All rules are in the other
modules, so a Pygame front end can later replace these files alone.
"""

from __future__ import annotations

import argparse
import random

from .career import SAVE_PATH, load_career, new_career, save_career
from .career_menu import CareerScreens
from .choreography import carry_over
from .competition_categories import DEFAULT_SEASON_START_YEAR, programs_for_category, season_id
from .data_loader import load_catalog, load_events, load_names, load_rules
from .recruitment import first_candidates, generate_skater
from .ui import choose, choose_category, pick_executor, run_competition, show_capabilities, show_skater


def ask_age(rules) -> int | None:
    """None for different ages."""
    low, high = rules.recruitment["ages"]
    while True:
        answer = input(f"\nHow old should she be? [{low}-{high}, Enter for different ages]: ").strip()
        if not answer:
            return None
        if answer.isdigit() and low <= int(answer) <= high:
            return int(answer)
        print(f"  Please type an age from {low} to {high}, or just press Enter.")


def pick_skater(rules, rng: random.Random):
    """Recruit: choose an age, then one of three skaters, or look for three others."""
    catalog = load_catalog()
    age = ask_age(rules)
    while True:
        found = first_candidates(age, rng, catalog, rules)
        for skater in found:
            show_skater(skater, rules)
        while True:
            pick = choose("\nWhich skater?", [f"{s.name}, {s.age}" for s in found] + ["Find three others", "Choose a different age"])
            if pick >= len(found):
                break
            skater = found[pick]
            what = choose(skater.name, ["Take her", "See her capabilities", "Back to all three"])
            if what == 1:
                show_capabilities(skater, catalog, rules)
                what = choose(skater.name, ["Take her", "Back to all three"])
            if what == 0:
                return skater
        if pick == len(found) + 1:
            age = ask_age(rules)


def quick_competition(args, rng: random.Random) -> None:
    catalog, rules, events = load_catalog(), load_rules(), load_events()
    if args.event:
        skater = generate_skater(17, rng, catalog=catalog, rules=rules)
        event = next(e for e in events if e.id == args.event)
        category = "senior"
    else:
        skater = pick_skater(rules, rng)
        category = choose_category(skater)
        events = [e for e in events if category in e.categories]
        print("\nWhich competition?")
        event = events[choose("Event", [f"{e.name}  ({e.level})" for e in events])]
    season = season_id(DEFAULT_SEASON_START_YEAR)
    skater.programs = programs_for_category(skater, catalog, rules, category, season)
    show_skater(skater, rules)
    executor = pick_executor(rules, rng, True if args.auto else None, args.no_live)
    run_competition(skater, event, catalog, rules, executor, load_names(), rng, category, season)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Figure Skater RPG")
    parser.add_argument("--auto", action="store_true", help="skip the key mini-game and roll dice")
    parser.add_argument("--event", help="quick competition at this event id (data/events.json), e.g. nationals")
    parser.add_argument("--seed", type=int, help="random seed, for repeatable runs")
    parser.add_argument("--no-live", action="store_true", help="type keys then Enter, without the live timer")
    args = parser.parse_args(argv)
    rng = random.Random(args.seed)

    print("=" * 68)
    print("  FIGURE SKATER RPG")
    print("=" * 68)

    if args.event:
        quick_competition(args, rng)
        return

    saved = load_career()
    options = ["New career"]
    if saved:
        options.append(f"Continue career  ({saved.skater.name}, {saved.season_label()}, week {saved.week})")
    options.append("Quick competition")
    pick = options[choose("Start", options)]

    if pick.startswith("Quick"):
        quick_competition(args, rng)
        return
    if pick.startswith("Continue"):
        career = saved
    else:
        if saved and choose("This replaces your saved career. Sure?", ["Yes, start over", "No"]) == 1:
            return main(argv)
        rules = load_rules()
        skater = pick_skater(rules, rng)
        career = new_career(skater, rules, rng, choose_category(skater))
        hers = skater.programs
        skater.programs = programs_for_category(skater, load_catalog(), rules, career.category,
                                                season_id(career.season_start_year))
        for segment, program in skater.programs.items():
            carry_over(hers[segment], program)
        save_career(career)
        print(f"\nCareer started. Saved to {SAVE_PATH}")
    CareerScreens(career, rng, True if args.auto else None, args.no_live).run()


if __name__ == "__main__":
    main()
