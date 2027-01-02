# Athlete Development v1 — Design Specification

*Status: Partially implemented. Step 2 and the listed career/gameplay additions are in the code; steps 3-8 remain planned or in progress as recorded below.*
*Last updated: 2026-12-29.*
*Scope: Women's singles skater career, initially one player-controlled skater.*

This document records the decisions made during the athlete-development design discussion. It is intended as an implementation brief. It deliberately separates agreed behavior from numerical values and details that remain open.

## 1. Goals and design principles

Athletes should develop differently based on their individual attributes, potential, age, training choices, element practice, and competition experience.

The system should:
- Preserve and extend the existing game rather than replace its architecture.
- Keep general ability separate from proficiency in individual elements or spin skills.
- Make training choices meaningful with two independently selected, fully interchangeable sessions per training week, while keeping total development pacing balanced.
- Make aging consequential but not deterministically end a career.
- Make competition experience matter without allowing it to replace technical training.
- Keep technical rules and balance values data-driven where practical.
- Start with a playable, simplified model and leave room for more detailed skating rules.

The initial athlete model covers female skaters only. Do not add men's or pairs-specific assumptions in v1.

## 2. Athlete attributes, potential, and resources

### 2.1 Core attributes

Use these eight core attributes:

| Attribute | Meaning |
|---|---|
| Jumping | General jumping capability |
| Spinning | General spinning capability |
| Skating Skills | Edge quality, speed, flow, control, and ice coverage |
| Footwork | Turns, steps, and transitions; the technical execution of step sequences |
| Musicality | Rhythm, timing, phrasing, interpretation of the music, and connection between movement and music |
| Artistry | Expression, presentation, performance quality, and the overall artistic impression |
| Stamina | Ability to sustain physical and technical performance through a program |
| Mentality | Focus, confidence, discipline, adaptability, resilience after mistakes, and sustained concentration |

Each skater has an independent current value and an independent potential value for every core attribute. Do not force the eight potential values to add up to a fixed total. Distinct profiles, including skaters with several exceptionally high potentials, are valid.

### 2.2 Current ability versus potential

- **Current attribute** represents the skater's developed capability now and contributes to performance.
- **Attribute potential** represents long-term development capacity and influences growth rate and the long-term ceiling.
- Potential is attribute-specific. A skater can have high jumping potential and modest spinning potential.
- Potential is mostly stable, but may change slightly and infrequently through meaningful development events. Ordinary weekly training randomness should not constantly change potential.
- Growth should diminish as current ability approaches potential. Potential is a development ceiling/guide, not a guarantee that every skater reaches it.

The existing code currently treats `stats` largely as natural talent and only trains stamina. The intended model separates current attributes from potential. Migration of existing skaters and saves must be designed carefully; a backward-compatible default should preserve the old stat values rather than arbitrarily weaken existing skaters.

### 2.3 Mentality and Composure

**Mentality** is a core attribute representing the skater's general psychological capability: focus, confidence, discipline, adaptability, resilience after mistakes, and ability to sustain concentration through training and performance. It has its own current value and potential, like the other core attributes.

**Composure** remains a separate competitive attribute, not a ninth core attribute. It represents how effectively the skater handles pressure in a specific competitive setting. Mentality is the broader underlying capability; Composure is the competition-facing ability to deliver under pressure. Mentality may support the development or effectiveness of Composure, but the two must not be treated as interchangeable or double-counted in execution calculations. Competition experience remains a primary source of Composure growth.

### 2.4 Energy is separate from stamina

Use a simple **Energy** resource for v1:

- Energy is a dynamic resource on a 0–100 scale.
- Training and competitions consume energy.
- Rest restores energy.
- Low energy reduces training effectiveness.
- Energy is not an attribute and has no potential value.
- Energy answers: “How ready is the skater to train or compete right now?”

Stamina is a long-term core attribute:
- It affects endurance during programs.
- It helps preserve execution quality and consistency as a program progresses.
- It can be developed through fitness/endurance training.
- It is subject to age-related changes.
- Stamina answers: “How well can the skater sustain performance?”

**Scope simplification:** Do not add a separate accumulated-fatigue system in this version. The existing implementation uses fatigue; the future design should simplify/migrate that mechanic to the Energy resource rather than layering Energy on top of a second hidden fatigue meter. Exact energy costs and recovery values remain to be tuned.

## 3. Attribute interactions

Stamina has a broad influence on the skater's ability to sustain performance. It should affect endurance and consistency across demanding programs and elements, especially later in a program.

Stamina should not directly increase the skater's underlying jump or spin potential, nor should it simply add points to TES. It should influence the ability to express existing skill reliably over time.

The other attributes are mostly independent, with limited, logical synergies:
- Skating Skills can support Footwork, but the attributes measure different capabilities: skating fundamentals versus turns, steps, and transitions.
- Musicality can support Artistry, but musical interpretation and expressive presentation remain distinct.
- Mentality can support training discipline, focus, and recovery from mistakes; Composure governs competitive pressure response.
- Spinning can have a limited relationship with Artistry.
- Jumping and Stamina interact through sustained execution.
- Synergies should be modest and must not automatically train another attribute or element.

## 4. Training system

### 4.1 Weekly structure

Each training week provides **two independently selected training sessions**. The two sessions are fully interchangeable: neither slot is restricted to on-ice or off-ice activities, and the player may select the same activity twice or combine different activities. For example, a week may contain two jump sessions, skating skills plus choreography, or mental preparation plus fitness.

The expanded training catalogue should include:

| Session | Primary outcome | Secondary outcome |
|---|---|---|
| Jump technique | Selected jump proficiency | Smaller improvement to general Jumping |
| Spin technique | Selected basic position or variation proficiency | Smaller improvement to general Spinning |
| Footwork / step-sequence practice | Step-sequence proficiency | Smaller improvement to Footwork |
| Skating skills | Skating Skills (edges, speed, control, flow, and ice coverage) | Modest Footwork gain only if the drill explicitly includes turns/steps |
| Musicality / music interpretation | Musicality | Modest Artistry gain |
| Choreography / artistic performance | Artistry and/or choreographic-sequence proficiency | Musicality when the session explicitly includes musical interpretation |
| Mental preparation | Mentality | Composure may receive a smaller secondary gain, subject to balancing |
| Fitness | General Stamina | Consumes Energy |
| Program run-through | Familiarity with the selected program and performance consistency | Consumes Energy |
| Rest / recovery | Restores Energy | No direct attribute or element proficiency gain |
| Competition week | Competition, or withdrawal/rest | Consumes Energy when competing |

The two weekly slots are not separate training tracks. Both can be used for any available activity, subject to the existing calendar rules and resource requirements. The existing calendar currently disallows training during competition weeks; retain that rule unless later design work explicitly changes it.

Because the catalogue now covers more development areas, the two-session structure must be balanced across the whole system. Do not simply double the old weekly gains or allow every attribute and skill to develop twice as quickly. Recalibrate per-session gains, diminishing returns, Energy costs, and the childhood training simulation together, preserving the intended long-term progression target in D9 (an average skater starting around age 6 can build a standard Junior-level program around age 13). The exact per-session rates remain provisional until tested in multi-season simulations.

### 4.2 Targeted training plus general development

Training a specific element has two distinct outcomes.

**Jump training**
1. The player selects one specific jump (for example, 3A).
2. The selected jump's proficiency receives the primary improvement.
3. General Jumping ability receives a smaller secondary improvement.
4. Other individual jump proficiencies do not automatically improve.
5. General Jumping ability can still influence execution of other jumps.

**Spin training**
1. The player selects one specific basic spin position or unlocked variation.
2. That selected skill's proficiency receives the primary improvement.
3. General Spinning ability receives a smaller secondary improvement.
4. Other position/variation proficiencies do not automatically improve.
5. General Spinning ability can still influence execution of other spins.

