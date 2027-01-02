# Figure Skater RPG: Design and History

*A living design document. Last updated 2026-12-31 (injuries, retiring, recruiting).*
*Repo: github.com/sukjun9371/FigureSkaterRPG*

This document collects the vision, every system built so far (with its numbers), the
decisions behind them, and the open questions. It is written so it can be read on its
own, for brainstorming somewhere else, and then brought back as the plan for the next
round of building.

---

## 1. The game in one paragraph

An original **figure skating coach RPG** played in the terminal (Python, no packages).
You coach a women's singles skater: train her elements week by week, build her short
and free programs, and send her to competitions through a season. When she competes,
**you skate each element yourself** with a typing mini-game, while her training,
talent, condition and nerves decide how well that typing turns into landings and
scores. The score sheet follows the real ISU system, simplified.

### Design pillars

1. **Two layers of skill.** The player's hands (typing the keys, fast and accurate) and
   the skater's ability (talent and training). Neither alone is enough.
2. **Training matters.** What you practise in the off-season shows up on the ice. An
   element she hasn't learned rarely lands, however well you type.
3. **Real skating flavour.** ISU-style base values, GOE, components, deductions, jump
   ladders (2T before 3T), combinations, short/free program layout rules.
4. **Tunable by data.** Numbers live in `skaterrpg/data/` (JSON/CSV), not in code, so
   balance can be changed without programming.
5. **Front end can be swapped.** Rules are pure functions; only the menu files print and
   ask. A Pygame version can replace the menus later without touching the rules.

---

## 2. Where we are now

