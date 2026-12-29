# Competition Categories and Program Rules Specification

*Status: Category structure and season-selection design agreed; detailed ISU-derived requirements require final rule-source validation before implementation.*
*Last updated: 2026-12-29.*
*Scope: Women's singles; Novice, Junior, and Senior categories.*

This document formalizes the agreed competition categories, age eligibility, seasonal category selection, competition formats, and the current draft of program requirements. It intentionally distinguishes agreed game design from detailed rule values that still need verification against the applicable ISU season rules.

## 1. Design goals

- Support three competition categories: **Novice**, **Junior**, and **Senior**.
- Base category eligibility on age at the beginning of the competition season, not on birthdays during the season.
- Let the player choose among eligible categories once per season.
- Keep age eligibility separate from technical readiness: being eligible does not mean the skater is automatically capable of meeting a category's program requirements.
- Use simplified, data-driven, season-specific women's singles requirements inspired by ISU rules.
- Make program validation, automatic program generation, competition flow, and scoring use the selected category and season.

## 2. Categories and age eligibility

Age is evaluated on **July 1 preceding the competition season**. A skater's category eligibility remains unchanged for the full season, even if she has a birthday during that season.

| Category | Eligibility on July 1 |
|---|---|
| Novice | Has not reached age 16 |
| Junior | Has reached age 13, but has not reached age 19 |
| Senior | Has reached age 17 |

The resulting eligibility by age is:

| Age on July 1 | Eligible categories |
|---:|---|
| 12 or younger | Novice |
| 13–15 | Novice or Junior |
| 16 | Junior |
| 17–18 | Junior or Senior |
| 19 or older | Senior |

The age ranges intentionally overlap. For example, a 14-year-old may choose Novice or Junior, while a 17-year-old may choose Junior or Senior.

### 2.1 Category selection

- At the beginning of each season, the player chooses one category from the categories for which the skater is age-eligible.
- The selected category is locked for the entire season.
- The game may recommend a category based on current technical capability and program readiness, but it must not force the recommendation.
- Age eligibility and technical readiness are independent. A skater may be eligible for a category but not yet capable of meeting all its program requirements.
- The skater cannot change category mid-season. The next opportunity to choose is at the next season boundary.

The exact recommendation algorithm is open. It should consider capability and program readiness rather than age alone.

## 3. Competition format

| Category | Short Program | Free Skate |
|---|---|---|
| Novice | Not contested | Contested |
| Junior | Contested | Contested |
| Senior | Contested | Contested |

Novice competitions in this game are **Free Skate only**. Junior competitions include both a Short Program and a Free Skate; do not omit the Junior Short Program.

Competition orchestration must therefore be category-aware:
- Novice: start directly with Free Skate, then finish the event.
- Junior/Senior: Short Program first, then Free Skate, then finish the event.

## 4. Program requirements — design baseline

The game should use a simplified ISU-inspired rule model. The following values are the current design baseline from the planning discussion, not a claim that every detail has been fully source-verified for every season. Before implementation, validate the complete rule tables against the official ISU communications/rules applicable to the selected season and encode season-dependent requirements as data.

### 4.1 Novice — Free Skate only

Current draft baseline for the game's Novice category (based on ISU Intermediate Novice women's singles):

- Duration: **2:30 ± 10 seconds**.
- Maximum **5 jump elements**.
- At least one Axel-type jump.
- No triple or quadruple jumps.
- Up to **2 jump combinations**, or **1 combination plus 1 jump sequence**.
- Maximum **2 jumps** in each combination/sequence.
- One single jump and one double jump may each be repeated once, subject to the final verified repetition rules.
- **2 spins of different types**: one spin combination and one one-position spin.
- Maximum **1 step sequence**.
- Maximum element level: **Level 2**.

The exact spin revolution requirements, flying-entry constraints, sequence definition, jump-family repetition details, and any season-specific exceptions remain to be verified before implementation.

### 4.2 Junior — Short Program and Free Skate

#### Junior Short Program

- Duration: **2:40 ± 10 seconds**.
- **7 required elements**.
- The prescribed solo jump and flying spin are season-dependent.
- The prescribed solo jump rotates among **Flip (F), Loop (Lo), and Lutz (Lz)**.
- The prescribed flying spin alternates between **Flying Camel Spin (FCSp)** and **Flying Sit Spin (FSSp)**.
- These two rotations create six possible combinations across the cycle.
- The one-position spin requirement also has season-dependent permitted alternatives; represent it explicitly in the season rule data rather than assuming it is constant.

The documented cycle and the extrapolated continuation are:

| Season | Prescribed solo jump | Flying spin | One-position spin alternatives |
|---|---|---|---|
| 2024–25 | F | FCSp | Layback/sideways or Sit |
| 2025–26 | Lo | FSSp | Layback/sideways or Camel |
| 2026–27 | Lz | FCSp | Layback/sideways or Sit |
| 2027–28 | F* | FSSp* | To be verified |
| 2028–29 | Lo* | FCSp* | To be verified |
| 2029–30 | Lz* | FSSp* | To be verified |

The 2024–25 through 2026–27 entries reflect the season requirements identified during research. Entries marked with an asterisk are a logical continuation of the six-combination cycle, **not published official requirements**. Do not treat future seasons as confirmed ISU rules until official publication.

