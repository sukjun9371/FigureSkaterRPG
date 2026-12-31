# Rival Simulation Specification

## 1. Purpose and scope

Create a believable competitive environment with recurring rivals whose careers progress independently of the player. The initial system should be simple, lightweight, and reuse existing skater and competition systems wherever possible.

This is the design. Section 10 says what is built.

The initial scope is deliberately limited:
- Generate rivals independently of the player's attributes and capabilities.
- Allow some rivals to reappear across competitions and seasons.
- Give rivals simple independent development and competition histories.
- Simulate rivals only as needed; do not run a continuous world simulation.
- Use the existing performance engine for rivals who participate in the current event.

Do not build a detailed social, personality, injury, media, or world-economy simulation.

## 2. Rival population and organization

The rival population is dynamic. Generate competitors as needed for competition fields rather than maintaining a fixed number of skaters in every category. Preserve recurring rivals when useful, and archive inactive or retired rivals rather than deleting their identity and history.

Organize rivals by:
- **Category:** Novice, Junior, or Senior.
- **Competitive level:** Local, Regional, National, or International, as applicable to the category and event.

These levels describe a rival's current competitive environment; they are not substitutes for the event's actual eligibility or qualification rules.

## 3. Rival generation

Rival generation must be independent of the player's capabilities. Do not copy the player's skater and perturb their attributes to create normal gameplay opponents.

Generate each rival from category-appropriate distributions and a competition profile. Relevant factors include:
- Category baseline.
- Competition type/prestige (for example, a World-level event should generally have a stronger field than a lower-tier Challenger event).
- Season timing where appropriate (an early-season event may have a less established field than a comparable later-season event).
- Individual random variation.

These factors should shape generated attributes, element proficiencies, program capability, and execution consistency. Do not simply multiply final scores by a competition-tier or season-phase modifier.

Rivals should have varied strengths and weaknesses. Their profiles may naturally produce technical jumpers, spin specialists, artistic skaters, or balanced all-rounders. These are not rigid classes.

## 4. Development potential

Each rival has a simple, persistent development profile:
- **Starting ability:** initial attributes and element proficiencies.
- **Development potential:** how far relevant abilities can reasonably improve.
- **Development rate:** how quickly the rival develops toward that potential.

These values are independently generated and do not need a complex personality or training-choice system. Development may produce early bloomers, steady developers, and late bloomers as natural outcomes.

Update rival development periodically or when the simulated season advances. Do not simulate every weekly training session. Reuse the player's existing development concepts where practical, but keep rival calculations lightweight. Potential is not a guarantee of success; performance and results still vary.

## 5. Competition participation and progression

Rivals have simplified independent seasonal competition schedules. They may enter, skip, or become eligible/invited for events according to category, competitive level, ability, results, and schedule constraints.

A rival's movement to a higher competitive level should consider both:
1. Sufficient ability and element proficiency for the higher level.
2. Demonstrated competitive results at the current level.

Neither ability nor results alone should automatically guarantee progression. Actual event entry must still respect the event's eligibility, qualification, and invitation rules.

Competition results contribute to the rival's career history and can inform future progression. The initial system does not need to simulate every event in a rival's schedule in full detail.

## 6. Recurrence and career persistence

Some competitors should reappear, while other field positions are filled by newly generated skaters. Do not enforce a fixed recurring-rival percentage.

Persist a recurring rival's identity and relevant career data, including attributes, proficiencies, development profile, age/category, and competition history.

Use hybrid career persistence:
- A rival may transition from Novice to Junior and from Junior to Senior when age-eligible.
- Not every rival needs to remain active indefinitely.
- Inactive or retired rivals can be archived while retaining relevant history.

The field generator should select eligible existing rivals when appropriate and generate new competitors when the available pool is insufficient.

## 7. Competition execution and visibility

When a rival participates in the player's current competition, use the existing competition performance and scoring engine to generate that rival's result. Do not create a separate scoring model for rivals.

For competitions the player does not attend, use lightweight or deferred result simulation only when needed for career progression or later scheduling. Do not run detailed element-by-element performance simulations for every rival and every event.

**Initial result visibility is competition-only:** the player sees rival results when competing in the same event. A global results database, world rankings, news feed, and routine reporting of events the player did not attend are out of scope for the initial version.

## 8. Simplifications and non-goals

The initial rival system does not include:
- Detailed rival personalities or social relationships.
- Complex training schedules or weekly training simulation.
- Dedicated injury simulation.
- Detailed breakthrough, media, sponsorship, or retirement-event systems.
- A comprehensive global ranking or news system.
- Continuous simulation of every rival and every competition.

Competitive behavior should emerge primarily from attributes, element proficiencies, program construction, execution tendencies, and existing Composure/Competitive Judgment mechanics.

## 9. Implementation principles

1. Keep rival generation independent from the player's skater.
2. Reuse existing skater models, program generation, performance execution, scoring, and save infrastructure where practical.
3. Persist only the rival data needed for identity, development, eligibility, and career history.
4. Use event-driven updates: generate or update rivals when a competition field, season transition, or career decision requires it.
5. Run the full performance engine only for rivals participating in the current event.
6. Keep exact population sizes, generation distributions, progression thresholds, recurrence probabilities, and development formulas configurable and provisional until tested.
7. Add tests for player-independent generation, category/competition/season effects, recurring rival persistence, category transitions, progression eligibility, and use of the existing scoring engine.

## 10. Current status

**Built 2026-12-30** (`rivals.py`, numbers in `data/rivals.json` and the `tier` and `strength` of each event in `data/events.json`). All numbers are provisional.

| Section | As built |
|---|---|
| 2. Population | A pool per career. New rivals are created when a field needs them. Levels: Local, Regional, National, International |
| 3. Generation | Talent is drawn around the event's strength (59 at the Club Cup to 78 at the Grand Prix Final; a recruit averages 70), then varied per attribute, with strengths and weaknesses. Never from the player's skater. Programs get more familiar during the season, so later fields skate better |
| 4. Development | Potential, a development rate, and training weeks. Element skills are worked out from these with the player's training rules, so they are not stored. Attributes equal their potential, as for new recruits (D10) |
| 5. Progression | At the season change: a podium at her level (seen, or drawn quickly) **and** enough ability moves her up one level |
| 6. Recurrence | Suitable known rivals return by chance; there is no fixed share. They move to Junior and Senior when old enough and retire with age. Retired rivals she met at least twice keep their history; one-time opponents are forgotten |
| 7. Visibility | Results only from shared events. Standings and the Rivals screen show how often they met and who was ahead |

**Not built:** individual season schedules for rivals (they enter by level and chance), and links between a rival's own Regionals, Nationals, and Worlds results. The other skaters in the Grand Prix standings are still anonymous.

**Domestic events are easier (2026-12-31, owner's request).** Nationals were as hard as the Junior Grand Prix. Strengths now: Nationals 63 (was 70), Junior Grand Prix qualifier 62 (69), Regionals 61 (66), Autumn Classic 62 (67), local events 59 and 60 (61, 63). International events are unchanged, and international-level rivals come to domestic events less often (5%, was 25%; 10% at first, lowered when the new international events of the same day brought more of them into the pool). Average winning totals over 12 simulated fields: Junior Nationals 189 (was 198) against 194 at the Junior Grand Prix; Senior Nationals 200 (was 210) against 218 at the Grand Prix. PROVISIONAL.
