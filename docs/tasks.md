# Who does what

Five jobs. The person using this folder holds Person 2 and Person 3.

| Person | Owns | Report sections |
|---|---|---|
| 1 | The research numbers the Scenario Builder runs on | 2, 3, 4, References |
| 2 | The formulas in Algorithm 1 and the goal and rules of Algorithm 2 | 5, 6, 8 |
| 3 | The code for both algorithms | 10, link to the notebook, all plots |
| 4 | The floor plan, situation and responder inputs; reading the outputs | 7, floor plans and route maps |
| 5 | The document, technology section, summaries | 1, 9, 11, 12, Executive Summary, AI Use Statement, table of contents |

Everyone: hand-solve Figure 1 alone by Sat Dec 5, have sections in the Google Doc by noon Sat Dec 12, review one other person's sections that afternoon, present a section they did not write at the Sunday teach-back, and log each AI use as it happens.

## Person 2: formulas and goals

| When | Task | Status |
|---|---|---|
| Dec 4 to 5 | Formula sheet: each formula with symbols, units, a unit check and a worked example | Done, in `docs/model.md` |
| Dec 4 to 5 | Hand-solve Figure 1 in symbols for split by side, split by end and paired, both passes | Done, in `docs/model.md` |
| Dec 6 to 7 | Goals and rules as equations, two lower bounds, ordering-rule proof | Done, in `docs/model.md` |
| Dec 6 to 7 | Three test cases with hand answers for Person 3 | Done, in `run_tests()` |
| Dec 6 to 7 | Redo the Figure 1 numbers with Person 1's frozen parameters | Waiting on Person 1 |
| Dec 8 to 9 | Write sections 5 and 6 | Not started |
| Dec 8 to 9 | Extension specifications | Written in `docs/model.md`; two not yet built |
| Dec 10 to 11 | Write section 8 with results; review the math in section 7 | Not started |
| Dec 13 | Unit-check every formula in the report | Not started |

Say it back, without notes: derive s_quick from the detection formula, explain why the two passes add up to one full search, and derive the split-by-end formulas.

## Person 3: code

| When | Task | Status |
|---|---|---|
| Dec 4 to 5 | Loader, graph, travel-time table; check two Figure 1 paths by hand | Done |
| Dec 6 to 7 | Room sheet, plan scoring, exhaustive search; pass the three tests | Done |
| Dec 8 | Greedy rule, swap improvement, lower bounds, loop over number of units | Done |
| Dec 9 | Run buildings 2 and 3; send route tables, timelines and unit curves to Person 4 | Waiting on Person 4 |
| Dec 10 | Stress test, sensitivity, extension and sensor runs; plots | Functions done; two extensions not built; runs waiting on inputs |
| Dec 11 to 12 | Write section 10; share the notebook link as view-only and test it in a private window | Not started |
| Dec 13 | Rerun everything from scratch and confirm every number in the report | Not started |

Say it back, without notes: explain what `score_plan` returns and why exhaustive search stops working for large buildings.

## Person 1: research numbers

- Dec 4 to 5: build the parameters sheet (symbol, meaning, baseline, low, high, unit, source, justification, status). Confirm every sourced row by opening the source. Draft the assumptions list.
- Dec 6 to 7: justify every assumed row, write the emergency-type table, freeze the sheet as a tab named "frozen v1".
- Dec 8 to 9: write sections 2, 3 and 4. Find one measured time to validate the model, starting with NIST TN 1797 Tables 6 and 7.
- Dec 10 to 11: format references in Chicago style.
- Dec 13: check every number and citation against its source.

Highest priority, because the sensitivity analysis shows they drive the results: search speed, all-clear threshold, pre-evacuation delay, sweep width.

## Person 4: buildings and situations

- Dec 4 to 5: create the input template (five tabs, see `CLAUDE.md`), fill it for Figure 1, sketch buildings 2 and 3 with one sentence on what each demonstrates.
- Dec 6 to 7: turn buildings 2 and 3 into node and edge data with headcounts and a situation each.
- Dec 8 to 9: read the route tables, check each route makes physical sense, choose the number of units (smallest number where one more improves H and T by under 10%) and the start positions.
- Dec 10 to 11: draw the floor plans with networks and the route maps; write section 7.
- Dec 13: check every figure, label and cross-reference.

Suggested designs: building 2 is a two-story childcare and school with one stairwell and a kitchen fire. Building 3 is a four-story mixed-use building with an L-shaped corridor, a dead-end wing, two stairwells and a gas leak in a lab.

## Person 5: story and technology

- Dec 4 to 5: build the Google Doc with the section headings and page budget, start the AI use log, confirm the sources on children, smoke, occupant load, fire growth, gas and technology.
- Dec 5 to 6: read at most two published solutions to this problem and write a half-page memo; anything adopted is cited and must be fully understood.
- Dec 6 to 7: draft section 1 and a notation table; map each technology to the input it changes.
- Dec 8 to 9: draft section 9.
- Dec 10 to 11: add sensor results to section 9; write sections 11 and 12.
- Dec 12: merge, hold the page budget, make notation consistent, write the Executive Summary, insert the table of contents.
- Dec 13: write the AI Use Statement; final formatting.

Technology map: occupancy sensors change the `sensor` column; an addressable alarm panel gives the origin and the minutes until unsurvivable; a thermal imaging camera sets `thermal_camera`; digital door marking removes the communication-failure penalty.
