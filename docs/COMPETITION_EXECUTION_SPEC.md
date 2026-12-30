# Competition Execution and Competitive Judgment Specification

*Status: Core jump-execution and Plan B implementation exists. The second-half jump bonus is implemented (section 6.1); other scoring details remain subject to season-rule validation.*
*Last updated: 2026-12-29.*
*Scope: Women's singles competition, jump execution outcomes, Plan B decisions, and AI Competitive Judgment.*

This document formalizes the agreed design for jump execution, scoring integration, and AI tactical decision-making. Core execution and Plan B behavior have been implemented, as has the second-half jump bonus. Probability formulas and balance values remain configurable and subject to simulation. Competition category eligibility, season selection, and category-specific program requirements are defined separately in [COMPETITION_CATEGORIES_SPEC.md](COMPETITION_CATEGORIES_SPEC.md); this document's rule-evaluation architecture must consume those category/season rules.

## 1. Goals and principles

The competition system must distinguish what a skater intended, what she actually attempted, what technical call was made, and how the element was scored.

The design follows these principles:

1. **Jump-specific mastery is the primary driver of execution reliability.** Training one jump primarily improves that jump.
2. **Mistakes are distinct outcomes.** A pop, a fall, a quarter call, an under-rotation, and a technical downgrade must not be collapsed into one generic "under-rotated" state.
3. **Execution is probabilistic.** Higher mastery shifts the outcome distribution toward better execution but never guarantees a clean result.
4. **Plan B preserves player agency.** It presents physically possible options without filtering or warning based on program legality or scoring consequences.
5. **Rules and scoring evaluate what happened.** The completed executed program is assessed by the rule and scoring systems.
6. **Competitive Judgment improves AI decisions, not skating ability.** It does not change execution probabilities or directly change scores.
7. **Difficulty is rewarded by base value.** Risk tolerance is not a separate skater attribute.

## 2. Jump terminology and outcome model

### 2.1 Rotation calls

Use the following terminology consistently in domain logic, UI, commentary, score sheets, and documentation:

| Outcome | Protocol notation | Definition in the game |
|---|---|---|
| Clean rotation | — | No rotation call |
| Quarter | `q` | The jump is exactly one-quarter revolution short |
| Under-rotated | `<` | The jump is more than one-quarter but less than one-half revolution short |
| Downgraded (technical call) | `<<` | The jump is at least one-half revolution short; evaluate its base value using the jump one revolution lower |
| Pop | Game event; no rotation-call symbol | The intended takeoff difficulty is lost and a lower-revolution jump is performed instead |
| Fall | Separate landing/execution event | The skater falls; this is independent of the rotation call |

Do not use "under-rotated" as a catch-all label for every unsuccessful jump. In particular, a technical downgrade (`<<`) and a pop are not synonyms.

### 2.2 Pop versus technical downgrade

These represent different events:

- **Pop:** The intended jump difficulty is lost at takeoff. For example, a planned 3Lz may become an actually performed 1Lz. The scoring system evaluates the jump that was actually performed, subject to the applicable rules.
- **Technical downgrade (`<<`):** The skater attempted the planned jump, but the rotation was short by at least one-half revolution. The element receives the base value of the jump one revolution lower. This is not recorded as an intentional attempt of that lower jump.
- **Intentional Plan B downgrade / difficulty reduction:** The skater deliberately chooses a lower-revolution jump before attempting it. For example, choosing 2Lz instead of the planned 3Lz means the attempted element is 2Lz. If completed cleanly, it is a clean 2Lz, not a technical downgrade call.

The UI should use wording that makes the distinction clear. Where "downgrade" could be ambiguous, use **"reduce difficulty"** for the deliberate Plan B choice and **"downgraded (`<<`)"** for the technical call.

### 2.3 Fall is independent

A fall is a separate execution/landing event, not a rotation category.

- A jump can receive a rotation call and also result in a fall.
- A fall must not automatically imply a downgrade or under-rotation.
- A pop and a fall may both be recorded for the same attempt if the execution sequence supports both.
- Apply the appropriate fall deduction and element/GOE treatment through the scoring rules; do not encode the fall as a rotation call.

### 2.4 Record intended and actual execution separately

The competition engine must preserve enough information to reconstruct the performance accurately. At minimum, an executed jump record must distinguish:

- The program's planned element.
- The element actually attempted at takeoff (including a deliberate Plan B difficulty reduction).
- Whether a pop occurred and, if so, the lower-revolution jump actually performed.
- The rotation call, if any (`none`, `q`, `<`, or `<<`).
- Whether the skater fell.

These are conceptual fields; exact class names and serialization shape are implementation decisions. Do not overwrite the planned element with the performed element. Preserve the original intent for combination, Plan B, audit, and scoring logic.

