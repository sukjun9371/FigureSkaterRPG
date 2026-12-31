# Club Management — Design Specification

*Status: Built: money, training upgrades, programs and costumes, club reputation and recruiting (steps 1 to 4 of section 8), see D28 to D43. Amounts and formulas are provisional. Where D27 to D43 differ from older text, they take precedence.*
*Last updated: 2026-12-31.*
*Scope: One player-controlled skater. Multiple-skater roster support is a future TODO.*

This specification consolidates the club-management design discussion. It separates agreed direction from provisional values and unresolved details. It is a planning document, not a claim that these systems are already implemented; section 10 (D28 to D43) says what is.

## 1. Goals and principles

The game should develop into a figure-skating club-management RPG while keeping the skater's career and on-ice performance central.

Core loop:

**Develop the skater → compete → earn money and club prestige → invest in the club and programs → improve future development opportunities.**

Principles:
1. Club-level resources and reputation belong to the club, not the individual skater.
2. The economy is challenging but fair: a reasonably successful club can sustain its career, but cannot afford every opportunity and upgrade immediately.
3. Investments create meaningful trade-offs, not passive accounting chores.
4. Extend existing athlete-development, competition, and scoring systems rather than replacing them.
5. Keep numerical values configurable and provisional until playtesting.
6. Continue with one player-controlled skater. Do not implement a roster system as part of this initial design.

## 2. Club identity and reputation

### 2.1 Purpose and separation from skater reputation

Club reputation represents the club's prestige and credibility in the skating community, based on the competitive results and development of its skater.

It is distinct from skater reputation:
- Skater reputation already exists on the skater, is earned from individual competition results, and currently fades by 8% each season.
- Club reputation is a separate club-owned value (as built: D31).
- Club reputation is intended to influence recruitment quality and opportunities, not directly add points to the skater's PCS.

Use a 0–100 scale.

### 2.2 Seasonal reputation evaluation

Club reputation gains are calculated at the end of each season from the skater's overall season performance, not awarded immediately after each competition.

Use a hybrid evaluation:
- The skater's best result is the largest contributor.
- Other competition results also contribute, with less weight.
- Competition tier matters: stronger and more prestigious competitions contribute more.
- Consistency across the season has value.
- Meaningful career milestones and category advancement may contribute a smaller development bonus.
- Participation alone should not be a meaningful source of reputation.

The precise formula, result weights, milestone values, and treatment of a season with no results have a provisional answer in D31. Avoid allowing repeated low-level participation to become an easy reputation-farming strategy.

The initial decay assumption is **5% per season**. The formula and exact ordering/rounding of seasonal gains and decay must be explicit when implemented.

### 2.3 Recruitment effects

Higher club reputation should improve both:
1. **Candidate quality:** shift the pool toward skaters with stronger potential and/or current capabilities.
2. **Candidate availability:** unlock more prestigious prospects, including older or more developed skaters who may not be available to a low-reputation club.

The existing recruitment configuration already includes a potential bonus: mean potential starts at 70 and can receive up to +15 at reputation 100. This is an existing generation hook, not a fully implemented club reputation system or a locked final formula. Treat it as a baseline to review; the future system must also model candidate availability and profiles.

## 3. Recruitment

As built: D32, D41 and D42.

### 3.1 Candidate window
- Provide **three candidates** in a recruitment window.
- Provide **one free recruitment window per season**.
- Additional paid searches: only after the skater has retired (D42).
- The player chooses whether to sign a candidate. Signing incurs a one-time recruitment fee.
- No recurring maintenance or retention fee is charged.

### 3.2 Candidate generation

Generate candidate age, current ability, potential, and accumulated development through the athlete-generation model. Do not use three fixed templates or assign a profile solely from a label.

The age/development trade-off should emerge from the model:
- Younger candidates generally have lower current capabilities, more development runway, and often higher remaining potential.
- Older candidates generally have more accumulated development and can contribute sooner, but tend to have somewhat lower remaining potential or capability ceilings and less time to develop.
- These are tendencies, not deterministic rules. An older candidate can be less developed; a younger candidate can have modest potential.

The three candidates should be meaningfully distinct. Club reputation should affect both their quality distribution and which kinds of prospects are available.

