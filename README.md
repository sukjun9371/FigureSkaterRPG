# Figure Skater RPG

An original figure skating coach RPG, built step by step in Python.
You coach women's singles skaters, build their programs and send them to competitions.

So far: a **career mode** (pick a skater, train week by week, build her programs, compete
through a season) on top of a **competition engine** (short program and free skate against
a generated field, with an ISU-style score sheet).

## Play in the browser (phone or computer)

**https://sukjun9371.github.io/FigureSkaterRPG/** — the web version, made for phones in
portrait: six big buttons for your two thumbs (on a computer: W S X and O L .). The
first visit downloads the game engine (a few MB); after that it starts faster. Your
career is saved in that browser.

It runs the same Python rules as the terminal version, inside the browser (Pyodide).
The screens are in `web/`; `skaterrpg/webapi.py` is the bridge between them.

## Run it

Needs Python 3.10 or newer. No packages are needed to play.

```bash
git clone https://github.com/sukjun9371/FigureSkaterRPG.git
cd FigureSkaterRPG
python -m skaterrpg                  # menu: new career, continue career, quick competition
python -m skaterrpg --auto           # skip typing, roll dice for each element
python -m skaterrpg --event nationals --seed 7   # straight to one competition, repeatable
python -m skaterrpg --no-live        # old style: type the keys, then Enter
```

On Windows use `py -m skaterrpg` if `python` is not found.

## Career mode

**Recruit a random skater.** A new career starts with three skaters of random ages (6-19, mostly 10-14).
The game generates each one: a potential for each attribute (around 70 on average), strengths and
weaknesses, composure, and the age she started skating (mostly around 6). Then it
**plays out her childhood with the real training rules**, so what she can do fits her
age and talent: at 9 she typically has her singles and is starting doubles and spins;
by 15-16 most skaters have most triples. Finally she gets starter programs built from what she can do. You then choose an age-eligible competition category, and the program layout is adapted to that category. The game shows three such skaters to choose from. Like none of them? Look for three others. You can give your skater and your club a name of your own.

As your club grows more popular, recruits get more talented on average (club
reputation raises the average potential, up to +15 at full reputation). It shifts the
odds; it never guarantees a star. Club reputation grows at
the end of each season.

A season has 28 weeks. Weeks 1-7 are the **off-season**. The game saves every week to
`saves/career.json`.

**Season plan.** At the start of each season you choose her competitions. A week with a
competition she has entered has no training; any other week is a training week. You can
change the plan until the week before each event.

| Event | Who | How she gets in |
|---|---|---|
| Autumn Club Cup, Autumn Classic, Winter Open | everyone | register |
| Regional Championships | everyone | register; the top 6 go to Nationals |
| National Championships | everyone | from Regionals, a podium this season at the Autumn Classic or an international event, or a podium at last season's Nationals at the same level |
| Junior Grand Prix (2 events) | Junior | from the national qualifier: top 4 earn two events, 5th to 8th one |
| Grand Prix (2 events) | Senior | by invitation as soon as she qualifies, week 14 at the latest: 180+ at an international event this season or last, or top 12 at last season's Worlds |
| Junior and Senior Grand Prix Final | Junior / Senior | top 6 of the series standings |
| Challenger Series (1 to 4 a season) | Senior | register |
| International opens (1 to 3 a season) | Novice, Junior | register |
| Continental Championships | Senior | the top 3 at Nationals are selected |
| Olympic Winter Games, every fourth season | Senior | the top 2 at Nationals are selected |
| World Juniors / World Championships | Junior / Senior | the top 2 at Nationals are selected |

The number, names and weeks of the Challenger events and international opens change every season, and the Grand Prix weeks move a little. The weeks and all these numbers are in `data/calendar.json`. The Grand Prix rules are decided, the rest is provisional.

**Each training week has two sessions**, in any mix, also twice the same:

| Session | Effect |
|---|---|
| Train an element | + training % on that element, and a little of its attribute (Jumping, Spinning, Footwork or Artistry); energy -6 (jumps -8) |
| Train an attribute | Skating skills, Musicality, Performance (Artistry), Mental training or Fitness (Stamina), toward her potential, then slowly raising it (at most +10); energy -5 (fitness -8) |
| Train jumping, spinning or footwork overall | that attribute, toward her potential, and rarely the potential itself (at most +5); energy -8 / -6 / -6 |
| Program run-through | familiarity up to +8 for one program, less when she knows it well; polishes the choreography; energy -5 |
| Rest | energy +15 |
| *(competition week)* | compete (energy -15) or withdraw (= rest); **no training** |

Editing programs, viewing capabilities and the calendar don't use up the week.

**Energy and stamina.** Energy (0-100) is how ready she is to train or compete right
now: training and competing use it, rest restores it, and 6 comes back every week on
its own, and every season starts at 100. Energy alone decides her condition, from Great (90+) to Bad (under 30). A good
condition raises her consistency in competition and helps training a little, a bad one hurts both. Stamina is different: it is a
long-term attribute that only matters while she skates a program (late elements of the
free skate), and it doesn't change energy costs. So the off-season is the time to
build, and in season you juggle training, rest and events.

**Injuries.** Training can injure her: rarely while she is rested, more and more often the further it leaves her under 50 energy,
and most of all with jumps. She is then out for one to six weeks: only rest, mental training and
musicality, no competitions. A severe injury also costs her some of her jumps and spins,
and about 6 in 100 injuries end her career.

**No two sessions are alike.** Every session, rest included, can be a breakthrough or a
day when nothing works, and about one week in five brings a small surprise.

**Club money** pays the entry fees, and the top six of each competition win prize money. The
Club Cup, Regionals and Nationals are free to enter, so she can always compete. Now and then a donation
comes in, and a well-known skater is asked for advertisements. Spend the rest on:

- **Training upgrades** (Club): six areas, five levels, up to 20% more from each session. Permanent.
- **Choreography** (Programs): new choreography per program, or a yearly refresh of the one she has.
  With a program kept for another season, artistry, musicality, skating skills and choreography
  grow less (hardly at all if every program is repeated), so new programs are the way to a higher PCS.
- **Costumes** (Programs): mostly for the look.
- **The next skater** (Club): you can retire your skater at any time and then choose from three
  candidates, mostly 8 to 12 years old, or pay $200 to see three others. After the off-season, the new one starts with the next season. In the off-season you can also look
  at three candidates first; signing one of them ends your skater's career. The
  club keeps its money, upgrades, reputation and her record.

**Reputation** (0-100) grows with good placings, more at bigger events, and adds up to 1.0
to each component mark. **Career record** shows her medals, personal and season bests
(international events only), achievements and the results of every season. Seasons are named by her age and how long she has been at that
level, such as "Age 18 · Senior season 3".

**Current attributes and potential.** Each of the eight attributes (jumping, spinning,
skating skills, footwork, musicality, artistry, stamina, mentality) has a current value
and its own potential, shown as `Jumping 70/76`. The current value counts when she
skates; the potential sets how fast and how far she can learn. Growth slows close to her
potential. Most attributes with their own session can then still raise the potential
itself, by at most 10 points; for jumping, spinning and footwork that is rare, at most 5. Musicality and artistry shape the Presentation mark, and
mentality helps her recover from a bad landing inside a combination. All numbers are
provisional.

### Capabilities: talent + training

Every element has a **training %**. Its status:

| Status | Meaning |
|---|---|
| mastered | 85% or more |
| learned | 50% or more |
| learning | 1-49% |
| new | 0%, ready to start |
| locked | the rung below isn't learned yet: 3T needs 2T at 50%, level 4 steps need level 3 |

Jumps climb by rotation (1T, 2T, 3T, 4T), steps by level (Base to 4). A lower
rung is always at least as trained as the ones above it.