| Version | Date | What it added | Status |
|---|---|---|---|
| PR #1: competition engine | 2026-11-25 | Short + free program vs a generated field, typed or dice elements, ISU-style score sheet | Merged |
| PR #2: gameplay update | 2026-11-25 | Live timer bar, key layouts per element type and jump tier, one-line combinations, skater luck (landing roll), condition of the week, strengths/weaknesses, surprise keys, new GOE | Merged |
| PR #3: career mode | 2026-12-18 | 3 skaters, capabilities (talent + training + unlocking), program editor, weekly training, fatigue, season calendar, save/load | Merged |
| PR #4: athlete development spec | 2026-12-28 | `docs/ATHLETE_DEVELOPMENT_SPEC.md`, written in planning (design only) | Merged |
| PR #5: decisions D1-D6 | 2026-12-28 | Spec reviewed against the code: jump ladder, steps, spins later, Energy, affinities, edge flaws | Merged |
| PR #6: step 2 + training pace | 2026-12-28 | Current attributes vs potential, Energy replaces fatigue, save versions; training speed by rotation and level (D7-D9) | Merged |
| PR #7: random skaters, Plan B | 2026-12-28 | Random recruits with a simulated childhood, no presets (D10-D12); combination flow, Plan B, tag-on (D13-D16); spin and combination layout rules (D17) | Merged |
| PR #8: web version | 2026-12-28 | Play in the browser on a phone: 6-button pad, all screens; Python rules run in the browser (Pyodide); GitHub Pages | Merged |
| PR #9-#11: docs | 2026-12-28 | Design doc refresh, Energy wording, competition category and execution specs | Merged |
| PR #12: competition systems | 2026-12-28 | Novice/Junior/Senior categories, q / < / << calls, pops, post-performance rule review, opponents skated through the same engine | Merged |
| PR #13: docs | 2026-12-30 | Season planning, qualification, two sessions a week, eight attributes, rivals (design only); `CLAUDE.md` | Merged |
| PR #14: 2026-27 rules | 2026-12-30 | Second-half jump bonus (fixed number of last jumps), Junior short program layout, six-jump free skate with new combination and repetition limits, categories in the terminal version. Season plan: events by category, qualification, Grand Prix, Worlds selection | Merged |
| PR #15 | 2026-12-30 | Rivals with their own careers and stronger fields at bigger events; two training sessions a week and eight attributes; ISU 2026-27 rule check (+REP, no-value elements, choreographic spin, new base values, Junior and Novice scoring); drag to reorder programs | Merged |
| PR #16 | 2026-12-30 | Components easier to raise, limits that training can raise, skater reputation, variable sessions and week events (D21), career record with achievements | Merged |
| PR #17 | 2026-12-30 | Club-management design specification (club reputation, finances, training investments, seasonal programs; multiple skaters deferred) | Merged with #18 |
| PR #18 | 2026-12-30 | Club management: money, training upgrades, choreography and costumes, club reputation, retiring and recruiting the next skater (club D27 to D34); seasons named by age and level; changing the free skate after the short; random Grand Prix hosts, earlier invitations | Merged |
| PR #19 | 2026-12-30 | Three skaters to choose from in a new career (club D35) | Merged |
| PR #20 | 2026-12-30 | The three skaters of a new career come at once, with random ages; naming the skater and the club (club D36, D37) | Merged |
| PR #21 | 2026-12-30 | Starting ages mostly 10 to 14 (club D38); the 3A and quads only for rare talents (athlete D39) | Merged |
| PR #22 | 2026-12-31 | A harder game (athlete D40 to D45, club D39): a fixed button pattern per jump, more surprises for nervous skaters, jumps in combination as their own training, slower triples after 80%, jump quality, overcoming weaknesses, easier domestic events, keeping or replacing programs at the start of a season; the Olympics every four seasons, Challenger events, international opens and a calendar that changes each season (competition spec 4.10) | Merged |
| PR #23 | 2026-12-31 | Personal and season bests, and the 180 points for a Grand Prix invitation, count international events only; the Junior short program's prescribed jump and spins rotate for a whole career instead of stopping at 2029-30; a podium at last season's Nationals is a place at this season's; overall jumping, spinning and footwork sessions (athlete D46); condition follows energy instead of chance (athlete D47); repeated programs hardly raise the components (club D40); one mastery per spin, with flying and combination spins depending on the basic ones, and full energy at the start of a season (athlete D48); slower PCS growth (athlete D49) (competition spec 5.2; save format 11) | Merged |
| PR #24 | 2026-12-31 | Injuries from training a tired skater (athlete D50); retiring at any time (club D41); candidates mostly 8 to 12, and paying to see three others after retiring (club D42); advertisements and donations by luck (club D43); save format 12 | Merged |
| PR #25 | 2027-01-01 | Playtest feedback, collected while playing the live game: stricter GOE (athlete D51); places in the short program and free skate in the final results; a lighter score sheet without explanations of rotation calls; more changing buttons, and hidden ones to memorize or guess (athlete D52); bigger events ask for more mentality (athlete D53); career record with seasons that open and close, TES and PCS of every result and their average per season (save format 13), and a summary of the major competitions; a bad season costs reputation (athlete D54); a short program better or worse than expected moves the free skate's components (athlete D55); small swings per competition (athlete D56); the buttons of a program stay the same (athlete D57, save format 14) | Merged |
| PR #26 | 2027-01-02 | Playtest feedback, second round: she learns from competitions. Competing raises mentality as much as training, success even more, an unexpected failure lowers it, and now and then the elements she lands get more secure (athlete D58); a shaky or late jump in a combination makes the next one less consistent (athlete D59); nerves follow her mentality against the event (athlete D60) | Merged |
| PR #27 | 2027-01-02 | Playtest feedback, third round: TES and PCS in the career record separately for the short program and free skate; Plan B jumps are less consistent than planned ones (athlete D61) | In review |

**Play on a phone or computer:** https://sukjun9371.github.io/FigureSkaterRPG/ (every merge
into `main` updates it within a minute or two).

**Terminal version:** `python3 -m skaterrpg` from the repo folder (Python 3.9+).
Start menu: New career / Continue career / Quick competition.
Flags: `--auto` (dice instead of typing), `--no-live` (type then Enter), `--event <id>`
(straight to one competition), `--seed <n>` (repeatable).

**Tests:** run `python -m pytest`; GitHub runs them on every pull request.

**Current design work:** Athlete development is documented in [`ATHLETE_DEVELOPMENT_SPEC.md`](ATHLETE_DEVELOPMENT_SPEC.md). Club reputation, finances, training investments, and seasonal programs are documented in [`CLUB_MANAGEMENT_SPEC.md`](CLUB_MANAGEMENT_SPEC.md). Both specs distinguish agreed direction from implemented behavior and provisional values.