### 3.3 Recruitment costs

A signing fee is paid once when a candidate is recruited. The fee scale and whether candidate characteristics affect it remain open. Do not assume recurring costs. Roster limits and managing several careers are deferred (section 7).

## 4. Club finances

### 4.1 Economy philosophy

The economy should be **challenging but fair**:
- A reasonably successful club should be able to sustain its career.
- The player should not be able to fund every competition and development option immediately.
- A poor season can create a setback, but should not make recovery impossible.
- Higher-tier competitions carry greater financial risk and greater potential reward.

### 4.2 Starting funds

A new club starts with **moderate funds**, enough to enter its first season's planned competitions, cover basic entry expenses, and make at least one meaningful development investment. It should not be enough to purchase every available upgrade, program, and costume immediately.

No exact starting balance or currency unit has been selected. Use a configurable currency and tune it through playtesting.

### 4.3 Income: competition prize money

Prize money is:
- Fixed by competition tier and final placement.
- Paid only for a **top-six finish**; there is no participation payment.
- Separate from entry fees, which are paid individually for each competition.

Intended financial relationship:
- A third-place Regional result should roughly cover that competition's entry fee.
- A National podium should generally cover the entry fee and leave some profit.
- An international podium should produce a meaningful financial gain.
- The same placement at a higher-tier event pays more.

Exact prize amounts and placement bands remain open. Do not vary rewards by field size, field strength, or actual score in the initial system.

### 4.4 Expenses

Initial expense categories:
- Individual competition entry fees.
- Training-area upgrades.
- Choreography commissioning or replacement.
- Costumes.
- One-time recruitment signing fees when recruitment is introduced.

Competition fees are paid separately for every entered event; there are no bundled seasonal fees.

Relative fee direction:
- Club Cup: free or negligible.
- Regional: low.
- Nationals: low to moderate.
- Grand Prix: moderate.
- Challenger and other international events: higher.
- Worlds / World Junior: moderate rather than prohibitively expensive.

These are relative targets, not final amounts. International events should feel like investments, but fees should not discourage the main career path.

### 4.5 No recurring operating expenses initially

Do not charge recurring coaching, rink, staffing, or general operating costs in the initial economy. Money is spent on explicit player-selected actions. Recurring operating costs can be reconsidered if playtesting shows they add useful decisions rather than routine punishment.

## 5. Club training investment

### 5.1 Structure

Training investment belongs to the club and benefits its current skater. It should be designed so future club skaters can benefit too, but multiple-skater gameplay is not part of the initial implementation.

Provide six independently upgradeable training areas:

| Training area | Relevant development |
|---|---|
| Jump Training | Jump-related element training and associated attribute gains |
| Spin Training | Spin-related element training and associated attribute gains |
| Skating Development | Skating Skills and Footwork training gains |
| Artistic Development | Musicality and Artistry training gains |
| Physical Conditioning | Stamina training gains |
| Mental Coaching | Mentality training gains |

This grouping is an investment layer over the existing training catalogue. The detailed mapping of every primary and secondary gain to an upgrade must be explicit in implementation.

### 5.2 Levels and effectiveness

Each area has five levels, independently progressed:

| Level | Name | Training gain multiplier |
|---|---|---:|
| 1 | Basic | 1.00× |
| 2 | Developing | 1.05× |
| 3 | Established | 1.10× |
| 4 | Advanced | 1.15× |
| 5 | Elite | 1.20× |

These multipliers are provisional balancing assumptions, not playtested values.

The multiplier applies to relevant training gains, including primary and secondary attribute gains associated with the affected session. It does not directly grant attribute points outside training.

### 5.3 Purchase and effect rules

- Each level is purchased separately.
- Each training area progresses independently; there are no cross-discipline prerequisites.
- Upgrade costs differ by discipline and increase progressively at higher levels.
- An upgrade takes effect immediately after purchase.
- Upgrades are permanent, non-refundable club assets.
- No recurring maintenance fee is charged.
- All current and future club skaters benefit from the relevant club upgrade.

### 5.4 Boundaries

Training upgrades improve the effectiveness of existing training sessions. They do not:
- Directly award attributes or element proficiency without a training session.
- Increase an individual skater's natural potential or attribute caps.
- Guarantee a breakthrough or change existing training-outcome probabilities.
- Directly improve competition scores.