Both primary and secondary gains are intended to be subject to diminishing returns, potential, age, and training eligibility. **Energy does not modify training gains for now** (D7); low Energy instead affects competition consistency and the chance of a bad weekly condition. Exact gains and Energy costs remain provisional.

Fitness training develops Stamina. Run-throughs improve familiarity with one selected program. Rest restores Energy. Musicality, Artistry, and Mentality are trained as distinct capabilities rather than being collapsed into one general performance stat.

### 4.3 Diminishing returns

Training gains should become smaller as the current attribute or skill approaches its applicable potential or proficiency ceiling. A skater with more room to develop should generally gain more from the same session than a skater already near her ceiling, all else equal.

Do not hardcode illustrative values from design discussions as final balance values.

## 5. Aging and long-term development

- Age-related development changes begin after age 20.
- The game initially models female skaters only.
- Aging should be gradual, not a sudden penalty on a particular birthday.
- Physical attributes, especially Stamina, may gradually decline with age.
- Training can slow or offset much of the physical decline; age should not make decline inevitable in every attribute.
- Development speed and recovery efficiency may change with age.
- Skill maintenance becomes more demanding as a skater gets older.
- Neglected skills deteriorate faster at older ages.
- Musicality, Artistry, Mentality, Composure, experience, and technical maturity can continue to develop later in a career.
- Potential remains mostly stable, with rare and small changes.
- Careers are open-ended. No automatic retirement age; retirement remains player-controlled.

Exact age bands, curves, and rates have not been chosen. Avoid implementing abrupt age brackets without further balancing discussion.

## 6. Jump development

Retain the existing jump-proficiency system as the foundation:
- Individual jump proficiency remains separate for each jump.
- Existing learning/mastery thresholds and jump ladder/unlocking logic should be reviewed and preserved where they still fit.
- The player selects the specific jump to train.
- Training improves the selected jump substantially and general Jumping ability slightly.
- Other jump proficiencies remain unchanged by that session.
- Jump proficiency is distinct from general Jumping ability and Jumping potential.
- General Jumping ability affects execution capability; it does not automatically grant proficiency in every jump.

Do not redesign jumps from scratch unless code inspection shows a concrete incompatibility with this model.

## 7. Spin development and construction

Spins should use a position-based, compositional system distinct from the jump ladder.

### 7.1 Basic positions and variations

The four foundational positions are:
- Camel
- Sit
- Upright
- Layback

Each basic position has its own proficiency. Specific variations under each basic position are learned separately and have their own proficiency. Examples discussed include camel sideways and camel upright; the exact variation catalogue and canonical naming should be validated before implementation.

A skater must reach a required basic-position proficiency before unlocking/learning a variation. Exact unlock thresholds remain open.

**Parent proficiency ceiling:** a variation's maximum effective proficiency cannot exceed its parent basic-position proficiency. For example, if Camel basic is 65, a Camel variation cannot have effective proficiency above 65.

If the parent position later deteriorates below a variation's stored proficiency:
- Do not erase the variation's stored proficiency.
- Cap its effective/usable proficiency at the parent's current proficiency.
- If the parent is later improved, the retained variation proficiency can become available again, subject to its own value.

Improving a variation does not automatically improve its parent. Improving the parent can raise the ceiling available to its variations.

### 7.2 Features and construction

Keep these concepts distinct:
1. Basic position (Camel, Sit, Upright, Layback).
2. Position variation (a specific learned variation within a basic position).
3. Spin feature (for example, flying entry or change of foot).

The player first selects a spin category/type. The game then automatically proposes a construction based on the skater's learned skills, prioritizing the **highest achievable technical level**. The player can inspect and modify the construction, including removing or changing a position/feature, and the game recalculates the technical level and expected execution quality.

Use a hybrid workflow:
- Spin category/template selection for convenience.
- Underlying construction represented as actual positions and features.
- Player can customize the generated construction.
- A simpler construction may be preferable if it yields a higher valid technical level or better execution; the generator's default priority is technical level, not number of positions.

Do not assume that adding more positions automatically increases the level. A valid technical-level calculation must be based on recognized requirements.

### 7.3 ISU rules approach

Start with a simplified, recognizable ISU-inspired model. Design the data structures so more detailed technical rules can be added later:
- Feature eligibility requirements.
- Proficiency requirements.
- Position and transition requirements.
- Repetition/combination restrictions when introduced.
- Rule-version or season-specific configuration.

Do not claim simplified game rules are exact current ISU rules. Validate the position/variation taxonomy and technical features before encoding them. A variation being learned does not automatically mean it qualifies as a level feature.

## 8. Skill maintenance and deterioration

Use a hybrid model for jumps and spin skills:

- Track practice history/proficiency independently for each individual jump, basic spin position, and spin variation.
- Each skill has a grace period before deterioration begins.
- Deterioration is gradual, not immediate after missing one or two weeks.
- Older skaters deteriorate faster when skills are neglected.
- Practising a related skill provides a small maintenance benefit to related skills, but does not grant their primary proficiency gain.
- Relearning a previously developed skill is faster than learning it from scratch.
- General attributes do not automatically deteriorate just because one individual element is neglected.

For spins, preserve the parent-child ceiling described above. If a parent basic position deteriorates, child variations are capped but their stored proficiency is not deleted.

Exact grace periods, decay rates, related-skill maps, and relearning bonuses remain open for simulation and balancing. Decay processing must be deterministic/idempotent within a career week so loading or processing a week twice cannot apply deterioration twice.

## 9. Competition experience

Competition experience is cumulative and has diminishing returns.

Experience gains should consider:
1. **Competition importance:** major championships provide more experience than lower-tier events. Worlds should be more valuable than a Challenger Series or an ordinary international competition.
2. **Final placement:** podiums and wins provide achievement value.
3. **Performance relative to expectations:** exceeding the expected result provides an additional achievement bonus. A developing skater who substantially exceeds expectations can gain meaningful experience even without winning.

A skater still gains participation experience when she performs below expectations. Winning under pressure should provide a stronger influence than merely participating.

Experience primarily improves:
- Composure.
- Technical execution reliability under pressure.
- Competitive maturity/ability to deliver in important events.

Experience does not directly grant large increases to Jumping, Spinning, or individual element proficiency. Technical training is still required to learn and improve those skills.

Experience gains diminish as experience accumulates. Exact tier weights and formulas remain open.

## 10. Competition pressure

Pressure v1 uses three inputs:
1. Competition importance.
2. Skater expectations/reputation.
3. Rivalries/direct competitive context.

Pressure and composure are different:
- Pressure is the challenge imposed by the competitive situation.
- Composure and experience help the skater handle that pressure; they do not erase it.

### Short program versus free skate

- **Short program:** Higher baseline execution pressure. There is less room to recover from a mistake, so mistakes can be especially consequential.
- **Free skate:** Pressure is more dynamic and depends on standings and circumstances. A skater trailing may feel pressure to make up ground; a leader may feel pressure to protect the lead. The longer program offers more opportunities to recover from an individual mistake.

Do not make the free skate automatically more pressurized just because it is longer. A mistake may influence pressure on subsequent elements, but the exact feedback mechanic is not yet decided.

Pressure should affect execution reliability through composure/experience, not directly add or subtract TES points. Exact pressure formulas and element-level effects remain open.

## 11. Future club and career systems

These are future-facing design constraints, not v1 implementation requirements:

- Every skater has individual attribute potentials.
- As the skating club becomes more popular/reputable, recruitment should have a higher probability of producing skaters with high overall potential.
- Club reputation changes the distribution/probability of recruited talent; it should not guarantee elite recruits.
- Future opponents may become persistent athletes with their own attributes, potential, age, skills, experience, and development.
- Persistent rivals and a living competition field should eventually support the pressure and expectation systems.

