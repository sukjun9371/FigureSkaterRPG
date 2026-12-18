"""Terminal front end:  python -m skaterrpg

    New career        pick a skater, then go week by week: train, rest,
                      edit programs and compete through the season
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
from .data_loader import load_catalog, load_events, load_names, load_rules, load_skaters
from .ui import choose, pick_executor, run_competition, show_skater


def pick_skater(rules):
    skaters = load_skaters()
    print("\nChoose your skater:")
    for s in skaters:
        show_skater(s)
    return skaters[choose("\nSkater", [f"{s.name}  -  {s.blurb}" for s in skaters])]


def quick_competition(args, rng: random.Random) -> None:
    catalog, rules, events = load_catalog(), load_rules(), load_events()
    if args.event:
        skater = load_skaters()[0]
        event = next(e for e in events if e.id == args.event)
    else:
        skater = pick_skater(rules)
        print("\nWhich competition?")
        event = events[choose("Event", [f"{e.name}  ({e.level})" for e in events])]
    show_skater(skater, rules)
    executor = pick_executor(rules, rng, True if args.auto else None, args.no_live)
    run_competition(skater, event, catalog, rules, executor, load_names(), rng)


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
        options.append(f"Continue career  ({saved.skater.name}, season {saved.season} week {saved.week})")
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
        career = new_career(pick_skater(rules), rules, rng)
        save_career(career)
        print(f"\nCareer started. Saved to {SAVE_PATH}")
    CareerScreens(career, rng, True if args.auto else None, args.no_live).run()


if __name__ == "__main__":
    main()
