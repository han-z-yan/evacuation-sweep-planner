# Report plan

Due Monday Dec 14, 2026, 1:40 pm US Eastern, shared with Dr. Schofer as a Google Doc.

## Format rules

From the course expectations (`reference/course_expectations.md`) and Dr. Schofer's answers on Dec 3.

| Rule | Detail |
|---|---|
| Main report | 8 to 20 pages, 20 maximum |
| Not counted toward 20 pages | Cover page, AI Use Statement, Executive Summary, table of contents, references |
| AI Use Statement | Under one page: tools used; nature and purpose; evaluation and verification |
| Executive Summary | One page maximum: the problem, the approach, the main findings |
| Table of contents | Wanted |
| HiMCM letter to the Local Emergency Planning Committee | Not required. Its recommendations go in the conclusion. |
| Code | Link to it. Do not paste it into the report. |
| Citation style | Chicago. The group plans to use author-date. |
| Published solutions to this problem | Allowed as sources, cited, and only if fully understood |
| Font and margins | Not specified for course projects. M3 requires 11 point minimum and 1 inch margins, which is a safe default. |

## What is graded

- Are the assumptions reasonable and justified?
- Is the mathematics appropriate?
- Are the calculations and results correct?
- Does the group understand the mathematics and what the results mean?
- Does the group recognize weaknesses in the model?
- Can the group adapt the model when conditions change?
- Is the report coherent, and does it flow?

After submission each student explains and defends the math without AI, and writes a private reflection that includes how they used AI and an honest share of the work.

## Front matter

| Part | Owner |
|---|---|
| Cover page | Person 5 |
| AI Use Statement | Person 5, from `AI_LOG.md` and the group's log |
| Executive Summary | Person 5 |
| Table of contents | Person 5 |

## Main report

| # | Section | Pages | Owner | Answers |
|---|---|---|---|---|
| 1 | Introduction and problem restatement | 0.5 | Person 5 | Framing |
| 2 | Understanding the problem | 1.5 | Person 1 | Requirement 1 |
| 3 | Assumptions and justifications | 1.25 | Person 1 | Rubric: assumptions |
| 4 | Variables and parameters | 0.75 | Person 1 | Requirement 2 |
| 5 | The model: two algorithms | 2.25 | Person 2 | Requirement 2 |
| 6 | Base case: Figure 1 | 1.25 | Person 2 | Requirement 2 |
| 7 | Applying the model: buildings 2 and 3 | 4 | Person 4 | Requirement 3 |
| 8 | Extensions | 2.5 | Person 2 | Requirement 4a |
| 9 | Technology | 0.75 | Person 5 | Requirement 4b |
| 10 | Sensitivity analysis | 1.5 | Person 3 | Rubric: understanding |
| 11 | Strengths, weaknesses, refinement | 0.75 | Person 5 | Rubric: weaknesses |
| 12 | Conclusion and recommendations | 0.75 | Person 5 | Requirement 5 content |
| | Reserve for figures | 2.25 | | |

Sections total 17.75 pages.

### What each section contains

1. **Introduction.** The task in the group's own words: check every room, reach the people in most danger first, miss nobody. The two-algorithm approach in one paragraph. A short roadmap.
2. **Understanding the problem.** The all-clear criterion. An occupancy table for office, daycare, warehouse and lab. Responders: wardens versus firefighters, the pairing rule, gear. Redundancy: quick look, then a thorough check by a different unit, with door marking. An emergency-type table for alarm only, fire with smoke, and gas leak.
3. **Assumptions.** Ten to thirteen numbered assumptions, each with a one-sentence justification and a citation, grouped by building, responders, occupants and hazard.
4. **Variables and parameters.** One table: symbol, meaning, unit, baseline, range, source.
5. **The model.** 5.1 how inputs flow through the Scenario Builder and the Sweep Planner. 5.2 Algorithm 1: inputs, seven steps with formulas, outputs. 5.3 Algorithm 2: pass 1 goal, pass 2 goal, rules, method, lower bounds, the ordering rule with its proof.
6. **Base case.** Figure 1 as a network with dimensions and a situation. The hand solution in symbols, then numbers, for both passes. Split by side, split by end and paired compared. The answer with a range. Confirmation that the code matches.
7. **Buildings 2 and 3.** For each: what it demonstrates, floor plan with network, occupants, situation, room order per unit, time against number of units, chosen number and start positions, minimum time. Then what the three buildings show together.
8. **Extensions.** Spreading hazard with re-planning, communication failure, fewer responders than optimal, occupants moving during the sweep. For each: what changes, one result, what it means.
9. **Technology.** Each technology and the Scenario Builder input it changes, results with and without it, a recommendation per building.
10. **Sensitivity analysis.** Each parameter at its low and high value, ranked by effect. The spread from the stress test.
11. **Strengths, weaknesses, refinement.** Strengths tied to evidence. Weaknesses with their direction and size. What more time or data would allow.
12. **Conclusion and recommendations.** Three or four findings with numbers, and practical recommendations by building type and occupant type.

## Back matter

- References in Chicago style (Person 1).
- A link to the notebook, shared as view-only (Person 3).
- Optional appendix: input sheets and full route tables (Person 4).

## Schedule

| Dates | Milestone | Done when |
|---|---|---|
| Fri Dec 4 to Sat Dec 5 | Sources confirmed, assumptions drafted, Figure 1 solved by hand, input template filled for Figure 1 | One agreed hand answer |
| Sun Dec 6 to Mon Dec 7 | Parameters frozen, buildings 2 and 3 as data, code passes the hand tests | Code output equals the hand answer |
| Tue Dec 8 to Wed Dec 9 | Buildings 2 and 3 run, units chosen, heuristic checked | Route tables and charts for all three buildings |
| Thu Dec 10 | Extensions, technology runs, sensitivity analysis | One result per extension |
| Fri Dec 11 to Sat Dec 12 | All sections written and merged | Full draft in the Google Doc by noon Saturday |
| Sun Dec 13 | Executive Summary, AI Use Statement, unit and number checks, teach-back | Any member can explain any section without notes |
| Mon Dec 14 | Final read and submit before 1:40 pm | Submitted |

## Hand-offs that gate other work

| From | To | What | By |
|---|---|---|---|
| Person 4 | Person 3 | Input template, filled in for Figure 1 | Sat Dec 5 |
| Person 2 | Person 3 | Algorithm 1 formulas with units | Sat Dec 5 (done) |
| Person 1 | Persons 2 and 3 | Frozen parameters sheet | Mon Dec 7 |
| Person 2 | Person 3 | Three test cases with hand answers | Mon Dec 7 (done) |
| Person 4 | Person 3 | Input sheets for buildings 2 and 3 | Mon Dec 7 |
| Person 3 | Person 4 | Route sheets and timeline charts | Wed Dec 9 |
| Person 2 | Person 3 | Extension specifications | Wed Dec 9 (in `docs/model.md`) |
| Person 3 | Persons 1, 2 and 5 | Sensitivity, extension and sensor results | Thu Dec 10 |
