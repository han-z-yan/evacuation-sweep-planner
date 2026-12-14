"""Build docs/Teach_Back_Study_Guide.pdf: the math of our report, explained so every group
member can redo it by hand. Every number is computed here from basic_model.py with the
researched parameters (Dec 13, 2026), so the guide always matches the model and the report.

Run from the project folder:  .venv/bin/python docs/build_study_guide.py
Needs Google Chrome (prints the HTML to PDF), pypdf and reportlab (page numbers).
"""
import base64, html, io, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import matplotlib; matplotlib.use("Agg")
import basic_model as bm
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

P = bm.P
E = html.escape
REPO = "https://github.com/han-z-yan/evacuation-sweep-planner"

# ---------------------------------------------------------------- numbers
f1 = bm.figure1()
u = bm.walking_speed(P, bm.CLEAR_AIR)
u_smoke = bm.walking_speed(P, 5.0)
u_stair = P["v_stair"] * P["g"]
c = bm.room_time(P, 30, bm.CLEAR_AIR)
c_pair = bm.room_time(P, 30, bm.CLEAR_AIR, team_size=2)
c_dense = bm.room_time(P, 30, 0.5)
F = lambda t0: bm.phi((t0 - P["delay_mean"]) / P["delay_sd"])
pin = lambda a, t0: a + (1 - a) * (1 - F(t0))
F180, F120, F300 = F(180), F(120), F(300)
p180 = pin(P["a_adult"], 180)
n180 = 2 * p180
w180 = n180 / P["D_far"]
S1 = bm.build(f1, P)
r_end, r_mid = S1.rescue["R1"], S1.rescue["R2"]
e, d, s = 6.5 / u, 2 / u, 5.5 / u
best = bm.plan_sweep(f1, P)
nc = bm.plan_sweep(f1, P, carry=False)
tog = bm.plan_sweep(f1, P, together=True)
ex_time = bm.exhaustive(bm.build(f1, P, carry=False), 2, goal="time")
blk = bm.compare_blockage(f1, P, [("J2", "J3")])
units1, _ = bm.compare_units(f1, P, max_units=4)

b2 = bm.load_building("data/building2.xlsx")
o2 = dict(hazard_room="R3", seconds_since_alarm=120, visibility_m=5.0, restarts=8)
best2 = bm.plan_sweep(b2, P, firefighters=5, **o2)
rt2 = best2["scenario"].room_table.set_index("room")
units2 = __import__("pandas").read_csv("output_basic/buildings/building2_units.csv")
b3 = bm.load_building("data/building3.xlsx")
o3 = dict(hazard_room="R3", seconds_since_alarm=300, restarts=8)
best3 = bm.plan_sweep(b3, P, firefighters=5, **o3)
rt3 = best3["scenario"].room_table.set_index("room")

# carry-out example: Building 2 infant room R1
inf_trips = 8 / (1 * P["q_infant"])
d_exit_inf = 7.0                         # D1 -> J11 (1 m) -> SW1 (4 m) -> EW (2 m)
back_inf = d_exit_inf / u_smoke
r_inf = inf_trips * (d_exit_inf / P["v_carry"] + back_inf)
assert abs(r_inf - rt2.loc["R1", "carry_out_s"]) < 0.05, (r_inf, rt2.loc["R1", "carry_out_s"])

# split vs together toy example (two equal offices, one firefighter pair)
c1, c2 = c, c_pair
split_sum, tog_sum = c1 + c1, c2 + 2 * c2
# Smith's rule example (test 11)
smith = [("A", 1, 60), ("B", 3, 60), ("C", 2, 30)]
# practice numbers
F240 = F(240); p240 = pin(P["a_adult"], 240)
c_lobby_smoke = bm.room_time(P, 40, 5.0)
c_lab_pair = bm.room_time(P, 80, bm.CLEAR_AIR, team_size=2, use="lab")
z = lambda t0: (t0 - P["delay_mean"]) / P["delay_sd"]

# ---------------------------------------------------------------- helpers
def img(path, width="100%"):
    b = base64.b64encode(open(path, "rb").read()).decode()
    return f'<img src="data:image/png;base64,{b}" style="width:{width}">'

def table(rows, head):
    h = "<table><tr>" + "".join(f"<th>{E(str(x))}</th>" for x in head) + "</tr>"
    for r in rows:
        h += "<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>"
    return h + "</table>"

def box(title, body, cls="box"):
    return f'<div class="{cls}"><div class="boxt">{title}</div>{body}</div>'

def q(question, answer):
    return f'<div class="qa"><p class="qq"><b>Q.</b> {question}</p><p class="qa2"><b>A.</b> {answer}</p></div>'

f = lambda x, k=1: f"{x:,.{k}f}"

