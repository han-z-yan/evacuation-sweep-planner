# MAT690 Problem A: Emergency Evacuation Sweeps

## What this is

A five-person high-school modeling project for MAT690 Mathematical Modeling (Dr. Schofer) on HiMCM 2025 Problem A, "Emergency Evacuation Sweeps". The problem statement is `reference/2025_HiMCM_Problem_A.pdf`.

- **Due:** Monday Dec 14, 2026, 1:40 pm US Eastern, shared as a Google Doc.
- **The person you are working with** holds two of the five jobs: Person 2 (model and math) and Person 3 (code and analysis).
- **Their goal for you:** run the Python model on this computer, then build a local app that lets the team load a building, run the model and export results. The app brief is `docs/app_brief.md`.

## Rules that shape how you help

- The course allows and encourages AI for modeling, research, code and writing (`reference/course_expectations.md`).
- Every use must be acknowledged. After each piece of work, append an entry to `AI_LOG.md`: date, what was asked, what you produced, how it was checked.
- Each student is assessed afterward **without AI** and must explain all the math. So explain every change in plain language, keep code readable and commented, and do not add math that is not written up in `docs/model.md` or `docs/basic_model.md`.
- Never present a placeholder number as a sourced fact. Since Dec 13 the parameters are researched (Person 1); rows marked "modeling choice" have no source.
- Grading looks at: justified assumptions, appropriate math, correct calculations, understanding of results, recognized weaknesses, ability to adapt the model, and a coherent report.

## Current scope (decided Dec 4)

Work on **`basic_model.py`** (write-up `docs/basic_model.md`), not the full two-pass model, which stays untouched as a source for later extensions. The group has been told.

Built and approved by the user on Dec 4: (1) stairs and multiple floors, (2) room types and occupants, (3) a fast method for big buildings (greedy + small changes + restarts, with lower bounds), (4) the best number of firefighters and starting points with the group's 10% rule, (5) a harm score: the goal is **minimize harm H, then T**. Added Dec 7 (approved by the user): (6) carrying out people who cannot leave on their own, as an expected round-trip time per room (`carry=True` by default). Added Dec 8 (approved by the user, items 1–5 of the blocked-hallway plan): (7) blocked hallway pieces (`blocked=` in `plan_sweep`, or a `blocked` column in the edges tab), split buildings and cut-off rooms handled, `compare_blockage()` with the meaningful-disruption verdict, `blockage_scan()`, and an optional path around the outside between exits (`outside=True`, off by default). Not yet chosen: redundancy (second check), hazard extensions (spreading fire, communication failure), sensors. **Ask the user before adding features**: they approve the feature list first.

Run: `python basic_model.py` (24 tests: 1 to 23 on the OLD placeholder values frozen in `TEST_PARAM_ROWS`, test 24 on the researched values, then tables and charts to `output_basic/`, a few seconds). A correct run prints `All basic-model tests passed.`, then `Figure 1, clear air, no carry-out: fastest T = 146.7 s; least harm H = 0.518 with T = 146.7 s; together T = 183.3 s` and `Figure 1, clear air, with carry-out: least harm H = 0.527 with T = 152.3 s` and `Figure 1, J2-J3 blocked: least harm H = 0.569 with T = 197.0 s (+29% T, +8% H: meaningful)`. Those three lines are the old-value hand checks; the next lines give the new-value Figure 1 hand solution (`T = ... = 1109.6 s;  H = 3.096`).

Parameters (Dec 13, 2026): Person 1's researched values are now `PARAM_ROWS` (status column in `data/parameters.xlsx`: sourced or modeling choice). Every number in the report comes from `make_new_results.py` → `docs/new_results_2026-12-13.md`. Old placeholder outputs are in `output_basic_placeholders_2026-12-13/`.

Visualizer (only the user uses it, on this Mac): `.venv/bin/streamlit run visualizer.py`. Layouts come in as **format A** workbooks (tabs nodes, edges, rooms; see `docs/basic_model.md` and `data/template_building.xlsx`). `data/test_building_two_floor.xlsx` is a made-up test building, not building 2 or 3.

