# Competition Categories and Program Rules Specification

*Status: Core category/season framework implemented. The 2026–27 Junior/Senior Free Skate jump-count and combination limits, and Junior/Senior second-half bonus requirements, and the Junior Short Program layout are implemented (2026-12-30). Section 4 (season plan, qualification, Grand Prix, selection) is built with provisional numbers, see section 4.9.*
*Last updated: 2026-12-31.*
*Scope: Women's singles; Novice, Junior, and Senior categories.*

This document formalizes the agreed competition categories, age eligibility, seasonal category selection, competition formats, and the game's season-specific program requirements. The core category framework is implemented, but rule data, generation, validation, and scoring must remain aligned with the selected season's official ISU rules. The 2026–27 Junior/Senior Free Skate limits below are the active baseline; later seasons must be checked against their own publications.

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

### Changing the free skate after the short (owner's request, built 2026-12-30)

- Between the segments the player sees her place, the gaps to the leader, to third place and to the next skater, and may edit the free skate with the normal editor and rules. The editor shows the planned base value.
- Changes count for this competition only. Afterwards the free skate and its familiarity are back to what she entered with.
- Each changed element costs familiarity for that free skate, as in training weeks; reordering is free. PROVISIONAL.
- Not for Novice, which has only a free skate. Opponents do not change their programs.

## 4. Competition calendar, eligibility, and qualification

Competition availability is determined by the skater's selected category for the season and the event's entry pathway. Being age-eligible for a category does not automatically make a skater eligible for every competition in that category.

### 4.1 Competition eligibility overview

The initial game model uses the following competition access rules:

| Competition | Novice | Junior | Senior | Entry pathway |
|---|---:|---:|---:|---|
| Local / regional events | Yes | Yes | Yes | Category eligibility and event registration |
| National Championships | Yes | Yes | Yes | Category eligibility and applicable national qualification rules |
| Grand Prix series events | No | Yes | Yes | Junior: assignment count determined by Junior Grand Prix National Qualifier; Senior: invitation-only |
| World Junior Championships | No | Yes | No | Junior eligibility and national federation selection |
| World Championships | No | No | Yes | Senior eligibility and national federation selection |

This is the game's initial competition-access model. Additional competitions and country-specific qualification rules can be added through event data rather than hard-coded category checks.

### 4.2 Season competition planning and player selection

At the beginning of each competition season, after choosing the skater's category, the player reviews the season calendar and selects the competitions the skater intends to pursue. This is a season plan, not a guarantee of entry: each event's eligibility, qualification, assignment, invitation, and selection rules still apply.

Classify season-plan choices by entry pathway:

- **Direct registration:** The player may select eligible local, regional, and other open-entry competitions and register during the season-planning window, subject to event capacity and schedule conflicts.
- **Qualification target:** The player may select National Championships and the applicable World or World Junior Championships as season objectives. Selecting a championship does not grant entry. The skater must complete the required regional/national pathway and, where applicable, receive federation selection and fit within the country's quota.
- **Junior Grand Prix pathway:** A Junior skater may select the standalone Junior Grand Prix National Qualifier during season planning. The qualifier result determines entitlement to zero, one, or two Junior Grand Prix assignments. The player does not directly choose individual Junior Grand Prix events before earning that entitlement; event assignment and scheduling follow the qualifier outcome and applicable allocation rules.
- **Senior Grand Prix pathway:** Senior Grand Prix events are invitation-only. The player cannot pre-register for or select a specific Senior Grand Prix event at season planning. If an invitation is later offered, the player may choose whether to accept it, subject to the two-assignment seasonal maximum.
- **Grand Prix Finals:** Neither the Junior nor Senior Grand Prix Final is selectable during season planning. Entry is earned automatically by finishing in the top six of the corresponding category's Grand Prix series standings.

The season plan should distinguish a selected objective, a submitted registration, an earned assignment, an invitation offered, an invitation accepted, a qualified entry, and a final confirmed entry. These are different states and must not be represented as interchangeable.

The player may revise the plan only within configurable registration deadlines. After a deadline, changes require an explicit withdrawal or late-entry rule rather than silently changing the original plan. Event dates and deadlines must be checked for schedule conflicts. The season plan should not automatically enter the skater into every available event.