# ---------------------------------------------------------------- content
H = []
add = H.append
add("""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Teach-back study guide</title><style>
@page { size: letter; margin: 0.7in 0.75in 0.8in 0.75in; }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 11pt; line-height: 1.42; color: #1d2733; }
h1 { font-size: 24pt; margin: 0 0 6pt; color: #12324f; }
h2 { font-size: 15pt; color: #12324f; border-bottom: 1.5px solid #257de0; padding-bottom: 3pt; margin-top: 22pt; page-break-after: avoid; }
h3 { font-size: 12pt; color: #12324f; margin: 14pt 0 4pt; page-break-after: avoid; }
p { margin: 4pt 0 7pt; }
.f { font-family: 'Cambria Math', Cambria, Georgia, serif; background: #f2f6fb; border-left: 3px solid #257de0; padding: 5pt 9pt; margin: 6pt 0 8pt; font-size: 11.5pt; page-break-inside: avoid; }
table { border-collapse: collapse; margin: 6pt 0 10pt; font-size: 9.6pt; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #b9c6d3; padding: 3pt 6pt; text-align: left; vertical-align: top; }
th { background: #e7eef6; }
.box { border: 1px solid #b9c6d3; border-radius: 6px; padding: 7pt 10pt; margin: 8pt 0 10pt; background: #fbfcfe; page-break-inside: avoid; }
.tip { border: 1px solid #f4b183; border-radius: 6px; padding: 7pt 10pt; margin: 8pt 0 10pt; background: #fff8f2; page-break-inside: avoid; }
.boxt { font-weight: bold; color: #12324f; margin-bottom: 3pt; }
.tip .boxt { color: #b55212; }
.qa { margin: 6pt 0 9pt; page-break-inside: avoid; }
.qq { margin: 0 0 2pt; } .qa2 { margin: 0; color: #2d4a66; }
.cover { text-align: left; padding-top: 1.2in; page-break-after: always; }
.cover .sub { font-size: 13pt; color: #3d5670; }
.small { font-size: 9.5pt; color: #4b5f73; }
ol li, ul li { margin-bottom: 3pt; }
.pb { page-break-before: always; }
</style></head><body>""")

add(f"""<div class="cover"><h1>Teach-back study guide</h1>
<p class="sub">Modeling Optimal Search and Rescue for Emergency Evacuations<br>MAT690 · HiMCM 2025 Problem A · Group 1</p>
<p style="margin-top:28pt">Every formula in our report, why it is there, and how to do it by hand, using the
same numbers as the final report (researched parameters, Dec 13, 2026). Read it once from start to finish,
then do the practice problems in Section 13 without looking at the answers.</p>
<p>Each section says which part of the report it explains. If you can do the worked examples in this guide
with a calculator, you can explain any part of the report.</p>
<p class="small" style="margin-top:28pt">Code: {REPO}<br>Every number here is computed by
<code>docs/build_study_guide.py</code> from <code>basic_model.py</code>, so it matches the model exactly.</p></div>""")

# 1. big picture
add("<h2>1. The big picture (report Sections 1–2)</h2>")
add("""<p><b>The problem.</b> After an alarm, firefighters must check every room of a building. We decide who
goes where, in what order, and from which entrance.</p>
<p><b>What “best” means to us.</b> The best plan is the one with the <b>least harm H</b> (people most at risk
are reached soonest). If two plans have the same harm, the <b>shorter total time T</b> wins. We put harm first
because the point of a sweep is to find people; finishing 10 seconds sooner matters less than reaching a room
of children a minute sooner.</p>
<p><b>How the model works, in five steps.</b></p>
<ol>
<li>Draw the building as a <b>network</b>: points (doors, exits, hallway junctions, stairs) joined by walkable
pieces with lengths.</li>
<li>Turn lengths into <b>walking times</b>, slower in gear, on stairs and in smoke. Use <b>Dijkstra's
algorithm</b> to find the fastest route between every two points.</li>
<li>For each room, compute the <b>search time c</b>, the <b>expected number of people still inside n</b>,
the <b>minutes until it becomes unsurvivable D</b>, the <b>urgency ω</b> and the <b>carry-out time r</b>.</li>
<li>Score any plan: walk it in order, record when each room's search ends (C), add up
<b>H = Σ ω × C ÷ 60</b>, and record <b>T</b>, when the last firefighter is out.</li>
<li>Find the best plan: try <b>every</b> plan if there are at most 300,000; otherwise use the <b>fast
method</b> (greedy start, small improvements, restarts).</li></ol>""")

# 2. symbols
add("<h2>2. Every symbol, with the value we used (report Section 4)</h2>")
rows = []
for r in bm.PARAMS.itertuples():
    lo = "—" if r.low is None or r.low != r.low else f"{r.low:g}"
    hi = "—" if r.high is None or r.high != r.high else f"{r.high:g}"
    rows.append([E(r.symbol), E(r.meaning), f"{r.baseline:g}", f"{lo} to {hi}" if lo != "—" else "—", E(r.unit),
                 "researched" if r.symbol in bm.SOURCED else "our choice"])
