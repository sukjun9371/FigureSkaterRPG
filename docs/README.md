# Docs: start here

*For planning sessions (for example with ChatGPT) and coding sessions (with Claude).*

**The split:** the overall structure and design are planned in Markdown here in `docs/`;
the code is written by Claude from those documents. GitHub is the shared memory between
the two: whatever is merged into `main` is the current truth.

## The documents

| File | What it is | Who updates it |
|---|---|---|
| [`DESIGN.md`](DESIGN.md) | The whole game: vision, every system as built (with its numbers), history of decisions, known issues, open questions | Both: planning adds ideas and questions, coding updates "as built" |
| [`ATHLETE_DEVELOPMENT_SPEC.md`](ATHLETE_DEVELOPMENT_SPEC.md) | The athlete-development design spec. Section 15 = implementation status, section 16 = decisions log (D1-D56) | Planning writes the spec; coding records decisions and status |
| [`COMPETITION_CATEGORIES_SPEC.md`](COMPETITION_CATEGORIES_SPEC.md) | Novice/Junior/Senior eligibility, season selection, program formats, and category-specific program requirements | Planning writes the spec; coding validates rules and implements them |
| [`COMPETITION_EXECUTION_SPEC.md`](COMPETITION_EXECUTION_SPEC.md) | Jump execution outcomes, Plan B behavior, scoring/rule-evaluation boundaries, and AI Competitive Judgment | Planning writes the spec; coding audits and implements it |
| [`RIVAL_SIMULATION_SPEC.md`](RIVAL_SIMULATION_SPEC.md) | Recurring rivals: generation, careers, and when they are simulated. Section 10 = what is built | Planning writes the spec; coding implements it |
| [`CLUB_MANAGEMENT_SPEC.md`](CLUB_MANAGEMENT_SPEC.md) | Club reputation, finances, training investments, seasonal programs, recruitment direction, and deferred roster support | Planning writes the spec; coding implements it |
| [`../README.md`](../README.md) | How to play and how the code is organised | Coding |

The game itself: **https://sukjun9371.github.io/FigureSkaterRPG/** (phone or computer).

## How a planning session hands over to coding

1. **Read first:** `DESIGN.md` sections 2 (where we are), 5 (known
   issues) and 6 (open questions), and the relevant spec's implementation status,
   decisions, and open questions.
2. **Write the plan as Markdown in `docs/`:** either extend an existing spec, or add a
   new file for a new area.
3. **Make it buildable.** For each feature, say:
   - what the player does and sees (screens, choices, what happens next),
   - the rules, with rough numbers if you have them (they become provisional in
     the data files, easy to tune later),
   - what is decided and what is still open (keep an "Open questions" list; Claude
     won't treat open questions as decided),
   - the order you want things built in, in small playable steps.
4. **Put it on GitHub** (commit to a branch and open a pull request, or ask Claude to do
   it). Then tell Claude which file to implement.

## What Claude does with a plan

- Checks it against the code first and reports discrepancies or gaps, then goes through
  them with you one by one. Each answer is recorded as a new D-number in the decisions log.
- Builds it in small steps on a branch, with tests, marking new numbers PROVISIONAL.
- Plays it (terminal and browser) before handing over, updates `DESIGN.md` and the
  status table, then opens a pull request. Merging into `main` updates the live game.

## Conventions

- **Numbers live in data files** (`skaterrpg/data/*.json`, `elements.csv`), never only in
  the docs or the code. The docs name the file and key.
- **Decisions get a D-number** in the spec's decisions log, with a date. A later decision
  that changes an earlier one says so.
- **Real skating terms** (ISU element codes such as 3Lz, CCoSp4, StSq3) are used everywhere.
- **No real people or trademarked names** in the game's data; event names are placeholders.