**New invitations and newly available opportunities may be handled flexibly after the season begins.** The season plan is not a one-time lock on all participation:

- When a new invitation is offered after season planning, the player receives a decision prompt and may accept or decline it within the invitation's response deadline.
- Accepting a new invitation adds the event to the active season plan and must re-check category eligibility, assignment limits, schedule conflicts, and any event-specific conditions.
- Declining an invitation does not automatically withdraw the skater from other events or invalidate the original season plan.
- The same principle may apply to newly opened direct-entry opportunities or late-entry windows when the event explicitly permits them.
- This flexibility does not allow the player to bypass qualification, earn an assignment without the required result, self-enter an invitation-only event, or register for a Grand Prix Final without qualifying.
- The player must be able to review the updated season plan after an invitation is accepted or declined.

### 4.3 Regional qualification and same-level podium exemption

The player may select a championship pathway during season planning, but selection does not guarantee entry. Regional qualification is normally required before a skater can advance through the applicable national championship pathway.

Apply this podium exemption:

- A skater who finishes in **1st, 2nd, or 3rd place (podium)** at a recognized competition in a competitive level is exempt from the Regional Championships requirement for that same level.
- The exemption applies only within the same competitive level: Novice results can exempt a Novice skater, Junior results can exempt a Junior skater, and Senior results can exempt a Senior skater.
- A podium finish at a lower level does not grant an exemption after moving up. For example, a Novice podium does not exempt the skater from Junior Regionals.
- The exemption removes only the Regional Championships requirement. It does not automatically qualify the skater for National Championships, guarantee a national entry, or replace any applicable federation selection or quota rules.
- The set of competitions whose podium finishes count as recognized results, and the period for which a podium result remains valid, must be configurable. Do not treat an arbitrary exhibition or unrecognized event as qualifying without an explicit event-data designation.

### 4.4 Senior Grand Prix invitations and assignments

Senior Grand Prix is a Senior-only international invitation series. Novice and Junior skaters must never appear in Senior Grand Prix event entry lists. Junior Grand Prix uses the separate domestic qualification pathway in section 4.5.

- A skater must meet a configurable minimum Grand Prix qualification-points threshold to be considered.
- Among eligible skaters who meet the threshold, invitations are offered in ranking order until each event's available invitation slots are filled.
- Meeting the threshold does not guarantee an invitation; ranking and event capacity still matter.
- A skater may receive assignments to **no more than two Grand Prix events in one season**.
- Event-specific invitation capacity and the qualification-points threshold must be configurable data, not constants scattered through event logic.
- The qualification-points system used to determine invitations is distinct from the placement points awarded at Grand Prix events.

The exact qualification-points sources, threshold, tie-breakers, invitation timing, and event capacities remain configurable design values to be balanced. The initial model should support designated qualifying competitions and/or a season ranking as sources without requiring a rewrite.

### 4.5 Junior Grand Prix National Qualifier

Junior Grand Prix participation is determined through a dedicated national-level qualifying competition held **before the Junior Grand Prix series begins**. This is a Junior-only pathway and is separate from the Senior Grand Prix invitation system.

- Junior skaters who want to pursue Junior Grand Prix assignments must participate in this qualifying competition.
- The skater's result determines how many Junior Grand Prix assignments she earns for the season: **zero, one, or two**.
- A result that earns zero assignments means the skater does not participate in the Junior Grand Prix series that season.
- A result that earns one assignment makes the skater eligible for one Junior Grand Prix event; a result that earns two makes her eligible for up to two.
- The qualifying competition is held early enough for the assignment outcome to be known before Junior Grand Prix event entry and scheduling.
- Assignment allocation is based on the qualifying competition result, not on the Senior Grand Prix qualification-points threshold or invitation ranking.
- The exact placement-to-assignment mapping, tie-breakers, field size, and any country/federation-specific allocation rules remain to be defined and configurable.

The **Junior Grand Prix National Qualifier is a standalone competition**, separate from the Junior National Championships and other domestic championship events. It must have its own event entry, schedule, results, and qualification outcome. Its sole qualification purpose is to determine each participating skater's Junior Grand Prix assignment entitlement for the season.

### 4.6 Junior and Senior Grand Prix Final qualification