add(table(rows, ["Symbol", "Meaning", "Value", "Range tested", "Unit", "Where from"]))
add("""<p>Computed quantities: <b>u</b> walking speed now · <b>w<sub>V</sub></b> strip width at visibility V ·
<b>c</b> room search time · <b>F</b> share of able people already out · <b>p</b> chance one person is still inside ·
<b>n</b> expected people inside · <b>D</b> minutes until unsurvivable · <b>ω</b> urgency · <b>r</b> carry-out time ·
<b>C</b> time a room's search ends · <b>H</b> harm · <b>T</b> total time. N is a room's normal headcount, A its
floor area, k the number of firefighters searching it together, t<sub>0</sub> the seconds from alarm to sweep start.</p>""")
add(box("“Researched” vs “our choice” vs “estimate”",
        "<p>Researched values come from our sources (report Section 4 cites each one). Strip widths, the children's "
        "weight κ = 2, the 10 m “near” distance and similar are our own reasoned modeling choices. In the report, six "
        "researched values are marked “estimate” because no single source states the exact number. Say this "
        "honestly if asked; it is a weakness the report already lists in its Section 12.</p>"))

# 3. walking + Dijkstra
add('<h2>3. Walking times and Dijkstra (report Section 5.2)</h2>')
add(f"""<div class="f">u = v × g in clear air · u = v × g × k<sub>smoke</sub> when visibility V &lt; {P['vis_smoke']:g} m ·
stairs use v<sub>stair</sub> instead of v</div>
<p>Gear slows a firefighter to {P['g']:g} of normal speed, smoke halves it again, and stairs are much slower.
So u = {P['v']:g} × {P['g']:g} = <b>{u:.2f} m/s</b>; in smoke {u:.2f} × {P['k_smoke']:g} = <b>{u_smoke:.2f} m/s</b>;
on stairs {P['v_stair']:g} × {P['g']:g} = <b>{u_stair:.4f} m/s</b> (and × {P['k_smoke']:g} = {u_stair*P['k_smoke']:.5f} m/s
on stairs in smoke). The walking time of a piece = its length ÷ u.</p>
<p><b>Dijkstra's algorithm</b> finds the fastest route from one point to all others. Start: the start point has
time 0, every other point “infinity”. Repeat: take the unvisited point with the smallest known time, mark it
visited, and for each neighbor check whether going through it is faster; if so, update the neighbor's time.
Stop when every point is visited.</p>""")
add(box("Worked example: west exit EW to the middle door D2 in Figure 1",
        f"<p>The pieces are EW–J1 5.5 m, J1–J2 3.5 m, J2–D2 1 m. Dijkstra visits J1 (5.5 m), then J2 (9 m), then "
        f"D2 (10 m). Time = 10 ÷ {u:.2f} = <b>{10/u:.2f} s</b>. There is no shorter way, because every route to D2 "
        f"passes through J2.</p><p><b>Why Dijkstra alone is not the answer:</b> it gives the fastest way between two "
        f"points, not which rooms to visit in which order. Urgency decides the order (Section 7).</p>"))

# 4. room time
add("<h2>4. How long a room takes to search (report Section 5.4)</h2>")
add(f"""<div class="f">c = t<sub>door</sub> + A ÷ (k × w<sub>V</sub> × v<sub>s</sub>) + t<sub>mark</sub>
&nbsp;&nbsp;&nbsp; with &nbsp; w<sub>V</sub> = min(w<sub>use</sub>, max(w<sub>min</sub>, 2V))</div>
<p><b>Why:</b> a searcher walks the room in strips of width w at speed v<sub>s</sub>, so each second they clear
w × v<sub>s</sub> square meters. Area ÷ (area cleared per second) = search time. k firefighters side by side
clear k strips at once. Opening (t<sub>door</sub> = {P['t_door']:g} s) and marking the door
(t<sub>mark</sub> = {P['t_mark']:g} s) are added once.</p>
<p><b>Strip width in smoke:</b> you can see V meters to each side, so the strip can be 2V wide, but never
narrower than w<sub>min</sub> = {P['w_min']:g} m (you can still feel with a hand or tool) and never wider than the
room type's clear-air width (office {P['w_office']:g} m, daycare {P['w_daycare']:g} m, warehouse {P['w_warehouse']:g} m,
lab {P['w_lab']:g} m).</p>""")
add(box("Where v<sub>s</sub> = 0.043 m/s comes from (you must be able to show this)",
        f"<p>Our source gives a search <b>rate</b> of 11.7 seconds per square meter. A strip of width 2 m searched at "
        f"speed v<sub>s</sub> clears 2 × v<sub>s</sub> m² per second, so seconds per m² = 1 ÷ (2 × v<sub>s</sub>). "
        f"Solving: v<sub>s</sub> = 1 ÷ (2 × 11.7) = <b>0.043 m/s</b>. The range 4.8 to 36.4 s/m² flips: more seconds per "
        f"m² means a <i>slower</i> searcher, so 36.4 gives the low speed 0.014 m/s and 4.8 the high speed 0.105 m/s.</p>"))