Existing training randomness, energy costs, session count, and individual development limits remain in place. Any gain beyond an attribute or element ceiling is discarded; upgrades cannot bypass caps.

## 6. Seasonal program management

### 6.1 Scope and separation

Each skater has two independently managed programs: Short Program (SP) and Free Skate (FS).

Each program has its own choreography, quality, familiarity, development history, and costume. A change to one program does not reset or modify the other.

For the initial version, keep this system focused on choreography, familiarity, and costumes. Detailed music selection and the broader artistry model are deferred for later discussion.

### 6.2 Choreography commissioning

The player selects one of three commissioning tiers for a new program:

| Tier | Relative cost | Expected quality |
|---|---|---|
| Basic | Low | Moderate |
| Professional | Medium | High |
| Elite | High | Very high |

The selected tier sets the expected quality range. Final quality is generated with some randomness; an exceptional result may exceed the tier's expected range. Exact ranges and probabilities remain open.

Choreography quality primarily contributes to the program's Composition potential. Detailed PCS formulas and future program-fit or artistry factors are outside this initial specification.

### 6.3 Reuse versus new choreography

Retaining an existing program:
- Preserves familiarity and accumulated choreography quality.
- Costs less than commissioning a new program.
- Provides a more predictable start to the season.
- Can continue to improve, but with diminishing returns and a practical quality ceiling.

Commissioning new choreography:
- Costs more.
- Starts with low familiarity.
- Offers greater potential for long-term PCS improvement.
- Is not automatically better; generated quality and subsequent preparation matter.

The precise familiarity reset value, quality-growth curve, practical ceiling, and costs remain open.

### 6.4 Familiarity and practice

- Program practice uses one of the existing two weekly training-session slots.
- A run-through session is allocated to either SP or FS, not both at once.
- Familiarity gains diminish as familiarity approaches 100.
- Competing with a program also improves its familiarity, regardless of placement; strong performances may provide a somewhat larger bonus.
- Retaining choreography between seasons preserves familiarity.
- Commissioning new choreography resets that program to a low familiarity value.
- Integrate program practice and competition familiarity gains with the existing training and competition flow rather than creating a separate weekly schedule.

The exact competition bonus and familiarity-growth curve remain open.

### 6.5 Mid-season changes

- New choreography can be commissioned in preseason or during the season.
- Mid-season commissioning is allowed but costs more than preseason commissioning.
- A new mid-season program starts with low familiarity.
- A costume can be changed during the season without resetting choreography familiarity.
- Costumes are selected separately for SP and FS, but an existing costume may be reused across programs.
- Costume quality tiers may support customization and presentation, but costumes should not directly purchase a large scoring advantage.

Costume prices and quality tiers remain provisional. Music selection and the relationship between program work and Musicality are deferred.

### 6.6 PCS boundary with current implementation

Agreed future direction:
- Choreography quality primarily influences Composition.
- Familiarity primarily supports execution consistency and Presentation.

The scoring code follows this since D30. The PCS weights stay provisional.

## 7. Future TODO: multiple skaters

The initial game remains one player-controlled skater. Do not implement multiple-skater roster gameplay in the first club-management work.

When revisited, the architecture should allow:
- Independent skater careers, attributes, programs, and competition histories.
- Shared club finances, reputation, and training upgrades.
- Individual training schedules and competition eligibility.
- Recruitment and roster management.

Club-owned reputation, finances, and training upgrades should not be unnecessarily tied to one skater. This is an architectural consideration, not a requirement to build roster support now.

## 8. Recommended implementation sequence

This is a recommendation, not a separately approved priority decision:

1. **Club foundation and economy:** introduce club-owned state and configurable starting funds, competition fees, and placement-based prizes.
2. **Training investments:** add six upgrade tracks and apply their multipliers to existing training gains.
3. **Program management:** add seasonal retention/commissioning, familiarity progression, and costume management; reconcile PCS behavior deliberately.
4. **Club reputation and recruitment:** add end-of-season reputation calculation, then use it for three-candidate recruitment and one-time signing.
5. **Playtesting and tuning:** simulate several seasons and review solvency, investment choices, recruitment quality, and program progression.