On this Mac `.venv` is a link to `~/.venvs/mat690` (Dec 7). The Desktop syncs to iCloud with storage optimization, and a venv kept inside it was offloaded to the cloud, which made the app take minutes to start. Never put a venv back inside this folder.

## The full model in brief

Two algorithms, approved by the group on Dec 3.

1. **Scenario Builder** turns a building, a situation and a list of responders into numbers: travel times between all places, a quick-search time and a thorough-search time for each room, an urgency score for each room, and an expected rescue time.
2. **Sweep Planner** turns those numbers into a plan in two passes.
   - **Pass 1, rescue first:** quick looks, ordered to minimize the harm score H = sum of urgency x quick-look finish time.
   - **Pass 2, all clear:** thorough checks by a different unit, ordered to minimize T, the time the last unit reaches an exit.

Small buildings are solved by exhaustive search. Larger ones use a greedy rule plus swap improvement, graded against lower bounds.

Full formulas, the Figure 1 hand solution, the proof and the open modeling choices are in `docs/model.md`.

## Files

| Path | What it is |
|---|---|
| `basic_model.py` | The working model (Requirements 2 and 3): floors, room types, harm score, exhaustive + fast planner, number of firefighters, smoke, what-if. Tests, charts. |
| `docs/basic_model.md` | Basic model: assumptions, formulas, hand solution with proof, results, choices to confirm. |
| `output_basic/` | What `python basic_model.py` writes. |
| `examples.py` | Five made-up "realistic scenario" buildings (daycare, school wing, office and labs, warehouse, 10-story tower) for the app. Not buildings 2 and 3. |
| `visualizer.py` | Streamlit page over `basic_model.py`: animated plan, smoke, what-if, building check, export. Display only. |
| `data/template_building.xlsx` | Figure 1 in layout format A, with a "how to fill in" tab. |
| `data/test_building_two_floor.xlsx` | Made-up two-floor daycare/office building for testing (not building 2 or 3). |
| `.streamlit/config.toml` | Forces the light theme. |
| `sweep_model.py` | Full model: both algorithms, tests, charts. Importable; also a script. |
| `rust_app/` | Rust/egui desktop port of `sweep_model.py` (full model, not the basic model), added Dec 11 from the user's zip, unchanged. Not built here (no Rust on this Mac). |
| `sweep_model.ipynb` | The same code as a Colab notebook for teammates. |
| `test_sweep_model.py` | Runs the hand-answer tests. |
| `requirements.txt` | pandas, networkx, matplotlib, openpyxl. |
| `data/building1a_alarm.xlsx` | Figure 1, alarm only, two single units. |
| `data/building1b_fire.xlsx` | Figure 1, fire in the north-east office, one pair. |
| `data/parameters.xlsx` | Researched parameters (Dec 13) with low and high values and a status column. |
| `expected_output/` | What a correct `python sweep_model.py` run writes to `output/`. |
| `docs/model.md` | Formulas, hand solution, proof, bounds, choices to confirm, findings. |
| `docs/report_plan.md` | Report outline, page budget, owners, teacher's rules, schedule. |
| `docs/tasks.md` | Who does what, by date. |
| `docs/sources.md` | Source bank for parameters, with how each was checked. |
| `docs/app_brief.md` | What the app should do. |
| `AI_LOG.md` | Running log of AI use, for the AI Use Statement. |
| `reference/` | Problem statement, course expectations, two example papers. |