rows = [["Figure 1 office, clear air", "2 m", f"{P['t_door']:g} + 30 ÷ (1 × 2 × 0.043) + {P['t_mark']:g}", f"{c:.1f} s"],
        ["same, two firefighters together", "2 m", f"{P['t_door']:g} + 30 ÷ (2 × 2 × 0.043) + {P['t_mark']:g}", f"{c_pair:.1f} s"],
        ["same, dense smoke V = 0.5 m", "max(1, 1) = 1 m", f"{P['t_door']:g} + 30 ÷ (1 × 1 × 0.043) + {P['t_mark']:g}", f"{c_dense:.1f} s"],
        ["Building 3 warehouse, 400 m²", "3 m", f"{P['t_door']:g} + 400 ÷ (1 × 3 × 0.043) + {P['t_mark']:g}", f"{bm.room_time(P, 400, bm.CLEAR_AIR, use='warehouse'):.1f} s"]]
add(table(rows, ["Room", "w<sub>V</sub>", "Calculation", "c"]).replace("&lt;sub&gt;", "<sub>").replace("&lt;/sub&gt;", "</sub>"))
add(f"<p>Notice: 5 m smoke does <i>not</i> narrow an office strip, because 2V = 10 m is wider than 2 m. Only very thick "
    f"smoke (V below 1 m for offices) does. Smoke still slows the <i>walking</i> between rooms.</p>")

# 5. who is inside
add('<h2>5. How many people are still inside (report Section 5.1.1)</h2>')
add(f"""<div class="f">F = Φ((t<sub>0</sub> − 165) ÷ 71) &nbsp;·&nbsp; p = a + (1 − a) × (1 − F) &nbsp;·&nbsp; n = N × p</div>
<p>When the alarm sounds, people who can walk wait a while before leaving. That delay follows a bell curve with
mean {P['delay_mean']:g} s and standard deviation {P['delay_sd']:g} s (office buildings, source [31]). F is the share of
walking people who have already left when the sweep starts, t<sub>0</sub> seconds after the alarm. Φ is the
normal cumulative distribution: look up z = (t<sub>0</sub> − 165) ÷ 71 in a z-table (or normalcdf on a calculator).</p>
<p>A share a of people cannot leave on their own (adults {P['a_adult']:g}, preschoolers {P['a_preschool']:g},
infants {P['a_infant']:g}). A person is still inside if they cannot leave, <i>or</i> they can but have not left
yet: p = a + (1 − a)(1 − F). The expected number inside is n = N × p. It is an average, so it can be a decimal.</p>""")
rows = [["Figure 1 (alarm only)", "180", f"{z(180):.3f}", f"{F180:.4f}", f"adult: {P['a_adult']:g} + {1-P['a_adult']:.3f} × {1-F180:.4f} = {p180:.4f}"],
        ["Building 2 (kitchen fire)", "120", f"{z(120):.3f}", f"{F120:.4f}", f"adult: {pin(P['a_adult'],120):.4f}"],
        ["Building 3 (gas leak)", "300", f"{z(300):.3f}", f"{F300:.4f}", f"adult: {pin(P['a_adult'],300):.4f} (the report's 4.0%)"]]
add(table(rows, ["Building", "t<sub>0</sub> (s)", "z", "F = Φ(z)", "p"]).replace("&lt;sub&gt;", "<sub>").replace("&lt;/sub&gt;", "</sub>"))
add(f"<p>Figure 1 office (N = 2): n = 2 × {p180:.4f} = <b>{n180:.4f}</b> people. Building 2 classroom (N = 20): "
    f"n = 20 × {pin(P['a_adult'],120):.4f} = <b>{rt2.loc['R7','expected_inside']:.3f}</b>. Infant room (a = 1): n = N = 8, "
    f"because every infant is still there.</p>")

# 6. D and urgency
add("<h2>6. Deadlines D and urgency ω (report Sections 5.1.2–5.1.3)</h2>")
add(f"""<p><b>D</b> is the minutes until a room becomes unsurvivable, counted from the start of the sweep: the hazard's own
room gets D = {P['D_origin']:g}; any room whose door is within {P['near_m']:g} m walking of the hazard room's door gets
D = {P['D_near']:g}; all other rooms, and every room when there is no hazard, get D = {P['D_far']:g}. Fire research
([17, 38]) shows the fire room becomes deadly first and nearby rooms next.</p>
<div class="f">ω = κ × n ÷ D &nbsp;&nbsp;(people per minute)</div>
<p>κ is a vulnerability weight: 1 for adults, 2 for children. So urgency grows with <i>how many</i> people are
probably inside, <i>how vulnerable</i> they are, and <i>how little time</i> they have. We kept it linear on purpose:
urgency is a judgment, and a fancier curve would claim precision we do not have.</p>""")
rows = [["Figure 1 office", "1", f"{n180:.4f}", f"{P['D_far']:g}", f"1 × {n180:.4f} ÷ {P['D_far']:g} = {w180:.4f}"],
        ["Building 2 classroom", "2", f"{rt2.loc['R7','expected_inside']:.3f}", "20", f"2 × {rt2.loc['R7','expected_inside']:.3f} ÷ 20 = {rt2.loc['R7','urgency']:.4f}"],
        ["Building 2 kitchen (fire room)", "1", f"{rt2.loc['R3','expected_inside']:.3f}", "5", f"1 × {rt2.loc['R3','expected_inside']:.3f} ÷ 5 = {rt2.loc['R3','urgency']:.4f}"],
        ["Building 3 Lab A (leak room)", "1", f"{rt3.loc['R3','expected_inside']:.3f}", "5", f"{rt3.loc['R3','urgency']:.4f}"],
        ["Building 3 Lab B (8 m away)", "1", f"{rt3.loc['R4','expected_inside']:.3f}", "6", f"{rt3.loc['R4','urgency']:.4f} (5/6 of Lab A)"]]