Do not implement club management, recruitment, persistent opponents, or rankings as part of the initial athlete-development implementation unless explicitly scoped later.

## 12. Architecture and implementation guidance

Preserve the existing package structure and inspect the current code before changing it. Likely responsibilities:
- `models.py`: current attributes, per-attribute potential, Energy, spin position/variation proficiency, and any practice-history state.
- `development.py` (proposed): age effects, attribute growth, potential changes, and long-term development.
- `training.py`: weekly activity outcomes, targeted jump/spin training, secondary general-attribute gains, Energy use/recovery.
- `capability.py`: current ability/potential effects and jump capability; extend carefully rather than duplicate.
- A spin-specific module (proposed): spin positions, variations, construction, and technical-level evaluation.
- `experience.py` (proposed): competition experience gain and diminishing returns.
- `competition.py` / `engine.py`: pressure-adjusted execution inputs while retaining the existing scoring engine.
- `career.py`: weekly orchestration and persistence.
- `data/rules.json` or dedicated rule data: tunable thresholds and rates.

Implementation requirements:
- Verify the current branch and code before editing.
- Add backward-compatible save migration. Existing saves should load without losing current skater proficiency or attributes.
- Keep presentation code separate from domain logic.
- Keep scoring rules separate from pressure and development calculations.
- Add unit tests for each rule and integration tests for weekly processing/save-load.
- Simulate at least 8–10 seasons to check attribute growth, age effects, skill decay, and competitive viability.
- Avoid adding exact numerical values until the relevant system is implemented and tested.

## 13. Decisions still open

These have not been finalized; Claude should not silently invent them as settled design:
- Exact current-attribute and potential ranges/formulas.
- How potential changes are triggered and bounded.
- Age curves, age stages, and physical decline/recovery rates.
- Energy costs for each session, competition cost, and weekly/rest recovery.
- Exact per-session training gain formulas and primary-to-secondary gain ratios after moving to two sessions per week.
- Exact training gain rates and secondary-gain ratios for Skating Skills, Musicality, Artistry, and Mentality; define when practice also improves specific choreographic/step skills and Composure.
- Jump proficiency ceilings after the new potential model is introduced.
- Exact spin variation catalogue, canonical labels, unlock thresholds, and feature eligibility.
- Simplified ISU spin level-feature rules and rule-version data format.
- Skill deterioration grace periods, decay rates, related-skill maintenance map, and relearning bonus.
- Competition tier weights, placement bonus, expectation calculation, and experience diminishing-returns curve.
- Pressure formula, rivalry strength, and how pressure changes after an early mistake.
- Whether and how pressure differs numerically between individual elements and program segments.

Until these are decided, use clearly labelled provisional values in isolated configuration and do not present them as design-approved.

## 14. Recommended implementation sequence

1. Inspect current models, training, capability, career cycle, save format, and tests. Report discrepancies before editing.
2. Design and implement current attributes versus per-attribute potential, plus Energy and backward-compatible save migration.
3. Implement the two-session weekly training scheduler and rebalance per-session gains against the expanded training catalogue and D9 pacing target.
4. Implement targeted jump training with secondary general Jumping growth and diminishing returns.
5. Implement spin basic positions, variations, parent unlock/cap rules, and targeted spin training with secondary general Spinning growth.
6. Implement Footwork, Skating Skills, Musicality, Artistry/choreography, and Mentality training with clearly separated primary and secondary outcomes.
7. Implement weekly practice tracking, grace periods, hybrid deterioration, and faster relearning.
8. Implement age-dependent development/maintenance effects.
9. Implement competition experience and pressure.
10. Add/adjust tests and run multi-season simulations before tuning numbers.

Do not attempt to implement every future system in one large rewrite. Keep each stage playable and testable.

## 15. Implementation status

| Step (section 14) | Status |
|---|---|
| 1. Inspect code, report discrepancies | Done 2026-12-28; resolved as decisions D1-D6 below |
| 2. Current attributes vs potential, Energy, save migration | Existing implementation done 2026-12-28 for the attributes/resources then in scope. The eight attributes of D18 were built 2026-12-30 (D20). Energy replaces fatigue everywhere (D4); v1 saves upgrade (energy = 100 - fatigue, potential from the starting skater, never below current). |
| 3. Targeted jump training (with D1, D5) | Next. Training speeds tuned (D7, D8) against the pacing target (D9); still to build: D1 unlock/cap rules, secondary attribute gains, D5 affinities |
| Random skaters (D10-D12) | Done 2026-12-28: generator, childhood simulation, automatic programs; preset skaters removed |
| Combination flow, Plan B, tag-on, wording (D13-D16) | Done 2026-12-28 |
| Layout rules for spins and combinations (D17) | Done 2026-12-28 |
| Web version (browser, phone first) | Done 2026-12-28: the engine runs step by step; `webapi.py` + `web/` with the 6-button pad; GitHub Pages |
| Two sessions a week, attribute training (steps 3 and 6, D18) | Done 2026-12-30, see D20 |
| Harder game: jump patterns, nerves, combination training, jump quality, overcoming weaknesses (D40-D45) | Done 2026-12-31 |
| 4. Spins | Partly done 2026-12-31: one mastery per spin, flying and combination rules (D48) |
| Injuries from training, mostly when tired (D50) | Done 2026-12-31 |
| Learning from competitions: mentality and mastery (D58) | Done 2027-01-02 |
| 5, 7-9 | Not started |

## 16. Decisions log

Decisions made after the specification above, while reviewing it against the code. Where they conflict with earlier sections, these take precedence.

### D1. Jump ladder: unlock at 100%, lower jump caps higher jump (2026-12-28)

Replaces the current code's rule that a lower jump is always at least as trained as the jumps above it (`fill_ladders`), which conflicted with sections 4.2 and 8.

1. **Unlock:** a jump opens only when the jump one rotation below reaches **100%** proficiency (2T → 3T, 1A → 2A → 3A, 3T → 4T, and so on). The threshold is a data value, provisionally 100.
2. **Separate proficiency:** each jump stores its own proficiency. Training a jump improves only that jump; each jump deteriorates on its own.
3. **Cap:** a jump's usable proficiency can never exceed the usable proficiency of the jump one rotation below. If the lower jump declines (age, injury, neglect), the higher jump is capped at the lower jump's value. Its stored proficiency is kept, and becomes usable again once the lower jump is trained back up. This mirrors the spin parent cap in section 7.1.
4. **Train the base first:** training a capped jump cannot raise its usable proficiency above the cap; the lower jump must be trained first.
5. **Stays open:** once a jump has opened, it stays open even if the lower jump later drops below 100%. It can still be trained, but only up to the cap.
6. **Existing skaters:** jumps that starting skaters or existing saves already have trained stay open, even where the lower jump is below 100%. They are still subject to the cap. The 100% rule applies to jumps opened from now on.
7. **Limit below 100 (amended 2026-12-28):** the next jump opens when the jump below reaches 100% **or its limit, whichever is lower**. A skater whose natural limit on a jump is below 100 can still attempt the next jump, which stays capped by the cap rule (point 3). Without this, a weakness could block a jump for a whole career.

100% proficiency is still not a guaranteed landing: effective consistency stays capped below 100 (currently 99) and condition, Energy and pressure still apply.

### D2. Step sequences: one skill, level from proficiency (2026-12-28)

Section 4 covers jumps and spins only. Step sequences use a simple model in v1; the focus stays on the RPG systems.

