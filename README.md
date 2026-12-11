# Evacuation sweep model

**Team guide (how to use it, and all the math):** [docs/Sweep_Planner_Guide.pdf](docs/Sweep_Planner_Guide.pdf)

Code and notes for the MAT690 project on HiMCM 2025 Problem A.

## Run it

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python sweep_model.py
```

You should see `All tests passed.`, then tables, then `Saved tables and charts to output/`. Compare `output/` with `expected_output/`.

Add `--show` to open the charts in windows.

### Sweep model (start here)

```
python basic_model.py
```

See it in a browser:

```
.venv/bin/streamlit run visualizer.py
```

The page opens at http://localhost:8501. Stop it with Ctrl+C in the terminal.

- **Sidebar:** the scenario. Building, goal (least harm or fastest), team size and whether they split up, hazard room and smoke. "More settings" holds entrances, start delay, planning method and animation speed.
- **Plan:** headline numbers, the floor plan with numbered stops (press Play to watch the sweep; rooms turn yellow while searched and green once cleared), each firefighter's steps in words, a timeline, and room and route tables.
- **Team size:** the best plan for 1, 2, 3… firefighters and the group's 10% rule.
- **Smoke** and **Sensitivity:** how smoke and each parameter change H and T.
- **Building:** the building check, the drawing with point names, and editable tables.
- **Parameters:** all placeholder values, editable.
- **Export:** CSV tables, report-style PNG charts, the animation as one HTML file, the building workbook, a Markdown summary, or everything as a zip.

**Built-in examples:** the sidebar also offers five "Realistic scenario" buildings from `examples.py` (daycare, school wing, office and labs, warehouse, 10-story office tower). They are made-up layouts with typical sizes, not buildings 2 and 3. For buildings over 20 rooms the Team size, Smoke and Sensitivity tabs wait for a switch, because they re-plan many times.

**Blocked hallway:** pick a hallway piece in the sidebar (or tick `blocked` in the edges tab) to re-plan the sweep without it. The Blocked hallway tab compares the revised plan with the original, says whether the disruption is meaningful (the original plan used the piece and the new plan is at least 10% worse in T or H), and can scan every piece to find the most critical one. A sidebar switch lets firefighters walk around the outside between exits.

**New building:** download the template from the sidebar. It is Figure 1, with a "how to fill in" tab. Fill in the three tabs (nodes, edges, rooms), upload it, and check the Building check tab.

Plans sweeps for Figure 1 and any uploaded building (several floors, room types and occupants), minimizing harm (urgent rooms first), then time. Also finds the best number of firefighters. You should see `All basic-model tests passed.`, then tables, then `Saved tables and charts to output_basic/`. The math is in `docs/basic_model.md`.

## Desktop version of the full model (optional)

`rust_app/` is a Rust desktop app that ports the older full model (`sweep_model.py`), not the basic model. See `rust_app/README.md`. It needs Rust installed and is not required for anything else.

## Use it in Colab instead

Upload `sweep_model.ipynb` at colab.research.google.com and choose Runtime, then Run all.

## Where things are

- `CLAUDE.md`: project context for Claude Code. Start here.
- `docs/basic_model.md`: the basic model, its hand solution and results.
- `docs/model.md`: the full model's formulas and the Figure 1 hand solution.
- `docs/report_plan.md`: report outline, page budget, schedule.
- `docs/tasks.md`: who does what.
- `docs/sources.md`: sources for the parameters.
- `docs/app_brief.md`: the app to build.
- `AI_LOG.md`: log of AI use for the AI Use Statement.
- `data/`: sample buildings and placeholder parameters.
- `reference/`: problem statement, course expectations, example papers.

All parameter values are placeholders until Person 1 freezes the parameters sheet.

The `reference/` folder (problem statement, example papers, course expectations) is not in the public repo because those documents are copyrighted or course-internal.