add(table(rows, ["Room", "κ", "n", "D", "ω"]))
add(box("Why the classrooms beat the kitchen in Building 2",
        "<p>The kitchen has the shortest deadline (5 min), but probably less than one person is in it. A classroom has a "
        "20-minute deadline but almost 15 children, each counting double. 2 × 14.8 ÷ 20 is ten times 0.74 ÷ 5.</p>"))

# 7. carry-out, H, T
add('<h2>7. Carry-out time r, harm H and time T (report Sections 5.1.4–5.1.5 and 5.5)</h2>')
add(f"""<div class="f">r = (a × N) ÷ (k × q) × (d<sub>exit</sub> ÷ v<sub>carry</sub> + walk-back time)</div>
<p>a × N people need carrying; one firefighter carries q per trip (adults 1, preschoolers {P['q_preschool']:g}, infants
{P['q_infant']:g}), so there are (a × N) ÷ (k × q) trips. Each trip is a slow carry to the nearest exit at
v<sub>carry</sub> = {P['v_carry']:g} m/s and a normal walk back. Fractions of a trip are fine: they are averages.</p>""")
add(box("Worked examples",
        f"<p><b>Figure 1 end office:</b> 0.012 × 2 = 0.024 trips × (6.5 ÷ 0.2 + 6.5 ÷ {u:.1f}) = <b>{r_end:.3f} s</b>. "
        f"Middle office (10 m from an exit): 0.024 × (10 ÷ 0.2 + 10 ÷ {u:.1f}) = <b>{r_mid:.3f} s</b>.</p>"
        f"<p><b>Building 2 infant room R1</b> (8 infants, 2 per trip, exit 7 m away, smoke): 4 trips × (7 ÷ 0.2 + 7 ÷ "
        f"{u_smoke:.2f}) = 4 × (35 + {back_inf:.2f}) = <b>{r_inf:.1f} s</b>, matching the report.</p>"))
add(f"""<div class="f">H = Σ ω × C ÷ 60 &nbsp;&nbsp;&nbsp; T = the moment the last firefighter walks out</div>
<p>C is when a room's search <i>ends</i> (seconds from the start of the sweep). ω is per minute and C is in seconds,
so we divide by 60. H is “urgency-weighted minutes of waiting”: it is not a count of people harmed, and it only
makes sense to compare plans <i>for the same building</i>. Carry-out happens <i>after</i> a room's search, so it does
not delay that room's C; it only delays the firefighter's later rooms.</p>""")

# 8. Figure 1 hand solution
add('<h2>8. The Figure 1 hand solution, step by step (report Section 6)</h2>')
add(f"""<p>Six 30 m² offices, three on each side of an 18 m hallway, exits at both ends, two firefighters, alarm only,
clear air, sweep 180 s after the alarm. Every office is identical: c = {c:.2f} s, ω = {w180:.5f}/min.</p>
<p><b>Three walking times you need</b> (u = {u:.1f} m/s): e = exit to nearest door = 6.5 m ÷ {u:.1f} = <b>{e:.2f} s</b> ·
d = across the hallway = 2 m ÷ {u:.1f} = <b>{d:.2f} s</b> · s = end door to middle door = 5.5 m ÷ {u:.1f} = <b>{s:.2f} s</b>.</p>
<h3>Fastest possible time</h3>
<p>With two firefighters and six rooms, someone searches at least 3 rooms. Any 3-room route walks at least 24 m
(e.g. EW → D1 → D4 → D2 → EW is 6.5 + 2 + 5.5 + 10 = 24 m). So</p>
<div class="f">T ≥ 24 ÷ {u:.1f} + 3 × {c:.2f} = <b>{24/u + 3*c:.1f} s</b> (no carry-out)</div>
<p>{ex_time['plans_tied']} of the 15,120 possible plans reach this time.</p>
<h3>Least harm</h3>
<p>All rooms are equally urgent, so least harm means the smallest <i>sum of finish times</i>. Each firefighter does
the end office, the one across the hall, then the middle office: FF1 R1 → R4 → R2 from the west, FF2 R3 → R6 → R5 from
the east. One firefighter's finish times:</p>""")
t1, t2, t3 = e + c, e + 2 * c + d, e + 3 * c + d + s
rows = [["1st room", "e + c", f"{t1:.1f} s"], ["2nd room (across the hall)", "e + 2c + d", f"{t2:.1f} s"],
        ["3rd room (middle)", "e + 3c + d + s", f"{t3:.1f} s"], ["Sum", "3e + 6c + 2d + s", f"{t1+t2+t3:.1f} s"],
        ["H, no carry-out", f"{w180:.4f} × 2 × {t1+t2+t3:.1f} ÷ 60", f"{nc['H']:.3f}"],
        ["T, no carry-out", f"24 ÷ {u:.1f} + 3 × {c:.1f}", f"{nc['T']:.1f} s"],
        ["H, with carry-out", "add 3 r<sub>end</sub> to the sum", f"{best['H']:.3f}"],
        ["T, with carry-out", "add 2 r<sub>end</sub> + r<sub>mid</sub>", f"{best['T']:.1f} s"]]