---

## 3. Systems in detail

### 3.1 Competition and scoring

- A competition = **Short Program** then **Free Skating**, against a generated field of
  opponents. Opponents are not simulated element by element: their scores are drawn
  around the event's typical winning total.
- **Segment score = TES + PCS - deductions.**
- **Base values and rules** follow the ISU 2026-27 documents; what was checked and what is
  simplified is in section 5.5 of [COMPETITION_CATEGORIES_SPEC.md](COMPETITION_CATEGORIES_SPEC.md).
- **GOE** -5 to +5, each point = 10% of base value (0.5 points for choreographic elements).
  In a combination GOE uses the highest-value jump that counts.
- **Under-rotated** (`<`) jumps keep 80% of base value; a repeated solo triple (`+REP`) 80%;
  an element beyond the limits (`*`) nothing.
- **Spins/steps** that go wrong lose a level (CCoSp4 becomes CCoSp3).
- **Components (PCS):** all rise with reputation (up to +1.0 each; Novice reaches 20 of 100, Junior 50). Composition (choreography quality, musicality), Presentation
  (artistry, musicality, familiarity, composure and a very little costume, minus per fall), Skating Skills. Marks 0.25-10 in
  quarter steps. Factor x1.33 short, x2.67 free, x1.7 Novice.
- **Fall deductions:** Senior -1, -1, -2, -2, then -3 each; Junior -1 each; Novice none.

**Events** (`events.json`): each has a level, a field strength and a field size (8 to 24).

**Program layout rules:** per category and season in `competition_categories.py`.

### 3.2 The element mini-game (the player's skill)

*Two versions of the same rules:* the **terminal** (keys below) and the **web version**
(phone first): six big buttons, three per thumb (left blue, right red). Every jump has its own
fixed hand pattern with two-thumb presses (`jump_patterns`, athlete D40), spins stay on one thumb, step sequences zigzag. The buttons belong to
her program and stay the same until it changes (athlete D57). The sequence is hidden until the player taps Ready. On a computer the six buttons are W S X / O L .

For each element a key sequence appears, with a **live timer bar** that shrinks
(green, yellow, red). Press Space when ready, then type the keys. No Enter. Typed keys
turn green (right) or red (wrong), and the next key is shown in [brackets].

| Typing result | Outcome |
|---|---|
| 0 mistakes | clean |
| 1 mistake | shaky |
| 2 mistakes | under-rotated (jumps) / loses a level (spins, steps) |
| 3+ mistakes or time runs out | fall |

**Keys differ by element type, and harder jumps reach further:**

| Element | Keys |
|---|---|
| Spin | home row `A S D F J K L` |
| Step / choreo sequence | top row `E R T Y U I` |
| Easy jump (singles, 2T 2S 2Lo 2F 2Lz) | `Q W` / `O P`, taking turns left/right |
| Mid jump (2A, 3T, 3S, 3Lo) | `Q W Z X` / `P O . ,` |
| Hard jump (3F, 3Lz, 3A, quads) | `1 2 Q Z` / `9 0 . /` |

- **Length:** harder elements have more keys (2A: 5, 3Lz: 7, a level 4 spin: 6), and jumps worth more leave less time per key.
- **Time limit** grows with the skater's effective consistency and composure: a skater
  in form gets more time.
- **Combinations play as one element:** one Space, one shared timer bar with the time of
  all its jumps, all jumps on one line (`3Lz: 1 . Q / Z + 3T: P Z P W`). Time saved on
  the first jump carries over. Each jump is judged on its own, and **a fall ends the
  combination** (later jumps are not done and score nothing).
- **Surprise key:** while typing, one key a little ahead can change (magenta with `!`).
  Chance per layout: easy jump 15%, spin 20%, step 25%, mid jump 28%, hard jump 38%, for a
  skater with the mentality the event asks for. A nervous skater has more, a calm one fewer (athlete D60).
- Backspace fixes a key but the clock keeps running.

