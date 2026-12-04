# App brief

## Goal

A local app that lets any teammate, including those who do not code, load a building, describe the emergency, run the model, and export the tables and charts the report needs.

It must do, through a screen, everything `python sweep_model.py` does, for any building.

## Constraints

- **Thin layer.** All model logic stays in `sweep_model.py`. The app imports it and calls its functions. If the app needs a new calculation, add it to `sweep_model.py` with a test.
- **Runs locally and offline** with one command.
- **Suggested stack:** Streamlit, because it is pure Python and reuses the existing pandas tables and matplotlib charts. Change it if the user prefers something else. Add any new package to `requirements.txt`.
- **Plain language on screen.** Teammates and the teacher may see it. Label things as the report does: quick look, thorough check, harm score H, all-clear time T, unit.
- **Placeholders stay visible.** Show which parameters are placeholders so nobody mistakes them for sourced values.

## Screens

### 1. Building

- Choose a built-in building (Figure 1 alarm only, Figure 1 fire) or upload a workbook with the five tabs described in `CLAUDE.md`.
- Show the five tables and let the user edit them in place.
- Draw the floor plan from node coordinates, one panel per floor: exits, doors, junctions and stairs as marks, edges as lines, room names beside their doors.
- Validate and report problems in plain words: a room whose door is not in `nodes`, an edge that names a missing node, a door that cannot reach an exit, an edge whose length disagrees with its coordinates by more than 10%, an unknown `use`, a missing start node.
- Save the current building as a workbook.

### 2. Situation and responders

- Emergency type, origin room, seconds since the alarm.
- A button that fills each room's minutes until unsurvivable and visibility from the origin: `D_origin` for the origin room, `D_near` for rooms within 10 m of travel distance, `D_far` otherwise. The user can then edit any cell.
- Sensor reading per room.
- Responders table: size, start node, gear, thermal camera. Start nodes come from a list of the building's nodes.

### 3. Parameters

- The parameter table with baseline, low and high, editable, with a reset button.
- Load a parameters workbook.
- A status column that marks each row as placeholder or confirmed.

### 4. Plan

- Options: detection model (random search or perfect sweep), communication failure on or off, include expected rescue time, method (auto, exhaustive, heuristic).
- A Run button. After it:
  - H, T, the method used, the two lower bounds, and the gap to each bound.
  - The room sheet.
  - The route table.
  - The timeline chart.
  - The floor plan with each unit's route drawn in its own color and numbered in visiting order, pass 1 and pass 2 switchable.
- Warn when exhaustive search would take too long and fall back to the heuristic.

### 5. Number of units

- Choose the largest number of units and the candidate start nodes.
- Show the table and the two-panel chart from `compare_units`.
- State the recommended number using the group's rule: the smallest number where one more unit improves both H and T by less than 10%.

### 6. Stress test

- Choose the number of trials.
- Show the histogram, the median, the 5th to 95th percentile range of T, and the share of trials in which someone was missed.

### 7. Sensitivity

- Run `sensitivity` and show the two ranked bar charts, for T and for H.
- Show the underlying table.

### 8. Export

- Download every table as CSV and every chart as a 300 dpi PNG.
- Download one results summary in Markdown: building name, situation, options, H, T, bounds, chosen units, top three sensitivity drivers, stress-test range. This is what the report writers copy from.

## Nice to have, after the screens above work

- Compare two scenarios side by side, such as with and without a sensor or a thermal camera.
- The two unbuilt extensions from `docs/model.md`: re-planning when the hazard spreads, and occupants leaving during the sweep.
- A simple editor that adds rooms and corridors by clicking, so Person 4 does not have to type node tables.

## Acceptance checks

1. `python test_sweep_model.py` still prints `All tests passed.`
2. In the app, Figure 1 alarm only with rescue time excluded gives H = 0.727 and T = 571.8 s. With rescue time included it gives H = 0.736 and T = 577.4 s.
3. Figure 1 fire with one pair from the west exit sends the pair to room R3 first and gives H = 1.343 and T = 669.7 s.
4. Uploading `data/building1b_fire.xlsx` gives the same result as the built-in fire building.
5. A workbook with a deliberate error, such as a door that reaches no exit, produces a clear message and no crash.
6. Every export opens correctly.
7. The app starts with one documented command, and `README.md` says what it is.

## After building it

- Add a short "How to use the app" section to `README.md`.
- Append what you built and how you checked it to `AI_LOG.md`.
- Walk the user through what each screen computes, in plain language, so they can explain it without the app in front of them.