1. **One skill:** "Step sequence" has a single proficiency, replacing today's separate per-level ladder (StSqB to StSq4).
2. **Levels from proficiency:** each level (Base to 4) needs a minimum step-sequence proficiency, and the higher levels also a minimum Footwork. The requirements are data values, provisional until tuned.
3. **Planning above her level is allowed:** a program can plan a level she doesn't meet yet. That element is likely to go wrong or lose a level, like other elements beyond her capability.
4. **Training:** a step-sequence week gives the main gain to step-sequence proficiency and a smaller gain to Footwork, the same pattern as jumps and spins (section 4.2). Proficiency deteriorates like other skills (section 8).
5. **Choreographic sequence:** stays one skill with no levels. Its training can improve Artistry, with Musicality as a secondary outcome when the session includes music interpretation. The exact gain split remains provisional.
6. **Later, not v1:** step sequences could be mastered at the level of individual turns and steps (a construction model like spins). Out of scope until the RPG systems are in place.

### D3. Spins: unchanged until the spin step (2026-12-28)

Today's spin model (fixed codes with levels such as `FCSp4`, `CCoSp4`) keeps working unchanged until implementation reaches the spin step (section 14, step 4). The open spin questions (variation catalogue and names, level features and rules, variation unlock thresholds, and how a construction maps to a spin code and level on the score sheet) are decided at that step, one by one.

### D4. Energy replaces fatigue; Stamina only affects programs (2026-12-28)

Refines section 2.4.

1. **Energy replaces fatigue everywhere it is used today:** low Energy lowers effective consistency in competition and makes a bad condition of the week more likely (time limits follow effective consistency). The initial design also proposed lower training gains, but this was explicitly deferred by D7; Energy does not change training gains for now.
2. **Stamina affects programs only:** it sustains execution quality and consistency as a program goes on (especially the second half of the free skate). It no longer changes how much Energy training or competing costs. Energy costs and recovery are the same for every skater (values provisional).
3. **Old saves:** Energy = 100 - fatigue.
4. **Later, not v1:** a stronger in-program Stamina effect can make fitness weeks more valuable, without linking Stamina to Energy.

### D5. Strengths and weaknesses become training affinities (2026-12-28)

Today strengths/weaknesses (element families such as Lz, F, LSp, StSq) add +-8 effective consistency in competition and also count as extra/less talent in training.

1. **Affinity:** a strength makes that family learn faster and allows it to be trained higher; a weakness makes it learn slower with a lower limit. Exact effects are provisional data values.
2. **No flat competition bonus:** competition execution comes from proficiency, which already reflects the affinity, so the old +-8 is removed to avoid counting it twice.
3. **Mostly fixed:** like potential, affinities are part of who the skater is and rarely change.
4. Attribute potential (section 2) is the broad talent; affinities are the finer detail within it.

### D6. Edge flaws: a born characteristic that training can correct (2026-12-28)