### 3.3 The skater's luck (her skill)

Typing is the player's part; **landing is hers**. After each element (and each jump in
a combination) a **landing roll** can make the outcome worse even after perfect typing.

**Effective consistency** (shown next to every element) is built from:

| Factor | Effect |
|---|---|
| Training | her training % for that element |
| Strengths / weaknesses | +8 / -8 for listed families (e.g. Lz, F, LSp, StSq) |
| Condition | Great +5, Good +2, Normal 0, Off -5, Bad -10 |
| Program familiarity | low familiarity lowers it |
| Energy, composure | low energy or nerves lower it |
| The day | usually up to 7 either way, drawn for each program (athlete D56) |
| Mentality | at an event that asks for more than she has, 0.25 lower per point short (athlete D53) |
| Stamina | low stamina hurts the second half of the free skate |
| Combination | the 2nd and later jumps count her training in combination and are harder (x0.85), athlete D42 |

**Chance to hold a perfectly typed element:**
- At 50% or more (learned): `1 - (100 - consistency)% x 0.35`. 80% gives 93%, 99% gives 99.65%.
- Below 50% (not learned): falls in a straight line to **5% at 0%**, and a miss costs
  **two steps** (clean to under-rotated, shaky to fall).

**Condition** follows energy, without chance (athlete D47): Great 90+, Good 75+, Normal 50+, Off 30+, Bad below.
Updated after every session and week.

### 3.4 GOE (how good a clean element looks)

Clean GOE = effective consistency (50% gives 0, 80% gives +2, 95% gives +3)
+ typing speed (fast up to about +2, slow down to about -2)
+ stats (element stat and artistry, small)
+ judge variation (up to one step either way)
+ jump quality (jumps only, a chance of +1 or +2, athlete D44)
+ Perfectionist trait (+1), then the judges' strictness (athlete D51): 0.75 off, and only half of
what is over +2 counts, so +5 stays rare. A clean element never goes below 0.

Shaky starts at -2 and under-rotated at -3; typing speed moves each one step either way.
A fall is always -5.

### 3.5 Capabilities: talent + training (career)

- Every element has a **training %**:

| Status | Meaning |
|---|---|
| mastered | 85%+ |
| learned | 50%+ |
| learning | 1-49% |
| new | 0%, can start |
| locked | the rung below isn't learned yet |

- **Ladders:** jumps climb by rotation (1T, 2T, 3T, 4T), steps by level (Base to 4).
  3T is locked until 2T is learned; level 4 steps until level 3 is learned. A lower
  rung is always at least as trained as the rungs above it.
- **Spins (athlete D48):** one mastery per spin, a level every 20%. Flying spins need their basic
  position at Level 2; combination spins stop at her weakest basic spin (CSp, SSp, LSp). Planned
  spins always have her current level.
- **Natural talent** for an element = its stat (jumping, spinning or footwork) +-
  strengths/weaknesses. Stats are now *current* attributes, each with its own potential
  (since step 2); only stamina is trained directly so far.
- **Limit (ceiling)** = `100 - (difficulty - talent) x 3` (minimum 10). Each element has
  a difficulty 0-100 in `elements.csv` (e.g. 3T 52, 3Lz 67, 3A 85, 4T 90).
- **Rare jumps (athlete D39):** the 3A and quads can only be learned with exceptional Jumping
  potential (3A 90+, quads 94+), or with a strength in that jump and good potential (3A 72+,
  quads 80+). For everyone else they are locked. About 1 in 25 recruits can ever learn a 3A.

### 3.6 Training weeks, energy and the season (career)

*Energy replaced fatigue in step 2 of the athlete development spec (decision D4).*

**Two sessions per training week** (D18, D20):

| Session | Effect |
|---|---|
| Train an element | + training % on that element, and a little of its attribute (Jumping, Spinning, Footwork or Artistry); energy -6 (jumps -8) |
| Train an attribute | Skating skills, Musicality, Performance (Artistry), Mental training or Fitness (Stamina), toward her potential, then slowly raising it (at most +10); energy -5 (fitness -8) |
| Train jumping, spinning or footwork overall | that attribute, toward her potential; a 3% chance to raise the potential by 1 (at most +5, D46); energy -8 / -6 / -6 |
| Program run-through | familiarity up to +8 for one program, less when she knows it well; polishes the choreography; energy -5 |
| Rest | energy +15 |
| *(competition week)* | compete (energy -15) or withdraw (= rest); **no training** |