## How to run

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python sweep_model.py            # tests, then the demo; writes output/
python sweep_model.py --show     # same, and opens the charts in windows
python test_sweep_model.py       # tests only
```

A correct run prints `All tests passed.` and `Figure 1 (alarm only): H = 0.727, all-clear T = 571.8 s`, then writes five CSV files and five PNG charts to `output/` that match `expected_output/`.

Without `--show` the script never opens a window, so it will not block.

## Code map (`sweep_model.py`)

| Function | Role |
|---|---|
| `building1(situation)` | Built-in Figure 1 data, `"1a"` or `"1b"`. |
| `load_xlsx(path)`, `load_sheet(id)` | Read a workbook from disk or a shared Google Sheet. |
| `build_scenario(data, P, detection, comm_failure)` | Algorithm 1. Returns `S` with travel times, search times, urgency, rescue times and `S.room_sheet`. |
| `score_plan(S, plan1, plan2)` | H, T and the route table for any plan. |
| `exhaustive(S)` | Best plan by trying all of them. |
| `greedy_pass1`, `improve_pass1`, `greedy_pass2`, `improve_pass2`, `heuristic` | Plan for larger buildings. |
| `plan_scenario(S, method)` | Picks exhaustive or heuristic and returns the scored result. |
| `lower_bounds(S)` | Numbers no plan can beat. |
| `compare_units(data, P, max_units, candidate_starts)` | Best plan for each number of units and start combination. |
| `stress_test(S, plan1, plan2, trials)` | Random occupants and rescue trips. |
| `sensitivity(data, P)` | Each parameter at its low and high value. |
| `plot_timeline`, `plot_units`, `plot_sensitivity`, `plot_stress` | The four chart types. |
| `run_tests()` | Hand-answer tests. Must always pass. |
| `demo(...)` | Runs everything on one building and saves the results. |

## Input format

A building is one workbook with five tabs.

```
rooms       room_id, name, floor, area_m2, use, headcount, door_node, visibility_m, minutes_unsurvivable, sensor
nodes       node_id, kind, floor, x_m, y_m
edges       from_node, to_node, length_m, kind, blocked, visibility_m
situation   key, value        (emergency_type, origin_room, seconds_since_alarm, optional delay_multiplier)
responders  unit_id, size, start_node, gear, thermal_camera
```

- `use`: office, lab, warehouse, storage, kitchen, classroom, infant, preschool.
- `kind` for nodes: exit, door, junction, stair. For edges: corridor, stair.
- `sensor`: none, empty, occupied. `blocked`, `gear`, `thermal_camera`: 0 or 1. `size`: 1 or 2.
- A room is reached through its `door_node`. Exits are where units finish.

Parameters are one table: symbol, baseline, low, high, unit, meaning.

## Status on Dec 4

**Done**
- Model design, formulas, Figure 1 hand solution, ordering-rule proof, lower bounds.
- Code for both algorithms, tested against the hand solution.
- Charts, stress test, sensitivity, unit comparison.
- Options: `detection="perfect"`, `comm_failure=True`, sensors, thermal camera, pairs.

**Not done**
- Frozen parameters from Person 1 (due Dec 7). Everything now runs on placeholders.
- Buildings 2 and 3 from Person 4 (due Dec 7).
- Two extensions: re-planning when the hazard spreads, and occupants leaving during the sweep.
- The app.
- Report sections 5, 6, 8 and 10.

## What to do next, in order

0. (Dec 4) Environment set up in `.venv`; full model tests pass and `output/` matches `expected_output/` (sensitivity.csv differs only by ~1e-13 rounding). Basic model built. Next: the group reviews `docs/basic_model.md` and its "Choices to confirm", then complications are added back one at a time.
1. Set up the environment, run the script, and confirm the tests pass and `output/` matches `expected_output/`.
2. Build the app in `docs/app_brief.md`. Keep it a thin layer over `sweep_model.py`.
3. Add the two missing extensions, each with a test and a write-up in `docs/model.md`.
4. When the frozen parameters and buildings 2 and 3 arrive, rerun everything and save the tables and charts for the report.
5. Help draft sections 5, 6, 8 and 10 from `docs/report_plan.md`, in plain language the student can defend.

## Working rules

- Keep all model logic in `sweep_model.py`. The app only calls it.
- `run_tests()` must keep passing. If a formula changes, update `docs/model.md`, the test and `AI_LOG.md` in the same change.
- Units: meters, seconds, people. Urgency is people per minute. H is in urgency-minutes. T is in seconds.
- Ask before changing any item listed under "Choices to confirm" in `docs/model.md`. Those belong to the group.
- Charts: reuse the existing style. Two series colors (blue `#257de0`, orange `#f47230`), dark text, a legend whenever there are two series, no dual axes.
- The report links to the code and does not paste it, so keep the notebook and the script in step.