Split implementation into small playable PRs. Keep values in data files and mark new numbers PROVISIONAL.

## 9. Open questions

The high-level direction is agreed, but these details are not finalized:
These have a provisional answer in the code (D28 to D34) and need the owner's confirmation or playtesting:
- Currency name, starting funds, entry fees and prizes.
- Exact seasonal club-reputation formula, weights, rounding, and gain/decay ordering.
- Whether career milestones or category advancement contribute to club reputation, and by how much.
- Final recruitment-potential formula, candidate availability thresholds, candidate age distributions, and signing-fee scale.
- Exact training-upgrade costs by discipline and level, and confirmation of multiplier values through playtesting.
- Exact mapping of primary and secondary training gains to each upgrade.
- Choreography quality ranges, commissioning costs, quality ceiling, diminishing-return curve, and familiarity gains.
- Costume price/quality tiers and any limited scoring relevance.

Still open, nothing built:
- How program preparation should influence Musicality and the broader artistry model; intentionally deferred.
- Music selection and several skaters at once.

Do not treat an open question as a finalized rule.

## 10. Decisions log

### D22. Club-management foundation and finances (2026-12-30)

1. Shift the design toward a club-management RPG while keeping the skater career central.
2. Economy target: challenging but fair. Start with moderate funds; no recurring operating expenses initially.
3. Competition prize money is fixed by competition tier and placement, and only the top six receive prize money. No participation payment.
4. Competition entry fees are paid individually for each competition. Higher-tier events cost more; podiums should have increasing financial upside by tier.
5. Recruitment will eventually have a one-time signing fee, not recurring maintenance.
6. Money creates trade-offs among competition entry, training investment, choreography, costumes, and future recruitment. Exact amounts are deferred until playtesting.

### D23. Club reputation and recruitment direction (2026-12-30)

1. Club reputation is a separate club-owned 0–100 value, distinct from skater reputation.
2. Club reputation uses a hybrid model: achievements add reputation and 5% decays each season.
3. Reputation gains are calculated at season end from overall skater performance. The best result has the greatest weight; other results contribute too. Competition tier matters, and consistency is rewarded. Participation alone should not be a meaningful source.
4. Higher club reputation improves both recruit quality and access to more prestigious candidate profiles.
5. Recruitment eventually presents three modeled candidates per window, with one free window per season. Age, current ability, potential, and accumulated development are generated by the athlete model rather than fixed templates. Younger candidates generally have more development runway; older candidates generally have more current development but somewhat less remaining potential/time.
6. A recruit is signed with a one-time fee. Additional paid candidate searches are a possible future feature, not part of the initial scope.

### D24. Club training investments (2026-12-30)

1. Club training investment has six independent areas: Jump Training, Spin Training, Skating Development, Artistic Development, Physical Conditioning, and Mental Coaching.
2. Each area has five levels. Provisional training multipliers are 1.00×, 1.05×, 1.10×, 1.15×, and 1.20×.
3. Each level is purchased separately. Costs differ by discipline and increase progressively by level.
4. There are no cross-discipline prerequisites. Upgrades take effect immediately, are permanent, non-refundable, and have no maintenance fee.
5. Upgrades belong to the club and benefit every club skater.
6. The multiplier applies to relevant primary and secondary training gains. Existing training randomness remains; upgrades do not alter potential or caps, and excess gain beyond a cap is discarded.

### D25. Seasonal programs and costumes (2026-12-30)

1. SP and FS are managed independently, each with its own choreography, quality, familiarity, development history, and costume.
2. New choreography has Basic, Professional, and Elite commissioning tiers. The player chooses the tier; generated quality varies around its expected range and may occasionally exceed it.
3. Reusing choreography preserves familiarity and accumulated quality, costs less, and has diminishing quality returns with a practical ceiling. New choreography costs more, starts with low familiarity, and has greater potential for PCS improvement.
4. Program practice uses one of the existing two weekly training sessions and focuses on either SP or FS. Familiarity gains diminish near 100. Competition participation improves familiarity regardless of placement, with a possible modest bonus for strong performances.
5. Retaining a program carries familiarity over between seasons. New choreography resets familiarity to a low value.
6. New choreography can be commissioned preseason or mid-season; mid-season commissioning costs more. Costume changes can occur mid-season without resetting familiarity.
7. Costumes are separate for SP and FS but can be reused. Costume quality is primarily presentation/customization and must not create a large direct scoring advantage.
8. Detailed music selection and broader artistry design are deferred. Choreography quality should primarily influence Composition; familiarity should primarily support execution consistency and Presentation. (Matched by the scoring code since D30.)