## 3. Jump mastery and execution probability

### 3.1 Inputs

For an attempted jump, execution outcome probabilities are influenced by:

1. **Jump-specific mastery — primary influence.** The proficiency of the exact jump being attempted.
2. **General Jumping — secondary influence.** Broad jumping capability.
3. **Energy/current condition — secondary influence.** Readiness and condition affect current consistency.
4. **Composure and competitive pressure — secondary influence.** Pressure handling can influence execution reliability.

The exact formula, weights, ranges, and random distribution are intentionally not specified here.

### 3.2 Mastery progression

As jump-specific mastery increases, the outcome distribution should shift toward better execution. The intended qualitative progression is:

- At low mastery, pops and falls are more likely.
- With developing mastery, technical downgrades (`<<`) become more likely than pops, while better outcomes remain possible.
- At intermediate mastery, under-rotations (`<`) become more likely than technical downgrades.
- At advanced mastery, quarter calls (`q`) become more likely than under-rotations.
- At high mastery, clean execution becomes the most likely outcome.

This is a probability trend, not a guaranteed ladder or a hard threshold system. Outcomes can occur outside the typical mastery band: a low-mastery skater can land a clean jump, and a highly mastered jump can still pop, be under-rotated, or result in a fall.

A fall is an independent event and should not be forced into the rotation-quality sequence.

### 3.3 Training relationship

- Training a selected jump primarily improves that jump's proficiency.
- The same session may provide a smaller secondary improvement to general Jumping, according to the athlete-development specification.
- Training one jump does not directly improve the proficiency of other jumps.
- General Jumping can influence execution of multiple jumps, but does not substitute for jump-specific mastery.
- Mastery and general ability remain separate from potential and from the element's base value.

### 3.4 No direct mastery score bonus

Mastery changes the probability distribution of execution outcomes. It does not add an arbitrary direct bonus to TES. The scoring engine evaluates the resulting element and applies the relevant base value, GOE, calls, and deductions.

## 4. Plan B decision system

### 4.1 Purpose

Plan B is a tactical decision point during a competition. It gives the player control over how the skater responds to an execution problem; it is not a legality validator or an automatic rule-enforcement system.

### 4.2 Player-facing behavior

When Plan B is invoked:

- Present every option that is physically possible in the current execution state.
- Do not remove an option merely because it could cause a program-rule violation or reduce the final score.
- Do not show warnings, legality labels, or estimated scoring consequences for an option.
- Let the player choose.
- Do not change the available option set based on the skater's Competitive Judgment.

An option may be omitted only when it is physically or procedurally impossible in the current state (for example, the required jump cannot be attempted because the combination has already ended). This is a feasibility restriction, not a scoring or legality restriction.

### 4.3 Evaluation after the choice

The engine records the player's choice and the resulting execution. The rule evaluator and scoring engine later assess the executed program, including any consequences such as:

- Element or repetition limits.
- Combination/sequence constraints.
- Invalid or reduced-value elements.
- Deductions or other rule-based scoring consequences.

The player may therefore choose a physically possible action that later proves strategically or legally disadvantageous. This is intentional: understanding and managing the rules is part of the gameplay.

### 4.4 Separation of responsibilities

Keep these responsibilities distinct:

1. **Execution layer:** Determines what action was attempted and what physically happened.
2. **Plan B layer:** Presents physically possible tactical choices and records the selected choice.
3. **Program rule evaluator:** Evaluates the complete executed program against the applicable rules.
4. **Scoring layer:** Calculates element values, GOE, components, and deductions from the executed record and rule-evaluation results.

The rule evaluator must not retroactively rewrite what the skater physically performed.

## 5. Competitive Judgment

### 5.1 Definition

**Competitive Judgment** measures how effectively a skater evaluates tactical choices in competition.

It is a decision-quality attribute. It is not a technical skill, an execution attribute, a score modifier, or a measure of willingness to take risks.

### 5.2 Scope of influence

Competitive Judgment affects AI-controlled tactical decisions only:

- AI-controlled opponents use it when choosing among available tactical options.
- When the player chooses a simulated competition rather than making interactive decisions, the AI decision process uses the player skater's Competitive Judgment as well.
- In interactive competition, the player makes the decision. Competitive Judgment does not alter the options, information, or outcomes presented to the player.

The same physically possible options must be available regardless of the skater's Competitive Judgment.

### 5.3 AI decision process

The AI decision process should be conceptually separated into these stages:

1. **Feasibility:** Determine which options are physically possible in the current state.
2. **Execution estimates:** Use the same execution-probability model used by the competition engine. These estimates come from technical ability/mastery and current condition, not from Competitive Judgment.
3. **Outcome evaluation:** Consider potential base value, likely execution/scoring outcomes, program context, and remaining opportunities.
4. **Decision quality:** Competitive Judgment influences how effectively the AI evaluates and compares those trade-offs.
5. **Selection:** The AI chooses one of the feasible options.

Higher Competitive Judgment should produce better decisions on average, not perfect decisions. It must not make every AI skater behave identically; their technical profiles and program situations still matter.

The exact decision-quality algorithm (for example, how judgment affects evaluation error, consistency, or selection quality) remains open for implementation and balancing. Do not let Competitive Judgment modify the execution probabilities themselves.

### 5.4 Risk and base value

Do not add a separate Risk Tolerance attribute.

A more difficult jump already offers a higher base value and usually carries greater execution risk. The AI should compare that potential reward with the relevant execution and program context. Competitive Judgment affects the quality of that comparison; it does not make the AI inherently conservative or aggressive.

### 5.5 Development

- Competitive Judgment can improve through competition experience.
- It does not directly improve through ordinary training sessions.
- Its growth should be subject to diminishing returns as it develops.
- Exact experience gains, growth rates, ceiling, and interaction with age remain open and should be aligned with the athlete-development/competition-experience system.

## 6. Scoring and rule-evaluation requirements

- Score the jump that was actually performed after a pop, not the originally planned jump.
- For a technical downgrade (`<<`), apply the base value of the jump one revolution lower while preserving the fact that the higher jump was attempted and downgraded.
- For `<` and `q`, apply the appropriate reduced-value treatment defined by the active scoring rules.
- Treat falls as separate execution events and apply the relevant deduction and GOE treatment.
- A deliberate Plan B difficulty reduction is scored as the lower jump actually selected and performed; it is not a technical downgrade call.
- Evaluate program-level constraints from the complete executed record. Do not assume that an individually executable element makes the resulting program legal.
- Plan B must not pre-emptively enforce program legality.

Exact numerical base values, GOE adjustments, fall deductions, and season-specific rule tables belong in the scoring/rules data and must be validated against the simplified rule set selected for the game. This document does not freeze those numbers.

### 6.1 Second-half jump bonus (implemented 2026-12-30)

For the 2026–27 Junior and Senior women's singles baseline, implement the ISU second-half factor for jump elements:

- Multiply the eligible jump element's **Base Value by 1.1**. GOE is not multiplied.
- The second half starts at the midpoint of the required program duration, excluding the ±10-second tolerance.
- Short Program: apply the factor only to the **last 1 jump element** started in the second half.
- Free Skate: apply the factor only to the **last 3 jump elements** started in the second half.
- A solo jump, combination, and sequence each count as one jump element. A combination or sequence receives one element-level factor; its component jumps do not consume separate eligibility slots.
- Current cutoffs: **1:20** for the 2:40 Short Program, **1:45** for the 3:30 Junior Free Skate, and **2:00** for the 4:00 Senior Free Skate.
- Use the element's start time to determine whether it began in the second half. Do not use landing/completion time.
- Apply the factor to the executed/scored element after its actual execution and rule status are known. Do not award it simply because the planned element was scheduled in the second half.
- Keep Novice behavior separate until its applicable rule/bonus system is verified; do not automatically apply the Junior/Senior 1.1 factor to Novice.

**As built** (`program_clock.py`): start times come from the planned layout. Each kind of element takes a set number of seconds (`rules.json`, `program_timing`, PROVISIONAL) and the remaining time is shared equally between elements. The music fixes the timing, so Plan B choices and tag-ons do not move later elements. Rule 353 names no exception for pops, falls, or rotation calls, so the factor applies to the reduced base value of what was performed. The game gives no element "no value" yet, so invalid elements do not come up. Generated programs place their late jumps in the second half; the player can reorder freely.

The exact interaction with pop, fall, rotation calls, and invalid-element status must follow the applicable season's official scoring rules. Implement these cases explicitly and test them; do not infer eligibility solely from the generic `Outcome` enum.

**Required tests:** cutoff boundary immediately before/at/after the midpoint; SP last-one and FS last-three selection; combinations/sequences counting as one element; Base Value rounded to two decimals after factoring; GOE unchanged; elements started before the midpoint excluded even if they finish after it; category-specific thresholds; and execution/rule-status eligibility cases.

## 7. Implementation architecture guidance

Keep the following responsibilities independently testable:

- **Jump execution resolver:** Takes the attempted jump and relevant execution inputs; resolves pop, rotation call, and fall as distinct outcomes.
- **Mastery/probability model:** Calculates execution outcome probabilities from jump-specific mastery and secondary inputs.
- **Plan B options provider:** Returns physically possible choices without filtering by rule legality or scoring consequences.
- **AI tactical evaluator:** Uses execution estimates and program context; Competitive Judgment affects decision quality only.
- **Executed-program record:** Preserves planned, attempted, and performed elements plus calls and falls.
- **Program rule evaluator:** Evaluates the completed executed program against the active category/segment/season rules.
- **Scoring evaluator:** Calculates element and program scores from the executed record and rule-evaluation results.

These are logical responsibilities, not mandatory new Python modules. Inspect the current package and preserve its architecture where practical. Avoid duplicating rule logic between the program editor, Plan B, and competition engine.

## 8. Acceptance criteria

The design is correctly implemented when all of the following are true:

1. UI and logs distinguish pop, fall, quarter (`q`), under-rotation (`<`), and technical downgrade (`<<`).
2. A deliberate Plan B reduction from 3Lz to 2Lz is recorded and scored as an attempted 2Lz, not as a technical downgrade of 3Lz.
3. A 3Lz attempt receiving `<<` remains recorded as an attempted 3Lz and receives the lower-revolution base value.
4. A pop preserves both the intended jump and the lower-revolution jump actually performed.
5. A fall can coexist with a rotation call and is not used as a substitute for one.
6. Higher jump-specific mastery shifts probabilities toward better outcomes without making any mistake impossible.
7. Targeted jump training does not directly increase other jump proficiencies.
8. General Jumping, Energy/current condition, and composure/pressure can influence execution as secondary inputs; Competitive Judgment cannot.
9. Player-facing Plan B shows all physically possible options and gives no legality or score-consequence warnings.
10. Plan B does not filter options based on rule legality.
11. The rule evaluator assesses the executed program and applies program-level consequences after the choice.
12. Competitive Judgment changes AI decision quality only; it does not change the available options, execution probabilities, or scores.
13. High Competitive Judgment improves AI decisions on average but does not guarantee optimal decisions.
14. The same execution-probability model is used for player and AI skaters; the difference is who chooses the tactic.
15. Eligible Junior/Senior Short Program jump elements receive a 1.1 Base Value factor only for the last jump element started in the second half; GOE is unchanged.
16. Eligible Junior/Senior Free Skate jump elements receive a 1.1 Base Value factor only for the last three jump elements started in the second half; combinations and sequences each count as one element.
17. The midpoint is based on prescribed program duration, not the ±10-second tolerance: 1:20 SP, 1:45 Junior FS, 2:00 Senior FS for the current baseline.
18. Bonus assignment uses actual element start time and the executed/scored element; Novice does not inherit this rule without separate verification.

## 9. Open questions — do not silently decide

The following are intentionally unresolved:

- Exact probability formulas, weights, curves, and outcome bands for each mastery level.
- How the interactive key mini-game maps to pop, rotation calls, and fall, versus how simulated execution resolves those outcomes.
- Whether and how jump family/edge flaws affect the execution outcome model (edge calls are separately tracked in the athlete-development decisions).
- Exact GOE treatment for pop, `q`, `<`, and `<<`, and their interaction with a fall.
- Second-half bonus for invalid elements, once the game can give an element no value (pops, falls, and rotation calls: see section 6.1).
- Exact base values and season-specific scoring/rule data.
- Which Plan B states trigger a prompt and the exact physically possible options in each state; retain existing triggers unless separately redesigned.
- How Competitive Judgment numerically affects AI decision quality (evaluation error, consistency, or another mechanism).
- Competitive Judgment's numeric range, initial generation, potential/ceiling, and experience-growth curve.
- Whether AI decision evaluation includes explicit placement/standings strategy in the first implementation or only the current program's expected score.

## 10. Recommended implementation sequence

1. Audit current jump execution, Plan B, scoring, program validation, AI simulation, and tests against this specification.
2. Introduce explicit execution outcome terminology and a structured executed-jump record without changing probability balance.
3. Separate intentional Plan B difficulty reduction from technical downgrade calls and pop outcomes.
4. Implement and test the rotation-call and fall scoring paths using the selected simplified rule data.
5. Implement the Junior/Senior second-half Base Value factor from section 6.1, including timer-position tracking and category-specific midpoint tests.
6. Refactor Plan B option generation to represent physical feasibility only; move legality evaluation to the executed-program rule evaluator.
7. Implement the mastery-driven outcome distribution, starting with provisional configurable values and simulation tests.
8. Add Competitive Judgment to AI decision selection only; keep execution probability calculation independent.
9. Run automated tests and multi-season / multi-event simulations, then tune provisional values.

Do not combine all steps into one rewrite. Keep each stage independently testable and playable.