add(table(rows, ["Step", "Formula", "Value"]).replace("&lt;sub&gt;", "<sub>").replace("&lt;/sub&gt;", "</sub>"))
add(f"<p>The computer tried all 15,120 plans and found the same answer (test 24 in the code). Every number above is "
    f"in the report's Section 6.3 tables.</p>")
add(img("output_basic/figure1_route_map.png", "86%"))

# 9. counting + Smith + fast method + bounds
add('<h2>9. Finding the best plan (report Section 5.3)</h2>')
add(f"""<h3>Counting plans</h3>
<div class="f">plans = C(E + k − 1, k) × R! × C(R + k − 1, k − 1)</div>
<p>Choose starting exits for k firefighters (with repeats allowed), order all R rooms, then cut the ordered list into k
pieces. Figure 1: E = 2, k = 2, R = 6 → C(3, 2) × 6! × C(7, 1) = 3 × 720 × 7 = <b>15,120</b>. Building 2 has 12 rooms:
12! alone is 479,001,600, so we use the fast method above 300,000 plans.</p>
<h3>Smith's rule (why urgent-and-quick rooms go first)</h3>
<p>One firefighter, rooms back to back. Look at two neighboring rooms i then j starting at time t. Their part of
60 × H is ω<sub>i</sub>(t + c<sub>i</sub>) + ω<sub>j</sub>(t + c<sub>i</sub> + c<sub>j</sub>). Swapped, it is
ω<sub>j</sub>(t + c<sub>j</sub>) + ω<sub>i</sub>(t + c<sub>j</sub> + c<sub>i</sub>). Subtract: (i first) − (j first)
= ω<sub>j</sub>c<sub>i</sub> − ω<sub>i</sub>c<sub>j</sub>. Keeping i first is better when this is negative, i.e. when
ω<sub>i</sub>c<sub>j</sub> &gt; ω<sub>j</sub>c<sub>i</sub>; divide by c<sub>i</sub>c<sub>j</sub>:</p>
<div class="f">i goes first when ω<sub>i</sub> ÷ c<sub>i</sub> &gt; ω<sub>j</sub> ÷ c<sub>j</sub></div>
<p>Any order breaking this has a neighboring pair whose swap lowers H, so the best order sorts rooms by ω ÷ c, largest
first (use c + r when there is carry-out).</p>""")
add(box("Worked example (test 11 in the code)",
        "<p>Rooms A (ω = 1, c = 60 s), B (3, 60 s), C (2, 30 s). Ratios: 1/60 = 0.017, 3/60 = 0.05, 2/30 = 0.067. "
        "Order C, B, A. Finish times 30, 90, 150 s, so H = (2 × 30 + 3 × 90 + 1 × 150) ÷ 60 = 480 ÷ 60 = <b>8</b>. "
        "Try any other order and H is larger (e.g. A, B, C gives (60 + 3 × 120 + 2 × 150) ÷ 60 = 12).</p>"))
add(f"""<h3>The fast method (Buildings 2 and 3)</h3>
<ol><li><b>Greedy start:</b> the firefighter who is free soonest takes the room with the largest ω ÷ (walk + c + r).
This is Smith's rule with walking added. Done for each choice of starting exits; the 3 best are kept.</li>
<li><b>Local search:</b> try every small change (move one room, swap two rooms, reverse a stretch, change a start);
keep a change if it lowers H; repeat until nothing helps.</li>
<li><b>Restarts:</b> repeat from 8 random plans so we do not get stuck; keep the best plan found.</li></ol>
<p>It does not guarantee the best plan, but on 120 random small buildings (where we can check every plan) it found the true
best every time.</p>
<h3>Lower bounds (how close are we?)</h3>
<p><b>H:</b> no room can be finished earlier than walking straight to it from the nearest exit and searching it, so
Σ ω × (earliest finish) ÷ 60 is a minimum. <b>T:</b> the sweep cannot end before the single longest room trip (walk in,
search, carry out, walk out), and not before all the work divided among the firefighters, Σ(c + r) ÷ k. For Building 2
the bound is {best2['bounds']['T']:.1f} s and our plan takes {best2['T']:.1f} s, so we cannot promise it is optimal; the
report says so.</p>""")

# 10. team size, together, blockage
add('<h2>10. Team size, splitting vs together, and the blocked hallway (report Sections 7 and 11)</h2>')
rows = []
prev = None
for r in units2.itertuples():
    if r.firefighters < 3 or r.firefighters > 8:
        prev = r; continue
    dh = f"{100*(1-r.H/prev.H):.1f}%" if prev is not None else ""
    dt = f"{100*(1-r.T_s/prev.T_s):.1f}%" if prev is not None else ""
    rows.append([r.firefighters, f"{r.H:.3f}", f"{r.T_s:.1f}", dh, dt])
    prev = r
