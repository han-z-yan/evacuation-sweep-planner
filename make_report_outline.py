"""Build the full report outline (bullets + every data table) as one HTML file for
pasting into Google Docs. All numbers come from a fresh run of basic_model.py."""
import html, math, os, sys
sys.path.insert(0, "/Users/hanyan/Desktop/MAT690-Problem-A")
os.chdir("/Users/hanyan/Desktop/MAT690-Problem-A")
import matplotlib; matplotlib.use("Agg")
import pandas as pd
import basic_model as bm, examples as ex

P = bm.P
OUT = sys.argv[1] if len(sys.argv) > 1 else "output_basic/report_outline.html"
E = html.escape


# ---------- formatting helpers ----------
def num(v, d=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    if isinstance(v, float) and math.isinf(v):
        return "no workable plan"
    if isinstance(v, (bool,)):
        return "yes" if v else "no"
    if isinstance(v, (int,)):
        return str(v)
    if isinstance(v, float):
        return f"{v:,.{d}f}"
    return str(v)


def pct(v):
    if isinstance(v, float) and math.isinf(v):
        return "—"
    return f"{v:+.1f}%"


def table(rows, header, caption=None):
    h = ""
    if caption:
        h += f"<p><b>{E(caption)}</b></p>"
    h += '<table border="1" cellpadding="3" style="border-collapse:collapse">'
    h += "<tr>" + "".join(f"<td><b>{E(str(c))}</b></td>" for c in header) + "</tr>"
    for r in rows:
        h += "<tr>" + "".join(f"<td>{E(str(c))}</td>" for c in r) + "</tr>"
    return h + "</table><p></p>"


def ul(items):
    out = "<ul>"
    for it in items:
        if isinstance(it, tuple):
            out += f"<li>{E(it[0])}{ul(it[1])}</li>"
        else:
            out += f"<li>{E(it)}</li>"
    return out + "</ul>"


def h(level, text):
    return f"<h{level}>{E(text)}</h{level}>"


def p(text, italic=False):
    t = E(text)
    return f"<p><i>{t}</i></p>" if italic else f"<p>{t}</p>"


def routes_str(routes, starts):
    return "; ".join(f"FF{i+1} from {s}: " + " → ".join(r) for i, (s, r) in enumerate(zip(starts, routes)))


def room_numbers(res):
    rt = res["scenario"].room_table
    rows = []
    for r in rt.itertuples():
        rows.append([r.room, r.use, num(float(r.headcount), 0), num(float(r.area_m2), 0), num(float(r.room_time_s), 1),
                     num(float(r.p_still_inside), 3), num(float(r.expected_inside), 3), num(float(r.vulnerability), 0),
                     num(float(r.minutes_unsurvivable), 0), num(float(r.urgency), 4), num(float(r.carry_out_s), 1)])
    return table(rows, ["Room", "Use", "Headcount N", "Area (m²)", "Room time c (s)", "Chance still inside p",
                        "Expected inside n", "Vulnerability κ", "Minutes until unsurvivable D", "Urgency ω (people/min)",
                        "Carry-out r (s)"], "Room-by-room numbers")


def routes_table(res, caption):
    rows = [[r.firefighter, r.start, r.order, r.room, num(float(r.arrive_s)), num(float(r.done_s)), num(float(r.carry_s)),
             num(float(r.leave_s))] for r in res["table"].itertuples()]
    return table(rows, ["Firefighter", "Starts at", "Stop", "Room (out = exit)", "Arrives (s)", "Search done (s)",
                        "Carry-out (s)", "Leaves (s)"], caption)


def units_table(units, nocarry=None, caption="Number of firefighters (each row: best plan found)"):
    rows = []
    for i, r in enumerate(units.itertuples()):
        if i == 0:
            gh, gt = "—", "—"
        else:
            prev = units.iloc[i - 1]
            gh = f"{100 * (prev.H - r.H) / prev.H:.1f}%"
            gt = f"{100 * (prev.T_s - r.T_s) / prev.T_s:.1f}%"
        row = [r.firefighters, r.starts, num(float(r.H), 3), num(float(r.T_s)), gh, gt,
               "try every plan (exact)" if r.method.startswith("try") else "fast method"]
        if nocarry is not None:
            row += [num(float(nocarry.iloc[i].H), 3), num(float(nocarry.iloc[i].T_s))]
        rows.append(row)
    hdr = ["Firefighters", "Starting exits", "H", "T (s)", "H better than one fewer by", "T better than one fewer by",
           "Method"]
    if nocarry is not None:
        hdr += ["H, no carry-out", "T (s), no carry-out"]
    return table(rows, hdr, caption)


def scan_table(scan, caption):
    rows = []
    for r in scan.itertuples():
        rows.append([r.piece, r.kind, num(float(r.length_m)), "yes" if r.plan_uses_it else "no", num(float(r.H), 3),
                     num(float(r.T_s)), pct(float(r.H_change_pct)), pct(float(r.T_change_pct)),
                     r.rooms_cut_off if isinstance(r.rooms_cut_off, str) and r.rooms_cut_off else "none", r.verdict])
    return table(rows, ["Blocked piece", "Kind", "Length (m)", "Original plan uses it", "New H", "New T (s)",
                        "H change", "T change", "Rooms cut off", "Verdict"], caption)


def whatif_table(wi, caption, only_nonzero=False):
    rows = []
    sym = list(dict.fromkeys(wi.symbol))
    for s in sym:
        lo = wi[(wi.symbol == s) & (wi.setting == "low")].iloc[0]
        hi = wi[(wi.symbol == s) & (wi.setting == "high")].iloc[0]
        if only_nonzero and max(abs(lo.H_change_pct), abs(hi.H_change_pct), abs(lo.T_change_pct), abs(hi.T_change_pct)) < 0.05:
            continue
        rows.append((max(abs(lo.H_change_pct), abs(hi.H_change_pct)),
                     [s, lo.meaning, f"{lo.value:g} / {hi.value:g}", pct(lo.H_change_pct), pct(hi.H_change_pct),
                      pct(lo.T_change_pct), pct(hi.T_change_pct)]))
    rows.sort(key=lambda x: -x[0])
    return table([r for _, r in rows], ["Symbol", "Meaning", "Low / high value", "H change at low", "H change at high",
                                        "T change at low", "T change at high"], caption)


def layout_table(b):
    rooms = b["rooms"]
    if "width_m" in rooms:
        rows = [[r.room_id, r.name, r.floor, f"{r.width_m:g} × {r.depth_m:g}", num(float(r.area_m2), 0), r.use,
                 num(float(r.headcount), 0), r.door_node] for r in rooms.itertuples()]
        return table(rows, ["Room", "Name", "Floor", "Size (m)", "Area (m²)", "Use", "Headcount", "Door node"], "Rooms")
    rows = [[r.room_id, r.name, r.floor, num(float(r.area_m2), 0), r.use_original, r.use, num(float(r.headcount), 0), r.door_node]
            for r in rooms.itertuples()]
    return table(rows, ["Room", "Name", "Floor", "Area (m²)", "Use in Alyssa's sheet", "Use in the model",
                        "Headcount (placeholder)", "Door node"], "Rooms (from Alyssa's sheet; headcounts are placeholders)")


def edges_table(b):
    rows = [[r.from_node, r.to_node, num(float(r.length_m)), r.kind, "yes" if r.blocked else "no"]
            for r in b["edges"].itertuples()]
    return table(rows, ["From", "To", "Length (m)", "Kind", "Blocked"], "Network: hallway pieces, door stubs and stairs")


# ---------- runs ----------
f1 = bm.figure1()
f1_best = bm.plan_sweep(f1, P)
f1_nc = bm.plan_sweep(f1, P, carry=False)
f1_fast = bm.plan_sweep(f1, P, goal="time")
f1_units, _ = bm.compare_units(f1, P, max_units=6)
f1_units_nc, _ = bm.compare_units(f1, P, max_units=6, carry=False)
f1_strat = bm.compare_strategies(f1, P)
f1_strat_nc = bm.compare_strategies(f1, P, carry=False)
f1_curve = bm.smoke_curve(f1, P)
f1_wi = bm.what_if(f1, P)
blk = bm.compare_blockage(f1, P, [("J2", "J3")])
blk_w = bm.compare_blockage(f1, P, [("EW", "J1")])
blk1 = bm.compare_blockage(f1, P, [("J2", "J3")], firefighters=1, outside=True)
blk1_no = bm.plan_sweep(f1, P, firefighters=1, blocked=[("J2", "J3")])
f1_scan, _ = bm.blockage_scan(f1, P)

STANDINS = [
    dict(key="b2", name="Building 2: two-floor daycare and school, kitchen fire", file="data/building2.xlsx", hazard="R3",
         hazard_name="kitchen (R3), fire with smoke", vis=5.0, t0=120, max_units=12),
    dict(key="b3", name="Building 3: four-floor warehouse, labs and offices, gas leak", file="data/building3.xlsx", hazard="R3",
         hazard_name="Lab A (R3), gas leak", vis=bm.CLEAR_AIR, t0=300, max_units=8),
]
for s in STANDINS:
    b = bm.load_building(s["file"])
    o = dict(hazard_room=s["hazard"], restarts=8, seconds_since_alarm=s["t0"])
    ov = dict(o, visibility_m=s["vis"])
    s["b"] = b
    s["units"], plans = bm.compare_units(b, P, max_units=s["max_units"], **ov)
    s["n"], s["why"] = bm.recommend_units(s["units"])
    n = s["n"]
    s["best"] = plans[n]
    s["fast"] = bm.plan_sweep(b, P, firefighters=n, goal="time", **ov)
    s["tog"] = bm.plan_sweep(b, P, firefighters=n, together=True, **ov)
    s["nc"] = bm.plan_sweep(b, P, firefighters=n, carry=False, **ov)
    s["fewer"] = plans[n - 1]
    s["h2"] = plans[2]
    s["f2"] = bm.plan_sweep(b, P, firefighters=2, goal="time", **ov)
    s["smoke"] = [(lab, vis, bm.plan_sweep(b, P, vis, firefighters=n, **o)) for lab, vis in bm.SMOKE_LEVELS]
    s["plans"] = plans
    s["scan"], _ = bm.blockage_scan(b, P, firefighters=n, **ov)
    s["wi"] = bm.what_if(b, P, firefighters=n, **ov)
    s["people"] = int(b["rooms"].headcount.sum())
    tag = "building" + s["key"][1]
    od = "output_basic/buildings"; os.makedirs(od, exist_ok=True)
    s["units"].to_csv(f"{od}/{tag}_units.csv", index=False)
    s["best"]["table"].to_csv(f"{od}/{tag}_routes.csv", index=False)
    s["best"]["scenario"].room_table.to_csv(f"{od}/{tag}_rooms.csv", index=False)
    s["scan"].to_csv(f"{od}/{tag}_blockage_scan.csv", index=False)
    s["wi"].to_csv(f"{od}/{tag}_what_if.csv", index=False)
    bm.plot_route_map(s["best"], f"{s['name']}: least-harm routes, {n} firefighters").savefig(f"{od}/{tag}_route_map.png", dpi=200)
    bm.plot_timeline(s["best"], f"{s['name']}: who is where, and when").savefig(f"{od}/{tag}_timeline.png", dpi=200)
    bm.plot_units(s["units"], f"{s['name']}: effect of adding firefighters").savefig(f"{od}/{tag}_units.png", dpi=200)


def plans_compare(s):
    rows = []
    for lab, r in (("Least harm, 2 firefighters", s["h2"]), ("Fastest, 2 firefighters", s["f2"]),
                   (f"Least harm, {s['n']} firefighters (recommended)", s["best"]),
                   (f"Fastest, {s['n']} firefighters", s["fast"]),
                   (f"All {s['n']} as one team (least harm)", s["tog"])):
        rows.append([lab, num(r["H"], 3), num(r["T"]), routes_str(r["routes"], r["starts"])])
    return table(rows, ["Plan", "H", "T (s)", "Routes"], "Least harm vs fastest vs staying together")


# ---------- outline ----------
H = []
add = H.append
add("<html><head><meta charset='utf-8'></head><body>")
add(h(1, "Full report outline with all data (Dec 11)"))
add(p("Each bullet is something the written text must say; each table is the data to put in the report "
      "(reformat as needed). All numbers: basic_model.py, placeholder parameters, carry-out on, clear air, "
      "sweep starting 180 s after the alarm, unless a table says otherwise. Buildings 2 and 3 are Alyssa's layouts; their "
      "headcounts and three room-type mappings are placeholders she should confirm, then rerun. Files: output_basic/ and "
      "output_basic/buildings/ in the repo.", italic=True))

add(h(2, "Rules for the whole report"))
add(ul([
    "HiMCM limit: 25 pages total including the one-page Summary Sheet, table of contents and references; the AI report does not count. Our budget: main report 20 pages or less.",
    "One model only: one systematic search of every room, then the door is marked. Delete every mention of \"two sweeps\", \"quick look\", \"thorough check\", \"second pass\", \"wardens\", \"pairing rule\" and \"random-search detection formula\".",
    "Every parameter is a placeholder. Say so in section 4 and section 11. Never call a placeholder \"sourced\".",
    "Use the notation table (section 4) everywhere. Units: meters, seconds, people; D in minutes.",
    "Every figure and table gets a number and caption and is referred to in the text.",
    "Figures listed below are PNG files in output_basic/ and output_basic/buildings/ (Han can send them).",
]))

# Front matter
add(h(2, "Front matter"))
add(h(3, "Cover page (Person 5)"))
add(ul(["Title, team names, MAT690 (Dr. Schofer), Dec 14, 2026, HiMCM 2025 Problem A."]))
add(h(3, "Summary Sheet, 1 page (Person 5, write Sunday)"))
b2, b3 = STANDINS
add(ul([
    "Problem: after an alarm, firefighters must check every room; decide who goes where, in what order, from which entrance.",
    "Our definition of best: least harm first (reach the people in most danger soonest), then least time.",
    "Approach: building as a network + Dijkstra; room time = door + area ÷ (strip width × search speed) + marking; expected people still inside from a bell-curve leaving delay; urgency = vulnerability × expected people ÷ minutes until unsurvivable; harm = urgency × time each room is reached; best plan by trying every plan (small) or greedy + local search + 8 restarts (large).",
    f"Figure 1: 2 firefighters, one at each exit, T = {f1_best['T']:.1f} s with carry-out ({f1_nc['T']:.1f} s without), H = {f1_best['H']:.3f}.",
    f"Building 2: {b2['n']} firefighters, T = {b2['best']['T']:.1f} s. Building 3: {b3['n']} firefighters, T = {b3['best']['T']:.1f} s.",
    f"Least harm vs fastest (2 firefighters): harm −{100*(1-b2['h2']['H']/b2['f2']['H']):.0f}% for +{100*(b2['h2']['T']/b2['f2']['T']-1):.1f}% time (building 2), −{100*(1-b3['h2']['H']/b3['f2']['H']):.0f}% for +{100*(b3['h2']['T']/b3['f2']['T']-1):.1f}% (building 3).",
    f"Blocked hallway: Figure 1 middle hallway blocked: T +{blk['T_change_pct']:.0f}%, H +{blk['H_change_pct']:.0f}% (meaningful); building 2's single stairwell blocked cuts off the whole upper floor.",
    "Most sensitive inputs: pre-evacuation delay, minutes until unsurvivable, search speed, strip width.",
    "One-line recommendation (same as section 13).",
]))
add(h(3, "Table of contents (Person 5)"))
add(ul(["Insert → Table of contents after headings are final; update Monday."]))
add(h(3, "AI Use Statement, under 1 page (Person 5; not counted in 25 pages)"))
add(ul([
    "Tools: Claude (chat) for problem choice, research planning, outline; Claude Code for basic_model.py, the visualizer app, the guide PDF, running Alyssa's buildings and this outline; plus any tools teammates used (each person reports theirs by Saturday).",
    "What AI did: proposed the network model and harm score, wrote and tested the code, suggested sources, drafted outlines.",
    "How we checked: every use logged in AI_LOG.md; Figure 1 redone by hand and matched (146.7 s, H = 0.518); 23 tests with hand-checked answers all pass; fast method matched trying every plan in 120 of 120 random small cases and 80 of 80 blocked cases; modeling choices listed for the group to accept or reject.",
    "Changed or rejected: narrowed from the two-sweep model to one sweep; AI corrected its own plan count for 11 rooms and one wrong hand ordering.",
    "Delete the line \"Here is the reformatted version… copy and paste it directly into Google Docs.\"",
]))

# 1
add(h(2, "1. Introduction and problem restatement (Person 5, 0.5 page)"))
add(ul([
    "The task: after an alarm, check every room, reach the people in most danger first, miss nobody.",
    "Optimal = least harm first, least time second; one sentence on why people come before speed.",
    "Approach in one paragraph: building → network; each room gets a search time and an urgency; the planner chooses starting exits and room order.",
    "Remove the two-sweep paragraph and the \"[EDIT FOR MORE IF ADDED]\" and \"[CITATION]\" tags.",
    "Roadmap: one sentence per section 2 to 13.",
]))

# 2
add(h(2, "2. Understanding the problem (Aarti, 1.5 pages, Requirement 1)"))
add(ul([
    "All-clear criterion: a room is clear when searched once, systematically, strip by strip, and its door is marked. The building is clear when every reachable room is clear and every firefighter is out (that moment is T).",
    "Why room type matters (use the table): children count double, infants can never leave alone, daycare rooms use a 1 m strip (vs 2 m) so they take longer and need carrying.",
    "Responders: firefighters in gear (gear slows walking to 75%). They may split up during an alarm sweep (OSHA two-in two-out applies to interior fire attack). k firefighters in one room search k times as fast.",
    "Redundancy: one search per room plus door marking; no second check. Why: time, and marking prevents repeat searches. A second check is a refinement (section 11).",
    "Open questions the problem leaves and our choices: Figure 1 has no measurements (we use 6 m × 5 m offices, 18 m × 2 m hallway, 2 people per office); the sweep starts 180 s after the alarm.",
]))
rows = []
for use, (wk, ak, kk, qk) in bm.USE.items():
    rows.append([use, f"{P[wk]:g} ({wk})", f"{P[ak]:g} ({ak})", f"{P[kk]:g} ({kk})", f"{P[qk]:g} ({qk})"])
add(table(rows, ["Room use", "Strip width w (m)", "Share who cannot leave alone a", "Vulnerability κ",
                 "People carried per trip q"], "Table: room types (placeholders)"))
add(table([
    ["Alarm only", "30 m (clear air)", "none", "15 min for every room", "Figure 1"],
    ["Fire with smoke", "5 m (building 2); 0.5 m dense smoke as a what-if", "fire room", "3 min fire room, 6 min within 10 m, 15 min rest", "Building 2 (kitchen fire)"],
    ["Gas leak", "30 m (no smoke)", "leak room", "3 min leak room, 6 min within 10 m, 15 min rest", "Building 3 (Lab A)"],
    ["Any of the above + blocked hallway", "as above", "as above", "as above", "Section 12"],
], ["Emergency type", "Visibility V", "Hazard room", "Minutes until unsurvivable D", "Where we use it"],
    "Table: emergency types and what changes in the model"))

# 3
add(h(2, "3. Assumptions and justifications (Aarti, 1.25 pages)"))
add(p("Numbered table, grouped; each row: assumption, one-sentence justification, citation or \"modeling choice\". Must match the 13 choices to confirm in docs/basic_model.md."))
add(table([
    ["Building", "1", "Hallways and stairs are checked by eye while walking; they add travel time only.", "Firefighters see the whole corridor as they pass."],
    ["Building", "2", "Rooms are entered only through their door; firefighters start and finish at exits.", "Matches the floor plan; T includes walking out."],
    ["Building", "3", "Figure 1 sizes: 6 m × 5 m offices, 18 m × 2 m hallway, 2 people per office.", "The problem gives no dimensions; typical small offices."],
    ["Responders", "4", "Walking speed u = v × g; stairs v_stair × g; no elevators.", "Gear slows walking; elevators are not used in a fire."],
    ["Responders", "5", "Room time c = t_door + A ÷ (k × w × v_s) + t_mark.", "Systematic strip search: area covered at width w and speed v_s."],
    ["Responders", "6", "Firefighters may split up; a team of k searches k times as fast.", "Alarm sweep, not interior attack (OSHA two-in two-out)."],
    ["Occupants", "7", "Leaving delay is a bell curve (mean 165 s, spread 71 s); sweep starts 180 s after alarm; people act independently.", "NIST TN 1624 (to confirm)."],
    ["Occupants", "8", "Only people who cannot leave alone are carried (1 adult, 2 preschoolers, 3 infants per trip); harm clock stops when the room's search ends.", "Able people walk out once found."],
    ["Occupants", "9", "A room takes the same time whether or not someone is found.", "Simplification (weakness)."],
    ["Hazard", "10", "Smoke: one visibility for the building, fixed; below 10 m walking × 0.5; strip = 2 × visibility, between 1 m and the room's width.", "Searchers can only sweep what they can see."],
    ["Hazard", "11", "Danger by walking distance from the hazard: 3 / 6 / 15 min, near = within 10 m.", "Fire and gas affect nearby rooms first."],
    ["Hazard", "12", "A blocked hallway is known before the sweep and stays blocked.", "Reported by dispatch or the first crew."],
    ["Goal", "13", "Minimize harm H first, then time T.", "People before speed."],
], ["Group", "#", "Assumption", "Justification (add citation)"], "Table: assumptions (fill in citations)"))
add(ul(["Fill \"[BELL CURVE OCCUPANCY THING]\" with assumption 7; replace \"random-search detection formula\" with assumption 5."]))

# 4
add(h(2, "4. Variables and parameters (Aarti, 0.75 page, Requirement 2)"))
add(ul(["State that every value is a placeholder until sourced; low/high are the values used in section 10.",
        "Where a source disagrees, add a note instead of changing the number (NIST walking 0.48 m/s ≈ our in-gear, in-smoke 0.45 m/s; CFBT 2.33 min per room needs the room size before it can replace v_s)."]))
rows = [[r.symbol, r.meaning, f"{r.baseline:g}", "—" if pd.isna(r.low) else f"{r.low:g}",
         "—" if pd.isna(r.high) else f"{r.high:g}", r.unit, "placeholder"] for r in bm.PARAMS.itertuples()]
rows.append(["t0", "seconds from the alarm to the start of the sweep", "180", "—", "—", "s", "placeholder"])
add(table(rows, ["Symbol", "Meaning", "Baseline", "Low", "High", "Unit", "Status"], "Table: parameters"))
add(table([
    ["N", "headcount of a room", "people"], ["a", "share who cannot leave on their own", "—"],
    ["F", "share of able people already out when the sweep starts", "—"], ["p", "chance a person is still inside = a + (1 − a)(1 − F)", "—"],
    ["n", "expected people still inside = N × p", "people"], ["κ", "vulnerability (1 adult, 2 child)", "—"],
    ["D", "minutes until the room is unsurvivable", "min"], ["ω", "urgency = κ × n ÷ D", "people/min"],
    ["A", "room floor area", "m²"], ["w", "search strip width", "m"], ["v_s", "search speed", "m/s"],
    ["c", "room time = t_door + A ÷ (k × w × v_s) + t_mark", "s"], ["k", "firefighters searching one room together", "—"],
    ["r", "expected carry-out time", "s"], ["C", "time a room's search ends", "s"],
    ["u", "walking speed = v × g (× k_smoke in smoke)", "m/s"], ["V", "visibility", "m"],
    ["H", "harm = Σ ω × C ÷ 60", "urgency × min"], ["T", "time the last firefighter is out", "s"],
], ["Symbol", "Meaning", "Unit"], "Table: notation"))

# 5
add(h(2, "5. The model (Han, 2.25 pages, Requirement 2)"))
add(ul([
    "Call it \"The model\": one step turns the building into numbers, one step finds the best plan.",
    "5.1 Overview: inputs (layout tabs nodes/edges/rooms, situation, parameters) → numbers for every room → best plan → outputs (routes, H, T, timeline, route map). Include a flow diagram.",
    ("5.2 From building to numbers:", [
        "Network: points = exits, doors, junctions, stairs; lines = hallway pieces with lengths. Walking time = length ÷ speed; Dijkstra gives the shortest time between every pair.",
        "Speeds: u = v × g = 1.2 × 0.75 = 0.9 m/s in clear air; × 0.5 (0.45 m/s) below 10 m visibility; stairs v_stair × g = 0.375 m/s.",
        "Room time with unit check: m² ÷ (m × m/s) = s.",
        "Expected people inside, urgency and carry-out: use the worked example table.",
    ]),
    ("5.3 Goals:", [
        "H = Σ ω × C ÷ 60 (C in s). Lower H = urgent rooms reached sooner.",
        "T = second the last firefighter walks out.",
        "Minimize H; among equal H, minimize T. Also report the fastest plan to show the trade-off.",
        "Why straight-line urgency: urgency is not measured data, so the simplest form avoids false precision (keep the main-doc paragraph).",
    ]),
    ("5.4 Finding the best plan:", [
        "A plan = each firefighter's starting exit + ordered list of rooms.",
        f"Up to {bm.EXHAUSTIVE_LIMIT:,} plans: try every plan (guaranteed best). Figure 1 with 2 firefighters: 15,120 plans.",
        "More: greedy start (most urgency per second of effort), then local search (move a room, swap two, reverse part of a route, change the start) and 8 random restarts.",
        "Smith's rule: one firefighter, no walking: order rooms by ω ÷ (c + r), largest first. Proof by exchange: swapping two neighbours i, j changes H by (ω_j c_i − ω_i c_j)/60, so the larger ratio goes first. Test example: rooms (ω, c) = (1, 60), (3, 60), (2, 30) → order C, B, A, H = 8.",
        "Lower bounds: H ≥ Σ ω × (each room's earliest possible finish: walk straight from the best exit, then search) ÷ 60; T ≥ the slowest single room trip (walk in, search, carry out, walk out), and T ≥ total room work (searches + carry-outs) ÷ number of firefighters.",
        "Check: fast method matched trying every plan in 120 of 120 random small cases.",
    ]),
    "5.5 Number of firefighters: the 10% rule: smallest number where one more improves both H and T by under 10%. The planner also picks each firefighter's starting exit.",
]))
F = bm.share_left(P, bm.SECONDS_SINCE_ALARM)
add(table([
    ["Share already out F", "Φ((180 − 165) ÷ 71) = Φ(0.211)", f"{F:.4f}"],
    ["Chance still inside p", f"0.02 + 0.98 × (1 − {F:.4f})", f"{0.02 + 0.98 * (1 - F):.4f}"],
    ["Expected inside n", f"2 × {0.02 + 0.98 * (1 - F):.4f}", f"{2 * (0.02 + 0.98 * (1 - F)):.4f}"],
    ["Urgency ω", f"1 × {2 * (0.02 + 0.98 * (1 - F)):.4f} ÷ 15", f"{2 * (0.02 + 0.98 * (1 - F)) / 15:.4f} people/min"],
    ["Room time c", "5 + 30 ÷ (1 × 2 × 0.5) + 5", "40 s"],
    ["Carry-out r, end office", "0.04 × (6.5 ÷ 0.2 + 6.5 ÷ 0.9)", "1.589 s"],
    ["Carry-out r, middle office", "0.04 × (10 ÷ 0.2 + 10 ÷ 0.9)", "2.444 s"],
], ["Quantity", "Calculation", "Value"], "Table: worked example, one Figure 1 office (2 adults, alarm only, 180 s after alarm)"))

# 6
add(h(2, "6. Base case: Figure 1 (Han, 1.25 pages, Requirement 2)"))
add(ul([
    "Figure: Figure 1 as a network (figure1_route_map.png shows the plan on the floor plan). Situation: alarm only, clear air, 2 firefighters.",
    "Hand solution, fastest: some firefighter checks at least 3 rooms and walks at least 24 m (18 m of hallway + 2 m in and out of each of 3 door stubs), so T ≥ 24 ÷ u + 3c = 146.7 s (no carry-out). Split by side reaches it; 344 of 15,120 plans tie.",
    "Hand solution, least harm: every office has the same ω, so minimize the sum of finish times: split by end (FF1 west: R1 → R4 → R2; FF2 east: R3 → R6 → R5). Use the hand-solution table.",
    "Putting people first costs no time in Figure 1 (least-harm T = fastest T).",
    f"Code check: trying every plan gives the same plan and numbers. Lower bounds with carry-out: H ≥ {f1_best['bounds']['H']:.3f}, T ≥ {f1_best['bounds']['T']:.1f} s.",
    f"Answer with a range: {f1_best['T']:.1f} s at baseline; search speed alone moves it from 118.5 s (0.8 m/s) to 212.3 s (0.3 m/s) (section 10).",
    "Team size: the 10% rule keeps adding firefighters up to 6 in Figure 1 (each one still cuts H by more than 10%), so we answer with the problem's 2 firefighters.",
    "Figures: figure1_route_map.png, figure1_timeline.png, figure1_units.png, figure1_smoke.png.",
]))
add(edges_table(f1))
add(layout_table(f1))
add(room_numbers(f1_best))
u = 0.9
e, d, s_ = 6.5 / u, 2 / u, 5.5 / u
add(table([
    ["e: exit to nearest door", "6.5 m ÷ 0.9", f"{e:.2f} s"],
    ["d: across the hallway", "2 m ÷ 0.9", f"{d:.2f} s"],
    ["s: end door to middle door", "5.5 m ÷ 0.9", f"{s_:.2f} s"],
    ["Finish times, one firefighter", "e + c, e + 2c + d, e + 3c + d + s", f"{e+40:.1f}, {e+80+d:.1f}, {e+120+d+s_:.1f} s"],
    ["Sum of finish times (one side)", "3e + 6c + 2d + s", f"{3*e+240+2*d+s_:.1f} s"],
    ["H, no carry-out", "0.0571 × 2 × 272.2 ÷ 60", f"{f1_nc['H']:.3f}"],
    ["T, no carry-out", "24 ÷ 0.9 + 3 × 40", f"{f1_nc['T']:.1f} s"],
    ["H, with carry-out", "0.0571 × 2 × (3e + 6c + 2d + s + 3 r_end) ÷ 60", f"{f1_best['H']:.3f}"],
    ["T, with carry-out", "24 ÷ 0.9 + 3 × 40 + 2 r_end + r_mid", f"{f1_best['T']:.1f} s"],
], ["Step", "Calculation", "Value"], "Table: Figure 1 hand solution"))
add(routes_table(f1_best, "Table: Figure 1 least-harm plan, with carry-out"))
add(routes_table(f1_nc, "Table: Figure 1 least-harm plan, no carry-out (matches the hand solution)"))
add(table([["Least harm", num(f1_best["H"], 3), num(f1_best["T"]), routes_str(f1_best["routes"], f1_best["starts"])],
           ["Fastest", num(f1_fast["H"], 3), num(f1_fast["T"]), routes_str(f1_fast["routes"], f1_fast["starts"])]],
          ["Plan", "H", "T (s)", "Routes"], "Table: Figure 1 least harm vs fastest (2 firefighters)"))
add(units_table(f1_units, f1_units_nc, "Table: Figure 1, number of firefighters"))
rows = [[r.smoke, f"{r.visibility_m:g}", f"{r.walking_speed_m_s:g}", num(r.H_split, 3), num(r.T_split_s), num(r.H_together, 3),
         num(r.T_together_s), num(f1_strat_nc.iloc[i].T_split_s), num(f1_strat_nc.iloc[i].T_together_s)]
        for i, r in enumerate(f1_strat.itertuples())]
add(table(rows, ["Smoke", "Visibility (m)", "Walking speed (m/s)", "H split", "T split (s)", "H together",
                 "T together (s)", "T split, no carry-out", "T together, no carry-out"],
          "Table: Figure 1, split up vs stay together, by smoke level"))

# 7
add(h(2, "7. Applying the model: buildings 2 and 3 (Alyssa, 3.5 to 4 pages, Requirement 3)"))
add(ul([
    "Requirement: each building must change the number of floors, the floor plan and the occupants compared with Figure 1, with a different number of firefighters. Building 2 has 2 floors, building 3 has 4.",
    "Alyssa's Building 1 sheet is Figure 1 and reproduces our numbers exactly (H 0.527, T 152.3 s); say so in section 6.",
    "Placeholders to confirm (Alyssa): headcounts (her sheets had none); room types mapped staff room → office, lobby → office, chemical store → storage; building 2 smoke set to 5 m visibility (her sheet says fire with smoke, no number). Sweep start times are hers: 120 s (building 2), 300 s (building 3).",
    "Her responders tab lists two pairs (one at each exit). The model instead finds the best number of single firefighters and their exits; state that difference.",
    "For each building, the text covers: what it demonstrates, floor plan with network, occupants, situation, room order per firefighter, H and T against number of firefighters, chosen number and starting exits, minimum time, least harm vs fastest.",
    "Figures per building (output_basic/buildings/): building2_route_map.png, building2_timeline.png, building2_units.png, and the same for building3. Alyssa draws the floor plans; the route maps show the network without room outlines.",
]))
LAYOUT_TEXT = {
    "b2": ["What it shows: young children (infants must be carried), a big upstairs school population, smoke, and a single stairwell.",
           "Layout: floor 1 hallway from the west exit (x = 0) to the east exit (x = 32); rooms off junctions at x = 6, 16, 26 on both sides. One stairwell at the west end (x = 2, 8 m of stairs). Floor 2 hallway runs from the stair to a dead end at x = 26.",
           "Floor 1: infant rooms A and B (50 m², 8 infants each), preschool rooms A and B (60 m², 16 each), kitchen (fire, 30 m², 1), office (20 m², 1). Floor 2: classrooms A to D (60 m², 20 each), staff room (30 m², 3), storage (20 m², 0).",
           "Situation: kitchen fire (R3) with smoke at 5 m visibility; sweep starts 120 s after the alarm."],
    "b3": ["What it shows: four floors, an L-shaped corridor with a dead-end wing, two stairwells, and a gas leak in a lab.",
           "Layout: every floor has a hallway from the west stair (x = 2) east to x = 24, then turning north to y = 15 (L shape); east stair at (24, 8). Exits: west (0, 0) and east (25, 8). 8 m of stairs between floors.",
           "Floor 1: warehouse (400 m², 4) and lobby (40 m², 2). Floor 2: labs A, B, C (80 m², 4 each; gas leak in Lab A) and chemical store (24 m², 0). Floors 3 and 4: eight 20 m² offices each (1 person each).",
           "Situation: gas leak in Lab A (R3), no smoke; sweep starts 300 s after the alarm."],
}
summary_rows = []
for s in STANDINS:
    n = s["n"]
    add(h(3, s["name"]))
    bullets = LAYOUT_TEXT[s["key"]] + [
        f"Totals: {len(s['b']['rooms'])} rooms, {s['people']} people, {s['b']['rooms'].floor.nunique()} floor(s).",
        f"Recommended number: {n} firefighters. {s['why']}",
        f"Best plan with {n}: {routes_str(s['best']['routes'], s['best']['starts'])}. H = {s['best']['H']:.3f}, T = {s['best']['T']:.1f} s ({s['best']['method']}). Lower bounds: H ≥ {s['best']['bounds']['H']:.3f}, T ≥ {s['best']['bounds']['T']:.1f} s.",
        f"Least harm vs fastest with 2 firefighters: harm −{100*(1-s['h2']['H']/s['f2']['H']):.0f}% for +{100*(s['h2']['T']/s['f2']['T']-1):.1f}% time.",
        f"Staying together ({n} as one team): H = {s['tog']['H']:.3f}, T = {s['tog']['T']:.1f} s, vs split up H = {s['best']['H']:.3f}, T = {s['best']['T']:.1f} s. " + ("Splitting up wins on both." if s['tog']['H'] >= s['best']['H'] else "One big team gives lower harm (it finishes the most urgent room fastest) but takes much longer."),
    ]
    if s["best"]["method"] == "fast method":
        bullets.append("Honest note: found by the fast method; compare H and T with the lower bounds to say how close to best it must be.")
    add(ul(bullets))
    add(layout_table(s["b"]))
    add(room_numbers(s["best"]))
    add(units_table(s["units"], caption=f"Number of firefighters ({s['name']})"))
    add(plans_compare(s))
    add(routes_table(s["best"], f"Route table, least-harm plan, {n} firefighters"))
    summary_rows.append([s["name"].split(":")[0], s["b"]["rooms"].floor.nunique(), len(s["b"]["rooms"]), s["people"],
                         s["hazard_name"], n, ", ".join(s["best"]["starts"]), num(s["best"]["H"], 3), num(s["best"]["T"])])
add(h(3, "All buildings together"))
add(table([["Figure 1", 1, 6, 12, "none (alarm only)", 2, ", ".join(f1_best["starts"]), num(f1_best["H"], 3), num(f1_best["T"])]]
          + summary_rows, ["Building", "Floors", "Rooms", "People", "Hazard", "Firefighters", "Starting exits", "H", "T (s)"],
          "Table: summary of all buildings"))
add(ul([
    "What they show together: compare the summary table rows: number of firefighters needed, how much least-harm plans cost in time, and which rooms go first (children, the hazard area).",
]))

# 8
add(h(2, "8. Extensions (Han, 2.5 pages, Requirement 4a)"))
add(ul([
    "For each: what changes in the model, one result with numbers (tables below), what it means.",
    "Prioritizing high-risk areas (labs, childcare): urgency uses κ and D. Result: least-harm vs fastest rows below.",
    "Carrying out people who cannot leave: formula r = (a × N) ÷ (k × q) × (d_exit ÷ v_carry + d_exit ÷ u). Result: carry-out table. Meaning: carry-out is why daycares need many more firefighters.",
    "Decreased visibility (smoke): walking × 0.5 below 10 m, strip = 2 × visibility. Result: smoke tables (Figure 1 in section 6, buildings below). Figure: figure1_smoke.png.",
    "Fewer than optimal responders: the row above the recommended number. Result: fewer-responders table.",
    "Non-standard layout: blocked hallways (section 12), building 3's L-shaped corridor and dead-end wing.",
    "Not built (one sentence each, then section 11): fire spreading with re-planning, communication failure, occupants moving during the sweep, odorless gas awareness.",
    "Delete the \"Possible Extensions (Pick 2 or 3 to Build)\" list.",
]))
rows = []
for lab, h_, f_ in [("Building 2", b2["h2"], b2["f2"]), ("Building 3", b3["h2"], b3["f2"])]:
    rows.append([lab, num(h_["H"], 3), num(h_["T"]), num(f_["H"], 3), num(f_["T"]), f"−{100*(1-h_['H']/f_['H']):.1f}%", f"+{100*(h_['T']/f_['T']-1):.1f}%"])
add(table(rows, ["Building (2 firefighters)", "Least-harm H", "Least-harm T (s)", "Fastest H", "Fastest T (s)", "Harm saved", "Extra time"],
          "Table: prioritizing urgent rooms"))
rows = [["Figure 1 (2)", num(f1_nc["H"], 3), num(f1_nc["T"]), num(f1_best["H"], 3), num(f1_best["T"]), pct(100 * (f1_best["T"] / f1_nc["T"] - 1))]]
for s in STANDINS:
    rows.append([f"{s['name'].split(':')[0]} ({s['n']})", num(s["nc"]["H"], 3), num(s["nc"]["T"]), num(s["best"]["H"], 3), num(s["best"]["T"]),
                 pct(100 * (s["best"]["T"] / s["nc"]["T"] - 1))])
add(table(rows, ["Building (firefighters)", "H, no carry-out", "T, no carry-out (s)", "H, with carry-out", "T, with carry-out (s)", "T change"],
          "Table: effect of carry-out"))
rows = []
for s in STANDINS:
    for lab, vis, r in s["smoke"]:
        rows.append([f"{s['name'].split(':')[0]} ({s['n']})", lab, f"{vis:g}", num(r["H"], 3), num(r["T"])])
add(table(rows, ["Building (firefighters)", "Smoke", "Visibility (m)", "H", "T (s)"], "Table: smoke in buildings 2 and 3"))
rows = [["Figure 1", "2 → 1", num(f1_units.iloc[0].H, 3), num(f1_units.iloc[0].T_s), pct(100 * (f1_units.iloc[0].H / f1_units.iloc[1].H - 1)), pct(100 * (f1_units.iloc[0].T_s / f1_units.iloc[1].T_s - 1))]]
for s in STANDINS:
    rows.append([s["name"].split(":")[0], f"{s['n']} → {s['n']-1}", num(s["fewer"]["H"], 3), num(s["fewer"]["T"]),
                 pct(100 * (s["fewer"]["H"] / s["best"]["H"] - 1)), pct(100 * (s["fewer"]["T"] / s["best"]["T"] - 1))])
add(table(rows, ["Building", "Firefighters", "H with one fewer", "T with one fewer (s)", "H change", "T change"],
          "Table: one firefighter fewer than recommended"))

# 9
add(h(2, "9. Technology (Person 5, 0.75 page, Requirement 4b)"))
add(ul([
    "Each technology → the model input it changes → effect, from the sensitivity tables (section 10).",
    "Occupancy sensors: the basic model has no sensor input; describe qualitatively (known empty rooms get urgency 0 and go last) or as future work.",
    "Recommendation per building: daycare → thermal cameras + occupancy sensors in children's rooms; office/lab → addressable panel + gas detectors in labs; Figure 1 office → door marking and radios.",
]))
def wi_val(wi, sym, setting, col):
    r = wi[(wi.symbol == sym) & (wi.setting == setting)]
    return pct(float(r.iloc[0][col])) if len(r) else "—"
rows = [
    ["Thermal imaging camera", "faster search v_s 0.5 → 0.8 m/s", wi_val(f1_wi, "v_s", "high", "H_change_pct") + " H, " + wi_val(f1_wi, "v_s", "high", "T_change_pct") + " T",
     wi_val(b2["wi"], "v_s", "high", "H_change_pct") + " H, " + wi_val(b2["wi"], "v_s", "high", "T_change_pct") + " T",
     wi_val(b3["wi"], "v_s", "high", "H_change_pct") + " H, " + wi_val(b3["wi"], "v_s", "high", "T_change_pct") + " T"],
    ["Thermal camera (wider view)", "strip width w_office 2 → 3 m", wi_val(f1_wi, "w_office", "high", "H_change_pct") + " H, " + wi_val(f1_wi, "w_office", "high", "T_change_pct") + " T",
     wi_val(b2["wi"], "w_daycare", "high", "H_change_pct") + " H, " + wi_val(b2["wi"], "w_daycare", "high", "T_change_pct") + " T (w_daycare 1 → 1.5 m)",
     wi_val(b3["wi"], "w_lab", "high", "H_change_pct") + " H, " + wi_val(b3["wi"], "w_lab", "high", "T_change_pct") + " T (w_lab 2 → 3 m)"],
    ["Addressable alarm panel / gas detector", "hazard room known, so D = 3 / 6 / 15 by room", "no hazard in Figure 1", "kitchen fire set as hazard", "lab set as hazard; planner sends FF1 to CHEM first"],
    ["Pre-planned routes on a tablet", "firefighters follow the computed plan", "—", "—", "—"],
    ["Radios / location tracking", "less communication failure (not modeled)", "—", "—", "—"],
    ["Digital door marking", "verifiable all-clear; supports one search instead of a second check", "—", "—", "—"],
    ["Faster alarm response (training, voice alarm)", "shorter leaving delay delay_mean 165 → 89 s", wi_val(f1_wi, "delay_mean", "low", "H_change_pct") + " H",
     wi_val(b2["wi"], "delay_mean", "low", "H_change_pct") + " H", wi_val(b3["wi"], "delay_mean", "low", "H_change_pct") + " H"],
]
add(table(rows, ["Technology", "Model input it changes", "Figure 1 effect", "Building 2 effect", "Building 3 effect"],
          "Table: technology and its effect (sensitivity runs, placeholders)"))

# 10
add(h(2, "10. Sensitivity analysis (Han, 1 to 1.5 pages)"))
add(ul([
    "Method: each parameter at its low, then high value, one at a time, everything else at baseline; record % change in H and T. Tornado charts: figure1_what_if_H.png, figure1_what_if_T.png.",
    "Figure 1 ranking (table): pre-evacuation delay and D_far move H a lot but not T (they change urgency, not walking or searching); search speed and strip width move both.",
    "Zero in Figure 1 and why: no stairs (v_stair), clear air (k_smoke), all adult offices (daycare/lab/warehouse widths, child values), no hazard (D_origin, D_near). Those matter in buildings 2 and 3 (tables). Fix the main-doc list that calls child vulnerability most influential for Figure 1.",
    "What it means: the plan's order barely changes, but times scale with search speed and strip width, so those need the best sources; H depends heavily on the delay curve and D, so compare plans by H only under one set of parameters.",
    "Smoke curve: T against visibility (table below, figure1_smoke.png).",
    "Remove \"the spread from the stress test\" (no stress test in the basic model).",
]))
add(whatif_table(f1_wi, "Table: Figure 1 sensitivity (2 firefighters), sorted by effect on H"))
add(whatif_table(b2["wi"], f"Table: Building 2 sensitivity ({b2['n']} firefighters), nonzero rows", only_nonzero=True))
add(whatif_table(b3["wi"], f"Table: Building 3 sensitivity ({b3['n']} firefighters), nonzero rows", only_nonzero=True))
cv = f1_curve.drop_duplicates(subset=["T_split_s", "T_together_s"], keep="first")
add(table([[f"{r.visibility_m:g}", num(r.H_split, 3), num(r.T_split_s), num(r.H_together, 3), num(r.T_together_s)] for r in f1_curve.itertuples()],
          ["Visibility (m)", "H split", "T split (s)", "H together", "T together (s)"], "Table: Figure 1 smoke curve"))

# 11
add(h(2, "11. Strengths, weaknesses, refinement (Aarti, 0.75 page)"))
add(ul([
    ("Strengths, each with evidence:", [
        "Works on any building from a spreadsheet (format A: nodes, edges, rooms).",
        "Guaranteed best plan for small buildings (Figure 1: 15,120 plans checked).",
        "Fast method matched the exact answer in 120 of 120 random tests and 80 of 80 blocked tests.",
        "Figure 1 can be checked by hand and matches the code.",
        "Handles floors, smoke, room types, carry-out, team size and blocked hallways; interactive app.",
    ]),
    ("Weaknesses, each with its direction:", [
        "Every parameter is a placeholder.",
        "Search time is the same whether a room is full or empty (overstates time in empty rooms).",
        "Carry-out uses expected trips and always returns to the same door (slightly too slow); time carried through smoke is not counted as harm.",
        "Smoke and danger do not change during the sweep; fire does not spread (optimistic).",
        "Expected values: half a person counts as half.",
        "Harm keeps growing after a room is unsurvivable.",
        "Only all-split or all-together, no mixed teams (for example a pair for an infant room and singles elsewhere).",
        f"Fast method has no guarantee for big buildings; bounds are loose (building 3: H {b3['best']['H']:.2f} vs bound {b3['best']['bounds']['H']:.2f}).",
        "Blockage known in advance and all-or-nothing; outside path is a rough rectangle 1 m out.",
        "No redundancy beyond door marking.",
    ]),
    "Delete \"Nobody is found or carried out\" and \"Add rescue time\" (both are built).",
    "Refinement: real data for search speed and strip width; spreading hazard with re-planning; second check by a different firefighter; sensor input; mixed teams; re-planning when a blockage is found mid-sweep.",
]))

# 12
add(h(2, "12. The twist: blocked hallway (Han, 1.5 pages; Day 6 modification)"))
add(ul([
    "What changes: the blocked piece is removed from the network; walking times, carry-out trips and the plan are recomputed; rooms that can no longer be reached are \"cut off\" (reported, not searched).",
    "Why 10%: the same line as the team-size rule; smaller changes are within parameter uncertainty.",
    "Proof of \"no effect\": removing a piece only removes options; if the old best plan never used it, it is still available and still best.",
    "Figure 1, J2–J3 (middle hallway) blocked: only R5 changes firefighter (FF2 → FF1) and finishes 44.7 s later; the old plan cannot be kept at all. Figures: figure1_route_map.png vs figure1_blocked_route_map.png side by side.",
    f"Figure 1, EW–J1 (west entry) blocked: H {pct(blk_w['H_change_pct'])}, T {pct(blk_w['T_change_pct'])} → {blk_w['verdict']}.",
    f"One firefighter, J2–J3 blocked: no workable plan without the outside path (feasible = {blk1_no['feasible']}). Outside path: 36 m (40 s). With it: H {pct(blk1['H_change_pct'])}, T {pct(blk1['T_change_pct'])} → {blk1['verdict']}.",
    "Scans: every hallway piece blocked one at a time (tables). Severe rows show lower H only because cut-off rooms are dropped; the people there are unreachable, which is worse.",
    "Meaning: single stairwells and single entrances are the weak points; recommend a second stairwell or a pre-planned outside route for children's floors.",
    "Honest note: a few rows show small negative changes, meaning the fast method found a slightly better plan on the re-run.",
]))
add(table([["No effect", "the original plan never uses the piece", "best plan provably unchanged"],
           ["Minor", "the plan used it; best new plan less than 10% worse in both H and T", "small detour"],
           ["Meaningful", "best new plan at least 10% worse in H or T", "re-plan before entering"],
           ["Severe", "a room is cut off, or no workable plan exists", "need another way in"]],
          ["Verdict", "Rule", "Meaning"], "Table: what \"meaningfully disrupt\" means"))
def blk_summary(c, caption):
    rows = [[r.plan, num(float(r.H), 3), num(float(r.T_s)), pct(float(r.H_change_pct)), pct(float(r.T_change_pct))] for r in c["summary"].itertuples()]
    return table(rows, ["Plan", "H", "T (s)", "H change", "T change"], caption)
add(blk_summary(blk, f"Table: Figure 1, J2–J3 blocked, 2 firefighters ({blk['verdict']})"))
rows = [[r.room, r.before_by, r.before_stop, num(float(r.before_done_s)), r.after_by, r.after_stop, num(float(r.after_done_s)),
         num(float(r.done_change_s)), "yes" if r.changed_hands else "no"] for r in blk["rooms"].itertuples()]
add(table(rows, ["Room", "Before: by", "Before: stop", "Before: done (s)", "After: by", "After: stop", "After: done (s)", "Later by (s)", "Changed firefighter"],
          "Table: Figure 1, J2–J3 blocked, room by room"))
add(table([["New routes", routes_str(blk["new"]["routes"], blk["new"]["starts"])]], ["", ""], None))
add(blk_summary(blk_w, f"Table: Figure 1, EW–J1 blocked, 2 firefighters ({blk_w['verdict']})"))
add(blk_summary(blk1, f"Table: Figure 1, J2–J3 blocked, 1 firefighter, walking around the outside allowed ({blk1['verdict']})"))
add(scan_table(f1_scan, "Table: Figure 1 scan, every hallway piece blocked (2 firefighters)"))
for s in STANDINS:
    add(scan_table(s["scan"], f"Table: {s['name']} scan ({s['n']} firefighters)"))

# 13
add(h(2, "13. Conclusion (Person 5, 0.25 to 0.5 page)"))
add(ul([
    "Restate the question and our definition of best (least harm, then least time).",
    f"Findings with numbers: Figure 1 {f1_best['T']:.1f} s with 2 firefighters from opposite exits; the cost of urgent-first depends on the building (section 8 table: building 2 pays much more time than building 3); building 2 (children, carry-out) needs {b2['n']} firefighters, building 3 needs {b3['n']}; one blocked stairwell can cut off a floor (building 2).",
    "Recommendations, one line each: split up from opposite exits; urgent rooms (children, hazard area) first; size teams by the 10% rule; plan an outside route where there is one stairwell.",
    "What would make it more reliable: sourced parameters and the section 11 refinements.",
]))
add(h(2, "References (Aarti)"))
add(ul(["Chicago style; every source cited in the text, including teammates'; checked against the original on Sunday."]))
add(h(2, "Appendix (Han and Alyssa)"))
add(ul(["Code: github.com/han-z-yan/evacuation-sweep-planner (view-only; test in a private window).",
        "Input sheets for buildings 2 and 3 (data/building2.xlsx, data/building3.xlsx) and full route tables (CSV files in output_basic/buildings/)."]))
add("</body></html>")
open(OUT, "w", encoding="utf-8").write("".join(H))
print("wrote", OUT, sum(len(x) for x in H), "chars")
for s in STANDINS:
    print(s["key"], s["n"], round(s["best"]["H"], 3), round(s["best"]["T"], 1))