#### Junior Free Skate

Current 2026–27-inspired draft baseline:

- Duration: **3:30 ± 10 seconds**.
- Maximum **6 jump elements**, including one Axel-type jump.
- Maximum **3 spins**: one spin combination, one flying spin, and one choreographic spin.
- Maximum **1 choreographic sequence**.
- No step sequence in the 2026–27 Junior Free Skate draft.

The exact jump-combination/sequence limits, repeated jump rules, spin requirements, and future-season changes require official rule validation. Do not copy Senior Free Skate requirements into Junior automatically.

### 4.3 Senior — Short Program and Free Skate

#### Senior Short Program

- Duration: **2:40 ± 10 seconds**.
- **7 required elements**.
- Use the applicable Senior women's singles required-element set for the selected season.
- Keep the required-element set in season-aware rule data even where the requirements are stable across several seasons.

The exact seven-element list should be stored as structured rule data and checked against the official rulebook for the target season; do not bury it in validator code.

#### Senior Free Skate

Current design baseline:

- Duration: **4:00 ± 10 seconds**.
- Maximum **6 jump elements**, including one Axel-type jump.
- Maximum **3 spins**.
- Maximum **1 step sequence**.
- Maximum **1 choreographic sequence**.

The exact spin composition, jump combination/sequence limits, repetition rules, and scoring details must be represented in the season's rule data and validated against the applicable official requirements.

## 5. Rule data and validation architecture

Requirements must be data-driven and keyed by at least:

- Category: `novice`, `junior`, or `senior`.
- Segment: `free` or `short` (Novice has no Short Program).
- Season identifier.

The data model should be able to represent:
- Segment duration and allowed time range.
- Required element slots and allowed element families/codes.
- Maximum counts by element type.
- Jump-element count, Axel requirement, and jump difficulty restrictions.
- Combination and sequence limits, including jumps per combination/sequence.
- Jump repetition rules.
- Spin count, spin-type requirements, and level limits.
- Step-sequence and choreographic-sequence limits.
- Season-specific prescribed elements and alternatives.

The program validator must return structured rule violations or warnings rather than relying only on free-form text. Program editor validation and post-performance rule evaluation should use the same underlying rule definitions, while evaluating the appropriate record (planned program versus executed program).

### 5.1 Competition flow

- The event controller reads the skater's selected category for the current season.
- Novice starts with Free Skate and ends after it.
- Junior and Senior start with Short Program, continue to Free Skate, and then end.
- Score sheets and standings must identify the category and segment.
- Do not create a Short Program result or request for Novice.

### 5.2 Program generation

- Automatic program generation must use the skater's selected category and season.
- It must not build Senior-style programs for every age group.
- It should build a valid layout when possible, based on the category's requirements and the skater's current capability.
- Technical readiness does not alter the rulebook. If the skater cannot meet a requirement, the generator/editor should expose the unmet requirement rather than silently changing the category rules.

## 6. Acceptance criteria

1. The game exposes exactly three initial competition categories: Novice, Junior, Senior.
2. Eligibility uses age on July 1 preceding the season.
3. The eligibility overlap matches the table in section 2.
4. The player selects one eligible category at the start of each season.
5. The selected category remains locked until the next season.
6. Category recommendations may consider readiness but do not override player choice.
7. Novice contests Free Skate only.
8. Junior and Senior contest Short Program and Free Skate.
9. Junior Short Program seasonal solo-jump and flying-spin requirements are separate data fields.
10. The six Junior prescribed jump/flying-spin pairings can be represented without code changes.
11. The one-position spin's season-specific alternatives are represented separately.
12. Program validation and automatic generation use the selected category and season.
13. Competition flow does not start a Short Program for Novice.
14. Detailed rule values are traceable to the official season source used to validate them.

## 7. Open questions and validation required

Do not silently treat these as settled:

- Final source-verified Novice jump-combination, repetition, spin-revolution, and flying-entry rules.
- Final source-verified Junior Free Skate combination/sequence and repetition rules.
- Full Junior Short Program annual required-element set, including the one-position spin alternatives for each season.
- Official Junior seasonal requirements after 2026–27; the 2027–30 rotation in section 4.2 is an extrapolation only.
- Complete Senior Short Program required-element list and any season-specific changes.
- Complete Senior/Junior/Novice spin requirements and technical-level constraints.
- Exact scoring treatment for invalid elements and rule violations.
- How the category recommendation algorithm measures readiness.
- Whether later game versions should add other disciplines or categories. Initial scope remains women's singles only.

## 8. Recommended implementation sequence

1. Verify the applicable official ISU source documents and freeze the first supported season's category rule tables.
2. Design the category/season rule-data schema.
3. Implement age eligibility and season-boundary category selection.
4. Make program validation category-, segment-, and season-aware.
5. Update automatic program generation to use category rules and current skater capability.
6. Update competition orchestration for Novice Free-only versus Junior/Senior Short+Free.
7. Update score sheets, standings, and UI to display category.
8. Add unit and integration tests for age boundaries, seasonal changes, program validation, generation, and event flow.

Do not implement the entire category system in one rewrite. Keep each stage testable and playable.
