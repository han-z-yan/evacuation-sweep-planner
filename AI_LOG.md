# AI use log

For the AI Use Statement. Add a row for every piece of AI work, as it happens. The last column is the important one: the course requires the group to evaluate and verify AI output, not just accept it.

| Date | Tool | What was asked | What it produced | How it was checked, and what the group changed or rejected |
|---|---|---|---|---|
| Dec 2 | Claude (chat) | Compare HiMCM 2025 Problems A and B against the grading rubric and recommend one | A recommendation for Problem A, with two solution pathways for each problem | Group chose A. To add: the group's own reasons |
| Dec 2 | Claude (chat) | What to research and what math to learn | A research list, six math topics, and a schedule | To add |
| Dec 3 | Claude (chat) | Read two example papers and outline the report | Report outline, page budget, first-pass source bank of 21 rows | Claude opened about half the sources; the rest are search summaries. Group must open every source. To add: which rows were confirmed or replaced |
| Dec 3 | Claude (chat) | A model that puts search and rescue first | The two-algorithm design: Scenario Builder and Sweep Planner, two passes | Group approved it on Dec 3. To add: any changes |
| Dec 3 | Claude (chat) | Split the work among five people, with detailed steps | Task lists per person, including placeholder parameter values | Placeholders are flagged as assumed. To add: values Person 1 replaced |
| Dec 3 | Claude (chat) | Apply Dr. Schofer's answers on format | Updated page budget and tasks; Chicago citation patterns | To add |
| Dec 4 | Claude (chat) | Do the Person 2 math | Formula sheet with unit checks and worked examples; Figure 1 hand solution for three strategies; ordering-rule proof; lower bounds | Claude checked the formulas numerically. To add: which derivations each member redid by hand |
| Dec 4 | Claude (chat) | Write the Person 3 code | `sweep_model.py` and `sweep_model.ipynb`: both algorithms, tests, charts, stress test, sensitivity | Code reproduces the three hand formulas; heuristic compared with exhaustive search on 25 random cases. To add: the group's own test runs |
| Dec 4 | Claude (chat) | Package the project for Claude Code | This folder, including `CLAUDE.md` and the app brief | To add |
| Dec 4 | Claude Code (Opus 5.5) | Set up Python and run the existing model | A `.venv` with the four packages; ran `sweep_model.py` | Tests passed; `output/` matched `expected_output/` except rounding at the 13th decimal in `sensitivity.csv` |
| Dec 4 | Claude Code (Opus 5.5) | Narrow the scope to the problem's basic scenario (two firefighters, Figure 1), including smoke | `basic_model.py` and `docs/basic_model.md`: walking and room times, smoke effects, every-plan search, split-up vs stay-together, smoke and what-if tables and charts; hand proof that T = 24/u + 3c is optimal | Six tests compare the code with hand formulas; the every-plan search found nothing better than the hand answer. To add: the group redoes the proof and the clear-air and dense-smoke numbers by hand |
| Dec 4 | Claude Code (Opus 5.5) | A visualizer for the basic model, and a way to import building layouts | `visualizer.py` (Streamlit page: animated plan, smoke and what-if charts, building check with editable tables, exports); layout format A with a template workbook; `check_building()`; replay functions for the animation | Tests 7 and 8 added; page loaded without errors at several settings and gave the hand-formula values (146.7, 263.3, 306.7 s); animation checked by eye against the routes table; a deliberately broken workbook gave the expected messages. To add: the group's own check |
| Dec 4 | Claude Code (Opus 5.5) | Add five approved features: stairs and floors, room types and occupants, a fast method for big buildings, best number of firefighters and starts, and a harm score as the goal | Rewrote `basic_model.py` and `docs/basic_model.md`; updated `visualizer.py`; a two-floor test building | 15 tests against hand answers (stairs, urgency, hazard distances, split-by-end harm H = 0.518, Smith's rule, 10% rule). Fast method matched trying every plan in 120 of 120 random cases. Visualizer checked in the browser on both buildings. To add: the group redoes the harm and stair hand answers |
| Dec 4 | Claude Code (Opus 5.5) | Make the visualizer's interface much better | Redesigned `visualizer.py` (display only, no model changes): scenario header, tidier sidebar, cleaner map with numbered stops and auto floor layout, a plan-in-words panel, interactive charts, readable tables, Parameters and Export tabs | Ran every scenario with no errors; checked each tab and the animation in the browser at a laptop window size; the numbers match the model's command-line output |
| Dec 4 | Claude Code (Opus 5.5) | A PDF guide for teammates (how to use the planner, all the math) and a shared GitHub link | `docs/Sweep_Planner_Guide.pdf` (built from `docs/guide_source.html` by `docs/build_guide.py`), screenshots in `docs/guide_images/`; public repo github.com/han-z-yan/evacuation-sweep-planner without the copyrighted reference files | Every number in the guide was checked against the model's output and hand formulas; pages checked visually after building. To add: each member reads Part 2 and redoes the Figure 1 hand solutions |
| Dec 7 | Claude Code (Opus 5.5) | The visualizer would not open | Found the cause: iCloud had offloaded the Python setup folder from the synced Desktop. Rebuilt it at `~/.venvs/mat690` (outside iCloud) and linked `.venv` to it. No model or app code changed | App started in 2 s in a test run; same packages and versions |
| Dec 7 | Claude Code (Opus 5.5) | Model firefighters carrying people out, the simplest realistic way | Expected carry-out time per room: people who cannot leave on their own (a × N), q per trip (adults 1, preschool 2, infants 3: placeholders), round trip to the nearest exit at v_carry and back; harm clock stops when the room's search ends. Added to `basic_model.py` (on by default, `carry=False` turns it off), the app (switch, timeline bars, plan cards, tables) and `docs/basic_model.md` (formulas, Smith's rule with c + r, bounds, hand solution, results) | Han chose each modeling option (who is carried, q, when the clock stops, round trips). New tests 16–17 match hand values (Figure 1: H = 0.527, T = 152.3 s); all 17 tests pass; fast method matched trying every plan on 80 random cases with carry-out. Guide PDF rebuilt Dec 7 with the carry-out math, new numbers and the scenarios |
| Dec 7 | Claude Code (Opus 5.5) | More built-in examples labeled as realistic scenarios, and a 10-story building to see how long planning takes | `examples.py`: daycare, school wing, office and labs, warehouse, 10-story office tower (made-up layouts, typical sizes, suggested hazard and team), added to the app's building menu. Timed the tower: 2 firefighters 37 s, 4 firefighters 11.4 min with 8 restarts; 5–8 s without restarts at under 1% worse harm. Han chose option 1: for buildings over 20 rooms the app skips restarts and the slow tabs wait for a switch | All five pass the building check; every built-in building runs in the app with no errors; model tests unchanged and passing. Sizes and headcounts are guesses, not sources |

## Modeling choices Claude made that the group must accept, change or reject

Listed in `docs/model.md` under "Choices to confirm". Record each decision here with the date and the reason.

| Choice | Decision | Date | Reason |
|---|---|---|---|
| Random-search detection as baseline | | | |
| Thorough check waits for the quick look | | | |
| No second visit when already below the threshold | | | |
| A pair searches twice as fast | | | |
| Occupancy chance capped at 0.99 | | | |
| Expected rescue time added after each quick look | | | |
| Finish time includes walking to an exit | | | |
| Occupants leave independently | | | |
| Minutes until unsurvivable by distance | | | |
