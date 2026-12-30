# Figure Skater RPG

A figure skating coach game in Python: terminal version plus a browser version (Pyodide).
The owner plans in Markdown (often with ChatGPT); Claude checks the plan against the code and builds it.

## Read first

- `docs/README.md`: which document holds what, and how planning hands over to coding.
- `docs/DESIGN.md`: what is built, known issues, open questions.
- The spec for the area you are changing (`docs/*_SPEC.md`). `ATHLETE_DEVELOPMENT_SPEC.md`
  section 15 has implementation status and section 16 the decisions log (D-numbers), which
  overrides older text.

A spec describes the intended design. Check the code before saying something is built.

## Commands

- Tests: `pip install -r requirements-dev.txt`, then `python -m pytest`
- Terminal game: `python -m skaterrpg` (`--auto --event nationals --seed 7` for a quick repeatable run)
- Browser game, from the repo root: `python -m http.server`, then open `/web/`

## Working rules

- Rules live in data files and pure functions; menu and web code only ask and display.
  `web/app.js` talks to the game only through `skaterrpg/webapi.py`.
- Tunable numbers go in `skaterrpg/data/`. Mark untested ones PROVISIONAL.
  Season rules per category are in `skaterrpg/competition_categories.py`.
- Never silently settle an item listed under "Open questions". Ask, or build it as
  configurable data and say so.
- Old saves must keep loading: raise `SAVE_VERSION` and add a migration in `career.py`
  when the save format changes.
- Build in small playable steps on a branch, with tests, one pull request per feature.
  Update the docs' status in the same pull request. Merging to `main` updates the live game.
- Women's singles only. No real skater names. Check ISU rule values against the official
  documents for the season, and cite them in the spec.