### D26. Multiple-skater support deferred (2026-12-30)

Keep the initial game centered on one player-controlled skater. Multiple-skater roster gameplay is a future TODO. Club-owned systems should be designed with future roster expansion in mind, but roster management is not part of the initial implementation.

### D27. Owner's answers after the code review (2026-12-30)

1. **One skater at a time.** When recruiting is built: her career ends when the player retires her, and the club keeps its money, upgrades and reputation for the next skater.
2. **No bankruptcy.** The club can always recover. Regional and National championships are free to enter, as is the Club Cup. This replaces "Regional: low" and "Nationals: low to moderate" in section 4.4, and point 1 of the fee relationship in section 4.3 now applies to Regional-level opens.
3. **The top six are paid everywhere**, also at the Finals, where that is everyone.

### D28. Money, as built (2026-12-30)

All amounts are PROVISIONAL, in `data/club.json`; the rules are in `skaterrpg/club.py`.

1. **The club** is part of the career save (format 9) and separate from the skater: name, funds and a ledger. New clubs and careers from before this version start with $3,000. The dollar sign is a placeholder, one setting.
2. **Fees:** Club Cup, Regionals, Nationals and the Junior Grand Prix National Qualifier are free. Winter Open $100, Autumn Classic $150, Junior Grand Prix $400, World Juniors $500, Senior Grand Prix $700, Worlds $800.
3. **When it is paid:** with the result, together with the prize money. Withdrawing costs nothing. She can only start if the club can pay the fee; there is no debt.
4. **Prizes, first to sixth:**

| Table | Events | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---:|---:|---:|---:|---:|---:|
| Local | Club Cup, Winter Open | 150 | 100 | 60 | 40 | 30 | 20 |
| Regional | Regionals, Autumn Classic, Junior Grand Prix National Qualifier | 400 | 250 | 150 | 100 | 60 | 40 |
| National | Nationals | 1,200 | 800 | 500 | 300 | 200 | 100 |
| Junior series | Junior Grand Prix and Final | 1,000 | 700 | 500 | 300 | 200 | 100 |
| Senior series | Senior Grand Prix and Final | 2,000 | 1,400 | 1,000 | 600 | 400 | 200 |
| World Juniors | World Junior Championships | 2,500 | 1,700 | 1,200 | 700 | 500 | 300 |
| Worlds | World Championships | 5,000 | 3,500 | 2,500 | 1,500 | 1,000 | 600 |

5. **Measured** over nine simulated careers of 5 seasons that entered every event: a weak player slowly used up most of the starting funds (once she had to skip an event), a middling one ended with $600 to $3,300, and a strong one earned up to $4,000 a season. D32 point 6 has the numbers with something to spend it on.

### D29. Training upgrades, as built (2026-12-30)

PROVISIONAL numbers in `data/club.json` ("upgrades"); rules in `skaterrpg/club.py`.

1. **Which upgrade counts:** a session belongs to the area of the attribute it works on. A jump session is Jump Training, step sequences are Skating Development, choreographic sequences and Musicality are Artistic Development. The multiplier applies to everything the session gives, side gains included.
2. **Not multiplied:** how far training raises a limit, run-throughs and rest. The chance of a breakthrough does not change either.
3. **Prices for levels 2 to 5:** $400, $900, $1,800, $3,200 for spins, skating and artistry; a quarter more for jumps, a quarter less for physical and mental.

### D30. Programs, choreography and costumes, as built (2026-12-30)

PROVISIONAL numbers in `data/club.json` ("choreography", "costumes"); rules in `skaterrpg/choreography.py`.

