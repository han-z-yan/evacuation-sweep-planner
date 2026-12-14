"""Build the WRITER'S GUIDE: one self-contained HTML page (explanations, every number,
every table, every figure) for the person typing up the report in the Google Doc.

Run:  python make_writer_guide.py            -> output_basic/writer_guide.html
It reuses make_report_outline.py (which runs the model on Figure 1 and buildings 2 and 3),
so every number here comes from basic_model.py with the current placeholder parameters."""
import base64, html, math, os, re, struct, sys

sys.argv = sys.argv[:1]                       # make_report_outline reads argv; give it none
import make_report_outline as R               # runs every model case (about 2 minutes)
import basic_model as bm
import matplotlib.pyplot as plt

P = bm.P
OUT = "output_basic/writer_guide.html"
FIG = "output_basic/guide_figures"
os.makedirs(FIG, exist_ok=True)
b2, b3 = R.STANDINS
f1, best1, nc1 = R.f1, R.f1_best, R.f1_nc


# ---------------- helpers ----------------
def md(t):
    """Escape text, then turn **x** into bold."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(t))


def H1(t): return f"<h1>{md(t)}</h1>"
def H2(t): return f"<h2>{md(t)}</h2>"
def H3(t): return f"<h3>{md(t)}</h3>"
def Pp(t): return f"<p>{md(t)}</p>"
def NOTE(t): return f"<p><i>{md(t)}</i></p>"


def UL(items):
    out = "<ul>"
    for it in items:
        if isinstance(it, tuple):
            out += f"<li>{md(it[0])}{UL(it[1])}</li>"
        else:
            out += f"<li>{md(it)}</li>"
    return out + "</ul>"


def OL(items):
    return "<ol>" + "".join(f"<li>{md(i)}</li>" for i in items) + "</ol>"


def TABLE(rows, header, caption=None):
    return R.table(rows, header, caption)


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def IMG(path, caption, width=620):
    w, h = png_size(path)
    hh = int(width * h / w)
    b = base64.b64encode(open(path, "rb").read()).decode()
    return (f'<p><img src="data:image/png;base64,{b}" width="{width}" height="{hh}" '
            f'style="width:{width}px;height:{hh}px"></p><p><i>{md("Caption to use: " + caption)}</i></p>'
            f'<p><i>{md("File: " + path)}</i></p>')


def save(fig, name):
    path = f"{FIG}/{name}.png"
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return path


def stacked_route_map(result, title, name):
    """plot_route_map draws floors side by side, which is unreadable on a page for wide
    buildings. Draw it, cut one panel per floor, and stack the panels vertically
    (same drawing, only rearranged), with the legend at the bottom."""
    import numpy as np
    import matplotlib.colors as mcol
    fig = bm.plot_route_map(result, title)
    fig.axes[0].set_title("", loc="left")
    S = result["scenario"]
    if S.blocked:                     # redraw blocked pieces so a blocked STAIR is not drawn across a floor
        axb = fig.axes[0]
        for ln in list(axb.lines):
            if mcol.to_hex(ln.get_color()) == "#d64545":
                ln.remove()
        for coll in list(axb.collections):
            fc = coll.get_facecolor()
            if len(fc) and mcol.to_hex(fc[0]) == "#d64545":
                coll.remove()
        sh = bm.floor_shifts(S.building)
        def pos(n):
            d = S.G.nodes[n]
            return d["xy"][0] + sh[d["floor"]], d["xy"][1]
        for a_, c_ in S.blocked:
            (xa, ya), (xc, yc) = pos(a_), pos(c_)
            if S.G.nodes[a_]["floor"] == S.G.nodes[c_]["floor"]:
                axb.plot([xa, xc], [ya, yc], "-", color="#d64545", linewidth=5, zorder=1.5)
                axb.scatter((xa + xc) / 2, (ya + yc) / 2, s=110, marker="X", color="#d64545", edgecolors="white", zorder=4)
            else:
                axb.scatter([xa, xc], [ya, yc], s=140, marker="X", color="#d64545", edgecolors="white", zorder=4)
    fig.set_dpi(130)
    fig.canvas.draw()
    ax = fig.axes[0]
    img = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy()
    Hpx, Wpx = img.shape[:2]
    b = result["scenario"].building
    shift = bm.floor_shifts(b)
    xs = list(b["nodes"].x_m.astype(float))
    span = max(xs) - min(xs)
    leg = ax.get_legend().get_window_extent()
    ytop, ybot = ax.get_window_extent().y1, ax.get_window_extent().y0
    rows = slice(max(0, int(Hpx - ytop) - 30), min(Hpx, int(Hpx - ybot) + 5))
    panels = []
    for f, sx in sorted(shift.items()):
        x0 = ax.transData.transform((sx + min(xs) - 2.0, 0))[0]
        x1 = ax.transData.transform((sx + min(xs) + span + 2.0, 0))[0]
        panels.append(img[rows, max(0, int(x0)):min(Wpx, int(x1))])
    legend = img[max(0, int(Hpx - leg.y1) - 4):min(Hpx, int(Hpx - leg.y0) + 4), max(0, int(leg.x0) - 4):min(Wpx, int(leg.x1) + 4)]
    width = max(max(p.shape[1] for p in panels), legend.shape[1])
    def pad(a):
        out = np.full((a.shape[0], width, 3), 255, dtype=np.uint8)
        out[:, :a.shape[1]] = a
        return out
    gap = np.full((12, width, 3), 255, dtype=np.uint8)
    parts = []
    for pnl in panels:
        parts += [pad(pnl), gap]
    parts.append(pad(legend))
    plt.close(fig)
    out = np.vstack(parts)
    f2 = plt.figure(figsize=(out.shape[1] / 130, out.shape[0] / 130 + 0.4), dpi=130)
    ax2 = f2.add_axes([0, 0, 1, out.shape[0] / (out.shape[0] + 52)])
    ax2.imshow(out)
    ax2.axis("off")
    f2.text(0.01, 0.99, title, ha="left", va="top", fontsize=11, color=bm.INK)
    return save(f2, name)


def r1(x): return f"{x:.1f}"
def r3(x): return f"{x:.3f}"


# ---------------- extra runs for figures ----------------
fig_paths = {}
fig_paths["f1_route"] = save(bm.plot_route_map(best1, "Figure 1: least-harm routes, 2 firefighters"), "f1_route_map")
fig_paths["f1_timeline"] = save(bm.plot_timeline(best1, "Figure 1: who is where, and when"), "f1_timeline")
fig_paths["f1_units"] = save(bm.plot_units(R.f1_units, "Figure 1: effect of adding firefighters"), "f1_units")
fig_paths["f1_smoke"] = save(bm.plot_smoke(R.f1_curve, "Figure 1: how smoke changes the sweep"), "f1_smoke")
fig_paths["f1_wiH"] = save(bm.plot_what_if(R.f1_wi, "H_change_pct", "Figure 1: what changes harm H (low and high values)"), "f1_what_if_H")
fig_paths["f1_wiT"] = save(bm.plot_what_if(R.f1_wi, "T_change_pct", "Figure 1: what changes time T (low and high values)"), "f1_what_if_T")
fig_paths["f1_blk"] = save(bm.plot_route_map(R.blk["new"], "Figure 1: middle hallway J2–J3 blocked, re-planned"), "f1_blocked_route_map")
for s in (b2, b3):
    k = s["key"]
    o = dict(hazard_room=s["hazard"], restarts=8, seconds_since_alarm=s["t0"], visibility_m=s["vis"])
    fig_paths[k + "_route"] = stacked_route_map(s["best"], f"{s['name'].split(':')[0]}: least-harm routes, {s['n']} firefighters", k + "_route_map")
    fig_paths[k + "_timeline"] = save(bm.plot_timeline(s["best"], f"{s['name'].split(':')[0]}: who is where, and when"), k + "_timeline")
    fig_paths[k + "_units"] = save(bm.plot_units(s["units"], f"{s['name'].split(':')[0]}: effect of adding firefighters"), k + "_units")
    s["o"] = o
blk_b2 = bm.compare_blockage(b2["b"], P, [("SW1", "SW2")], firefighters=b2["n"], **b2["o"])
fig_paths["b2_blk"] = stacked_route_map(blk_b2["new"], "Building 2: the only stairwell blocked (red X at the stair landings); floor 2 cut off", "b2_stair_blocked")

a18 = bm.plan_sweep(f1, dict(P, a_adult=0.18))   # Aarti's 0.18, as a what-if only (group decision Dec 13)

# useful numbers
u = P["v"] * P["g"]
F180, F120, F300 = (bm.share_left(P, t) for t in (180, 120, 300))
def p_of(a, F): return a + (1 - a) * (1 - F)


G = []
add = G.append
add("<html><head><meta charset='utf-8'></head><body>")

# =====================================================================
add(H1("WRITER'S GUIDE: everything needed to type up the report"))
add(Pp("This tab is written for the person typing the report into the Main Document. It assumes you have NOT followed the project. Read Part 0 first, then Parts A to D once (about 30 minutes), then use Part E section by section while you type. Every number, table and figure the report needs is in this tab. You never need to work anything out yourself: copy the numbers exactly as written here."))
add(Pp(f"Numbers were produced by the model code (basic_model.py) on {__import__('datetime').date.today():%b %d, %Y}. If Han sends updated numbers later, they replace these; the explanations stay the same."))

# ---------------- PART 0 ----------------
add(H2("Part 0. How to use this guide (read first)"))
add(H3("0.1 What goes where"))
add(UL([
    "**Main Document tab** = the actual report. Type everything there, under its existing headings.",
    "**This tab** = instructions + all material. Do not edit this tab; copy from it.",
    "**TO DO tab** = what each person does, and the group's decisions of Dec 13 (all already built into this guide).",
    "**Aarti's stuff / Numbers** = Aarti's research notes. You do not need them to write; the parameter table you need is in Part C here.",
]))
add(H3("0.2 Rules that apply to every section"))
add(UL([
    "**Copy numbers exactly** as they appear here, with the same rounding (times to 0.1 s, harm H to 3 decimals, percentages to whole numbers unless shown otherwise).",
    "**Units:** meters (m), seconds (s), people. The only quantity in minutes is D, \"minutes until a room becomes unsurvivable\". Write \"152.3 s\", not \"152.3 seconds\" in tables; in sentences either is fine but be consistent (use \"s\").",
    "**One sweep, not two.** The model sends firefighters through every room ONCE: open the door, search the room, mark the door, move on. Never write \"two sweeps\", \"two passes\", \"quick look\", \"thorough check\" or \"second sweep\". Those belong to an older version of the model that we dropped.",
    "**Placeholders.** Every parameter value is a placeholder (a reasonable guess or a lightly checked value, not a confirmed source). The report must say this once in the Variables and parameters section and once in the Strengths, weaknesses and refinement section. Never write that a placeholder value \"comes from\" a source unless Aarti has added the citation.",
    "**Harm first, then time.** Our definition of the best plan: the smallest harm score H; if two plans tie on H, the faster one (smaller T). Say it this way every time.",
    "**Say \"sweep plan\" or \"route\"**, never \"escape route\" (firefighters' routes are search routes, not escape routes).",
    "**Say \"firefighter\"** (not \"responder\", \"unit\" or \"operator\") everywhere, for consistency.",
    "**Say \"room time\"** for door + search + mark, and \"search time\" only for the searching part.",
    "**No letter.** The group decided not to write the letter to the Local Emergency Planning Committee. Do not add one.",
]))
add(H3("0.3 How to do things in Google Docs"))
add(UL([
    "**Headings:** select the heading text → toolbar style menu (\"Normal text\") → Heading 1 for numbered sections (\"4. The model\"), Heading 2 for subsections (\"4.1 Urgency and harm\"), Heading 3 for smaller parts. The table of contents is built from these.",
    "**Equations:** the simplest reliable way is to type each formula on its own line, centered, in italics, using the symbols in this guide (×, ÷, Σ, ≥, ω, κ). Copy the symbols from this tab. Optional: Insert → Equation gives nicer math, but is slower. Do not mix the two styles.",
    "**Tables:** click inside a table in this tab, select the whole table (drag from the first cell to the last), copy, then paste into the Main Document. Put a caption ABOVE every table: \"Table N: ...\" in bold. Number tables 1, 2, 3 ... in the order they appear in the report.",
    "**Figures:** click an image in this tab, copy, paste into the Main Document, center it (Format → Align → Center), then type the caption BELOW it: \"Figure N: ...\" in italics, centered. Number figures 1, 2, 3 ... in order. Every figure and table must be mentioned in the text before it appears (\"Figure 3 shows ...\").",
    "**Page breaks:** Insert → Break → Page break before each Heading 1 section only if pages are not too many (limit below).",
    "**Citations:** where a sentence uses a source, put (Author Year) at the end, e.g. (NIST 2008). Aarti owns the reference list; if you do not know the citation, type [CITE: what it is for] so she can find it.",
    "**Page limit:** 25 pages total for everything (summary, contents, report, references, appendix). The AI Use Statement does not count. Aim for the main report at 20 pages or less. If over: shrink figures to 5 inches wide first, then move long tables (route tables, sensitivity tables) to an appendix.",
]))

# ---------------- PART A ----------------
add(H2("Part A. The problem and our answer in plain words"))
add(H3("A.1 The problem (HiMCM 2025 Problem A, \"Emergency Evacuation Sweeps\")"))
add(Pp("When a building alarm goes off, firefighters do a \"sweep\": they go through the building and check every room so that nobody is left behind. The contest asks for a mathematical model that plans the sweep: which firefighter checks which rooms, in what order, starting from which entrance, and how long the whole sweep takes."))
add(Pp("The problem has five requirements. Our report answers four; the fifth (a letter) was dropped by the group."))
add(TABLE([
    ["1. Understand the problem", "What makes a room \"all clear\"; why the type of room and its occupants matter (daycare vs office vs warehouse); how many firefighters and what kind; redundancy (checking twice); type of emergency", "New section 2, Understanding the problem (see E.2b)"],
    ["2. Build the model", "Build a model; use it on the given basic building (Figure 1 of the problem: one floor, six offices, two exits, two firefighters) and say how long the sweep takes", "Sections 3 to 5"],
    ["3. Apply the model", "At least two more buildings with different floors, layouts and occupants; for each, the order of rooms, the best number of firefighters and where they start, and the minimum sweep time", "Section 6"],
    ["4a. Extend the model", "More realistic complications (examples given: communication failure, people unaware of the emergency, fire spreading, smoke, people moving, high-risk rooms first, fewer firefighters than ideal, unusual layouts)", "Sections 7 and 11 (blocked hallway)"],
    ["4b. Technology", "How sensors or building automation would change the model; which technology to recommend for each building", "Section 8"],
    ["5. Letter", "A 1–2 page letter to the Local Emergency Planning Committee", "NOT written (group decision)"],
], ["Requirement", "What it asks", "Where we answer it"], "Requirements and where each is answered"))
add(H3("A.2 Our answer in one paragraph"))
add(Pp("We turn the building into a network (a map of points joined by hallway pieces) and compute how long it takes to walk between any two points. For each room we compute how long it takes to search, how many people are probably still inside, and how urgent the room is (more people, more vulnerable people, and less time before the room becomes deadly all make it more urgent). A sweep plan says where each firefighter starts and the order of the rooms they check. We score every plan with a harm score H, which grows the longer urgent rooms wait, and the total time T until the last firefighter walks out. The best plan has the smallest H, and among plans with equal H, the smallest T. For small buildings the computer tries every possible plan, so the answer is guaranteed best; for large buildings it uses a fast method that builds a good plan and keeps improving it."))
add(H3("A.3 The headline results (what the report must communicate)"))
add(UL([
    f"**Basic building (Figure 1):** 2 firefighters, one starting at each exit, finish in **{r1(best1['T'])} s** (about 2.5 minutes) with harm H = **{r3(best1['H'])}**. Each takes three offices: the two end offices at their own end of the building (one on each side of the hallway), then a middle office. Without the carry-out step the answer is {r1(nc1['T'])} s, which is the number we can check by hand.",
    f"**Building 2 (two-floor daycare and school, kitchen fire, smoke):** the 10% rule recommends **{b2['n']} firefighters**; minimum time **{r1(b2['best']['T'])} s**. The time is limited by carrying children out of the two preschool rooms (it equals the lower bound, so no plan with this many firefighters can be faster).",
    f"**Building 3 (four-floor warehouse, labs and offices, gas leak in a lab):** **{b3['n']} firefighters**; time **{r1(b3['best']['T'])} s**.",
    f"**Least harm vs fastest:** putting urgent rooms first costs time that depends on the building: building 3 cuts harm {100*(1-b3['h2']['H']/b3['f2']['H']):.0f}% for {100*(b3['h2']['T']/b3['f2']['T']-1):.0f}% more time; building 2 cuts harm only {100*(1-b2['h2']['H']/b2['f2']['H']):.0f}% for {100*(b2['h2']['T']/b2['f2']['T']-1):.0f}% more time (with 2 firefighters).",
    "**Splitting up beats staying together** in every building we tested (lower harm and lower time).",
    f"**Blocked hallway (the twist):** blocking the middle of Figure 1's hallway makes the best plan {R.blk['T_change_pct']:.0f}% slower and {R.blk['H_change_pct']:.0f}% more harmful (\"meaningful disruption\"); blocking building 2's only stairwell cuts off the whole second floor (80 children).",
    "**Most important inputs:** how long people wait before leaving, how long rooms stay survivable, search speed and search strip width.",
]))

# ---------------- PART B ----------------
add(H2("Part B. Glossary (every term you will meet)"))
gl = [
    ["Sweep", "Going through a building after an alarm to check every room for people."],
    ["Firefighter", "One searcher. Firefighters may split up (each with their own route) or stay together as one team."],
    ["Network (graph)", "The building drawn as points (nodes) joined by lines (edges). Firefighters can only move along the lines."],
    ["Node / point", "A place in the building: an exit, a door, a junction (where a door's short corridor meets the hallway, or the hallway bends), or a stair landing."],
    ["Edge / hallway piece", "A walkable connection between two points, with a length in meters. Kinds: corridor, stair. A \"door stub\" is the 1 m piece from the hallway to a room's door."],
    ["Exit", "A door to the outside. Firefighters start at exits and finish by walking out of the nearest exit."],
    ["Dijkstra's algorithm", "A standard method that finds the shortest (fastest) path between points in a network. We use it for walking times between every pair of points."],
    ["Walking speed", "How fast a firefighter walks along a hallway, in m/s. Slower with gear, in smoke and on stairs."],
    ["Room time (c)", "Time spent at one room: open the door + search the room + mark the door, in seconds."],
    ["Search strip / strip width (w)", "A searcher moving through a room checks a band (strip) of floor on either side of them. The width of that band is w. Wider strip = faster search."],
    ["Search speed (v_s)", "How fast a searcher moves while searching, in m/s (slower than walking)."],
    ["Visibility (V)", "How far you can see in smoke, in meters. Clear air = 30 m in our model."],
    ["Pre-evacuation delay", "How long people wait after the alarm before they start to leave. Modeled as a bell curve (normal distribution) with mean 165 s and spread 71 s."],
    ["Normal distribution / bell curve, Φ", "A standard way to describe values spread around an average. Φ(z) is the share of the curve below z; e.g. Φ(0) = 0.5 (half)."],
    ["Share already out (F)", "The share of people who can walk who have already left by the time the sweep starts."],
    ["Chance still inside (p)", "The chance that one particular person is still in the room when the sweep starts."],
    ["Expected people inside (n)", "Headcount × chance still inside. An average, so it can be a fraction (0.86 people)."],
    ["Vulnerability (κ, kappa)", "A weight: adults 1, children 2. Children count double in the urgency score."],
    ["Minutes until unsurvivable (D)", "How long before conditions in a room become deadly: 3 minutes in the hazard's room, 6 within 10 m of it, 15 elsewhere (and 15 everywhere in an alarm with no hazard)."],
    ["Hazard", "The source of danger: the room with the fire or gas leak."],
    ["Urgency (ω, omega)", "How urgent a room is: ω = κ × n ÷ D, in people per minute. More people, more vulnerable people, less time left → more urgent."],
    ["Carry-out (r)", "Expected extra time to carry out the people who cannot leave on their own (infants, some preschoolers, a few adults), with round trips to the nearest exit."],
    ["Sweep plan", "For each firefighter: a starting exit and an ordered list of rooms."],
    ["Finish time of a room (C)", "The moment (in seconds after the sweep starts) when that room's search is done and its people are found."],
    ["Harm score (H)", "H = Σ ω × C ÷ 60: each room's urgency times the minutes until it is found, added over all rooms. Smaller is better: urgent rooms reached early."],
    ["Total time (T)", "Seconds from the start of the sweep until the last firefighter walks out of the building."],
    ["Least-harm plan", "The plan with the smallest H (ties broken by smaller T). This is our recommended plan."],
    ["Fastest plan", "The plan with the smallest T, ignoring urgency. Used only for comparison."],
    ["Try every plan (exhaustive search)", "The computer lists every possible plan and scores each one. Guaranteed best. Used when there are at most 300,000 plans."],
    ["Fast method (heuristic)", "For bigger buildings: build a good plan with a greedy rule, improve it with small changes, repeat from 8 random starts, keep the best. Not guaranteed best."],
    ["Greedy rule", "Repeatedly give the firefighter who is free soonest the room with the most urgency per second of effort."],
    ["Local search", "Try every small change (move one room, swap two rooms, reverse part of a route, change a starting exit); keep a change if it improves the plan; stop when nothing helps."],
    ["Restart", "Running the fast method again from a random plan, to avoid getting stuck on a mediocre plan."],
    ["Lower bound", "A number no plan can beat (H cannot be below it, T cannot be below it). Used to judge how good a plan from the fast method is."],
    ["Smith's rule", "For one firefighter with no walking: do rooms in order of urgency ÷ room time, largest first. Proved by a swap argument (Part D.13)."],
    ["10% rule", "Our rule for the number of firefighters: the smallest number for which one more firefighter would improve BOTH H and T by less than 10%."],
    ["Placeholder", "A parameter value we are using for now that has not been confirmed from a source."],
    ["Sensitivity analysis / what-if", "Change one parameter to its low value, then its high value, keep everything else the same, and see how much H and T change."],
    ["Tornado chart", "A bar chart of the sensitivity results, biggest effect at the top (looks like a tornado)."],
    ["Blocked piece", "A hallway or stair piece that cannot be used (debris, fire). It is removed from the network."],
    ["Cut off", "A room that cannot be reached at all after a blockage. Reported separately; it cannot be swept from inside."],
    ["Outside path", "Optional: walking around the outside of the building from one exit to another (used only when a blockage splits the building)."],
    ["Verdicts (no effect / minor / meaningful / severe)", "How badly a blockage disrupts the sweep (defined in Part D.16)."],
    ["Carry-out on / off", "Whether the model includes carry-out time. On in all final results; off only for the hand-checkable Figure 1 solution."],
]
add(TABLE(gl, ["Term", "Meaning"], "Glossary"))

# ---------------- PART C ----------------
add(H2("Part C. Every variable and parameter"))
add(Pp("Parameters are fixed inputs (numbers we chose or looked up). Variables are quantities the model computes. All parameter values are placeholders."))
why = {
    "v": "typical adult walking pace; with gear it becomes 0.9 m/s", "v_stair": "people climb stairs much slower than they walk", "g": "full gear and breathing apparatus slow firefighters by about a quarter",
    "k_smoke": "in smoke people feel their way and slow down", "vis_smoke": "below about 10 m visibility the air counts as smoky", "w_office": "a searcher checks about 1 m on each side",
    "w_daycare": "small children hide in small spaces, so the strip is narrow", "w_warehouse": "open floor, easy to see across", "w_lab": "benches and equipment, like an office",
    "w_min": "even in thick smoke a searcher can feel about 0.5 m each side with a hand and tool", "v_s": "searching is much slower than walking", "t_door": "force/open the door and enter",
    "t_mark": "mark the door as searched (chalk, tag)", "delay_mean": "average time before people start leaving after an alarm", "delay_sd": "how spread out those waiting times are",
    "a_adult": "a few adults cannot leave on their own (injury, disability)", "a_infant": "infants cannot walk out, so all must be carried", "a_preschool": "some preschoolers will not leave without an adult",
    "kappa_adult": "adults are the reference (weight 1)", "kappa_child": "children are more vulnerable, so they count double", "D_origin": "conditions in the hazard's own room become deadly fastest",
    "D_near": "rooms near the hazard are next", "D_far": "rooms far from the hazard (or every room in an alarm with no hazard)", "near_m": "\"near\" means the room's door is within 10 m walking distance of the hazard room's door",
    "v_carry": "carrying a person is very slow", "q_adult": "a firefighter carries one adult at a time", "q_preschool": "two small children at a time", "q_infant": "three infants at a time",
}
used = {
    "v": "walking times", "v_stair": "walking times on stairs", "g": "walking times", "k_smoke": "walking times in smoke", "vis_smoke": "deciding if air is smoky",
    "w_office": "room time (office, kitchen, classroom)", "w_daycare": "room time (infant, preschool rooms)", "w_warehouse": "room time (warehouse, storage)", "w_lab": "room time (lab)",
    "w_min": "room time in thick smoke", "v_s": "room time", "t_door": "room time", "t_mark": "room time", "delay_mean": "share already out F", "delay_sd": "share already out F",
    "a_adult": "chance still inside p; carry-out", "a_infant": "chance still inside p; carry-out", "a_preschool": "chance still inside p; carry-out", "kappa_adult": "urgency", "kappa_child": "urgency",
    "D_origin": "urgency", "D_near": "urgency", "D_far": "urgency", "near_m": "which rooms count as near", "v_carry": "carry-out", "q_adult": "carry-out", "q_preschool": "carry-out", "q_infant": "carry-out",
}
rows = []
for r in bm.PARAMS.itertuples():
    rng = "—" if (isinstance(r.low, float) and math.isnan(r.low)) else f"{r.low:g} to {r.high:g}"
    rows.append([r.symbol, r.meaning, f"{r.baseline:g}", rng, r.unit, used.get(r.symbol, ""), why.get(r.symbol, ""), "placeholder"])
rows.append(["t0", "seconds from the alarm to the start of the sweep", "180 (Figure 1); 120 (building 2); 300 (building 3)", "—", "s", "share already out F", "time for firefighters to arrive; buildings 2 and 3 use Alyssa's values", "placeholder"])
rows.append(["V", "visibility in the building", "30 (clear air); 5 (building 2 smoke)", "—", "m", "walking speed, strip width", "30 m means no smoke", "placeholder"])
add(TABLE(rows, ["Symbol", "Meaning", "Value used", "Low to high (sensitivity)", "Unit", "Used for", "Why this value (plain words)", "Status"], "Table: all parameters (put in section 3)"))
add(Pp("Room types decide which parameters a room uses:"))
rows = []
for use, (wk, ak, kk, qk) in bm.USE.items():
    rows.append([use, f"{P[wk]:g} m", f"{P[ak]:g}", f"{P[kk]:g}", f"{P[qk]:g}"])
add(TABLE(rows, ["Room use", "Strip width w", "Share who cannot leave alone a", "Vulnerability κ", "Carried per trip q"], "Table: room types (put in section 2 or 3)"))
add(Pp("Note: classrooms count children as vulnerable (κ = 2) but assume school-age children can walk out (a = 0.02, like adults)."))
add(TABLE([
    ["N", "headcount of a room (how many people normally there)", "people", "input (building sheet)"],
    ["A", "floor area of a room", "m²", "input (building sheet)"],
    ["k", "firefighters searching one room together (1 if split up)", "—", "input (plan type)"],
    ["u", "walking speed in the current conditions = v × g (× k_smoke in smoke)", "m/s", "computed"],
    ["w_V", "strip width at visibility V", "m", "computed"],
    ["c", "room time = t_door + A ÷ (k × w_V × v_s) + t_mark", "s", "computed"],
    ["F", "share of able people already out = Φ((t0 − delay_mean) ÷ delay_sd)", "—", "computed"],
    ["p", "chance a person is still inside = a + (1 − a) × (1 − F)", "—", "computed"],
    ["n", "expected people still inside = N × p", "people", "computed"],
    ["D", "minutes until unsurvivable (3 / 6 / 15 rule)", "min", "computed from the hazard"],
    ["ω", "urgency = κ × n ÷ D", "people per minute", "computed"],
    ["r", "expected carry-out time", "s", "computed"],
    ["C", "time a room's search ends (from the start of the sweep)", "s", "computed for each plan"],
    ["H", "harm = Σ ω × C ÷ 60", "people (urgency × minutes)", "computed for each plan"],
    ["T", "time the last firefighter is out", "s", "computed for each plan"],
], ["Symbol", "Meaning", "Unit", "Where it comes from"], "Table: notation for computed quantities (put in section 3)"))

# ---------------- PART D ----------------
add(H2("Part D. The math, step by step (with worked examples)"))
add(Pp("Each step lists the formula, what each symbol means, a worked example with real numbers, and a unit check. Sections 4.1 to 4.5 of the report are written from these steps."))

add(H3("D.1 The building as a network; walking times"))
add(UL([
    "Every exit, door, junction and stair landing is a point. Every walkable connection is a line with a length in meters.",
    "Walking time along a line = length ÷ walking speed. Unit check: m ÷ (m/s) = s.",
    "Dijkstra's algorithm finds the fastest path between every pair of points (it repeatedly extends the closest not-yet-finished point; we use a standard implementation).",
    f"Example (Figure 1): from the west exit EW to the north-middle office door D2: EW → J1 (5.5 m) → J2 (3.5 m) → D2 (1 m) = 10 m; at u = {u:g} m/s that is 10 ÷ 0.9 = {10/u:.1f} s.",
    "Why a network: firefighters can only walk along hallways, and a network makes \"shortest path\" exact and easy to compute.",
]))
add(H3("D.2 Walking speed (gear, smoke, stairs)"))
add(TABLE([
    ["Clear air, hallway", "v × g", f"{P['v']:g} × {P['g']:g}", f"{u:.3g} m/s"],
    ["Smoke (V below 10 m), hallway", "v × g × k_smoke", f"{P['v']:g} × {P['g']:g} × {P['k_smoke']:g}", f"{u*P['k_smoke']:.3g} m/s"],
    ["Clear air, stairs", "v_stair × g", f"{P['v_stair']:g} × {P['g']:g}", f"{P['v_stair']*P['g']:.3g} m/s"],
    ["Smoke, stairs", "v_stair × g × k_smoke", f"{P['v_stair']:g} × {P['g']:g} × {P['k_smoke']:g}", f"{P['v_stair']*P['g']*P['k_smoke']:.4g} m/s"],
    ["Carrying a person", "v_carry", f"{P['v_carry']:g}", f"{P['v_carry']:g} m/s"],
], ["Situation", "Formula", "Numbers", "Speed"], "Table: walking speeds"))
add(H3("D.3 Room time c (open, search, mark)"))
add(UL([
    "c = t_door + A ÷ (k × w_V × v_s) + t_mark",
    "Why: a searcher sweeps the room in strips of width w at speed v_s, so they cover w × v_s square meters per second; the room's area A divided by that rate is the search time. k firefighters side by side cover k strips at once.",
    "Strip width in smoke: w_V = smallest of (the room type's width, largest of (w_min, 2 × V)). In words: in smoke you can see about V meters to each side, so the strip is 2V wide, but never narrower than 1 m (you can feel with a hand and tool) and never wider than the clear-air width.",
    "Unit check: m² ÷ (m × m/s) = s.",
]))
rt = []
for lab, use, A, V, k in [("Figure 1 office, clear air", "office", 30, 30, 1), ("Figure 1 office, smoke 5 m", "office", 30, 5, 1),
                          ("Figure 1 office, dense smoke 0.5 m", "office", 30, 0.5, 1), ("Figure 1 office, 2 firefighters together", "office", 30, 30, 2),
                          ("Building 2 infant room (50 m²), smoke 5 m", "infant", 50, 5, 1), ("Building 2 classroom (60 m²), smoke 5 m", "classroom", 60, 5, 1),
                          ("Building 3 lab (80 m²), clear air", "lab", 80, 30, 1), ("Building 3 warehouse (400 m²), clear air", "warehouse", 400, 30, 1)]:
    w = bm.strip_width(P, V, use)
    rt.append([lab, f"{w:g} m", f"5 + {A} ÷ ({k} × {w:g} × 0.5) + 5", f"{bm.room_time(P, A, V, k, use):.1f} s"])
add(TABLE(rt, ["Room", "Strip width w_V", "Calculation", "Room time c"], "Table: room-time examples"))
add(H3("D.4 How many people are still inside (F, p, n)"))
add(UL([
    "When the alarm sounds, people who can walk start leaving after a delay. The delay differs from person to person: on average 165 s, typically within about 71 s of that (a bell curve).",
    "F = Φ((t0 − delay_mean) ÷ delay_sd) is the share of people who can walk who have already left when the sweep starts, t0 seconds after the alarm. Φ is the bell-curve (normal) cumulative share; any normal table or calculator gives it.",
    "Some people cannot leave on their own at all (share a). They are always still inside.",
    "Chance one person is still inside: p = a + (1 − a) × (1 − F). In words: either they cannot leave (a), or they can but have not left yet ((1 − a) × (1 − F)).",
    "Expected people still inside: n = N × p (N = headcount). It is an average, so fractions are fine.",
]))
add(TABLE([
    ["Figure 1 (t0 = 180 s)", f"(180 − 165) ÷ 71 = {(180-165)/71:.3f}", f"{F180:.3f}", f"{p_of(0.02,F180):.3f}", f"{p_of(0.2,F180):.3f}", "1"],
    ["Building 2 (t0 = 120 s)", f"(120 − 165) ÷ 71 = {(120-165)/71:.3f}", f"{F120:.3f}", f"{p_of(0.02,F120):.3f}", f"{p_of(0.2,F120):.3f}", "1"],
    ["Building 3 (t0 = 300 s)", f"(300 − 165) ÷ 71 = {(300-165)/71:.3f}", f"{F300:.3f}", f"{p_of(0.02,F300):.3f}", f"{p_of(0.2,F300):.3f}", "1"],
], ["Situation", "z = (t0 − 165) ÷ 71", "F = Φ(z)", "p, adults (a = 0.02)", "p, preschoolers (a = 0.2)", "p, infants (a = 1)"],
    "Table: share already out and chance still inside"))
add(Pp(f"Example: a Figure 1 office has N = 2 adults, so n = 2 × {p_of(0.02,F180):.4f} = {2*p_of(0.02,F180):.3f} people."))
add(H3("D.5 Minutes until unsurvivable (D)"))
add(UL([
    "Alarm only (no hazard): D = 15 minutes for every room.",
    "Fire or gas leak: the hazard's own room D = 3; any room whose door is within 10 m walking distance of the hazard room's door D = 6; every other room D = 15.",
    "Distance for \"near\" is measured on the full building, even if a hallway is blocked (smoke and gas are not stopped by debris).",
    "A building sheet may also give a room its own D; then that value is used.",
]))
add(H3("D.6 Urgency ω"))
add(UL([
    "ω = κ × n ÷ D, in people per minute.",
    "Why: more people (n), more vulnerable people (κ) and less time (D) make a room more urgent. We use the simplest form (a product and a ratio) because urgency is not something measured; a fancier formula would claim precision we do not have.",
    f"Example (Figure 1 office): ω = 1 × {2*p_of(0.02,F180):.4f} ÷ 15 = {2*p_of(0.02,F180)/15:.4f} people per minute.",
    f"Example (building 2 infant room, 8 infants, D = 15): n = 8 × 1 = 8; ω = 2 × 8 ÷ 15 = {2*8/15:.3f}.",
    f"Example (building 2 classroom, 20 children, t0 = 120 s): n = 20 × {p_of(0.02,F120):.3f} = {20*p_of(0.02,F120):.2f}; ω = 2 × {20*p_of(0.02,F120):.2f} ÷ 15 = {2*20*p_of(0.02,F120)/15:.3f}. A classroom is MORE urgent than an infant room here because it holds more children (most have not left yet 120 s after the alarm).",
    "Unit check: people ÷ minutes = people per minute.",
]))
add(H3("D.7 Carry-out time r"))
add(UL([
    "People who cannot leave on their own (a × N of them) must be carried to the nearest exit. One firefighter carries q people per trip (k × q for a team of k).",
    "Expected trips = a × N ÷ (k × q). One trip = carry to the nearest exit at v_carry, then walk back to the room's door at the normal walking speed.",
    "r = (a × N) ÷ (k × q) × (d_exit ÷ v_carry + walk-back time), where d_exit is the distance from the room's door to the nearest exit.",
    "Trips can be fractions because they are averages (0.04 trips = a 4% chance of one trip).",
    "Example (Figure 1 end office, door 6.5 m from an exit): r = (0.02 × 2) ÷ 1 × (6.5 ÷ 0.2 + 6.5 ÷ 0.9) = 0.04 × 39.72 = 1.589 s. Middle office (10 m): 0.04 × (10 ÷ 0.2 + 10 ÷ 0.9) = 2.444 s.",
    "Carry-out happens AFTER the room's search, so it does not delay that room's people being found (they are found at the end of the search); it delays the firefighter's later rooms.",
]))
add(H3("D.8 How a plan is timed"))
add(UL([
    "Each firefighter starts at their exit at time 0 (the start of the sweep).",
    "For each room in their list: walk to its door (shortest path) → room time c → this moment is the room's finish time C → carry-out r → walk to the next door.",
    "After the last room: walk out by the nearest exit. That moment is the firefighter's finish time.",
    "T = the largest finish time among all firefighters (when the last one is out).",
]))
add(H3("D.9 Harm score H"))
add(UL([
    "H = Σ ω × C ÷ 60, added over every room. (C is in seconds; ÷ 60 turns it into minutes so ω × minutes = people.)",
    "Meaning: each room \"charges\" its urgency for every minute it waits. Reaching urgent rooms early makes H small.",
    f"Example (Figure 1 hand solution, no carry-out): every office has ω = {2*p_of(0.02,F180)/15:.4f}; each firefighter finishes rooms at 47.2, 89.4 and 135.6 s (their sum is 272.2 s); so H = 0.0571 × 2 × 272.2 ÷ 60 = {nc1['H']:.3f}.",
    "Unit: people per minute × minutes = people (it can be read as \"people-weighted minutes of waiting\").",
]))
add(H3("D.10 The goal"))
add(UL([
    "Best plan = smallest H. If two plans have the same H, the one with smaller T. (Least harm first, then time.)",
    "The \"fastest plan\" (smallest T, ignoring urgency) is computed only to show what putting people first costs.",
    "Why harm first: the task is to find people; finishing 10 s sooner matters less than reaching a room full of children a minute sooner.",
]))
add(H3("D.11 Trying every plan"))
add(UL([
    "Number of plans for m firefighters, R rooms and E possible starting exits = (ways to choose starting exits) × R! × (ways to split the ordered rooms into m lists).",
    "Formula: C(E + m − 1, m) × R! × C(R + m − 1, m − 1).",
    "Figure 1 (R = 6, m = 2, E = 2): C(3, 2) × 6! × C(7, 1) = 3 × 720 × 7 = 15,120 plans. The computer scores all of them in about a second.",
    "We try every plan whenever there are at most 300,000 plans; above that we use the fast method. Building 2 (12 rooms) and building 3 (22 rooms) have far too many plans (12! alone is 479 million), so they use the fast method.",
]))
add(H3("D.12 The fast method (for big buildings)"))
add(OL([
    "Greedy start: the firefighter who is free soonest takes the room with the largest urgency ÷ (walk + room time + carry-out); repeat until every room is assigned. Done for each choice of starting exits (up to 40 choices); the 3 best are kept.",
    "Improve by small changes (local search): try every single change (move one room to another position or another firefighter; swap two rooms; reverse a stretch of one route; change one firefighter's starting exit). Make the best change if it lowers H. Repeat until no single change helps.",
    "Restarts: also start from 8 random plans and improve each the same way. Keep the best plan found overall.",
    "Check: on 120 random small buildings where every plan can be tried, the fast method found the true best plan every time.",
]))
add(H3("D.13 Smith's rule (ordering rule) and its proof"))
add(UL([
    "Rule: one firefighter, no walking between rooms: do the rooms in order of ω ÷ (c + r), largest first. (Without carry-out: ω ÷ c.)",
    "Proof (swap argument), without carry-out: take any order and look at two neighbouring rooms i then j, starting at time t. Their contribution to 60 × H is ω_i(t + c_i) + ω_j(t + c_i + c_j). If we swap them it becomes ω_j(t + c_j) + ω_i(t + c_j + c_i). Everything else is unchanged. The first minus the second = ω_j c_i − ω_i c_j. So i should go first exactly when ω_i ÷ c_i > ω_j ÷ c_j. Any order that breaks the rule has a neighbouring pair we can swap to lower H, so the best order follows the rule.",
    "Test example: rooms A (ω 1, c 60 s), B (ω 3, c 60 s), C (ω 2, c 30 s). Ratios: A 1/60, B 3/60, C 2/30 = 4/60. Order C, B, A. Finish times 30, 90, 150 s → H = (2 × 30 + 3 × 90 + 1 × 150) ÷ 60 = 480 ÷ 60 = 8.",
    "Why it matters: it explains why the plans send firefighters to urgent rooms first, and the greedy rule in D.12 is based on it.",
]))
add(H3("D.14 Lower bounds (numbers no plan can beat)"))
add(UL([
    "Earliest finish of each room: walk straight from the nearest allowed exit to its door, then do the room. No plan can find that room's people earlier.",
    "H ≥ Σ ω × (earliest finish) ÷ 60.",
    "T ≥ the slowest single room trip (walk in, do the room, carry out, walk out), because someone has to do that room.",
    "T ≥ (sum of all room times and carry-outs) ÷ number of firefighters, because the work has to be shared and someone does at least an equal share.",
    f"Figure 1 with carry-out: H ≥ {best1['bounds']['H']:.3f}, T ≥ {best1['bounds']['T']:.1f} s. Building 2: T ≥ {b2['best']['bounds']['T']:.1f} s and our plan's T is {b2['best']['T']:.1f} s, so it cannot be improved. Building 3: H ≥ {b3['best']['bounds']['H']:.3f} (ours {b3['best']['H']:.3f}), T ≥ {b3['best']['bounds']['T']:.1f} s (ours {b3['best']['T']:.1f} s): a gap, so building 3's plan may not be the very best.",
]))
add(H3("D.15 How many firefighters (the 10% rule)"))
add(UL([
    "For 1, 2, 3, ... firefighters, find the best plan (each firefighter's starting exit is chosen by the planner).",
    "Pick the smallest number for which adding one more firefighter would improve BOTH H and T by less than 10%.",
    f"Example (building 3): going from {b3['n']} to {b3['n']+1}: {b3['why'].split('improves ')[1] if 'improves ' in b3['why'] else b3['why']} So {b3['n']}.",
    "Why 10%: a smaller gain is within the uncertainty of our placeholder numbers, so it does not justify another firefighter.",
    "\"Fewer than optimal firefighters\" (Requirement 4) = the row just above the recommended number in each team-size table.",
]))
add(H3("D.16 Blocked hallway (the twist)"))
add(UL([
    "A blocked piece is removed from the network; walking times, carry-out trips and the best plan are all recomputed.",
    "A room that can no longer be reached from any exit is \"cut off\": it is listed separately and left out of the plan (it cannot be swept from inside).",
    "We compare the best plan before and after the blockage and give a verdict (table in section 11 instructions).",
    "No effect: the original best plan never used the blocked piece. Proof: removing a piece only removes options; the old best plan is still possible and nothing new became possible, so it is still the best.",
    "Minor: the plan used the piece, but the new best plan is less than 10% worse in both H and T. Meaningful: at least 10% worse in H or T. Severe: a room is cut off or no workable plan exists.",
    "Outside path (optional, off unless stated): a firefighter may leave by one exit and walk around the building to the other exit, along a rectangle 1 m outside the walls, at clear-air speed. Figure 1: 1 + 7 + 20 + 7 + 1 = 36 m (40 s), vs 18 m (20 s) through the hallway, so it only matters when the hallway is blocked.",
]))
add(H3("D.17 Sensitivity analysis"))
add(UL([
    "Each parameter is set to its low value, then its high value (ranges in Part C), one at a time, with all others at baseline; the best plan is recomputed each time and the % change in H and T recorded.",
    "% change = (new − baseline) ÷ baseline × 100.",
    "A parameter with 0% change does not affect that building (e.g. stair speed in a one-floor building).",
]))

# ---------------- PART E ----------------
add(H2("Part E. Section-by-section instructions (Main Document order)"))
add(Pp("For each section: what it is for, the target length, the paragraphs to write in order, the exact numbers, the tables and figures to insert, and what NOT to write. Section numbers follow the Main Document. One new section (Understanding the problem) is added as section 2; renumber the later sections +1 when you add it (Assumptions becomes 3, etc.). Below, both numbers are given."))

# ---- Front matter
add(H3("E.0 Front matter: title, AI Use Statement, Executive Summary, contents"))
add(UL([
    "**Title** (already there): \"Modeling Optimal Search and Rescue for Emergency Evacuations\". Names line: Aarti, Alyssa, Han, Kate, Rain. Add under it: \"MAT690 Mathematical Modeling, Dr. Schofer · HiMCM 2025 Problem A · December 14, 2026\".",
    ("**AI Use Statement** (under 1 page; replace the three prompts). Three headed parts:", [
        "AI tools used: Claude (chat) for choosing the problem, planning research and the report outline, and first versions of the math and code; Claude Code (an AI coding assistant) for the model code (basic_model.py), the visualizer app, the guide PDF, running the buildings, and the outlines in this document. [Each teammate adds any other tool they used, e.g. ChatGPT for finding sources.]",
        "Nature and purpose: modeling (proposed the network model, urgency and harm score, and the planning method); math (formula sheet with unit checks, Figure 1 hand solution, Smith's rule proof, lower bounds); coding (wrote and tested the model and app); research (suggested sources such as NIST data on pre-evacuation delay); writing (outlines and plain-language explanations). Why: to build and test a model that is too slow to compute by hand, so the group could spend its time on assumptions, checking and interpretation.",
        "Evaluation and verification: every AI use was logged as it happened; we re-did the Figure 1 solution by hand and it matches the code (146.7 s and H = 0.518 without carry-out); the code has 23 tests with hand-checked answers and all pass; on 120 small random buildings (and 80 with blocked hallways) the fast method matched the exhaustive best plan every time; every modeling choice was listed for the group to accept or reject; we narrowed the AI's first two-sweep model to a one-sweep model; the AI corrected one wrong count and one wrong hand ordering of its own; parameters from AI-suggested sources were checked against the original by Person 1.",
    ]),
    ("**Executive Summary** (1 page max; replace the three prompts; write it LAST, after every section is done). Three short paragraphs:", [
        "Problem: how firefighters should sweep a building after an alarm: who checks which rooms, in what order, from which entrance; our goal is to reach the people in most danger first, then finish fast.",
        "Approach: building as a network with Dijkstra walking times; room time from area, strip width and search speed; expected people still inside from a bell-curve leaving delay; urgency = vulnerability × expected people ÷ minutes until unsurvivable; harm = urgency × time each room waits; best plan = least harm then least time, by trying every plan (small buildings) or a greedy + local-search method with restarts (large ones); a 10% rule for the number of firefighters.",
        f"Findings (copy these numbers): Figure 1: 2 firefighters from opposite exits, {r1(best1['T'])} s, H = {r3(best1['H'])}. Building 2: {b2['n']} firefighters, {r1(b2['best']['T'])} s. Building 3: {b3['n']} firefighters, {r1(b3['best']['T'])} s. Splitting up always beat staying together. A blocked middle hallway in Figure 1: +{R.blk['T_change_pct']:.0f}% time, +{R.blk['H_change_pct']:.0f}% harm; building 2's single stairwell blocked cuts off 80 children. Results depend most on leaving delay, minutes until unsurvivable, search speed and strip width. Recommendation: split up from opposite exits, check children's rooms and rooms near the hazard first, size the team with the 10% rule, and plan a second way up for single-stairwell buildings.",
    ]),
    "**Table of contents:** after all headings are final: put the cursor after the Executive Summary, Insert → Table of contents (the version with page numbers).",
]))

# ---- Section 1
add(H3("E.1 Section 1. Introduction and problem statement (0.5 page)"))
add(UL([
    "Keep paragraph 1 (the task and our definition of optimal) and paragraph 2 (the network idea).",
    "In paragraph 2, replace \"[EDIT FOR MORE IF ADDED]\" with: \"and in smoke; a firefighter may also have to carry out people who cannot leave on their own.\" Replace \"each potential escape route through the rooms\" with \"each possible sweep plan\".",
    "DELETE paragraph 3 (the two-sweeps paragraph with [CITATION]). Replace it with: one systematic search per room, after which the door is marked as cleared; the plan is the starting exit and room order for each firefighter.",
    "Add a final roadmap paragraph, one sentence per section: Section 2 explains what the problem involves; section 3 lists assumptions; section 4 defines the parameters; section 5 builds the model; section 6 solves the basic building; section 7 applies the model to two more buildings; section 8 extends it; section 9 covers technology; section 10 tests sensitivity; section 11 lists strengths and weaknesses; section 12 handles a blocked hallway; section 13 concludes. (Adjust numbers if the group does not add section 2.)",
]))

# ---- New section 2
add(H3("E.2b NEW Section 2. Understanding the problem (1 to 1.5 pages; Requirement 1)"))
add(Pp("Group decision (Dec 13): add this section. Insert a new Heading 1 \"2. Understanding the problem\" after the introduction and renumber the later sections. Five short subsections, one per item the problem lists:"))
add(UL([
    "**2.1 When is a room all clear?** A room is all clear once a firefighter has searched it systematically, strip by strip, so every part of the floor has been seen or felt, and has marked the door. The building is all clear when every reachable room is clear and every firefighter has walked out. Any room that cannot be reached (for example behind a blocked stairwell) is reported separately.",
    "**2.2 Why the occupants and the room matter.** Use the room-type table (Part C). Daycare rooms: young children may hide, so the search strip is narrow (1 m instead of 2 m) and the search takes longer; infants cannot walk out (all must be carried, 3 per trip), and about 20% of preschoolers will not leave on their own (2 per trip); children count double in urgency (κ = 2). Offices and labs: adults, most leave on their own (2% cannot). Warehouses: open floor, wide strip (3 m), few people. Classrooms: children (κ = 2) who can walk out.",
    "**2.3 Number and type of responders.** Firefighters in full gear (gear slows walking to 75% of normal). During an alarm sweep they may split up (the OSHA \"two in, two out\" rule applies to fighting an active interior fire). k firefighters searching one room together search k times as fast. The best number is chosen by the 10% rule; the planner chooses where each starts.",
    "**2.4 Redundancy.** Our model uses one systematic search per room plus door marking, which prevents rooms being searched twice or skipped. We do not add a second check: it would roughly double the time. A second check by a different firefighter is listed as a refinement (section 11).",
    "**2.5 Type of emergency.** Insert the emergency-type table below and explain each row in one sentence.",
]))
add(TABLE([
    ["Alarm only", "30 m (clear air)", "none", "15 min for every room", "Figure 1 (basic building)"],
    ["Fire with smoke", "5 m in building 2 (0.5 m \"dense smoke\" as a what-if)", "fire room", "3 min fire room, 6 min within 10 m, 15 min rest", "Building 2 (kitchen fire)"],
    ["Gas leak", "30 m (no smoke)", "leak room", "3 min leak room, 6 min within 10 m, 15 min rest", "Building 3 (Lab A)"],
    ["Any of the above + blocked hallway", "as above", "as above", "as above", "Section 12"],
], ["Emergency type", "Visibility V", "Hazard room", "Minutes until unsurvivable D", "Where we use it"], "Table: emergency types and what changes in the model"))

# ---- Assumptions
add(H3("E.2 Section 2 → 3. Assumptions and justifications (1.25 pages)"))
add(UL([
    "Keep the existing two-column table (Assumption | Justification). Keep the team's own rows: \"People who have already evacuated inform responders of expected occupancy\" and \"All responders remain alive\" (its justification is already written).",
    "Change the row \"Searching a room follows the random-search detection formula\" to: \"Searching a room takes door time + area ÷ (strip width × search speed) + marking time.\" Justification: \"A systematic strip search covers the floor at a steady rate; see section 5.\"",
    "Fill the empty justifications and add the missing rows, using this table (copy the justification text; Aarti adds citations where it says CITE):",
]))
add(TABLE([
    ["Hallways and stairs need no extra search time", "Firefighters see the whole corridor as they walk through it."],
    ["Walking speed is reduced by gear and smoke; stairs are slower; no elevators", "Gear and breathing apparatus slow movement by about a quarter [CITE]; people move slower in low visibility [CITE]; elevators are not used in a fire."],
    ["Room time = door time + area ÷ (strip width × search speed) + marking time", "A systematic strip search covers the floor at a steady rate."],
    ["Occupants who can leave do so once found", "Firefighters direct them to the nearest exit; it takes no firefighter time."],
    ["A firefighter carries out anyone who cannot leave, to the nearest exit and back", "Infants and some preschoolers cannot evacuate on their own [CITE]; carrying is slow (0.2 m/s) [CITE]."],
    ["Leaving delay follows a bell curve (mean 165 s, spread 71 s); people act independently", "Measured pre-evacuation delays [CITE: NIST TN 1624]."],
    ["The sweep starts 180 s after the alarm (120 s in building 2, 300 s in building 3)", "Time for firefighters to arrive and enter; building values from Alyssa's scenarios."],
    ["Smoke is one visibility value for the whole building and does not change during the sweep", "Keeps the model solvable; spreading smoke is a refinement."],
    ["Danger: 3 / 6 / 15 minutes for the hazard room, rooms within 10 m, all others", "Conditions worsen first near the hazard [CITE]."],
    ["Firefighters may split up; k searchers in one room search k times as fast", "Alarm sweeps are not interior fire attack (OSHA two-in, two-out) [CITE]."],
    ["A room takes the same time whether or not someone is found", "Simplification; finding people is counted through the urgency score."],
    ["Figure 1 offices are 6 m × 5 m with 2 people each; the hallway is 18 m long and 2 m wide", "The problem gives no dimensions; these are typical small offices."],
    ["A blocked hallway is known before the sweep and stays blocked", "Reported by dispatch or the first crew."],
    ["The best plan has the least harm, then the least time", "The purpose of a sweep is to find people; speed matters second."],
], ["Assumption", "Justification"], "Table: assumptions (add these rows)"))

# ---- Variables
add(H3("E.3 Section 3 → 4. Variables and parameters (0.75 page)"))
add(UL([
    "Replace \"[Insert Aarti's work]\" with: one sentence (\"Table N lists every parameter with its baseline value and the low and high values used in the sensitivity analysis (section 10). All values are placeholders: reasonable values we have not yet confirmed from a source.\"), then the parameter table from Part C, then the room-type table, then the notation table.",
    "To save space you may drop the columns \"Used for\" and \"Why this value\" from the parameter table in the report (keep Symbol, Meaning, Value, Low to high, Unit, Status).",
]))

# ---- Model
add(H3("E.4 Section 4 → 5. The model (2.25 pages)"))
add(UL([
    "Opening paragraph (replace the current one): the model turns a building into numbers (walking times, room times, urgency, carry-out), then finds the sweep plan with the least harm and, among those, the least time. Small buildings: try every plan (guaranteed best). Large buildings: a fast method (greedy + local search + restarts).",
    "**4.1 Urgency and harm scores:** write from D.4, D.5, D.6, D.9, D.10. FIX the broken equations: urgency is ω = κ × n ÷ D (group decision: replace p with n and m with D everywhere; p is used for a probability). Harm is H = Σ ω × C ÷ 60. Keep the existing paragraph about why a linear model was chosen. DELETE the last paragraph about the \"second sweep\" and replace it with D.8's definition of T and D.10's goal.",
    "**4.2 Analyzing building data:** finish the sentence and write from D.1 and D.2 (network, Dijkstra, speeds table).",
    "**4.3 Rescue pathing → rename \"4.3 Finding the best sweep plan\":** DELETE \"two passes\". Write from D.8, D.11, D.12, D.13, D.14, D.15 (plan timing, try every plan with the 15,120 example, fast method steps, Smith's rule with proof, lower bounds, 10% rule).",
    "**4.4 Analyzing per-room search:** write from D.3 with the room-time examples table.",
    "**4.5 Rescuing occupants:** write from D.7 (carry-out formula and the 1.589 s / 2.444 s example).",
    "Include the worked-example table below (one Figure 1 office, all steps).",
]))
add(TABLE([
    ["Share already out F", "Φ((180 − 165) ÷ 71) = Φ(0.211)", f"{F180:.4f}"],
    ["Chance still inside p", f"0.02 + 0.98 × (1 − {F180:.4f})", f"{p_of(0.02,F180):.4f}"],
    ["Expected inside n", f"2 × {p_of(0.02,F180):.4f}", f"{2*p_of(0.02,F180):.4f}"],
    ["Urgency ω", f"1 × {2*p_of(0.02,F180):.4f} ÷ 15", f"{2*p_of(0.02,F180)/15:.4f} people/min"],
    ["Room time c", "5 + 30 ÷ (1 × 2 × 0.5) + 5", "40 s"],
    ["Carry-out r, end office", "0.04 × (6.5 ÷ 0.2 + 6.5 ÷ 0.9)", "1.589 s"],
    ["Carry-out r, middle office", "0.04 × (10 ÷ 0.2 + 10 ÷ 0.9)", "2.444 s"],
], ["Quantity", "Calculation", "Value"], "Table: worked example, one Figure 1 office (2 adults, alarm only, sweep 180 s after the alarm)"))

# ---- Basic building
add(H3("E.5 Section 5 → 6. Basic building (Figure 1) (1.25 pages)"))
add(UL([
    "Delete the \"[ALYSSA]\" label under the heading (group decision: Alyssa owns section 6, not this one).",
    "Paragraph 1: the building (one floor, six 30 m² offices, three on each side of an 18 m hallway, exits at both ends, 2 people per office, alarm only, clear air, 2 firefighters). Alyssa's Building 1 sheet is exactly this layout and gives the same results.",
    "Paragraph 2: the network (insert the network table; or describe: exits EW and EE at the ends, junctions J1, J2, J3 at 5.5, 9 and 12.5 m, a 1 m stub to each door).",
    "Paragraph 3: per-room numbers (room-by-room table): room time 40 s, urgency 0.0571 each.",
    "Paragraph 4: the hand solution (hand-solution table). Fastest: some firefighter must check 3 rooms and walk at least 24 m, so T ≥ 24 ÷ 0.9 + 3 × 40 = 146.7 s; 344 of the 15,120 plans reach it. Least harm: all rooms equally urgent, so minimize the sum of finish times: FF1 from the west exit checks R1, then R4 across the hall, then R2; FF2 does the same from the east (R3, R6, R5). H = 0.518, T = 146.7 s. Putting people first costs no time here.",
    f"Paragraph 5: with carry-out the same plan gives H = {r3(best1['H'])}, T = {r1(best1['T'])} s. The computer, trying all 15,120 plans, confirms both. This ({r1(best1['T'])} s) is our answer to Requirement 2.",
    f"Paragraph 6: range: depending on search speed (0.3 to 0.8 m/s) the time is 118.5 to 212.3 s (section 10).",
    "Paragraph 7: variations: staying together vs splitting, smoke (strategy table), number of firefighters (team-size table): the 10% rule never settles in Figure 1 (each extra firefighter still cuts harm by more than 10% up to 6, because each one takes rooms off the others); we answer with the 2 firefighters the problem specifies.",
    "Figures: route map and timeline (below). Figure caption text is given under each image.",
]))
add(R.edges_table(f1)); add(R.layout_table(f1)); add(R.room_numbers(best1))
e, d, s_ = 6.5 / u, 2 / u, 5.5 / u
add(TABLE([
    ["e: exit to nearest door", "6.5 m ÷ 0.9", f"{e:.2f} s"], ["d: across the hallway", "2 m ÷ 0.9", f"{d:.2f} s"],
    ["s: end door to middle door", "5.5 m ÷ 0.9", f"{s_:.2f} s"],
    ["Finish times, one firefighter", "e + c, e + 2c + d, e + 3c + d + s", f"{e+40:.1f}, {e+80+d:.1f}, {e+120+d+s_:.1f} s"],
    ["Sum of finish times (one firefighter)", "3e + 6c + 2d + s", f"{3*e+240+2*d+s_:.1f} s"],
    ["H, no carry-out", "0.0571 × 2 × 272.2 ÷ 60", f"{nc1['H']:.3f}"], ["T, no carry-out", "24 ÷ 0.9 + 3 × 40", f"{nc1['T']:.1f} s"],
    ["H, with carry-out", "0.0571 × 2 × (3e + 6c + 2d + s + 3 r_end) ÷ 60", f"{best1['H']:.3f}"],
    ["T, with carry-out", "24 ÷ 0.9 + 3 × 40 + 2 r_end + r_mid", f"{best1['T']:.1f} s"],
], ["Step", "Calculation", "Value"], "Table: Figure 1 hand solution"))
add(R.routes_table(best1, "Table: Figure 1 least-harm plan, with carry-out (final answer)"))
add(R.routes_table(nc1, "Table: Figure 1 least-harm plan, no carry-out (matches the hand solution)"))
add(R.units_table(R.f1_units, R.f1_units_nc, "Table: Figure 1, number of firefighters"))
rows = [[r.smoke, f"{r.visibility_m:g}", f"{r.walking_speed_m_s:g}", R.num(r.H_split, 3), R.num(r.T_split_s), R.num(r.H_together, 3), R.num(r.T_together_s)]
        for r in R.f1_strat.itertuples()]
add(TABLE(rows, ["Smoke", "Visibility (m)", "Walking speed (m/s)", "H split up", "T split up (s)", "H together", "T together (s)"], "Table: Figure 1, split up vs stay together, by smoke level (2 firefighters)"))
add(IMG(fig_paths["f1_route"], "Figure N: Least-harm routes in the basic building (Figure 1), 2 firefighters. Each room is labeled with who checks it and in what order."))
add(IMG(fig_paths["f1_timeline"], "Figure N: Timeline of the Figure 1 plan: when each firefighter walks, searches and carries out."))
add(IMG(fig_paths["f1_units"], "Figure N: Harm H and time T against the number of firefighters, Figure 1."))

# ---- Other buildings
add(H3("E.6 Section 6 → 7. Applying the model: buildings 2 and 3 (3.5 to 4 pages; Requirement 3)"))
add(UL([
    "Opening paragraph: the problem requires buildings with different floors, layouts and occupants and a varying number of firefighters; building 2 has 2 floors and young children; building 3 has 4 floors, an L-shaped hallway and a lab gas leak.",
    "For EACH building write, in this order: (1) what it demonstrates; (2) layout (insert Alyssa's floor plan drawing if she has one, else our route map shows the network); (3) occupants (rooms table); (4) situation; (5) the per-room numbers and what stands out (most urgent rooms); (6) number of firefighters (team-size table + the 10% rule sentence); (7) the best plan in words (who goes where first) + route table; (8) minimum time; (9) least harm vs fastest and staying together (comparison table).",
    "Placeholder note to include once: \"Headcounts and three room-type labels in buildings 2 and 3 are our estimates (the building sheets gave none).\"",
    "Then a short closing subsection \"What the three buildings show together\" with the summary table: number of firefighters grows with people and floors; carrying infants sets building 2's minimum time; urgent-first costs little time in building 3 but a lot in building 2; splitting up always beats staying together.",
]))
for s in (b2, b3):
    n = s["n"]
    add(H3(s["name"]))
    add(UL(R.LAYOUT_TEXT[s["key"]] + [
        f"Totals: {len(s['b']['rooms'])} rooms, {s['people']} people, {s['b']['rooms'].floor.nunique()} floors. Exits: west EW and east EE, both on floor 1.",
        f"Number of firefighters: **{n}**. {s['why']}",
        f"Best plan with {n} (least harm): {R.routes_str(s['best']['routes'], s['best']['starts'])}. H = {s['best']['H']:.3f}, T = **{s['best']['T']:.1f} s**. Lower bounds H ≥ {s['best']['bounds']['H']:.3f}, T ≥ {s['best']['bounds']['T']:.1f} s.",
        f"Least harm vs fastest with 2 firefighters: harm −{100*(1-s['h2']['H']/s['f2']['H']):.0f}% for +{100*(s['h2']['T']/s['f2']['T']-1):.1f}% time.",
        f"All {n} as one team: H = {s['tog']['H']:.3f}, T = {s['tog']['T']:.1f} s, worse on both than splitting up.",
    ]))
    if s["key"] == "b2":
        add(UL([
            "What to point out: the upstairs classrooms (20 children each, most still inside 120 s after the alarm) are the most urgent rooms, more than the infant rooms, because they hold more children. The two preschool rooms (R2, R5) take the longest: about 3 of each room's 16 preschoolers must be carried, 2 per trip, 17 m each way through smoke (196 s of carrying per room). The infant rooms are only 7 m from the west exit, so carrying their 8 infants (about 3 trips) takes 135 s.",
            f"The minimum time {b2['best']['T']:.1f} s equals the lower bound, so no plan with {b2['n']} firefighters can be faster: a preschool room alone (walk in 37.8 s, room 130 s, carrying 196.4 s, walk out 37.8 s) takes 402.0 s.",
            "Rooms R1–R6 are on floor 1 (R3 kitchen is the fire); R7–R12 are on floor 2, reached only by the west stairwell (SW1–SW2).",
        ]))
    else:
        add(UL([
            "What to point out: Lab A (gas leak, R3) has the shortest time until unsurvivable (3 minutes) and is checked first; Lab B (R4), whose door is 8 m from Lab A's, counts as near (6 minutes) and is also checked first by another firefighter; the 16 one-person offices on floors 3 and 4 are low urgency and are swept later.",
            "The building uses the fast method (22 rooms); the gap to the lower bounds means the plan is good but not proven best (say this honestly).",
            "Floors: 1 warehouse + lobby; 2 labs A, B, C + chemical store; 3 and 4 offices. Two stairwells (west SW and east SE).",
        ]))
    add(R.layout_table(s["b"]))
    add(R.room_numbers(s["best"]))
    add(R.units_table(s["units"], caption=f"Table: number of firefighters, {s['name'].split(':')[0]}"))
    add(R.plans_compare(s))
    add(R.routes_table(s["best"], f"Table: route table, least-harm plan, {n} firefighters, {s['name'].split(':')[0]}"))
    k = s["key"]
    add(IMG(fig_paths[k + "_route"], f"Figure N: Least-harm routes, {s['name'].split(':')[0]}, {n} firefighters (one panel per floor; the drawing shows the hallway network, not room outlines; each room label says which firefighter checks it and in what order; a line running off the edge of a panel is a firefighter using the stairs to another floor; colors repeat after four firefighters, so read the room labels)."))
    add(IMG(fig_paths[k + "_timeline"], f"Figure N: Timeline of the {s['name'].split(':')[0]} plan."))
    add(IMG(fig_paths[k + "_units"], f"Figure N: Harm H and time T against the number of firefighters, {s['name'].split(':')[0]}."))
add(H3("All buildings together"))
add(TABLE([["Figure 1", 1, 6, 12, "none (alarm only)", 2, ", ".join(best1["starts"]), R.num(best1["H"], 3), R.num(best1["T"])]]
          + [[s["name"].split(":")[0], s["b"]["rooms"].floor.nunique(), len(s["b"]["rooms"]), s["people"], s["hazard_name"], s["n"],
              ", ".join(s["best"]["starts"]), R.num(s["best"]["H"], 3), R.num(s["best"]["T"])] for s in (b2, b3)],
          ["Building", "Floors", "Rooms", "People", "Hazard", "Firefighters", "Starting exits", "H", "T (s)"], "Table: summary of all buildings"))
add(Pp("Note on H: H values are only comparable within one building (a building with more people has a bigger H). Compare buildings by T and number of firefighters."))
add(H3("Appendix material: building networks (put in the appendix, not the main text)"))
for s in (b2, b3):
    add(R.edges_table(s["b"]).replace("Network: hallway pieces, door stubs and stairs", f"Network of {s['name'].split(':')[0]}: hallway pieces, door stubs and stairs"))

# ---- Extensions
add(H3("E.7 Section 7 → 8. Extensions (2.5 pages; Requirement 4a)"))
add(Pp("Four extensions are built. For each write three short paragraphs: what changes in the model, the result (numbers from the table), what it means. Then one paragraph listing what is not built."))
add(UL([
    "**Prioritizing high-risk areas (labs, childcare):** the urgency score (κ, D) sends firefighters to children's rooms and the hazard area first. Result: prioritizing table. Meaning: in building 3 it costs little time; in building 2 almost every room is urgent so prioritizing changes little harm but costs time.",
    "**Carrying out people who cannot leave:** formula D.7. Result: carry-out table. Meaning: carry-out barely matters in offices but dominates daycare times; it is why building 2 needs many firefighters.",
    "**Decreased visibility (smoke):** walking × 0.5 below 10 m; strip = 2 × visibility (at least 1 m). Result: Figure 1 smoke table (section 6) and the smoke table here; smoke curve figure. Meaning: dense smoke nearly doubles the time.",
    "**Fewer than optimal firefighters:** result: one-fewer table. Meaning: one firefighter fewer than recommended costs 13% more time in building 3 and 26% in building 2 (and going from 2 to 1 in the basic building costs 87%).",
    "**Non-standard layout:** building 3's L-shaped hallway with a dead-end wing, and the blocked-hallway section (12).",
    "**Not built (say so honestly, one sentence each):** fire spreading during the sweep with re-planning; communication failure between firefighters; occupants moving during the sweep; occupants unaware of the emergency (e.g. odorless gas). These go to section 11 as refinements.",
]))
rows = []
for lab, h_, f_ in [("Building 2", b2["h2"], b2["f2"]), ("Building 3", b3["h2"], b3["f2"])]:
    rows.append([lab, R.num(h_["H"], 3), R.num(h_["T"]), R.num(f_["H"], 3), R.num(f_["T"]), f"−{100*(1-h_['H']/f_['H']):.1f}%", f"+{100*(h_['T']/f_['T']-1):.1f}%"])
add(TABLE(rows, ["Building (2 firefighters)", "Least-harm H", "Least-harm T (s)", "Fastest H", "Fastest T (s)", "Harm saved", "Extra time"], "Table: prioritizing urgent rooms"))
rows = [["Figure 1 (2)", R.num(nc1["H"], 3), R.num(nc1["T"]), R.num(best1["H"], 3), R.num(best1["T"]), R.pct(100 * (best1["T"] / nc1["T"] - 1))]]
for s in (b2, b3):
    rows.append([f"{s['name'].split(':')[0]} ({s['n']})", R.num(s["nc"]["H"], 3), R.num(s["nc"]["T"]), R.num(s["best"]["H"], 3), R.num(s["best"]["T"]), R.pct(100 * (s["best"]["T"] / s["nc"]["T"] - 1))])
add(TABLE(rows, ["Building (firefighters)", "H, no carry-out", "T, no carry-out (s)", "H, with carry-out", "T, with carry-out (s)", "T change"], "Table: effect of carry-out"))
rows = []
for s in (b2, b3):
    for lab, vis, r in s["smoke"]:
        rows.append([f"{s['name'].split(':')[0]} ({s['n']})", lab, f"{vis:g}", R.num(r["H"], 3), R.num(r["T"])])
add(TABLE(rows, ["Building (firefighters)", "Smoke", "Visibility (m)", "H", "T (s)"], "Table: smoke in buildings 2 and 3"))
rows = [["Figure 1", "2 → 1", R.num(R.f1_units.iloc[0].H, 3), R.num(R.f1_units.iloc[0].T_s), R.pct(100 * (R.f1_units.iloc[0].H / R.f1_units.iloc[1].H - 1)), R.pct(100 * (R.f1_units.iloc[0].T_s / R.f1_units.iloc[1].T_s - 1))]]
for s in (b2, b3):
    rows.append([s["name"].split(":")[0], f"{s['n']} → {s['n']-1}", R.num(s["fewer"]["H"], 3), R.num(s["fewer"]["T"]), R.pct(100 * (s["fewer"]["H"] / s["best"]["H"] - 1)), R.pct(100 * (s["fewer"]["T"] / s["best"]["T"] - 1))])
add(TABLE(rows, ["Building", "Firefighters", "H with one fewer", "T with one fewer (s)", "H change", "T change"], "Table: one firefighter fewer than recommended"))
add(IMG(fig_paths["f1_smoke"], "Figure N: Sweep time T against visibility in the basic building, split up vs staying together."))

# ---- Technology
add(H3("E.8 Section 8 → 9. Technology (0.75 page; Requirement 4b)"))
add(UL([
    "One sentence intro: technology helps by changing one of the model's inputs; the sensitivity runs tell us how much.",
    "Insert the technology table. For each row write one sentence.",
    "Occupancy sensors: our basic model has no sensor input, so describe what it would do (rooms known to be empty get urgency 0 and are checked last; known-occupied rooms move up).",
    "Recommendations: building 2 (daycare/school): thermal imaging cameras (faster search in smoke) and occupancy sensors in children's rooms; building 3 (labs/offices): addressable alarm panel and gas detectors in labs (the planner knows which room is the hazard), plus door-marking tags; basic office building: radios and door marking.",
]))
def wi_val(wi, sym, setting, col):
    r = wi[(wi.symbol == sym) & (wi.setting == setting)]
    return R.pct(float(r.iloc[0][col])) if len(r) else "—"
add(TABLE([
    ["Thermal imaging camera", "faster search: v_s 0.5 → 0.8 m/s", wi_val(R.f1_wi, "v_s", "high", "H_change_pct") + " H, " + wi_val(R.f1_wi, "v_s", "high", "T_change_pct") + " T",
     wi_val(b2["wi"], "v_s", "high", "H_change_pct") + " H, " + wi_val(b2["wi"], "v_s", "high", "T_change_pct") + " T", wi_val(b3["wi"], "v_s", "high", "H_change_pct") + " H, " + wi_val(b3["wi"], "v_s", "high", "T_change_pct") + " T"],
    ["Thermal camera (wider view)", "wider strip (office 2 → 3 m; daycare 1 → 1.5 m; lab 2 → 3 m)", wi_val(R.f1_wi, "w_office", "high", "H_change_pct") + " H, " + wi_val(R.f1_wi, "w_office", "high", "T_change_pct") + " T",
     wi_val(b2["wi"], "w_daycare", "high", "H_change_pct") + " H, " + wi_val(b2["wi"], "w_daycare", "high", "T_change_pct") + " T", wi_val(b3["wi"], "w_lab", "high", "H_change_pct") + " H, " + wi_val(b3["wi"], "w_lab", "high", "T_change_pct") + " T"],
    ["Voice alarm / training (people leave sooner)", "leaving delay 165 → 89 s", wi_val(R.f1_wi, "delay_mean", "low", "H_change_pct") + " H", wi_val(b2["wi"], "delay_mean", "low", "H_change_pct") + " H", wi_val(b3["wi"], "delay_mean", "low", "H_change_pct") + " H"],
    ["Addressable alarm panel / gas detector", "the hazard room is known, so D = 3 / 6 / 15 by room", "no hazard", "kitchen set as hazard", "Lab A set as hazard; checked first"],
    ["Pre-planned routes on a tablet", "firefighters follow the computed plan", "—", "—", "—"],
    ["Radios / location tracking", "less communication failure (not modeled)", "—", "—", "—"],
    ["Digital door marking", "a verifiable all-clear; supports one search instead of two", "—", "—", "—"],
    ["Occupancy sensors", "known-empty rooms get urgency 0 (not in our model)", "—", "—", "—"],
], ["Technology", "Model input it changes", "Basic building", "Building 2", "Building 3"], "Table: technology and its effect (sensitivity runs, placeholder parameters)"))

# ---- Sensitivity
add(H3("E.9 Section 9 → 10. Sensitivity analysis (1 to 1.5 pages)"))
add(UL([
    "Paragraph 1: method (D.17).",
    "Paragraph 2: Figure 1 results (tornado charts + table): the leaving delay and the minutes until unsurvivable change H a lot but not T (they change urgency, not walking or searching); search speed and strip width change both; door and marking time about ±10%; the rest under 7%.",
    "Paragraph 3: parameters with 0% in Figure 1 and why: stair speed (no stairs), smoke factor (clear air), daycare/lab/warehouse widths and child values (all adult offices), D_origin and D_near (no hazard). They DO matter in buildings 2 and 3 (tables).",
    "Paragraph 4: what it means: the order of rooms changes little, but the times scale with search speed and strip width, so those need the best sources; H depends heavily on the leaving-delay curve and D, so H is used to compare plans for the same building and parameters, not as an absolute number.",
    f"Paragraph 5 (group decision): one source suggests up to 18% of adults need help to get out [CITE: Aarti's HSAJ source]. We keep 2% for adults (with separate values for preschoolers and infants) because 18% would mean one in six office workers must be carried; as a what-if, with 18% the basic-building sweep takes {a18['T']:.1f} s instead of {best1['T']:.1f} s (H {a18['H']:.3f} instead of {best1['H']:.3f}).",
    "Do NOT mention a \"stress test\" (it is not part of this model).",
]))
add(IMG(fig_paths["f1_wiH"], "Figure N: Sensitivity of harm H in the basic building: % change when each parameter is set to its low and high value."))
add(IMG(fig_paths["f1_wiT"], "Figure N: Sensitivity of time T in the basic building."))
add(R.whatif_table(R.f1_wi, "Table: basic building (Figure 1) sensitivity, 2 firefighters, sorted by effect on H"))
add(R.whatif_table(b2["wi"], f"Table: building 2 sensitivity ({b2['n']} firefighters), rows with any change", only_nonzero=True))
add(R.whatif_table(b3["wi"], f"Table: building 3 sensitivity ({b3['n']} firefighters), rows with any change", only_nonzero=True))
add(TABLE([[f"{r.visibility_m:g}", R.num(r.H_split, 3), R.num(r.T_split_s), R.num(r.H_together, 3), R.num(r.T_together_s)] for r in R.f1_curve.itertuples()],
          ["Visibility (m)", "H split", "T split (s)", "H together", "T together (s)"], "Table: basic building smoke curve (data behind the smoke figure)"))

# ---- SWR
add(H3("E.10 Section 10 → 11. Strengths, weaknesses, refinement (0.75 page)"))
add(UL([
    ("Strengths (each with its evidence):", [
        "Works on any building given as a spreadsheet (points, hallway pieces, rooms).",
        "Guaranteed best plan for small buildings (Figure 1: all 15,120 plans checked).",
        "The fast method matched the exact answer in 120 of 120 random tests and 80 of 80 blocked-hallway tests.",
        "The basic case can be checked by hand, and the code matches the hand solution.",
        "Handles floors, smoke, room types, carrying people out, team size and blocked hallways; comes with an interactive app.",
    ]),
    ("Weaknesses (each with the direction of its effect):", [
        "Every parameter is a placeholder.",
        "A room takes as long to search whether full or empty (overstates time in empty rooms).",
        "Carry-out uses expected trips and always returns to the same door (slightly too slow); time spent being carried through smoke is not counted as harm.",
        "Smoke and danger are fixed during the sweep; fire does not spread (optimistic).",
        "Expected values: half a person counts as half a person.",
        "Harm keeps growing after a room is already unsurvivable.",
        "Firefighters either all split up or all stay together; mixed teams (a pair for an infant room) are not modeled.",
        f"The fast method has no guarantee for big buildings; the lower bounds are loose (building 3: H {b3['best']['H']:.2f} vs bound {b3['best']['bounds']['H']:.2f}).",
        "A blockage is known in advance and is all or nothing; the outside path is a rough rectangle.",
        "No redundancy beyond door marking.",
    ]),
    "DELETE the old lines \"Nobody is found or carried out\" and \"Add rescue time\" (both are built now).",
    "Refinement: real data for search speed and strip width; spreading hazard with re-planning; a second check by a different firefighter; sensor input; mixed teams; re-planning when a blockage is found mid-sweep.",
]))

# ---- Twist
add(H3("E.11 Section 11 → 12. Twist: blocked hallway (1.5 pages)"))
add(UL([
    "Paragraph 1: the twist: a hallway piece may be blocked; what changes in the model (D.16).",
    "Paragraph 2: what \"meaningfully disrupt\" means (verdict table) and why 10% (same line as the team-size rule; smaller changes are within our parameter uncertainty), with the 3-line proof of \"no effect\".",
    "Paragraph 3: Figure 1 example with the middle piece J2–J3 blocked: the old plan is impossible (FF2 cannot reach R5 from the east any more); the new plan: FF1 R1 → R4 → R2 → R5, FF2 R3 → R6; only R5 changes firefighter and is found 44.7 s later; T +29%, H +8% → meaningful. Insert the two route maps side by side (normal and blocked).",
    "Paragraph 4: west entry EW–J1 blocked → minor. One firefighter with J2–J3 blocked → no workable plan unless walking around the outside (36 m) is allowed; then +18% T, +11% H.",
    "Paragraph 5: the scans (every piece blocked one at a time) for all three buildings: building 2's single stairwell (and the floor-2 hallway) cut off up to all 6 upstairs rooms (severe); building 3's dead-end wing pieces cut off the rooms beyond them (severe), but its two stairwells mean no whole floor is lost. Severe rows show a LOWER H only because the cut-off rooms are dropped: the people there cannot be reached, which is worse.",
    "Paragraph 6: meaning: single stairwells and dead-end wings are the weak points; recommend a second stairwell or a pre-planned outside route for children's floors.",
    "Honest note: a few scan rows show small negative changes; that means the fast method found a slightly better plan on the re-run (no guarantee for big buildings).",
]))
add(TABLE([["No effect", "the original plan never uses the piece", "best plan provably unchanged"],
           ["Minor", "the plan used it; best new plan less than 10% worse in both H and T", "small detour"],
           ["Meaningful", "best new plan at least 10% worse in H or T", "re-plan before entering"],
           ["Severe", "a room is cut off, or no workable plan exists", "need another way in"]],
          ["Verdict", "Rule", "What it means for firefighters"], "Table: what \"meaningfully disrupt\" means"))
add(R.blk_summary(R.blk, f"Table: Figure 1, J2–J3 blocked, 2 firefighters ({R.blk['verdict']})"))
rows = [[r.room, r.before_by, r.before_stop, R.num(float(r.before_done_s)), r.after_by, r.after_stop, R.num(float(r.after_done_s)), R.num(float(r.done_change_s)), "yes" if r.changed_hands else "no"] for r in R.blk["rooms"].itertuples()]
add(TABLE(rows, ["Room", "Before: by", "Before: stop", "Before: done (s)", "After: by", "After: stop", "After: done (s)", "Later by (s)", "Changed firefighter"], "Table: Figure 1, J2–J3 blocked, room by room"))
add(R.blk_summary(R.blk_w, f"Table: Figure 1, EW–J1 blocked, 2 firefighters ({R.blk_w['verdict']})"))
add(R.blk_summary(R.blk1, f"Table: Figure 1, J2–J3 blocked, 1 firefighter, walking around the outside allowed ({R.blk1['verdict']})"))
add(IMG(fig_paths["f1_route"], "Figure N (left): Figure 1 routes with nothing blocked.", 300))
add(IMG(fig_paths["f1_blk"], "Figure N (right): Figure 1 with the middle hallway piece J2–J3 blocked (red X), re-planned.", 300))
add(R.scan_table(R.f1_scan, "Table: Figure 1 scan, every hallway piece blocked (2 firefighters)"))
for s in (b2, b3):
    add(R.scan_table(s["scan"], f"Table: {s['name'].split(':')[0]} scan ({s['n']} firefighters)"))
add(IMG(fig_paths["b2_blk"], "Figure N: Building 2 with its only stairwell blocked: all of floor 2 (four classrooms, 80 children, plus the staff room and storage) is cut off."))

# ---- Conclusion
add(H3("E.12 Section 12 → 13. Conclusion (0.5 page)"))
add(UL([
    "Restate the question and our definition of best (least harm, then least time).",
    f"Findings with numbers: basic building {r1(best1['T'])} s with 2 firefighters splitting from opposite exits; building 2 needs {b2['n']} firefighters ({r1(b2['best']['T'])} s), building 3 needs {b3['n']} ({r1(b3['best']['T'])} s); urgent-first costs little time in building 3 but much more in building 2; splitting up beats staying together; one blocked stairwell can cut off a whole floor.",
    "Recommendations, one line each: split up from opposite exits; check children's rooms and rooms near the hazard first; size the team with the 10% rule; carry-out capacity (enough firefighters to carry infants) decides daycare sweeps; plan an outside route or second stairwell where there is only one.",
    "What would make it more reliable: sourced parameters (especially search speed and strip width) and the refinements in section 11.",
]))

# ---- References / appendix
add(H3("E.13 References and appendix"))
add(UL([
    "References (Aarti): add a Heading 1 \"References\" after the conclusion; Chicago style; every (Author Year) in the text must appear here.",
    "Appendix: Heading 1 \"Appendix\". A. Code: \"The model code and app are at github.com/han-z-yan/evacuation-sweep-planner\" (Han confirms the link opens). B. Building input data: the network tables for buildings 2 and 3 (from E.6 appendix material). C. Any long tables moved out of the main text to save pages.",
]))

# ---------------- PART F: FAQ ----------------
add(H2("Part F. Questions you might have (answered)"))
faq = [
    ("Why are there two Figure 1 times, 146.7 s and 152.3 s?", "146.7 s leaves out carry-out and can be checked by hand; 152.3 s includes the small expected time to carry out the 2% of adults who cannot leave. The final answer is 152.3 s; 146.7 s is shown as the hand check."),
    ("Why does the problem's \"how long\" answer use 2 firefighters if the 10% rule says more?", "The problem specifies two firefighters for the basic building. The 10% rule is used for buildings 2 and 3, where the number is ours to choose."),
    ("Why harm first?", "The point of a sweep is to find people; we would rather reach a room full of children a minute earlier than finish the whole building 10 seconds earlier."),
    ("What does H mean as a number?", "Roughly \"people-weighted minutes of waiting\". Only compare H between plans for the same building and parameters."),
    ("Why can expected people be a fraction?", "It is an average over many possible alarms (like 2.5 children per family)."),
    ("Why do classrooms come before infant rooms in building 2?", "Each classroom has 20 children who mostly have not left yet (only 120 s after the alarm), so its urgency is higher; infant rooms have 8 infants each."),
    ("Why does building 2 need 8 firefighters?", "133 people, including 16 infants who must all be carried and 32 preschoolers (about 6 of whom must be carried). The 10% rule stops at 8 because a 9th improves harm by only 5% and time by 0%."),
    ("Why is building 2's time exactly its lower bound?", "Each preschool room needs about 1.6 carry trips of 17 m each way through smoke; one firefighter doing just that room (walk in, search, carry, walk out) takes 402 s, so no number of extra firefighters can finish sooner."),
    ("What does \"fast method\" mean for the results?", "Good plans, not proven best. For Figure 1 we try every plan, so those results are exact."),
    ("Why are some blockage changes negative?", "For severe rows: cut-off rooms are dropped, so H looks lower but people are unreachable. For other rows: the fast method happened to find a slightly better plan on the re-run."),
    ("Why don't we model fire spreading or communication failure?", "Time; they are listed as refinements. Say so in sections 8 and 11."),
    ("Why no second sweep?", "We chose one systematic search plus door marking; a second check would roughly double the time. Listed as a refinement."),
    ("Where do the placeholder values come from?", "Reasonable values the team picked or found in early reading; Aarti is checking sources. Say \"placeholder\" and do not attach a citation unless Aarti adds one."),
    ("What if Han or Aarti sends new numbers?", "Replace the tables and numbers with the new ones; every explanation here stays the same."),
    ("What if a section runs long?", "Move route tables and sensitivity tables for buildings 2 and 3 to the appendix and shrink figures to 5 inches wide."),
    ("Who writes which section?", "See the TO DO tab. You only need to type; each section's owner checks its content."),
    ("What are R1, D1, J1, EW, SW1?", "IDs from the building sheets: R = room, D = door, J = junction, EW/EE = west/east exit, SW/SE = west/east stair landing (the number after is the floor)."),
    ("What is the \"visualizer app\"?", "An interactive program Han built that shows the plan on the floor plan; mention it once as a strength, nothing more."),
]
add(TABLE([[q, a] for q, a in faq], ["Question", "Answer"], "FAQ"))

# ---------------- PART G: checklist ----------------
add(H2("Part G. Final checklist before handing in"))
add(UL([
    "No \"two sweeps\", \"quick look\", \"thorough check\", \"escape route\" anywhere (use Edit → Find).",
    "No leftover tags: [CITATION], [CITE, [EDIT, [Insert, [ALYSSA], [Add.",
    "Every table has \"Table N:\" above it; every figure has \"Figure N:\" below it; numbers in order; each is mentioned in the text.",
    "Every number matches this guide (or Han's latest version).",
    "Units on every number (s, m, m/s, people per minute).",
    "Placeholders stated in section 3/4 and section 10/11.",
    "Headings use Heading 1 / Heading 2 styles; table of contents inserted and updated (right-click → Update).",
    "Page count ≤ 25 (File → Print preview shows pages), not counting the AI Use Statement.",
    "Shared with Dr. Schofer.",
]))
add("</body></html>")

open(OUT, "w", encoding="utf-8").write("".join(G))
print("wrote", OUT, f"{sum(len(x) for x in G):,} chars", len(fig_paths), "figures")