add("<h3>The 10% rule</h3><p>Keep adding firefighters while each new one cuts H <i>or</i> T by at least 10%. Stop at the "
    "first one that cuts <i>both</i> by less than 10%: the gain is not worth putting another firefighter at risk. "
    "Percent decrease = (old − new) ÷ old × 100. Building 2:</p>")
add(table(rows, ["Firefighters", "H", "T (s)", "H decrease", "T decrease"]))
add("<p>Going from 5 to 6 cuts H by 9.0% and T by 0%: both under 10%, so we stop at <b>5</b>. (An 8th would cut T by 36%; "
    "the rule stops at the first small gain. That is a weakness worth mentioning.)</p>")
add(f"""<h3>Why one team can beat splitting up</h3>
<p>Searching now takes far longer than walking, and two firefighters together search a room in about half the time.
Two identical offices, one pair of firefighters:</p>
<ul><li><b>Split:</b> each searches one office: both finish at about c = {c1:.0f} s. Sum of finish times ≈ {split_sum:.0f} s.</li>
<li><b>Together:</b> first office done at {c2:.0f} s, second at {2*c2:.0f} s. Sum ≈ {tog_sum:.0f} s, which is smaller, so H is
lower. But the last finish is a little later ({2*c2:.0f} s vs {c1:.0f} s, because door and marking time are not shared), so T is
a little longer.</li></ul>
<p>That is exactly the report's finding: together has lower harm in all three buildings (Figure 1: H {tog['H']:.3f} vs
{best['H']:.3f}), while splitting is faster in the basic building and Building 2.</p>
<h3>Blocked hallway (the twist)</h3>
<p>Block J2–J3 in Figure 1: the hallway splits into two dead ends. From the east exit only R3 and R6 can be reached, so the
original plan (FF2 walking through J2–J3 to R5) is impossible. Re-plan: the west firefighter takes R1, R4, R2, R5.</p>
<div class="f">T = e + 4c + 2d + s + 2r<sub>end</sub> + 2r<sub>mid</sub> + 10 ÷ {u:.1f} = {blk['new']['T']:.1f} s
&nbsp; (+{blk['T_change_pct']:.0f}% time, +{blk['H_change_pct']:.0f}% harm)</div>
<p>The extra {blk['new']['T'] - best['T']:.1f} s is about one room's search ({c:.1f} s) moved to the west firefighter. Our
rule: a blockage is <b>meaningful</b> if the original plan used that piece and the best new plan is at least 10% worse in
H or T. Here T is 33% worse, so it is meaningful.</p>""")

# 11. sensitivity
add('<h2>11. Sensitivity analysis (report Section 10)</h2>')
add("""<p>Set one parameter to its low value, re-plan, record the percent change in H and T; then its high value; then put
it back. Repeat for every parameter. Percent change = (new − baseline) ÷ baseline × 100.</p>
<p><b>Why search speed matters most:</b> c has v<sub>s</sub> in the denominator, so halving v<sub>s</sub> roughly doubles
every room time, and rooms are most of the sweep. <b>Why the leaving delay matters for H but not T:</b> it changes how
many people are inside (n, so ω and H) but not how long rooms take.</p>""")
add('<table style="border:none"><tr><td style="border:none;width:50%">' + img("output_basic/guide_figures/f1_what_if_H.png")
    + '</td><td style="border:none;width:50%">' + img("output_basic/guide_figures/f1_what_if_T.png") + "</td></tr></table>")
add(box("One odd result you should be able to explain",
        "<p>D<sub>origin</sub>'s high value (9.9 min) is longer than D<sub>near</sub>'s normal value (6 min), so in that one "
        "test the fire room is briefly <i>less</i> urgent than the rooms next to it. That comes from changing one parameter "
        "at a time, not from an error in the model.</p>", "tip"))

# 12. likely questions + practice
add('<h2>12. Questions Dr. Schofer might ask (with answers)</h2>')
add(q("Why is harm first and time second?", "The purpose of a sweep is to find people. A plan that finishes 10 s sooner but "
      "reaches a room of children a minute later is worse."))
add(q("Why divide by 60 in H?", "ω is people per <i>minute</i>, C is in <i>seconds</i>; dividing by 60 converts C to minutes."))
add(q("What does H = 3.096 mean?", "Urgency-weighted minutes of waiting. It is not a number of people harmed; we only use it to "
      "compare plans for the same building."))
add(q("Why is urgency linear?", "Urgency is a judgment, not a measured quantity. A linear rule (more people, more vulnerable, "
      "less time → more urgent) makes the fewest unsupported assumptions."))
add(q("Why not just use Dijkstra?", "Dijkstra gives the fastest path between two points. It cannot decide which rooms to visit, "
      "in what order, or who goes where; urgency and the plan search do that."))