1. **New choreography:** Basic $300 (quality 45 to 58), Professional $1,000 (58 to 71), Elite $2,500 (70 to 83). One in twelve or so is exceptional, 7 points better. Familiarity starts at 20. The elements stay. It costs half as much again once the off-season is over.
2. **Keeping a program is free.** Its quality can still grow by up to 12 points, less and less: a little with each run-through and competition, and by about a third of what is left with a refresh ($200, once a season, familiarity stays). Nothing goes past 97.
3. **Familiarity:** a run-through gives 8 points and a competition 4 (6 on the podium), less in the last 40 points before 100.
4. **Components:** Composition is 60% choreography and 40% Musicality. Presentation is 40% Artistry, 35% Musicality, 15% familiarity and 10% Composure. This replaces the shares in D21 of the athlete spec. Rivals at higher levels have better choreography too.
5. **Costumes:** Simple $100, Custom $400, Designer $1,000, in nine colours. They add 0, 0.05 and 0.1 to Presentation before rounding. She owns them, and both programs can wear any of them.

### D31. Club reputation, as built (2026-12-30)

PROVISIONAL numbers in `data/club.json` ("reputation"). Worked out when the season ends, in this order:

1. The old reputation fades by 5%.
2. Each result is worth points by event level (2, 5, 9, 14), place (win 1, second 0.8, third 0.65, top half 0.3, otherwise nothing) and category (Novice 0.6, Junior 0.8, Senior 1).
3. The best result counts in full, the next ones 40%, 25%, 15%, 10% and 5%.
4. Four or more results with three quarters of them in the top half add 2. New achievements add 0.5 each, at most 2, and moving up a category adds 1. These come only on top of a result that counted.
5. The gain is smaller the closer the club is to 100, then everything is rounded once.
6. An older career gets the reputation its finished seasons would have earned.

### D32. Recruiting, as built (2026-12-30)

PROVISIONAL numbers in `data/club.json` ("scouting"); rules in `skaterrpg/scouting.py`.

1. **When:** in the off-season, three candidates per season. They stay the same until the season ends. One signing per season.
2. **Who:** the normal recruit model with different ages, from 8 up to 13 for an unknown club, 15 from reputation 20, 17 from 40 and 19 from 60. Reputation raises the average potential by up to 15. Over age 12, potential is a little lower per year.
3. **Signing fee:** more for potential and age. In 45 simulated candidates per level: average potential 69 and fee $670 at reputation 0, 75 and $1,070 at 30, 82 and $1,630 at 90.
4. **Retiring:** signing somebody ends the current career for good, after a confirmation. Her record stays with the club under former skaters. The new skater starts with her own category, plan and rivals.
5. **Affordable:** the cheapest candidate never asks for more than the club has, so a poor club can always go on.
6. **Measured** over twelve simulated careers of 6 seasons that entered every event, half of them buying upgrades and choreography. Club reputation after five seasons: weak player 19 to 31, middling 43 to 47, strong 53 to 63. Players who bought things ended with less money: weak $490 to $1,090, middling $500 to $1,950, strong $8,200 to $10,800. A strong player still has money left over, so prizes at the top or prices of the last levels may need another look.

### D33. Retiring (2026-12-30)

Owner's decision, built in `skaterrpg/scouting.py`.

1. **The player decides.** She can retire her skater in any off-season, after a confirmation. Not in the off-season she was signed in, because the three candidates come once a season.
2. **Farewell:** a screen with her medals, best scores, achievements and seasons. The record stays with the club.
3. **Next skater:** the club then has to sign one of the three candidates before the game goes on. Signing a candidate directly (D32) still works too.
4. **Age never forces her to stop**, and does not lower her skills yet (step 6 of the athlete spec).

### D34. Seasons without calendar years (2026-12-30)

Owner's decision. No screen shows a season year such as 2026-27. A season is named by the skater's age and how many seasons she has been at that level: "Age 18 · Senior season 3". The club's money table adds the name for seasons of former skaters. Inside the game the year still counts up, because the ISU rules (required jumps and spins) change by season.

### D35. Three candidates in a new career too (2026-12-30)

After the owner asked why recruiting did not show three options: a new career (and a quick competition) now shows three skaters at once, like the club's off-season search. They are all of the age the player picked, or of three different ages. They cost nothing, and the player may look for three others as often as wanted. The off-season search stays at three per season, with a signing fee.

### D36. No age choice at the start (2026-12-30)