**Spins** are one skill each, with one mastery from 0 to 100%. Every 20% is a level:
Level 1 from 20%, Level 4 from 80%. A flying spin opens once its basic position is at
Level 2 (the flying combination needs the camel, sit and layback). A combination spin
can't be mastered further than her weakest basic spin. The spins in her programs always
have the level she can do now.

**Natural talent** for an element is its stat (jumping, spinning, footwork...) plus or
minus her strengths and weaknesses. Talent sets a **limit**: the most she can ever train
that element to. Elements harder than her talent (`difficulty` in `elements.csv`) get a
lower limit: `100 - (difficulty - talent) x 3`. E.g. a skater with jumping 70 can
train the 3A only to 55% and quads to about 40%; one with jumping 85 can reach 100% on
the 3A.

**Weekly gain** = base x talent/70 x room left under her limit (never below 25%, so the
last stretch doesn't crawl) x condition, +-25% random. The base depends on the element:
easier rotations and levels learn much faster.

| Element | Base gain | Weeks from 0% to 100% (average talent) |
|---|---|---|
| Single jump | 80 | 2-3 |
| 1A | 64 | 2-3 |
| Double jump | 48 | about 5 |
| 2A | 36 | about 6 |
| Triple jump | 24 | about 10 |
| 3A | 18 | about 13 |
| Quad jump | 12 | about 20 |
| Step: Base, L1, L2, L3, L4 | 105, 60, 46, 37, 37 | 1, 2, 3, 3, 3 |
| Spin, all levels together | 6 | about 20 (13 to Level 4) |

The 3A and quad times assume a skater talented enough for a limit of 100; at average talent (70) the 3A stops at 55% and quads at about 40%.

Energy does not change training gains for now (D7). All of these numbers are provisional.

### Building programs

Edit programs from the week menu: replace, add, remove or move elements, and build
jump combinations. Each element shows her training % and status. The program editor
shows the selected category's season rule baseline, validates the category-specific
structural requirements, and flags any details that still require official-rule
verification. Each change costs 5 familiarity; a run-through week brings it back.

In a Junior or Senior competition you can still change the free skate after the short, to play
it safe or go for more. The change counts for that competition only.

### Competition categories and execution

At recruitment, choose an age-eligible category using age on July 1: Novice, Junior, or
Senior. The choice is locked for the season and selected again at the next season
boundary. Novice skates Free Skate only; Junior and Senior skate Short Program + Free
Skate. The program editor shows the current season's rule baseline and flags details
that still require official-rule verification.

Each jump now records intended, attempted, and performed difficulty separately.
Technical calls are distinct: q (exactly one-quarter short), < (more than one-quarter
but less than one-half short), and << (at least one-half short). A pop performs a lower
jump without a rotation-call symbol. A fall is independent and can coexist with a
rotation call. The probability curve and q / < / << GOE treatment are game-balance
baselines, not official scoring formulas.

Plan B offers physically possible options without filtering them for program legality.
After the segment, the game evaluates the executed program and reports rule violations
without changing the score already earned. AI opponents use category-specific programs
and the same performance engine. Competitive Judgment affects AI decision quality
only; it is not an execution stat or a separate risk preference.

You can put in anything, even elements she hasn't learned. That's allowed, but costly:
below 50% an element **rarely lands even when typed perfectly** (at 0% about 1 in 20),
and a miss costs two steps (clean -> under-rotated, shaky -> fall).

### The element mini-game

For each element you see a key sequence and a time limit. Press Space when ready,
then type the keys while a **live timer bar** counts down:

```
[3] JUMP  3Lz+3T  -  jump 1 of 2: 3Lz   (5 keys, 5.3s)
    ██████████████░░░░░░░░░░  3.1s     1  .  [Q]  /  Z
```

Typed keys turn green (right) or red (wrong), the next key is in brackets, and
the bar goes green, yellow, red. No Enter needed: the element ends when you've
typed all the keys, or as a fall when time runs out. Backspace fixes a key.
(When input is piped rather than typed, or with `--no-live`, the game falls back
to typing the keys and pressing Enter.)

Each kind of element has its own keys, so you can feel the difference:

| Element | Keys | Example |
|---|---|---|
| Spin | home row `A S D F J K L` | `S  J  D  K` |
| Step / choreo sequence | top row `E R T Y U I` | `T  R  U  E` |
| Easy jump (singles, doubles) | `Q W` and `O P`, taking turns | `Q  P  W` |
| Mid jump (2A, 3T, 3S, 3Lo) | adds `Z X` and `. ,` | `Z  P  Q  .` |
| Hard jump (3F, 3Lz, 3A, quads) | `1 2 Q Z` and `9 0 . /` | `1  .  Q  /  Z` |

Each element's layout is the `layout` column of `elements.csv`; the keys are in `rules.json`.

**Surprise keys.** While you type, one key a little ahead of you can change. It turns
magenta with a `!` and the line says `<- change!`. Type the new key. Harder layouts
surprise you more often (`surprise_chance` in `rules.json`, 10% for easy jumps up to
30% for hard ones). Surprises only happen with the live timer.

### The skater's luck

Typing is your part; landing is hers. After each element (or each jump of a
combination) there is a **landing roll**: even with perfect typing she can slip one
step (clean -> shaky -> under-rotated -> fall), e.g. `...but she steps out of the landing!`.

The chance is `(100 - effective consistency)% x luck_scale` (0.35), so a 90% element
slips 3.5% of the time and a 50% element 17.5%. Below 50% (not learned) it gets much
worse, down to landing only 5% of the time at 0%, and a miss costs two steps. **Effective consistency** is shown
next to each element and is built from:

| Factor | Where it comes from |
|---|---|
| Training | her training % for that element |
| Strengths / weaknesses | +8 / -8 for listed element families, e.g. `Lz`, `F`, `LSp`, `StSq` |
| Condition | from her energy, no chance: Great (90+) +5, Good (75+) +2, Normal (50+) 0, Off (30+) -5, Bad -10 |
| Program and body | familiarity, energy, composure, stamina late in the free skate, second jump of a combo |

The same number also sets the time limit, so a skater in form gets more time *and*
slips less. Auto mode uses effective consistency for its execution roll; Competitive
Judgment only affects its Plan B decision quality.

A **jump combination plays as one element**: one "ready", one timer bar with the time
of all its jumps, and all jumps on one line. Time you save on the first jump carries
over to the next:

```
[3] JUMP  3Lz+3T   (5+4 keys, 10.1s, 69/73% consistency)
    ██████████░░  8.7s     3Lz: 9  2  0  Z  . + 3T: W  [O]  X  .
```

Each jump is still judged on its own. A fall ends the combination: jumps after it are
never done and score nothing. The fallen jump is recorded with its own rotation call
(or no call); a fall does not automatically add `<`. The second and later jumps are
also a little harder.

**One landing sets up the next.** In a combination, how a jump lands changes the next
jump's consistency (and so its time and landing chance): clean +5, shaky -15,
under-rotated -30. The summary shows it, e.g. `3T CLEAN (0 errors, flow +5)`.

**Plan B.** After a shaky or under-rotated jump in a combination, a quick choice appears
on the same line, and the timer keeps running while you decide (up to 3 seconds):

```
    ███████████░  8.8s     3S: ,  Q  .  X + ?  [Space] go (3T)  [D] double (2T)  [S] skip
```

Go for it (with the penalty), double it (one rotation less: fewer keys, easier layout,
her better-trained double), or skip it (no risk, no points). No answer = go for it.

**Make it up later (tag-on).** If a combination ended short (skipped, or a fall), the
missing jump is owed. When a later solo jump lands clean, you're offered to tag it on:
`[Space] +3T  [D] +2T  [N] no` (no answer = no). The solo jump becomes the
combination on the score sheet (`3F+3T`). Plan B choices are not filtered by program legality. After the segment, the executed
program is checked and any rule violations are shown without changing the score.

In type-then-Enter mode the same choices come as a prompt; auto mode decides by itself. Its decision quality depends on Competitive Judgment,
an AI-only attribute that grows through competition experience.

| Your input | Result |
|---|---|
| no mistakes | clean, positive GOE (faster = higher) |
| 1 mistake | shaky execution signal; may receive a q call |
| 2 mistakes | under-rotation signal; may receive < or << |
| 3+ mistakes, or too slow | fall event; fall GOE and deduction are separate from the rotation call |
| Takeoff difficulty lost | pop: a lower jump is performed with no rotation-call symbol |

Harder elements show more keys (2A: 4, 3Lz: 5, a level 4 spin: 6).
A skater with higher consistency, familiarity and composure gets more time.

### Run the tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## How the code is organised

```
skaterrpg/
  data/
    elements.csv    every element: base value, key count, key layout, stat, difficulty
    rules.json      tunable numbers: keys, GOE, PCS, falls, timer, capability, training
    events.json     competitions: who may enter, how, level and strength of the field
    injuries.json   injury risk, how long they last and what they cost
    rivals.json     how rivals are generated, return, develop and retire
    calendar.json   the season: length, off-season, competition weeks, qualification numbers
    club.json       fees, prizes, upgrades, choreography, costumes, reputation, candidates
    names.json      made-up names for opponents
  models.py         data classes only (Skater, Program, ElementDef, ...)
  scoring.py        pure score math: base value, GOE, PCS, deductions
  minigame.py       key sequence, timer, judging, landing roll, surprise key; the executors
  condition.py      condition, from energy
  terminal.py       reads single key presses for the live timer (Mac, Linux, Windows)
  engine.py         perform_program(): skates a whole program and scores it
  programs.py       checks a program (layout rules, unlearned elements); builds programs automatically
  competition.py    one event: the field, both segments and the standings
  judging.py        what each element counts for: +REP, no value, program limits
  layout.py         the fixed places of a program, and what each one takes
  club.py           the club: money, entry fees, prizes, training upgrades, reputation
  choreography.py   choreography, familiarity and costumes of each program
  scouting.py       candidates, signing and former skaters
  records.py        career record: medals, best scores, achievements, seasons
  reputation.py     how reputation is earned and what it adds to the components
  week_events.py    small surprises between weeks
  hosts.py          the names of the Grand Prix and other series events of each season
  schedule.py       which competitions a season has, and in which week
  rivals.py         opponents with their own careers: fields, comebacks, development
  competition_categories.py  category eligibility, season rules, and post-performance validation
  jump_execution.py per-jump rotation calls, pops, and independent falls
  scoresheet.py     turns results into the printed score sheet
  spins.py          one mastery per spin: levels, flying and combination rules
  capability.py     talent, limits, training status, unlocking (ladders)
  training.py       training sessions: elements, attributes, run-through, rest; energy
  season_plan.py    which competitions she enters and earns: qualification, invitations, selection
  career.py         seasons, weeks, the calendar, results history, save/load, save upgrades
  __main__.py       start menu: new career, continue, quick competition
  career_menu.py    career screens: week menu, training, program editor, calendar
  injuries.py       injuries from training a tired skater
  recruitment.py    random skaters: roll talent, simulate her childhood, build her programs
  ui.py             shared screen helpers: element picker, capability table, competing
  webapi.py         the game for the web page: JSON in and out, step-by-step competitions
web/                the browser version: index.html, style.css, app.js (Pyodide + the 6-button pad)
tests/              pytest tests for scoring, the mini-game, the engine, luck and career
```

The idea: **rules live in data files and pure functions; the menu code only prints and asks.**
That keeps the math testable, and a Pygame screen can later replace the three menu files
(`__main__.py`, `career_menu.py`, `ui.py`) alone.

### The flow of one element

```
engine.perform_program
  -> attempt_element()         one attempt, or one per jump in a combination
       -> effective_consistency()   how likely is a clean element right now?
       -> executor.attempt(task)    LiveKeyExecutor / KeyPressExecutor (you type) or AutoExecutor (dice)
  -> resolve_jump_execution()  intended / attempted / performed, q / < / <<, pop, independent fall
  -> score_element()            per-jump execution -> base value, GOE, score sheet
  -> validate_executed_program() category rules after the full segment; advisory only
  -> scoring.*                  GOE points, TES, PCS, deductions, segment score
```

An executor is anything with an `attempt(task)` method.

## Scoring rules used (simplified)

- **Base values** from `elements.csv` (close to current ISU values; tune freely).
- **GOE** is -5 to +5, each point = 10% of base value. Current GOE handling is a
  simplified game-balance model, not an official ISU scoring implementation. A clean
  element's GOE comes from effective consistency, typing speed, skater attributes, and
  small judge variation. A q call, < call, << call, pop, and fall remain distinct in
  the execution record; the exact q / < / << GOE treatment is still provisional.
  A < call uses the configured under-rotation base-value factor; << uses the base value
  of the jump one revolution lower; pop performs and scores the lower jump. A fall is
  separate and does not automatically reduce base value or add a rotation-call symbol.
  Jumps never reached after a fall score nothing.
- **Second-half bonus** (Junior and Senior): base value x 1.1, GOE unchanged, for the last
  jump element of the short program and the last three of the free skate, wherever they
  come in the program. A combination is one element. The program editor shows which jumps
  get the bonus and the score sheet marks them with `x`, so putting your most valuable
  jumps last pays off.
- **What counts** (`judging.py`, ISU 2026-27 rules): a repeated solo triple or quad gets
  `+REP`, 80% of its base value; elements beyond the program's limits get `*`, no value.
  The program editor shows this before she skates, the score sheet afterwards. The full
  list and the sources are in `docs/COMPETITION_CATEGORIES_SPEC.md`, section 5.5.
- **Components** (all rise with reputation): Composition (choreography quality, musicality), Presentation
  (artistry, musicality, familiarity and composure, lower after falls), Skating Skills. Marks are 0.25
  to 10 in quarter steps. PCS = sum x 1.33 (short) or 2.67 (free); Novice x 1.7.
- **Falls** cost 1, 1, 2, 2, then 3 each in Senior, 1 each in Junior, nothing in Novice.
- **Rivals** (`rivals.py`) have their own talent, age and career, independent of your
  skater, and skate through the same engine. Bigger events draw stronger fields. Skaters
  you have met can come back, improve, move up a level or category, and retire; the
  Rivals screen shows your record against them. You only see results from events you
  skated in. All numbers are in `data/rivals.json` and `events.json`, and are provisional.

Event names are in `events.json`. Real-sounding names are fine for private play;
swap any trademarked names before sharing the game.

## Next steps

The full plan, the history of decisions and the open questions are in
[docs/DESIGN.md](docs/DESIGN.md), [docs/COMPETITION_CATEGORIES_SPEC.md](docs/COMPETITION_CATEGORIES_SPEC.md),
and [docs/COMPETITION_EXECUTION_SPEC.md](docs/COMPETITION_EXECUTION_SPEC.md).
Planning happens in Markdown in `docs/` and the code is built from it: start with
[docs/README.md](docs/README.md).

Ideas: coaches, skill loss when an element isn't practised, several
skaters at once, and a Pygame front end with graphics and two-key chords.


## Current design work

The next planned development milestone is documented in
[`docs/ATHLETE_DEVELOPMENT_SPEC.md`](docs/ATHLETE_DEVELOPMENT_SPEC.md).
It records the agreed direction for athlete attributes and potential, aging, Energy
versus Stamina, targeted jump and spin training, spin construction, skill deterioration,
competition experience, and pressure.

These specifications guide ongoing design and implementation. Not every planned
athlete-development or competition detail is complete; unresolved scoring and official
rule details are marked in the relevant documents and in the game interface.