1. **A characteristic, separate from affinities:** a skater can be born with an edge flaw on a jump, shown as in real judging: **"!"** (unclear edge, milder) or **"e"** (wrong edge, more severe). For example, Mira could have "! Flip".
2. **On the score sheet:** when the flawed jump is skated, it can be called with "!" or "e" and lose GOE and/or base value, as in ISU judging. Call chances and penalties are provisional.
3. **Correction:** edge-correction practice can eliminate the flaw over time, typically "e" -> "!" -> gone.
4. **Open:** which jumps can carry a flaw (proposed: Flip and Lutz only, as in real edge calls); whether edge correction is its own weekly activity (proposed: yes, using that week's one activity); how many weeks a correction takes; whether a corrected flaw can return (for example under pressure or after a break); penalty and call-chance values.

### D7. Training gains: no Energy effect for now; random factor kept (2026-12-28)

1. Energy does not change training gains for now. Energy still has its costs, rest still restores it, and low Energy still lowers competition consistency and makes a bad week more likely (D4). This sets aside "low Energy reduces training effectiveness" (section 2.4) until it is revisited.
2. The weekly random factor stays at +-25% (each value in the range equally likely; repeatable with `--seed`).

### D8. Training speed by rotation and level (2026-12-28)

Skaters should be busy: easy elements are mastered in weeks, and each rotation or level takes longer. Weekly gain = base x talent/70 x room left under her limit (never below 25%, so the last stretch to the limit doesn't crawl) x condition, +-25% random. Values provisional, in `rules.json`:

| Element | Base gain | Target: weeks from 0% to 100% at average talent |
|---|---|---|
| Single jump | 80 | 2-3 |
| Double jump | 48 | about 5 (a quarter of the earlier pace) |
| Triple jump | 24 | about 10 (a quarter of the earlier pace) |
| Quad jump | 12 | about 20 |
| Axels | 1A 64, 2A 36, 3A 18 | between the neighbouring rotations (1A is 1.5 rotations, and so on) |
| Spin / step levels Base, 1, 2, 3, 4 | 140, 80, 62, 50, 50 | 1, 2, 3, 4, 4 weeks |

Replaced for the 3A and quads by D39: only rare talents can learn them, and more slowly.

Talent shifts these: a more talented skater is faster, a weakness slower and may hit a limit below 100.

### D9. Pacing target: full program by the junior debut (2026-12-28)

The training numbers (D8) are tuned against this target:

- An **average skater** (all attributes 70, no strengths or weaknesses, Normal condition, average luck) who **starts from zero at about age 6** has the standard short and free program by about **age 13, the junior debut**.
- One season = one year. A season has 28 weeks, of which about 18 are training weeks (competition weeks and rest weeks take the rest).
- Standard programs used for the check:
  - Short: 3Lz+3T, 3F, 2A, LSp4, FCSp4, StSq3 (or 4), CCoSp4
  - Free: 3Lz+3T, 3F, 3Lo, 3Lz+2T+2Lo, 2A+3T, 3S, 2A, FCSp4, CCoSp4, FCCoSp4, StSq3 (or 4), ChSq1
- Simulated with the current numbers: every single and double at 100%, triples, spins and steps at 90%: **129 training weeks, about 7 seasons**. Everything at 100%: 145 training weeks, about 8 seasons. Breakdown at 90%: singles and doubles 44 weeks, triples 40, spins 32, steps and choreo 13.
- Spin levels still open at 50% of the level below (D3). If spins get a 100% unlock rule at the spin step, the spin share grows (to roughly 60 weeks) and the numbers need re-tuning against this target.
- Talent shifts the pace: talented skaters get there sooner, and weaknesses slow or cap single ladders.

### D10. Random skaters, generated by simulating their childhood (2026-12-28)

1. A new skater is generated: a potential for each attribute (average 70), strengths and weaknesses, composure, traits, and the age she started skating (mostly about 6; provisional weights 5: 15%, 6: 40%, 7: 30%, 8: 15%).
2. Her abilities come from **simulating every week from her start age to her current age with the real training rules**, following a sensible coaching plan: lower rotations and levels first, about two jump weeks per spin/step week, rest when energy runs low, no training in competition weeks. The plan first builds what the standard programs need (triples and 2A, the four standard spins plus any spin she is strong at, steps, choreo), then everything else (3A, quads, other spins).
3. Because it uses the real rules, generated skaters automatically stay consistent with the pacing target (D9) and with any later change to training.
4. She gets a legal short and free program built automatically from what she can do: reliable jumps (value = base value x training^2), the highest learned spin and step levels, realistic combinations (no jump twice in one combination, three-jump combinations end with doubles in the usual order, no element twice).
5. Until attributes can grow through training (section 14, step 3), **current attributes equal potential**, except Stamina (already trainable), which starts 5-15 below potential. Revisit at step 3, when current attributes should start lower and grow during the simulated childhood.
6. Measured (60 skaters per age, average talent): at 9, about 5.7 of 6 singles at 90%+ and doubles starting; at 13, all singles and doubles, 1.3 of 5 triples at 90%+ and 3.2 of 4 standard spins at level 4; at 15, 4 of 5 triples. That is about one season behind D9's "full program at 13": generated skaters start a little later on average (about 6.5), rest earlier, and get some bad-condition weeks.

### D11. No preset skaters (2026-12-28)

The game has no preset skaters: every career starts with a generated recruit (age chosen by the player or random; roll again until happy). The former presets (Mira, Ines, Rin) are kept only as test fixtures. Version-1 saves of those skaters still upgrade with their original potentials.

### D12. Club reputation raises the average talent of recruits (2026-12-28)

As the club becomes more popular, recruits are more talented on average: average potential = 70 + 15 x reputation/100 (provisional). It shifts the odds and never guarantees an elite recruit (section 11). How the club gains reputation is open; until the club system exists, reputation is 0.

### D13. In a combination, each landing affects the next jump (2026-12-28)

A clean landing helps the next jump, a bad one hurts: the next jump's effective consistency changes by +5 (clean), -15 (shaky) or -30 (under-rotated), provisional values in `rules.json` ("combo_flow"; stronger since D59). Through consistency this also changes its time limit and landing chance. A fall still ends the combination.

### D14. Plan B: decide mid-combination (2026-12-28)

After a shaky or under-rotated jump with more jumps to come (including before the third jump of a three-jump combination), the player chooses: **go for it** (with the D13 penalty), **double it** (one rotation less, e.g. 3T -> 2T: fewer keys, easier layout, her training on the double), or **skip it** (the combination ends; no risk, no points). Live screen: Space / D / S, on the same line, with a short window (up to 3 seconds, raised from 1 after playtesting) while the timer keeps running; no answer = go for it. No choice appears after a clean landing. Type-then-Enter mode asks a prompt; auto mode decides by rule (doubles or skips when the next jump's consistency would fall below 60). The score sheet shows what was done (`3Lz+2T`).

### D15. Make-up: tag the missing jump on to a later solo jump (2026-12-28)

1. A combination that ends short (skipped, or a fall) leaves the first missing jump **owed**. A doubled jump does not (the combination was completed).
2. When a later **solo jump lands clean**, the player is offered to tag the owed jump on (or the same jump one rotation less): Space = add, D = add the double, N = no; no answer = no tag-on.
3. Offered only if the program as it would then be skated stays legal: no new rule problems (for example at most 3 combinations in the free skate, no jump used more than twice). The double is offered on its own when only it is legal.
4. One make-up per missed combination. The score sheet shows the solo jump as the combination (planned `3F`, executed `3F+3T`). The tag-on jump gets the D13 flow from the clean solo landing. Every missed combination is remembered (fixed 2026-12-28: the first version only kept the most recent one); each later clean solo jump is offered the most valuable missed jump that can still legally be tagged on.

### D16. Spins and steps don't "under-rotate" (2026-12-28)

On screen, the two-mistake outcome is called UNDER-ROTATED only for jumps; for spins and steps it is LOST LEVEL (the element really drops a level).


### D17. Layout rules for spins and combinations (2026-12-28)

Found in playtesting: generated programs had an FCCoSp in the short program and two three-jump combinations in the free skate. The rule checker didn't check either. Added (simplified senior women, in `rules.json` "program_rules"):

- **Short program spins:** exactly one flying spin (FCSp or FSSp), one layback spin (LSp) and one change-foot combination spin (CCoSp).
- **Free skate spins:** three different spins, filling: a combination spin (CCoSp or FCCoSp), a flying spin or spin with a flying entry (FCSp, FSSp or FCCoSp), and a single-position spin.
- **Combinations:** at most two jumps in the short program; in the free skate at most three, and only one three-jump combination.

The program builder for generated skaters follows these rules (checked over 210 generated skaters, ages 6-19) and also avoids the same jumps twice in reordered combinations. Not yet checked (possible later rules): an Axel in the free skate, and the short program's solo-jump requirements.


### D18. Explicit skating, musicality, and mentality attributes (2026-12-29)

The core athlete model expands from six to **eight attributes**. The existing broad Skating attribute is renamed/redefined as Skating Skills; Musicality and Mentality are added as independent core attributes. Do not retain a separate broad Skating attribute alongside Skating Skills.

1. **Skating Skills** covers edge quality, speed, flow, control, and ice coverage. It is distinct from Footwork.
2. **Footwork** covers turns, steps, and transitions, including the technical capability used in step sequences.
3. **Musicality** covers rhythm, timing, phrasing, interpretation, and connection between movement and music.
4. **Artistry** covers expression, presentation, performance quality, and overall artistic impression. It is distinct from Musicality.
5. **Mentality** covers focus, confidence, discipline, adaptability, resilience after mistakes, and sustained concentration.
6. **Composure remains separate** from the eight core attributes. It measures competitive pressure response; Mentality is the broader underlying psychological capability. Mentality may support Composure, but the two must not be conflated or double-counted.
7. Training catalogue entries must target these capabilities distinctly: skating-skills practice develops Skating Skills; musicality practice develops Musicality; choreography/artistic-performance practice develops Artistry and relevant choreographic proficiency; mental preparation develops Mentality. Any secondary gains, including Composure, must remain modest and explicitly configured.
8. Attribute current values and potentials apply independently to all eight core attributes. Save migration must preserve the existing Skating value as the initial Skating Skills value and initialize new Musicality and Mentality values/potentials through explicit backward-compatible defaults; do not silently randomize or discard existing skater ability.

Exact formulas, starting distributions, training gains, and secondary interactions remain provisional and require simulation.

### D19. Future: program-specific quality and PCS model (2026-12-29)

**Status: Future TODO only. Design direction agreed; not implemented and not numerically specified.**

PCS should reflect both the skater's underlying capabilities and how effectively those capabilities are expressed through a particular program. Do not calculate PCS as a direct conversion of athlete attributes into points.

Keep three concepts distinct:
1. **Athlete capability:** the skater's eight core attributes, Composure, and relevant learned skills/proficiencies.
2. **Program quality and fit:** the quality of the program's choreography, music selection, transitions, structure, and how well these choices suit the skater.
3. **Program execution:** how well the skater actually delivers the program, including familiarity, consistency, condition, stamina over time, and competitive delivery.

The three PCS components used by the ISU since 2022-23, and by the game's scoring code, should be evaluated separately, using relevant athlete capabilities together with program design and execution:
- **Composition:** program design, including what was formerly judged as Transitions
- **Presentation:** performance and interpretation of the music
- **Skating Skills:** edges, speed, flow, control, and ice coverage

Program quality should eventually be a separate development system from permanent athlete attributes and element proficiencies. Programs may be developed, improved, replaced, and reused. Program run-throughs/practice should improve program familiarity and performance consistency, without necessarily increasing the skater's underlying attributes.

This creates a future gameplay distinction between **training the athlete** and **preparing a competition program**. A skater's attributes alone should not guarantee a high PCS result: choreography and music must provide opportunities to demonstrate those capabilities, and execution must realize the program's potential.

Do not implement a dedicated program-building phase, seasonal workflow, program-quality attributes, scoring weights, or numerical formulas yet. Those details remain future design work.

### D20. Two sessions and eight attributes, as built (2026-12-30)

All numbers are PROVISIONAL, in `data/rules.json`.

1. **Two sessions a week**, any mix. Element gains per session are about three quarters of the old weekly gain, energy costs about half. A quarter of the simulated childhood sessions go to attributes. Pacing still meets D9: at 13, a generated skater has all singles and doubles, 2 of 5 triples, and 3 of 4 standard spins at level 4.
2. **Potential sets learning speed and limits** of elements (before: the current value). The current value counts when she skates.
3. **Attributes grow.** A recruit starts skating at 35% of her potential and reaches about 65-70% at 13 and 80% at 17. This settles D10 point 5.
4. **Attribute sessions:** skating skills (also some Footwork), musicality (some Artistry), performance (Artistry), mental training (a little Composure, up to 80), and fitness (Stamina). Jumping, Spinning and Footwork grow from training their elements; choreographic elements build Artistry. An element at her limit can still be practised for its attribute.
5. **Effects of the new attributes, to be confirmed by the owner:** Presentation is 40% Artistry, 30% Musicality and 30% Composure (was 70% Artistry). Mentality softens the penalty a bad landing puts on the next jump of a combination: none at 50, 40% less at 100.
6. **Old saves (format 7)** keep every value. Skating becomes Skating Skills. Musicality starts equal to Artistry with at least 10 points of room, Mentality at the neutral 50 with potential 70, and the choreographic spin at the level of her choreographic sequence.

### D21. Easier PCS, reputation, more chance (2026-12-30)

Owner feedback after playing: components were too hard to raise, reputation should count, and
rest and attribute sessions should vary too. Replaces D20 points 4 and 5 where they differ. All numbers PROVISIONAL.

1. **Attribute sessions give more:** 3 points per session (was 2), at full speed until 20 points below her limit (was 40).
2. **More weight on trainable attributes:** Composition is 40% choreography, 30% familiarity and 30% Musicality (was 60/40 without Musicality). Presentation is 45% Artistry, 45% Musicality and 10% Composure (was 40/30/30). *These shares were replaced by club D30: familiarity moved from Composition to Presentation.*
3. **Limits can rise:** at her potential, an attribute session raises the potential itself, about 1 point per 2 sessions, at most 10 points per attribute. Only the five attributes with their own session (skating skills, musicality, artistry, mentality, stamina), so jump and spin limits do not move. An event between weeks never raises a limit.
4. **Reputation (0-100)** adds up to 1.0 to each of the three component marks, about 12 points over both programs in Senior. Every placing earns some, more at bigger events (win: Local 4, Regional 7, National 12, International 18), less the closer she is to the limit of that level (20, 40, 65, 100) and category (Novice 20, Junior 50, Senior 100). Bad results cost nothing; 8% fades each season. Rivals have a reputation from their level and ability. This is the skater's reputation; the club reputation of recruiting is separate.
5. **Every session varies:** breakthrough (7%, double), good (20%, x1.4), normal (45%), slow (21%, x0.6), nothing worked (7%, x0.1). Rest varies less (x0.3 to x1.6). The average stays about the same.
6. **Week events:** about one week in five has a small surprise (a cold, a good weekend, a visiting coach), from `data/week_events.json`. None is a lasting setback.
7. **Pacing** still meets D9 (at 13: all singles and doubles, 2.3 of 5 triples, 3.1 of 4 spins at level 4). In the simulated childhood, 12% of the sessions go to other things and 15% of the rest to attributes. Thirty sessions on the three component attributes now give about +17 PCS at age 13 (was +7), +8 at 17 (was +6) and +5 at 19 (was +2).
8. **Save format 8:** her past results count for reputation; everything else is kept.

### D39. The 3A and quads are for rare talents (2026-12-30)

Owner's request: only a few skaters, with high jumping ability or a natural gift for that jump, should be able to learn a 3A or more. This replaces the limits of about 55% (3A) and 40% (quads) an average skater had. All numbers PROVISIONAL, in `rules.json` (`rare_jumps`, `jump_gain_by_code`, `jump_gain_by_rotation`).

1. **Who can learn it:** Jumping potential 90+ for the 3A and 94+ for quads (not with a weakness in that jump), or a strength in that jump with potential 72+ (3A) or 80+ (quads). Everyone else sees the jump as locked, with the reason.
2. **How rare:** of average recruits about 4% can learn a 3A (was 57%) and 1-2% each quad. For a club with reputation 100 it is about 24% and 10-12%.
3. **Learning is about half as fast:** base gain 7 for the 3A (was 13.5) and 5 for quads (was 9).
4. **Rivals follow the same rule:** about 3% of the skaters at Worlds have a 3A (was 81%), so the best fields score lower.
5. **Older careers:** a skater who already trained one of these jumps without the talent keeps what she has, but it no longer grows.

### D40. Every jump has its own button pattern (2026-12-31)

Owner's request: harder buttons, above all for jumps, with more two-thumb presses, harder as the jump's score goes up, and a recognisable pattern per jump. All numbers PROVISIONAL, in `rules.json`.

1. **Pattern:** each jump has a fixed order of hands (`jump_patterns`: L = left/blue, R = right/red, B = both). The toe loop starts blue red red blue blue, the owner's example. Which of the thumb's three buttons to press is still random (since D57 fixed for each program). The training screen shows the patterns.
2. **Harder with value:** a jump worth more never has fewer presses (3T 7, 3F 9, 3Lz 10), and always has less time per button (`jump_pace`: 3% less per point of base value). Every triple and quad, the 1A and 2A, and the 2Lo, 2F and 2Lz now have two-thumb presses.
3. **Other elements:** the base time per button is 6% shorter; the longest step sequences have one or two two-thumb presses.
4. **One slip on a two-thumb press is one mistake** (before, the second thumb could count as another one).
5. The terminal can't see two keys at once: it follows the same left/right pattern with single keys.

### D41. Nervous skaters get more surprises (2026-12-31)

Owner's request ("trainer is more nervous" was read as the skater's composure). Buttons change more often in general (jumps 15% to 38%, was 10% to 30%), times 1 + 3% per point of composure below 50, less above it (`nerves`). A second change in the same element is possible (web only). Mental training raises composure. PROVISIONAL. (Replaced by D60: nerves follow mentality.)

### D42. Jumps in combination are their own training (2026-12-31)

1. **Owner's request:** a second or third jump (+2T, +3T...) is learned separately, once the solo jump is at 80%.
2. **As built:** for every jump, as `Skater.combo`. It can't pass the solo jump, learns 2.2 times as fast as the jump itself, and a +3T brings the +2T along. Recruits and rivals learn +1T, +2T, +2Lo and +3T.
3. **Harder than alone:** the lower of both trainings x 0.85 (was 0.95), so it stays harder even after a clean landing (+5, D13), with 7% less time per button.
4. **Save format 10:** an earlier skater keeps her toe loops and loops from 80%, and every second or third jump in her programs, at the level of the solo jump.

### D43. Triples slow down at 80% (2026-12-31)

Owner's request. From 80% on, a triple gains 0.65 of the normal amount per session (`late_jump`). Together with D42, a generated 13-year-old has about one mastered triple (was two), a 15-year-old three (was four), a 17-year-old the same as before.

### D44. Jump quality (2026-12-31)

Owner's request: a training that makes all jumps better. A ninth attribute with its own session, in the club's jump area. Up to 40 it changes nothing; above that, a clean jump has a chance of extra GOE steps ((quality - 40) / 35 on average: about +0.6 at 60, +1.1 at 80). Older skaters start at 40, so nothing changes for them until they train it. PROVISIONAL.

### D45. Overcoming a weakness (2026-12-31)

Owner's request: possible, but rare. Each session on an element (or combination jump) she is weak at has a 1.5% chance to end the weakness for good, which also raises her limit there. Childhood training never does. PROVISIONAL.

### D46. Overall jumping, spinning and footwork sessions (2026-12-31)

Owner's request: training for jumping, spinning and footwork as a whole, which may rarely raise the upper limit. Replaces D20 point 4 and D21 point 3 for these three attributes. All numbers PROVISIONAL, in `rules.json` ("attributes").

1. **Three more attribute sessions**, about 3 points each like the others. They do not raise the training % of any element (owner's decision).
2. **The limit rises only by luck:** each session has a 3% chance of +1 potential (`limit_chance`; more on a good day, less on a bad one), below her limit too, at most 5 points per attribute. There is no steady rise at the limit.
3. **Consequence:** potential sets learning speed and element limits, so a skater just short of the jumping potential for a 3A or quad (D39) can, with patience, get there.
4. Recruits' simulated childhoods don't use these sessions, so recruits and rivals are as before.

### D47. Condition follows Energy (2026-12-31)

Owner's request: condition should come from Energy, not chance. Replaces the weekly roll, and D7 and the "more likely" wording of D4 point 1 where they differ. All numbers PROVISIONAL, in `rules.json` ("conditions").

1. **Tiers by Energy:** Great 90+, Good 75+, Normal 50+, Off 30+, Bad below. Composure no longer plays a part here; it still counts on its own in competition. The condition is updated after every session, at the start of a week and when a save is loaded.
2. **Smaller bonuses:** Great +5 and Good +2 (were +8 and +4), because a rested skater now always has them. Off (-5) and Bad (-10) are unchanged.
3. **Training:** condition already shifted element gains (2% per point), so a tired skater now learns up to 20% less.
4. **Recruits:** the simulated childhood uses one fixed condition (`childhood_condition`), chosen so that recruits stay about as good as before.

### D48. One mastery per spin; seasons start rested (2026-12-31)

Owner's request. Replaces the spin parts of D3, D8, D9 and D20. Numbers are in `rules.json` ("spins", `spin_gain`, `element_also`) and PROVISIONAL.

1. **One mastery (0-100%) per spin, a level every 20%:** Base below 20%, Level 1 from 20%, Level 4 from 80%. In competition, a level she just reached is as reliable as an element at 50%, and one she is 20 points past as one at 100%.
2. **Flying spins** open when their basic position is at Level 2: FCSp needs CSp, FSSp needs SSp, FCCoSp needs CSp, SSp and LSp. The owner asked for a required level; Level 2 is Claude's proposal.
3. **Combination spins** (CCoSp, FCCoSp) can't be mastered further than the weakest of CSp, SSp and LSp.
4. **Slower:** base gain 6 points a session, slowing toward the limit (one level used to gain 37-105 of its own %). At average talent that is about 26 sessions from nothing to Level 4 and 39 to 100%; the old ladder took about 22 in all. A spin session adds about half as much Spinning as before.
5. **Programs:** a planned spin always has her current level, up to the category's highest.
6. **Older saves** (format 11): each spin keeps the highest level she had learned. A flying or combination spin beyond the new rules is kept, but can't grow until the basic spins catch up.
7. **Recruits and rivals** learn the three basic spins, the flying camel, the combination and the choreographic spin first. Their spins grow twice as fast before the player takes over (`childhood_spin_boost`), so they come with real programs: about Level 2 at 11, Level 3 at 13-15 and Level 4 at 17. Rival scores stay about the same.
8. **Energy** is 100 at the start of every season, and there is no surprise event in that week change.

### D49. Slower component growth (2026-12-31)

Owner's feedback on a simulation: PCS grew a little too fast. A session on Performance, Musicality or Skating skills now gives 2 points instead of 3 (PROVISIONAL). Recruits start as before (`childhood_program_boost`). With new choreography every season and 10 such sessions a season, an average 12-year-old goes from about 57 PCS (short and free together, without reputation) to 64 after one season and 79 after five (was 67 and 83).

### D50. Injuries from overtraining (2026-12-31)

Owner's request: too much training, with some randomness, can injure a skater; a severe injury can last a few weeks and cost her mastery of jumps and spins. The numbers are Claude's proposals, PROVISIONAL, in `data/injuries.json`; rules in `skaterrpg/injuries.py`.

1. **When:** from any training session. The chance is 0.3% (owner: rarely also above 50 Energy), plus 0.2% for each point the session leaves her Energy under 50, times 1.5 for jump sessions and 0.5 for attribute sessions: about 0.5% for a jump session of a rested skater, 3.5% for one that ends at 40, 9.5% at 20. Rest, mental training and musicality are safe. The week screen warns and shows the chance when a jump session would end under 50.
2. **How bad:** minor (52%) out for the rest of the week and 1 more, moderate (28%) 2 to 3 more, severe (14%) 3 to 6 more. About 6 in 100 injuries end her career (owner's request, 2026-12-31; raised from 2 in 100 because the owner wanted it more often): she retires at once, with the usual farewell, and the club signs its next skater (club D41).
3. **While injured** she can only rest or do mental training and musicality, and she can't compete, so she withdraws from events in that time.
4. **A severe injury** also costs, for every week out, 1 point on double jumps, 2 on triples, 2.5 on quads (alone and in combination) and 1 on every spin's mastery. Single jumps stay, and nothing is forgotten altogether.
5. **The break between seasons** heals everything.
6. **Measured** over 3,000 simulated seasons each: about 0.2 injuries a season for a coach who rests her whenever Energy is under 60 (so no session ends under 50), 0.3 when resting under 50, 0.8 under 40, 1.2 under 30 and 1.5 under 20.
7. **Not affected:** recruits' childhoods and rivals have no injuries. Save format 12.

### D51. Stricter GOE (2027-01-01)

Owner's feedback from playing: GOEs are a little too lenient. The numbers are Claude's proposals, PROVISIONAL, in `rules.json` under `goe`.

1. **Every clean element** loses 0.75 of a step, and above +2 only half of the rest counts. A clean element still never goes below 0. Mistakes and falls are as before.
2. **Judge variation** is now anything up to one step either way, not a whole step now and then, so that small gains in training always show in the average.
3. **Measured** on clean jumps, typing in 40% of the time: a solid skater averages +2.2 (was +3.5), a strong one +3.0 (was +4.7), a top one +3.8 (was +5.0).
4. **Rivals** are judged the same way. In a small simulation the winning total at Worlds went from about 223 to 214. The 180 points for a Grand Prix invitation are unchanged.

### D52. More changes, and hidden buttons (2027-01-01)

Owner's request: a little more challenge, above all in key changes, with some drastic cases where the buttons are hidden, to memorize or even guess. The numbers are Claude's proposals, PROVISIONAL, in `rules.json` (`surprise_chance`, `hidden`); code in `pad.py`.

1. **Changes** come about a third more often (jumps 20% to 50%, was 15% to 38%).
2. **Memorize:** 2 to 5 buttons in a row are marked from the start and go dark after the first press. Looking longer costs time, and with it GOE.
3. **Guess**, only when her mentality is more than 10% below what the event asks for (owner, 2027-01-01; below 72 at the Olympics, `guess_from`): one button never shows; its color says which thumb, so it is one in three. A wrong guess is one mistake.
4. **How often:** 6% to 20% of elements by difficulty, times her nerves like the changes; 3 in 10 of them are a guess when she is that short of mentality, none otherwise. A free skate has about 1.5 elements with hidden buttons and 4 with changes. Never both in one element or jump, never the first button, and nothing hidden in elements shorter than 4.
5. **Web version only.** The terminal only gets the more frequent changes. Rivals are not affected, as they don't press buttons.

### D53. Bigger events ask for more mentality (2027-01-01)

Owner's request: larger competitions should require higher mentality. The numbers are Claude's proposals, PROVISIONAL (`mentality` in `events.json`, `pressure` in `rules.json`); rules in `pressure.py`.

1. **What events ask for** (Senior): local 40, regional 50, national and international opens 60, Challenger 62, Grand Prix 65, continental 70, Grand Prix Finals 72, Worlds 75, Olympics 80. Junior 10 less, Novice 15 less.
2. **Not a gate:** she can always compete. For every point she is short, her consistency is 0.25 lower and buttons change or hide more often (since D60 3%). More mentality than needed adds no consistency, but since D60 it makes her calmer.
3. **Shown** in the season plan and before each program. Mental training raises mentality.
4. **Rivals** feel it too. In a small simulation the winning total at Worlds fell by about 2 points.
5. **Measured at the Olympics** (12 simulated fields, 276 rivals): 23% have the 80 it asks for, about 5 of 23 a field, and 1 or 2 of the top 3. Another 42% are at most 10 short and lose about 2 points; 27% are 11 to 20 short (about 5 points); 8% more than that (about 7 points).

### D54. A bad season costs reputation (2027-01-01)

Owner's request: reputation should be limited in Novice and Junior, and may decrease after a really bad season. The numbers are Claude's proposals, PROVISIONAL (`reputation` in `rules.json`).

1. **Limits** were there since D21 (Novice 20, Junior 50), but a surprise between weeks could push her past them. Now it can't. The career record shows the limit. A Senior who goes back to Junior keeps what she has.
2. **Bad season:** at the end of a season with at least two events above Local (Grand Prix Finals left out), her average finish counts, from 0 (always won) to 1 (always last). From 0.6 she loses 15% of her reputation, from 0.8 30%, on top of the usual 8%. In a field of 12, 0.6 is an average of about 8th place, 0.8 about 10th.
3. **One bad result** still costs nothing by itself.

### D55. The short program's place moves the free skate's components (2027-01-01)

Owner's request: the later groups tend to get slightly higher PCS. A skater who does better than expected in the short program gets slightly higher components in the free, and one who does worse slightly lower. (A first version, a penalty for mistakes, was replaced the same day.) What counts as expected and the numbers are Claude's proposals, PROVISIONAL (`short_to_free` in `rules.json`).

1. **Expected place:** her place in the short by components alone, the judges' view of her. Third in the short with the eighth-best components is five places better than expected.
2. **The shift** on each free-skate component: 0.25 from 15% of the field (4 places of 24, 2 of 12), 0.5 from 40% (10 of 24, 5 of 12), up or down. At least 2 places. In Senior 0.25 is 2 points, 0.5 is 4.
3. **Rivals** have the same rule, so they now skate the free after everyone's short. Novices have no short program.
4. Shown before the free skate and on its score sheet.
5. **Measured** in 4 simulated fields each: about 3 in 10 skaters at Worlds and the Grand Prix and 4 in 10 at Nationals get a shift, up about as often as down, and 1 in 10 or fewer the full 0.5 except at Nationals (about 1 in 7).

### D56. Small swings per competition (2027-01-01)

Owner's request: some more randomness, with the same upward trend from training but a little variation per competition. The numbers are Claude's proposals, PROVISIONAL (`day` in `rules.json`); rules in `day.py`.

1. **Her form,** drawn for each program: usually up to 7 points of consistency either way, never more than 14. From 7 on, the screen before the program says she feels sharp or a little off.
2. **The judges,** drawn for each event and the same for everyone: up to 0.7 of a GOE step more generous or strict on clean elements.
3. **Her components,** drawn for each program: usually up to 0.35 either way.
4. **Condition** still follows energy without chance (D47); this comes on top. Rivals have the same swings.
5. **They average out.** Measured with a test skater around 180 points and a nearly perfect player, 250 competitions each: the average stays the same, and the usual swing of her total goes from about 3.5 to 6 points. With 5 points more training in everything she beats her former score 82% of the time, with 10 more 96%.
6. **Raised the same day** at the owner's request ("a little more swing"), from 5 points, half a step and 0.25.

### D57. The buttons of a program stay the same (2027-01-01)

Owner's request: the buttons should stay the same throughout competitions, unless the player makes changes within the program or changes the program.

1. **They belong to the element in this choreography,** so the player can learn a program by heart. The same jump in the short and the free has different buttons (but the same hand pattern, D40).
2. **New buttons:** a changed element gets new ones, the others keep theirs. New choreography, also with the same elements, changes all of them. Moving an element, refreshing the choreography or a spin reaching a higher level keeps them (a longer spin adds buttons at the end).
3. **Surprises stay random:** changing, dark and hidden buttons (D41, D52) still come on top, so a guess can be answered by someone who knows the program.
4. **Save format 14.** Earlier programs get fixed buttons from now on.

### D58. She learns from competitions (2027-01-02)

Owner's request: success in an event may raise mentality and an unexpected failure lower it, and elements may gain mastery through competition. What counts as success or failure and the numbers are Claude's proposals, PROVISIONAL (`experience` in `rules.json`); rules in `experience.py`.

1. **Expected** is her own average total at her last three competitions at this level. Her first one can't be a failure.
2. **Mentality** (owner: competing should help it as much as training, if not more). An ordinary result gives about +3, as much as a session of mental training. **Success,** a podium or a total at least 6% above the expected, gives +6, as much as a whole week of it, and +8 for both. Less near her limit, as in training, and never past it.
3. **Unexpected failure,** a total at least 10% below it without a podium: about -2, from 15% below -3. Never below 20. Training brings it back.
4. **Bigger events count more:** the points are for an event that asks for 60 mentality (Nationals), a third less at a local one (where training helps more), a third more at the Olympics.
5. **Elements,** now and then: a competition has a 35% chance that it clicks (owner: a random event, not every time). Then each jump, spin or sequence she does cleanly counts as a quarter of a training session, once; jumps later in a combination count for their combination training. Falls, pops and under-rotated jumps teach nothing and cost nothing. Limits and prerequisites are those of training.
6. **Measured** with a test skater skating by itself, 24 runs of 8 Senior events: her mentality went from 50 to about 69 of a possible 75, the same as after eight sessions of mental training (68). About 1 in 10 results was a failure. Over many events the elements gain a little under half of what two training sessions per event would give, spread thinly over everything she landed.
7. **Rivals** don't learn this way; their growth between events is already simulated.

### D59. A shakier first jump makes the second less consistent (2027-01-02)

Owner's request: in a combination, if the first jump is a little shaky, the second jump's consistency should be lower. D13 had this, but it was too weak to notice and did not see degrees. The numbers are Claude's proposals, PROVISIONAL (`combo_flow` and `tight_landing` in `rules.json`).

1. **Shaky** now costs the next jump 25 points of consistency (was 15), **under-rotated** 45 (was 30).
2. **Clean but late** is a tight landing: up to 60% of the jump's time used gives the +5 as before, then it shrinks to -10 when all of it is used.
3. **Mentality** softens the losses as before. It also applies to the third jump, to tagged-on jumps and to rivals.
4. **Shown** while the next jump is skated, in the browser: "62% (−25)" next to the jump.
5. **Example** (a test skater, 3Lz+3T, perfect buttons): the 3T holds 89% of the time after a good 3Lz, 85% after a late one, 65% after a shaky one (was 81%) and 34% after an under-rotated one (was 58%). The average free skate without a player drops by about 0.3 points.

### D60. Nerves follow mentality (2027-01-02)

The owner asked how "nervous" is linked to mentality. It was mostly composure, a separate stat that training hardly moves, so a skater with high mentality could still be nervous. The owner agreed to change it. Numbers are Claude's proposals, PROVISIONAL (`pressure` and `nerves` in `rules.json`); rules in `pressure.py`.

1. **Her mentality against the event decides:** each point below what it asks for makes buttons change or hide 3% more often, each point above 3% less often, never less than a quarter of the usual.
2. **On screen** before a program: "nervous" from about 8 points short, "calm" from about 8 points to spare.
3. **Composure** is a small personal difference on top: 0.6% a point from 50 (was 3%), never enough by itself for either word. It still plays its small part in consistency, time per button, landings and Presentation.
4. **So** the same skater can be calm at a club cup and nervous at the Olympics, and both mental training and competing (D58) make her calmer.

### D61. Plan B jumps are less consistent than planned ones (2027-01-02)

Owner's request: for Plan B, consistency should be lower than planned. Read as: a jump she did not plan is less consistent than the same jump would be if it were in the program. The number is Claude's proposal, PROVISIONAL (`plan_b.unplanned` in `rules.json`).

1. **Doubled and tagged-on jumps** (D14, D15) lose 15 points of consistency, on top of what the landing before does (D13, D59).
2. **Going for it** is still the plan and loses nothing extra; skipping has no jump.
3. **Rivals** have the same rule and take it into account when they choose.

The career record also shows TES and PCS for the short program and the free skate apart, per result and as season averages with their change (owner's request, same day). Results from before save format 13 still have none.