Owner's decision, replaces the age choice in D35. A new career (and a quick competition) opens straight on three skaters. Each has a random age from 6 to 19, no two the same, and random attributes from the normal recruit formula. Looking for three others stays free.

### D37. Naming (2026-12-30)

Owner's request for a little customization. The player can change the skater's name and the club's name when a career starts, and the name of every skater the club signs later. An empty field keeps the generated name. Names are at most 24 characters and cannot be changed afterwards, because the season's Grand Prix hosts are drawn from the skater's name.

### D38. Starting ages center on 10 to 14 (2026-12-30)

Owner's request. The three skaters of a new career are still 6 to 19 and never the same age, but about 80% of them are 10 to 14 (`first_age_weights` in `rules.json`, PROVISIONAL). The off-season search keeps its own ages, because a club's reputation opens older ones.

### D39. Keep or replace the programs at the start of a season (2026-12-31)

Owner's request. After choosing her category, and before the season plan, the player keeps each program or makes a new one. For a new one the layout is designed first (from the old or a suggested layout; free, nothing changes yet), then the choreography is bought: **cheap, moderate or fancy** (the tiers of D30, renamed; same prices and quality), which decides its quality. A program that is kept now also keeps its elements; before, the layout was rebuilt every season. It is only replaced when she changes category or the season's rules no longer allow it. A new career asks too. Choreography can still be bought later in the season.

### D40. Repeated programs hardly raise the components (2026-12-31)

Owner's request: with a repeated program, artistry and the other pieces should grow very little, so that PCS does not really rise; new programs are the way to raise it. Numbers PROVISIONAL.

1. **Repeated:** a choreography she has finished a season with (`Program.seasons`). Changing its elements does not make it new; buying new choreography does, also mid-season.
2. **Choreography:** a repeated program gets 15% of the normal growth from run-throughs, competitions and the refresh (`repeat_share`). Replaces D30 point 2 for repeated programs.
3. **Attributes behind the components** (Artistry, Musicality, Skating Skills; `program_attributes` in `rules.json`): sessions, side gains and raising the limit give the average of her programs: 100% with both new, about 58% with one repeated, 15% with both.
4. **Unchanged:** nothing she has is lost, familiarity still grows (her advantage with an old program), and reputation still counts.
5. Programs in older saves count as new in the season under way.

### D41. Retiring at any time (2026-12-31)

Owner's request, replaces D33 point 1. The player can retire her skater in any week, also during the season, before a competition, or when the skater has only just signed.

1. **The next skater starts with the next season** (owner). When the skater retires during the season, the rest of it passes as soon as the next one is signed. In the off-season the next one starts right away, since the season has not begun.
2. **Club reputation** still counts the results of the season that was cut short.
3. **Looking for a new skater without retiring** the current one still works only in the off-season, once a season (D32).

### D42. Younger candidates, and paying to see three others (2026-12-31)

Owner's request, who also agreed to $200 as a start. Numbers PROVISIONAL, in `data/club.json` ("scouting").

1. **Ages:** about nine in ten candidates are 8 to 12 (`age_weights`), no two of the three the same age. Now and then one is older, up to the limits by reputation in D32. The three skaters of a new career keep their own ages (D38).
2. **Three others** cost $200 each time, as often as the club can pay, but only after the current skater has retired. Just looking around never offers it.
3. Retiring alone does not bring new candidates: whoever was already looked at this season is still there. After a signing there are three new ones.
4. The cheapest candidate still never costs more than the club has, so a search can't leave it stuck.

### D43. Money by luck (2026-12-31)

Owner's request: random events such as an advertisement or a donation. Numbers PROVISIONAL, in `data/club.json` ("windfalls").

1. **How often:** a 5% chance every week, about 1.3 a season, next to the other week events.
2. **Anyone:** a donation ($100 to $300) or a fundraiser ($150 to $400).
3. **A known club** (reputation 25): a city sports grant ($300 to $700).
4. **A known skater:** advertisements for a local shop ($300 to $600, her reputation 15), a skating brand ($600 to $1,200, reputation 40) and TV ($1,200 to $2,500, reputation 65).
5. They are listed in the club's income. Kept modest, because strong players already have money left over (D32).