The Junior and Senior Grand Prix Finals are separate culminating events for their respective Grand Prix series:

- Only Junior skaters who participated in the Junior Grand Prix series are eligible for the Junior Grand Prix Final; only Senior skaters who participated in the Senior Grand Prix series are eligible for the Senior Grand Prix Final.
- Each Grand Prix event awards **Grand Prix series points** according to the skater's final placement.
- A skater's results from their assigned Grand Prix events are combined to produce their season Grand Prix standing. A skater with two assignments has both results counted.
- The **top six skaters in each category's final series standings** qualify for that category's Grand Prix Final, subject to eligibility and tie-break rules.
- Neither Final is a third regular-season Grand Prix assignment; each is a separate championship event.
- The points awarded for Grand Prix event placement are separate from the qualification points used earlier to issue Grand Prix invitations.

The game should reward consistency across assignments. Junior and Senior standings must be calculated separately. Qualification should be based on cumulative series points, not a requirement to win every assignment. Exact placement-point values and tie-breakers are open configuration items. The standings calculation must also handle a skater with only one completed assignment, for example after a withdrawal or an unavailable second assignment, without treating a missing result as a zero-score performance unless that behavior is explicitly selected.

### 4.7 National selection for championships

World Championships and World Junior Championships require national federation selection in addition to category eligibility:

- World Championships: Senior skaters only.
- World Junior Championships: Junior skaters only.
- A skater cannot enter either event merely by reaching a score threshold or registering independently; the national federation must select the skater.
- National Championships results should be the primary selection input in the initial game model.
- Selection must respect the number of entries available to the skater's country. That quota may vary by country and season.
- The selection process should consider national championship placement and may include configurable discretionary selection rules, such as injury replacement or exceptional circumstances.
- Selection outcomes must be recorded explicitly so the event-entry system can distinguish eligible, selected, and not-selected skaters.

The exact national quota rules, selection criteria, and discretionary policies are country- and season-dependent and remain configurable. Do not assume every country sends the same number of skaters.

### 4.8 Competition points and standings are separate concepts

Keep these values distinct in the data model:

1. **Competition score:** the score earned in an individual event (for example, TES + PCS minus deductions).
2. **Grand Prix qualification points:** points or ranking values used to determine who receives Grand Prix invitations.
3. **Grand Prix series points:** placement points earned at each Grand Prix event and accumulated to determine Grand Prix Final qualification.
4. **National selection status:** a federation decision for World Championships or World Junior Championships; it is not a competition score.
5. **Junior Grand Prix assignment entitlement:** zero, one, or two assignments earned through the Junior Grand Prix National Qualifier; this is distinct from Senior invitation qualification points and Grand Prix series points.

Do not use raw TES/PCS totals as a substitute for series placement points or national selection decisions.

### 4.9 As built (2026-12-30)

Rules in `season_plan.py`; events in `data/events.json`; weeks and numbers in `data/calendar.json`. Rows marked **decided** are the owner's decisions (2026-12-30) and replace older text in sections 4.4, 4.5, and 8. Everything else in the "Value" column is a **placeholder for an open question in section 8**.

| Rule | Value |
|---|---|
| Junior Grand Prix qualifier (**decided**) | 1st–4th: two events; 5th–8th: one; lower: none (field of 12 is a placeholder) |
| Regionals to Nationals | top 6 |
| Last season's Nationals (owner, 2026-12-31) | the top 3 go straight to this season's Nationals. Same category only, like the podium exemption |
| Recognized events (podium replaces Regionals) | Autumn Classic, both Junior Grand Prix events, both Grand Prix events; same season and category only |
| Senior Grand Prix invitations (**decided**) | a total score of 180 or more at an international event (owner, 2026-12-31: domestic scores no longer count), **or** a top-12 finish at Senior Worlds. No qualification points or ranking |
| Series points | 15, 13, 11, 9, 8, 7, 6, 5, 4, 3, 2, 1; ties go to the better best place |
| Unfinished second assignment | adds no points; it is not scored as a last place |
| Finals | top 6 |
| World and World Junior selection | top 2 at Nationals; no discretionary replacements |
| Registration and invitation deadline | the week before the event |