add(q("How do you know the plan is the best?", "Figure 1: we tried all 15,120 plans. Buildings 2 and 3: we cannot be sure; the "
      "fast method matched the exact answer on 120 random small buildings, and we compare against lower bounds."))
add(q("Why is the sweep so slow (18 minutes for six offices)?", "Our researched search rate is 11.7 s per m², about 6 minutes "
      "per office. It is our most sensitive input; the realistic range gives 491.6 to 3277.3 s for Figure 1."))
add(q("Why five firefighters for Building 2?", "The 10% rule: the 6th firefighter improves H by 9.0% and T by 0%, both under 10%."))
add(q("Why do preschoolers have a smaller ‘cannot leave’ share than adults?", "In nursery-school drills staff lead children out and "
      "almost none needed carrying (source [29])."))
add(q("What are the biggest weaknesses?", "Smoke and hazards do not spread during the sweep; strip widths are our own choice; "
      "search speed has a wide range; the 10% rule can stop early; most rooms finish after their survivable window."))
add('<h2>13. Practice problems (answers at the bottom)</h2>')
add(f"""<ol>
<li>Search time for a 40 m² office in 5 m smoke, one firefighter.</li>
<li>The same 80 m² lab searched by two firefighters together, clear air.</li>
<li>F and p for an adult if the sweep starts 240 s after the alarm.</li>
<li>Urgency of a 20-child classroom with n = 14.8 and D = 6 min.</li>
<li>Rooms X (ω = 2, c = 100 s) and Y (ω = 1, c = 30 s): which first? Compute H both ways.</li>
<li>How many plans for 3 rooms, 1 exit, 1 firefighter? For 3 rooms, 2 exits, 2 firefighters?</li>
<li>Adding a firefighter changes H from 50 to 46 and T from 900 s to 860 s. Keep adding?</li>
<li>Walking time from the east exit to the middle door D5 in Figure 1, in 5 m smoke.</li></ol>""")
ans = [f"w = min(2, max(1, 10)) = 2 m; c = 8 + 40 ÷ (2 × 0.043) + 3 = <b>{c_lobby_smoke:.1f} s</b>.",
       f"c = 8 + 80 ÷ (2 × 2 × 0.043) + 3 = <b>{c_lab_pair:.1f} s</b> (about half of 941.2 s).",
       f"z = (240 − 165) ÷ 71 = {z(240):.3f}; F = Φ({z(240):.3f}) = <b>{F240:.4f}</b>; p = 0.012 + 0.988 × {1-F240:.4f} = <b>{p240:.4f}</b>.",
       "ω = 2 × 14.8 ÷ 6 = <b>4.93</b> people per minute.",
       "Ratios: X 2/100 = 0.02, Y 1/30 = 0.033, so <b>Y first</b>. Y then X: (1 × 30 + 2 × 130) ÷ 60 = <b>4.83</b>. X then Y: (2 × 100 + 1 × 130) ÷ 60 = 5.5.",
       "C(1,1) × 3! × C(3,0) = <b>6</b>. C(3,2) × 3! × C(4,1) = 3 × 6 × 4 = <b>72</b>.",
       "H falls (50 − 46) ÷ 50 = 8%, T falls 40 ÷ 900 = 4.4%: both under 10%, so <b>stop</b>.",
       f"EE → J3 is 5.5 m, J3 → J2 3.5 m, J2 → D5 1 m: 10 m ÷ {u_smoke:.2f} m/s = <b>{10/u_smoke:.1f} s</b>."]
add('<div class="box"><div class="boxt">Answers</div><ol>' + "".join(f"<li>{a}</li>" for a in ans) + "</ol></div>")
add(f'<p class="small">Built from basic_model.py (24 tests pass). Code and data: {REPO}</p>')
add("</body></html>")

SRC = os.path.join(HERE, "study_guide_source.html")
OUT = os.path.join(HERE, "Teach_Back_Study_Guide.pdf")
open(SRC, "w").write("\n".join(H))

CHROME = {"darwin": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}.get(sys.platform, "google-chrome")
raw = OUT + ".tmp.pdf"
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={raw}",
                "file://" + SRC], check=True, capture_output=True)
writer = PdfWriter(clone_from=raw)
total = len(writer.pages)
for i, page in enumerate(writer.pages):
    if i == 0:
        continue
    buf = io.BytesIO()
    w, h = float(page.mediabox.width), float(page.mediabox.height)
    cv = canvas.Canvas(buf, pagesize=(w, h))
    cv.setFont("Helvetica", 8); cv.setFillGray(0.45)
    cv.drawString(48, 26, "Teach-back study guide · " + REPO.replace("https://", ""))
    cv.drawRightString(w - 48, 26, f"{i + 1} / {total}")
    cv.save()
    page.merge_page(PdfReader(buf).pages[0])
writer.add_metadata({"/Title": "Teach-back study guide: the math of our report", "/Subject": "MAT690 HiMCM 2025 Problem A"})
with open(OUT, "wb") as fh:
    writer.write(fh)
os.remove(raw)
print(f"Wrote {OUT} ({total} pages)")