- Energy costs are the same for every skater; stamina only matters inside programs.
- Every week 6 energy comes back on its own. A new season starts at 100.
- **Injuries (athlete D50):** any session can injure her, rarely while rested, much more often when it leaves her under 50 energy, for 1 to 6 weeks
  of rest without competitions. A severe injury also costs training on jumps and spins, and
  about 6 in 100 end her career.
- **How a session goes** varies, rest included: from a breakthrough (double) to nothing worked (x0.1).
  About one week in five also has a small surprise (`week_events.json`).
- **Gain per session** = base x potential/70 x (room left under her limit, never below 25%) x
  condition, +-25% random, at least 1. Energy changes gains only through her condition (D47). Base by
  element (D8, provisional):

  | Element | Base gain | Sessions from 0% to 100% (average talent) |
  |---|---|---|
  | Single jump | 60 | 3-4 |
  | 1A | 48 | about 5 |
  | Double jump | 36 | about 6 |
  | 2A | 27 | about 8 |
  | Triple jump | 18 | about 13 |
  | 3A | 7 | about 33 |
  | Quad jump | 5 | about 47 |
  | Step: Base, L1, L2, L3, L4 | 105, 60, 46, 37, 37 | 1, 4, 5, 6, 6 |
  | Spin (one mastery, D48) | 6 | about 39 (26 to Level 4) |

  The 3A and quads assume a skater with the rare talent to learn them.

- **Program editing:** replace, add, remove or move elements; build 2-3 jump
  combinations. Each change costs 5 familiarity (minimum 20). Anything can be put in,
  even unlearned elements, with warnings before skating.
- **Season:** 28 weeks. Weeks 1-7 off-season. The player picks competitions in a season
  plan; which events exist depends on her category, and the big ones must be earned
  (`season_plan.py`, numbers in `calendar.json`, all provisional).
- **Saving:** automatic every week to `saves/career.json`.

### 3.7 Skaters: random recruits (no presets)

*Since 2026-12-28 the game has no preset skaters (decisions D10-D12 in the athlete
development spec). The former presets Mira, Ines and Rin are kept only as test fixtures.*

**Recruit a random skater.** A new career starts with three skaters of random ages (6-19).
The game generates each one: a potential for each attribute (around 70 on average), strengths and
weaknesses, composure, and the age she started skating (mostly around 6). Then it
**plays out her childhood with the real training rules**, so what she can do fits her
age and talent: at 9 she typically has her singles and is starting doubles and spins;
by 15-16 most skaters have most triples. Finally she gets a legal short and free
program built from what she can do. The game shows three to choose from
(club D35).

As your club grows more popular, recruits get more talented on average (club
reputation raises the average potential, up to +15 at full reputation). It shifts the
odds; it never guarantees a star. Club reputation comes from
whole seasons (club D31).

---

## 4. History of decisions

The game was shaped by playtesting. Each request below and how it was solved:

**Round 1: competition engine (PR #1).** Terminal prototype: one skater, both programs,
typed or dice elements, ISU-style score sheet. Typing was line-based (type, then Enter).

**Round 2: feel of the mini-game (PR #2)**

| Request after playing | Decision |
|---|---|
| "Each jump in a combination separately, with more risk" | Each jump is its own attempt; a fall ends the combination |
| "Different keys for jump / spin / step; jumps trickier, like Q and . for a triple Lutz" | Home row for spins, top row for steps, jumps alternate far-left/far-right keys |
| "I didn't even notice the timer; make it visual" | Rebuilt input to read single keys: live timer bar, coloured keys, no Enter |
| "Harder jumps should get harder key layouts" | Three jump tiers (easy / mid / hard) |
| "Two keys at the same time (like A+F)?" | Not possible in a terminal (it only sees characters, not key holds). Planned for a Pygame version |
| "Some random element" | Brainstormed 4 kinds; chosen: skater luck and surprise keys |
| "Luck based on training, strengths/weaknesses and condition of the week" | Landing roll on effective consistency; weekly condition; strengths/weaknesses |
| "A combination should feel like one thing" | One line, one shared timer, time carries over |
| "GOE based on training, condition and typing speed" | New GOE formula (section 3.4) |

**Round 3: career mode (PR #3)**

| Request | Decision |
|---|---|
| "Skaters have capabilities; unlock higher elements from natural skill and training" | Talent = stats +- strengths; ceiling per element from difficulty; ladders with unlocking |
| "Customise the program, even beyond capabilities, with a very low success rate" | Program editor; elements under 50% land rarely even with perfect typing |
| "Train one thing per week; more training off-season; care about stamina" | Weekly activities, fatigue scaled by stamina, 10-week off-season, no training in competition weeks |

**Round 4: athlete development spec (PRs #4-#6)**

| Request | Decision |
|---|---|
| A planning spec written outside Claude (attributes vs potential, Energy, spins, decay, aging, experience, pressure) | Reviewed against the code point by point; decisions D1-D6 recorded in the spec |
| "3T opens only after 2T hits 100%; 3T can never be better than 2T" | D1: unlock at 100% (or the lower jump's limit), higher jump capped by the lower one |
| "Steps: keep it simple, focus on RPG things" | D2: one step-sequence skill; turn-level mastery later |
| "Stamina impacts programs, energy impacts training and the rest" | D4 |
| "Edge calls (e / !) as a born trait, fixed through practice" | D6 |
| "Singles mastered in 2-3 weeks, doubles and triples a quarter of the old time; spin/step levels 1-2-3-4-4 weeks" | D8 training speeds |
| "Start at 6, have the standard SP/FS by 13 (junior debut)" | D9 pacing target (~7 seasons) |

**Round 5: random skaters and Plan B (PR #7)**

| Request | Decision |
|---|---|
| "Randomly generate a skater who fits her age; no preset skaters; a more popular club recruits more talent" | D10-D12: talent around 70, childhood simulated with the real rules, programs built automatically; club reputation raises the average |
| "Spins shouldn't say under-rotated" | D16: LOST LEVEL |
| "The landing of one jump should affect the next" | D13: clean +5, shaky -15, under-rotated -30 |
| "A plan B" | D14: go / double / skip after a bad landing, up to 3 seconds |
| "If I skip, can I make it up?" | D15: tag-on to a later clean solo jump, one per missed combination |
| Generated programs had FCCoSp in the SP and two three-jump combinations | D17: spin and combination layout rules |

**Round 6: web version for phones (PR #8)**

| Request | Decision |
|---|---|
| "Playable on mobile, with a virtual keyboard with fewer keys" | 6 big buttons (3 per thumb), portrait; jumps alternate thumbs, hard jumps add two-thumb chords, spins one thumb, steps zigzag |
| "Don't show the keys before Start, so the player can't prepare" | The sequence stays covered until Ready is tapped |
| "Python and GitHub Pages" | The Python rules run in the browser (Pyodide); the engine runs step by step so the page can answer it; hosted on GitHub Pages |

**Principles we follow**
- Build in small playable steps, play, then adjust.
- Numbers in data files so balance is easy to tune.
- Rules separate from screens: the terminal and the web page are two front ends on the same rules.
- New numbers are marked PROVISIONAL in the data files until tuned.
- Decisions are recorded in the spec's decisions log with a D-number.
- Every rule has automated tests.
- Names of skaters, opponents and clubs are made up. Event names are placeholders, to
  be swapped before sharing publicly.

---

## 5. Known issues and things to fix

Open, as of PR #9:

- [ ] **Not built yet from the spec:** D1 (unlock at 100%, cap by the lower jump; the code
      still opens the next rung at 50% and fills lower rungs), D5 (strengths/weaknesses
      still add a flat +-8 in competition), D6 edge flaws, the rest of the spins rework (step 4: features and positions), skill decay (step 5), aging
      (step 6), experience and pressure (step 7).
- [ ] **Generated skaters are about one season behind D9**: the full program at 14-15,
      not 13 (D10 point 6).
- [ ] **Club management** is built for one skater at a time (club D28 to D43), with provisional amounts. Not built: music, several skaters. A strong player still earns more than there is to buy.
- [ ] **Tag-on** owes only the first missed jump of a combination (kept on purpose for now).
- [ ] **Web version:** not yet checked on a real phone by the developer side (tested in
      desktop Chrome; the competition screen blocks pinch and double-tap zoom); the career is saved only in that one browser; first load
      downloads the engine (a few MB).

---

## 6. Ideas and open questions for brainstorming

**Career and progression**
- Ageing and peak years? (Retiring is up to the player, club D33.)
- Qualification: which results let you enter Nationals, the Grand Prix, Worlds?
- Rankings and season goals ("make the podium at Nationals")?
- Should natural talent (stats) grow slowly, for example artistry from choreography
  work, or with age?
- Skill fading when an element isn't practised?

**Coaching layer (the "RPG" part)**
- The club: several skaters at once? Then one training choice per skater per week?
- Music choice?
- Coaches or assistants with specialities (jump coach, spin coach)?
- Personality and traits beyond Perfectionist (e.g. Clutch, Nervous, Hard worker)?
- Story events between weeks (growth spurt, new boot, rivalry, homesick)?

**Competition**
- Opponents simulated with their own skaters and programs instead of random scores?
- Rivals who appear every season?
- Element value rules (bonus for jumps in the second half, Zayak rule details)?
- A men's or pairs discipline?

**Mini-game and front end**
- Pygame version: graphics of the rink, two-key chords (A+F at once), rhythm to music?
- Different mini-games for spins (hold a key?) and steps (rhythm?) vs jumps?
- Difficulty settings for the typing?

**Balance**
- Target feel: how many seasons should it take Rin to land a 3A in competition, or Mira
  to win Nationals?

---

## 7. How to bring ideas back

**The workflow:** plan in Markdown (for example with ChatGPT), code with Claude. See
[`docs/README.md`](README.md) for which file holds what and how a planning session
hands over to a coding session.

When coming back with a plan, the most useful format is:

1. **Fixes:** what felt wrong while playing, and what it should feel like instead.
2. **Next features in priority order:** for each, what the player does and sees, and any
   numbers you have in mind (they can be rough; they go into data files).
3. **Decisions on open questions** from section 6 (or new ones).

The code is organised so most balance changes are data edits:

| File (`skaterrpg/data/`) | What it holds |
|---|---|
| `rules.json` | keys, timer, luck, surprise chance, GOE step, PCS factors, falls, capability thresholds, training numbers, conditions |
| `elements.csv` | every element: base value, key count, key layout, stat, difficulty |
| `rules.json` → `recruitment` | random skaters: average potential and spread, club reputation bonus, start ages, coaching plan |
| `calendar.json` | season length, off-season, competition weeks (fixed or drawn), Olympic years, qualification |
| `events.json` | competitions: name, categories, entry, field size, level and strength |
| `club.json` | the club: fees, prizes, training upgrades, choreography, costumes, reputation, candidates |
| `injuries.json` | injuries: risk by energy and session, how long, what a severe one costs |
| `rivals.json` | rivals: talent, returning, development, retirement |
| `names.json` | made-up opponent names and clubs |


---

## 8. New design decisions: athlete development and competition

The design discussion on 2026-12-28 established a new direction for athlete development, training, spin construction, competition experience, and pressure. Implementation is partial: current attributes vs potential, Energy, save migration, recruitment, combination flow, layout rules, and the browser version are in place; the remaining development systems are tracked in the specification's implementation table.

See **[Athlete Development v1 Specification](ATHLETE_DEVELOPMENT_SPEC.md)** for the full specification, explicit boundaries, implementation guidance, and unresolved questions.

The older implementation descriptions above (especially fatigue, static talent stats, and generic spin-level ladders) describe the current code. They should not be mistaken for the agreed future design. The new specification explains the intended evolution and migration concerns.