- How the invitation rule is read: the score counts at any international event this season or last, and Worlds means last season's. Meeting either one brings invitations to both of the game's Grand Prix events. They are sent as soon as she qualifies (owner's decision, 2026-12-30): at the start of the season, before the season plan, if last season's results are enough; otherwise after the competition that qualifies her, at the latest in week 14.
- The game has two events per Grand Prix series that she can skate. The rest of each six-event series, and the other skaters' points, are simulated lightly for the standings.
- Meeting the podium exemption meets the only entry requirement for Nationals in this first version; the player still has to choose Nationals.
- Careers saved before this keep Nationals open for the season under way and choose a plan when opened.

### Grand Prix hosts (owner's request, built 2026-12-30)

The two Senior and the two Junior Grand Prix events get their hosts at random each season, from the lists in `data/events.json` ("hosts"; six Senior, eight Junior). The two events of a series never have the same host. Only the name changes: weeks, field strength, fees and prizes stay. Results keep the name of the event as it was.

### 4.10 The Olympics and a calendar that changes (owner's request, built 2026-12-31)

Code: `schedule.py`; weeks and chances in `calendar.json`; events in `events.json`; money in `club.json`. The owner asked for the Olympics every four years and for a few more Challenger and other international events, so that the schedule is not fixed. Everything below that goes further is Claude's proposal and **PROVISIONAL**.

**Olympics.** Seniors only, week 25, in every fourth season counted from 2029-30 (the Games of 2030): seasons 4, 8 and 12 of a new career. The top 2 at Nationals are selected, as for Worlds; the plan screen says how many seasons are left. The strongest field in the game after the Grand Prix Final (77), no entry fee, the highest prizes, and 1.5 times the reputation of Worlds. Simplified: the real Games have 29 women, places per country and a minimum technical score; here it is a field of 24, so everyone skates the free skate.

| New event | Who | How she gets in | When |
|---|---|---|---|
| Challenger Series, 1 to 4 a season | Senior | register; a podium replaces Regionals | drawn, weeks 8 to 21 |
| International opens, 1 to 3 a season | Novice, Junior | register; a podium replaces Regionals | drawn, weeks 14 to 25 |
| Continental Championships | Senior | goal; the top 3 at Nationals are selected | week 24 |

- **What changes each season:** how many of these events are held, their names (ten and nine to draw from, always in the order of a real season) and their weeks. The Grand Prix, Junior Grand Prix and Winter Open weeks also vary by one to two weeks. Qualifiers, Regionals, Nationals, Finals and championships never move. Two events of one category never share a week.
- **Level:** Challenger fields (69) are between Nationals and the Grand Prix; international opens (66) just above Nationals. They are worth 0.75 and 0.6 of a normal international event for reputation (`prestige`). Fees are higher than for the Grand Prix, as the club spec asks (section 4.4).
- **Recognized events:** that a podium at the new events replaces Regionals is a data flag (`recognized`), still an open question in section 8.
- Like the hosts, the schedule is drawn from the skater's name and the season, so it needs no saving. A season under way in an older save keeps its old weeks (`standard_season`, save format 10).

### 4.11 Personal and season bests (owner, 2026-12-31)

Only international events (tier 3) count toward her personal best in each category and her season best, as in ISU statistics. Club, regional and national results, the Junior Grand Prix qualifier included, stay in her record with their score but are never a best. This covers earlier results too, since the record is worked out from the history. The 180 points for a Grand Prix invitation (section 4.9) follow the same rule. The points achievements still count every score.

## 5. Program requirements — design baseline

The game should use a simplified ISU-inspired rule model. The following values are the current design baseline from the planning discussion, not a claim that every detail has been fully source-verified for every season. Before implementation, validate the complete rule tables against the official ISU communications/rules applicable to the selected season and encode season-dependent requirements as data.

### 5.1 Novice — Free Skate only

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

### 5.2 Junior — Short Program and Free Skate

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
| 2027–28 | F* | FSSp* | Layback/sideways or Camel* |
| 2028–29 | Lo* | FCSp* | Layback/sideways or Sit* |
| 2029–30 | Lz* | FSSp* | Layback/sideways or Camel* |
| 2030–31 | F* | FCSp* | Layback/sideways or Sit* |
| 2031–32 | Lo* | FSSp* | Layback/sideways or Camel* |
| 2032–33 on | the cycle starts again at 2026–27 | | |

The 2024–25 through 2026–27 entries reflect the season requirements identified during research. Entries marked with an asterisk are a logical continuation of the six-combination cycle, **not published official requirements**. Do not treat future seasons as confirmed ISU rules until official publication.

**In the code (2026-12-31):** `JUNIOR_SOLO_JUMPS` and `JUNIOR_SPINS` in `competition_categories.py` hold the cycle, which now runs without end. Before, the seasons were listed one by one up to 2029–30 and every later season repeated that one (solo Lutz, flying sit spin). Once the ISU publishes a season, an entry for it in `SEASON_RULES` overrides the cycle. A Junior season under way in an older save from 2030–31 on gets a short program that fits (save format 11). The 2026–27 values are from the [Technical Panel Handbook 2026–27](https://patinageromand.ch/wp-content/uploads/2026/08/TP-HandbookSingles-26-27-15-July-2026-1784641784-3364.pdf); 2025–26 (Loop, flying sit, layback or camel) matches [Skate Ontario's guide](https://skateontario.org/wp-content/uploads/2018/04/2025-2026-Singles-Program-Requirements-Quick-Reference-Guide-a3icwm.pdf).

#### Junior Free Skate

Current 2026–27 baseline:

- Duration: **3:30 ± 10 seconds**.
- Maximum **6 jump elements** (a solo jump, combination, or sequence each occupies one jump-element slot), including at least one Axel-type jump.
- Up to **2 jump combinations**, or **1 jump combination without an Euler plus 1 jump sequence**. Only one jump sequence is permitted.
- Of the two combination/sequence groups, one may contain up to **3 listed jumps** and the other up to **2 listed jumps**. An Euler may be used only once between two listed jumps in the Free Skate.
- Maximum **3 spins**: one spin combination, one flying spin, and one choreographic spin.
- Maximum **1 choreographic sequence**.
- No step sequence in the 2026–27 Junior Free Skate.

The 2026–27 jump-combination/sequence limits above are part of the active Junior baseline. Repetition details, spin requirements, and future-season changes still require official rule validation. Do not copy other Senior requirements into Junior automatically.

### 5.3 Senior — Short Program and Free Skate

#### Senior Short Program

- Duration: **2:40 ± 10 seconds**.
- **7 required elements**.
- Use the applicable Senior women's singles required-element set for the selected season.
- Keep the required-element set in season-aware rule data even where the requirements are stable across several seasons.

The exact seven-element list should be stored as structured rule data and checked against the official rulebook for the target season; do not bury it in validator code.

#### Senior Free Skate

Current design baseline:

- Duration: **4:00 ± 10 seconds**.
- Maximum **6 jump elements** (a solo jump, combination, or sequence each occupies one jump-element slot), including at least one Axel-type jump.
- Up to **2 jump combinations**, or **1 jump combination without an Euler plus 1 jump sequence**. Only one jump sequence is permitted.
- Of the two combination/sequence groups, one may contain up to **3 listed jumps** and the other up to **2 listed jumps**. An Euler may be used only once between two listed jumps in the Free Skate.
- Maximum **3 spins**: one spin combination, one flying spin, and one choreographic spin.
- Maximum **1 step sequence**.
- Maximum **1 choreographic sequence**.

The 2026–27 jump-element and combination/sequence limits above follow the ISU 2026–27 Singles rules. The detailed repetition constraints and any later-season changes must also be stored in season rule data and revalidated when the official rules change.

### 5.4 Second-half jump bonus — Junior and Senior

**Game rule (owner, 2026-12-30):** no start times or midpoint. The last 1 (Short Program) or last 3 (Free Skate) jump elements always get the bonus. The timing points below describe the ISU rule and are not used in the game; see section 6.1 of [COMPETITION_EXECUTION_SPEC.md](COMPETITION_EXECUTION_SPEC.md).

For the 2026–27 Junior and Senior singles baseline, apply the ISU second-half factor to jump elements as follows:

- Multiply the **Base Value only** by **1.1**; do not multiply GOE.
- The second half begins at the midpoint of the prescribed program duration. Ignore the allowed ±10-second duration tolerance when calculating this midpoint.
- Short Program: only the **last 1 jump element** started in the second half receives the factor.
- Free Skate: only the **last 3 jump elements** started in the second half receive the factor.
- A solo jump, jump combination, or jump sequence each counts as one jump element for this limit. For a combination/sequence, apply the factor to the jump element's combined Base Value, not separately as multiple eligible jump elements.
- For the current program durations, the cutoffs are **1:20** for the 2:40 Short Program, **1:45** for the 3:30 Junior Free Skate, and **2:00** for the 4:00 Senior Free Skate.
- Determine eligibility from when the jump element starts, not when it lands or finishes. Apply the factor to the element actually scored after execution and rule evaluation, not merely to the planned program entry.

The Novice category uses a separate rule baseline and must not inherit the Junior/Senior 1.1 rule automatically. Its applicable bonus treatment must be verified and represented separately before implementation.

Rule source: [ISU 2026 Sports Rules — Single & Pair Skating and Ice Dance, Rule 353](https://isu-d8g8b4b7ece7aphs.a03.azurefd.net/isudamcontainer/CMS/Corporate-Site/Governance/Isu-Regulations/2026-FS---Pair-Sports-Rules-FINAL-20260513-1778685370-9916.pdf); [ISU Technical Panel Handbook, Single Skating 2026–27](https://patinageromand.ch/wp-content/uploads/2026/08/TP-HandbookSingles-26-27-15-July-2026-1784641784-3364.pdf).

### 5.5 Rule check against the ISU documents (2026-12-30)

Checked against, for season 2026–27: [Technical Panel Handbook, Single Skating](https://patinageromand.ch/wp-content/uploads/2026/08/TP-HandbookSingles-26-27-15-July-2026-1784641784-3364.pdf) (TPH), [Communication 2786, Scale of Values](https://patinageromand.ch/wp-content/uploads/2026/05/2786-SinglesPairs-SOV-2026-27-updated-26-05-08-1778227839-8725.pdf) (SOV), [Communication 2770, Novice](https://mail.nzifsa.org.nz/rules/2770-SP-Novice-Guidelines-2026-27-upd-May11.pdf) (NOV), and Rule 353 of the 2026 Sports Rules (section 5.4).

| Was wrong or missing | Now | Source |
|---|---|---|
| A repeated solo triple or quad counted in full | `+REP`: 80% of the base value when neither jump is in a combination. (80% is the 2026–27 value; older rules had 70%) | TPH |
| Rule breaks only gave a message | An element or jump beyond the limits gets `*`, no value and no GOE. In a combination only the offending jump is lost | TPH |
| A third combination counted in full | Only its first jump counts, at 80% | TPH |
| Any number of quads could be repeated | Two different triples or quads may be repeated, only one of them a quad | TPH |
| No Axel in the free skate had no effect | The jump element in the last (sixth) place is lost | TPH |
| Short program jumps were hardly checked | Senior: solo 2A or 3A, any solo triple, a combination with at least one triple and no quad. Junior: solo 2A, 2Lz or 3Lz (2026–27), two doubles allowed in the combination. Solo jumps may not be repeated in the combination. Anything else gets no value, also after a pop | TPH |
| The Senior short program accepted only a layback | Layback, sit or camel, in another position than the flying spin | TPH |
| No choreographic spin | New element `ChSp1`. The free skate has a combination spin, a flying spin and a choreographic spin; a third spin that fits nowhere else is called as the choreographic spin | TPH, SOV |
| The same spin twice counted twice | The second has no value | TPH |
| Spin, step and choreographic base values were from an older table | The 2026–27 table, e.g. CCoSp4 4.20 (was 3.50), StSq4 4.10 (3.90), ChSq1 3.50 (3.00). Jump values were already right | SOV |
| Choreographic GOE was 10% of the base value | 0.5 points per step | SOV |
| Junior falls used the Senior scale | 1 point for every fall | Rule 353 |
| Novice used Senior components, falls and levels | Factor 1.7, no deduction for falls in elements, levels count up to 2, one single and one double may be repeated once, no flying entry in the combination spin, 2 bonus points for all six jump types | NOV |

**How it works:** `judging.py` decides what each element counts for, from the limits in `SEASON_RULES`. The program editor runs it on the plan, the engine on what was skated, and the program builder uses it to keep generated programs legal. While she skates, the call assumes the rest goes as planned; it is final at the end. A short program without its combination gives the spare jump `+COMBO`, as in real protocols.

**Simplified or not built:**

- The source does not say which value the GOE of a `+REP` jump is based on. The game uses the jump's full value.
- A combination that ends after its first jump counts as a solo jump.
- Spin and step details (revolutions, positions, `V`), edge calls (D6), Eulers, and time violations are not simulated.
- The ISU -0.5 for Novice falls outside elements does not occur, since the game has no such falls.
- **Later seasons:** any season without its own table uses the latest earlier one and is labelled as carried over.

### 5.6 Fixed places in the program editor (built, PR #15)

A program has one place per element its category and season allow (`skaterrpg/layout.py`,
from `SEASON_RULES`), and a place only takes elements that belong there:

| Program | Places |
|---|---|
| Short (Junior, Senior) | Axel jump, jump combination, solo jump, flying spin, combination spin, spin in one position, step sequence |
| Senior free | 6 jump elements, combination, flying and choreographic spin, step sequence, choreographic sequence |
| Junior free | the same without the step sequence |
| Novice free | 5 jump elements, combination spin, spin in one position, step sequence |

A free skate jump place takes one jump or a combination while combinations are left.
Empty places stay where they are, can be moved, and are saved (`Program.gaps`). An element
in an older program that fits no place is shown as "No place for this" and can be removed.

## 6. Rule data and validation architecture

Requirements must be data-driven and keyed by at least:

- Category: `novice`, `junior`, or `senior`.
- Segment: `free` or `short` (Novice has no Short Program).
- Season identifier.

The data model should be able to represent:
- Segment duration and allowed time range.
- Required element slots and allowed element families/codes.
- Maximum counts by element type.
- Jump-element count, Axel requirement, and jump difficulty restrictions.
- Combination and sequence limits, including the maximum number of groups, permitted combination/sequence mix, jumps per group, and Euler restrictions.
- Second-half bonus factor, eligible jump-element count, and whether the rule applies to the category/segment.
- Jump repetition rules.
- Spin count, spin-type requirements, and level limits.
- Step-sequence and choreographic-sequence limits.
- Season-specific prescribed elements and alternatives.

The program validator must return structured rule violations or warnings rather than relying only on free-form text. Program editor validation and post-performance rule evaluation should use the same underlying rule definitions, while evaluating the appropriate record (planned program versus executed program).

### 6.1 Competition flow

- The event controller reads the skater's selected category for the current season.
- Novice starts with Free Skate and ends after it.
- Junior and Senior start with Short Program, continue to Free Skate, and then end.
- Score sheets and standings must identify the category and segment.
- Do not create a Short Program result or request for Novice.

### 6.2 Program generation

- Automatic program generation must use the skater's selected category and season.
- It must not build Senior-style programs for every age group.
- For the Junior Short Program, the generated program must contain the exact season-prescribed solo-jump family as a **solo jump** (not merely somewhere inside a combination), the exact season-prescribed flying-spin family, one permitted one-position spin, and a change-foot combination spin. The seven required element slots must be retained.
- If the skater has not learned the prescribed family, generation may choose the best available code within that required family, but it must not substitute a different family to make the program appear valid. If no catalog element can satisfy the requirement, expose a clear unmet requirement.
- Revalidate the active program against category and season after loading a save or changing season. Do not silently treat a stale prior-season Junior Short Program as compliant; preserve valid player edits and report any remaining mismatch.
- It should build a valid layout when possible, based on the category's requirements and the skater's current capability.
- Technical readiness does not alter the rulebook. If the skater cannot meet a requirement, the generator/editor should expose the unmet requirement rather than silently changing the category rules.

## 7. Acceptance criteria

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
13. Junior Short Program generation uses the exact season-specific solo jump and flying spin families, plus a permitted one-position spin and a change-foot combination spin.
14. The prescribed solo jump is a solo element, not only a jump included in a combination.
15. Existing saves are revalidated against the active category/season and stale Junior requirements are surfaced rather than silently accepted.
16. Competition flow does not start a Short Program for Novice.
17. Detailed rule values are traceable to the official season source used to validate them.
18. Junior and Senior Free Skate generation and validation enforce six jump-element slots and the 2026–27 limit of up to two combinations, or one combination without an Euler plus one sequence.
19. Junior and Senior Free Skate validation enforces the three-listed-jump / two-listed-jump group limits and the one-sequence / one-Euler restrictions.
20. Junior and Senior Short Program and Free Skate scoring apply the 1.1 second-half factor to the correct last jump element(s), multiplying Base Value only (no midpoint, see section 5.4).

21. Competition entry is category-aware: Grand Prix is available to Junior and Senior through separate pathways, World Junior Championships is Junior-only, and World Championships is Senior-only.
21a. At season start, the player selects a competition plan; direct registrations, championship targets, Junior qualifier entry, later Senior GP invitations, and automatic Grand Prix Final qualification are represented as distinct entry states.
21b. New invitations and explicitly permitted late-entry opportunities may be accepted after season start; acceptance updates the plan and revalidates eligibility, limits, and schedule conflicts without bypassing qualification or invitation rules.
22. Senior Grand Prix invitations go to skaters with a configurable minimum total score or a configurable place at the previous Senior Worlds (section 4.9).
22a. Junior Grand Prix assignment entitlement is determined by a national qualifying competition held before the series and awards zero, one, or two assignments based on the result.
23. A Senior skater receives no more than two Grand Prix assignments per season.
24. Grand Prix event placement awards separate series points; cumulative series standings determine qualification for a six-skater Grand Prix Final.
25. Junior and Senior Grand Prix Final qualification is based on separate cumulative category standings, not a requirement to win every assignment; incomplete assignments are handled explicitly.
26. World Championships and World Junior Championships require national federation selection and respect country/season entry quotas.
27. Competition scores, Grand Prix invitation qualification points, Grand Prix series points, and national selection status are stored and evaluated separately.
28. A same-level podium finish at a recognized competition grants a Regional Championships exemption only for that same competitive level; it does not waive National Championships qualification or federation selection.

## 8. Open questions and validation required

- Which competition types count as recognized podium results for the Regional exemption, and how long a podium result remains valid (for example, same season only or a defined carry-forward period).

Do not silently treat these as settled:

- Future-season changes to Junior/Senior Free Skate combination/sequence and repetition rules; the 2026–27 baseline is documented in section 5.
- Full Junior Short Program annual required-element set, including the one-position spin alternatives for each season.
- Official Junior seasonal requirements after 2026–27; the rotation in section 5.2 from 2027–28 on is an extrapolation only.
- Spin revolutions, positions and level features.
- The GOE basis of a `+REP` jump (section 5.5).
- Junior Grand Prix National Qualifier tie-breakers and field size (the placement mapping is decided, section 4.9).
- Junior and Senior Grand Prix event placement-points tables and Final tie-breakers; each category's initial Final field size is six.
- Whether an uncompleted second Grand Prix assignment is ignored or treated differently for Final qualification after withdrawal or other exceptional circumstances.
- Country- and season-specific World/World Junior entry quotas and national selection criteria, including discretionary replacements.
- How the category recommendation algorithm measures readiness.
- Whether later game versions should add other disciplines or categories. Initial scope remains women's singles only.

## 9. Recommended implementation sequence

1. Define the season competition calendar, season-start player planning/registration flow, and data-driven event eligibility/entry pathways.
2. Implement the Junior Grand Prix National Qualifier and its zero-to-two assignment entitlement.
3. Implement Senior Grand Prix invitation qualification points, hybrid threshold-plus-ranking allocation, and the two-assignment cap.
4. Implement Grand Prix event placement points, cumulative standings, and Grand Prix Final qualification.
5. Implement national federation selection and country-specific entry quotas for World Championships and World Junior Championships.
5. Verify the applicable official ISU source documents and freeze the first supported season's category rule tables.
6. Design the category/season rule-data schema.
7. Implement age eligibility and season-boundary category selection.
8. Make program validation category-, segment-, and season-aware.
9. Update automatic program generation to use category rules and current skater capability.
10. Update competition orchestration for Novice Free-only versus Junior/Senior Short+Free.
11. Update score sheets, standings, and UI to display category.
12. Add unit and integration tests for age boundaries, seasonal changes, program validation, generation, event flow, invitations, standings, and national selection.

Do not implement the entire category system in one rewrite. Keep each stage testable and playable.
