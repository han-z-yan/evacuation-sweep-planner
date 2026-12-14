"""Every number the Main Document needs, recomputed with Person 1's researched
parameters (Dec 13, 2026). Writes docs/new_results_2026-12-13.md (old -> new, by
report section) and output_basic/new_results.json (the same numbers, for checking).

Run: .venv/bin/python make_new_results.py   (about 3 minutes; it reruns everything
in make_report_outline.py first)."""
import json, math, os, sys
sys.argv = [sys.argv[0], "/private/tmp/report_outline_unused.html"]
sys.path.insert(0, "/Users/hanyan/Desktop/MAT690-Problem-A")
os.chdir("/Users/hanyan/Desktop/MAT690-Problem-A")
import matplotlib; matplotlib.use("Agg")
import pandas as pd
import basic_model as bm
import make_report_outline as R

P = bm.P
f1, b2, b3 = R.f1, R.STANDINS[0], R.STANDINS[1]
J = {}           # every number, for the JSON file
L = []           # the markdown lines


def line(s=""):
    L.append(s)


def f(x, d=1):
    return "no workable plan" if isinstance(x, float) and math.isinf(x) else f"{x:,.{d}f}"


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(out)


def pct(new, old):
    return 100 * (new / old - 1)


# ---------------- Figure 1 ----------------
best, nc = R.f1_best, R.f1_nc
S1 = best["scenario"]
u = bm.walking_speed(P, bm.CLEAR_AIR)
c_office = bm.room_time(P, 30, bm.CLEAR_AIR)
F180 = bm.phi((180 - P["delay_mean"]) / P["delay_sd"])
p180 = P["a_adult"] + (1 - P["a_adult"]) * (1 - F180)
n180 = 2 * p180
w180 = n180 / P["D_far"]
r_end, r_mid = S1.rescue["R1"], S1.rescue["R2"]
e, d, s_ = 6.5 / u, 2 / u, 5.5 / u
ex_time = bm.exhaustive(bm.build(f1, P, carry=False), 2, goal="time")
tog = bm.plan_sweep(f1, P, together=True)
J["figure1"] = dict(T=best["T"], H=best["H"], T_nc=nc["T"], H_nc=nc["H"], T_together=tog["T"], H_together=tog["H"],
                    c=c_office, F=F180, p=p180, n=n180, omega=w180, r_end=r_end, r_mid=r_mid,
                    ties=ex_time["plans_tied"], checked=ex_time["plans_checked"])

# search-speed range for Figure 1 (section 6 last paragraph)
wi1 = R.f1_wi.set_index(["symbol", "setting"])
vs_lo_T, vs_hi_T = wi1.loc[("v_s", "low"), "T_s"], wi1.loc[("v_s", "high"), "T_s"]

line("# New results with Person 1's researched parameters (Dec 13, 2026)")
line()
line("All numbers from `basic_model.py` with the new PARAM_ROWS (carry-out on unless stated). "
     "Made by `make_new_results.py`. Old values were the placeholders (kept in TEST_PARAM_ROWS).")
line()
line("## Parameters used")
line()
line("| Symbol | Baseline | Low | High | Unit | Status |")
line("|---|---|---|---|---|---|")
for r in bm.PARAMS.itertuples():
    lo = "—" if r.low is None or pd.isna(r.low) else f"{r.low:g}"
    hi = "—" if r.high is None or pd.isna(r.high) else f"{r.high:g}"
    line(f"| {r.symbol} | {r.baseline:g} | {lo} | {hi} | {r.unit} | {'sourced (Person 1)' if r.symbol in bm.SOURCED else 'modeling choice'} |")
line()
line("## Figure 1 (basic building, 2 firefighters, alarm only, clear air, sweep 180 s after alarm)")
line()
line(f"- Walking speed u = 1.2 × 0.75 = {u:.2f} m/s; stairs {P['v_stair']} × {P['g']} = {P['v_stair'] * P['g']:.4f} m/s; "
     f"smoke {u * P['k_smoke']:.2f} m/s; smoke on stairs {P['v_stair'] * P['g'] * P['k_smoke']:.5f} m/s")
line(f"- Office room time c = {P['t_door']:g} + 30 ÷ (1 × 2 × {P['v_s']}) + {P['t_mark']:g} = {c_office:.1f} s")
line(f"- F = Φ((180 − 165) ÷ 71) = Φ(0.211) = {F180:.4f}; p = {P['a_adult']} + {1 - P['a_adult']:.3f} × (1 − {F180:.4f}) = {p180:.4f}; "
     f"n = 2 × {p180:.4f} = {n180:.4f}; ω = 1 × {n180:.4f} ÷ {P['D_far']:g} = {w180:.4f} people/min")
line(f"- Carry-out: a × N = {P['a_adult']} × 2 = {2 * P['a_adult']:.3f} trips. End office r = {2 * P['a_adult']:.3f} × (6.5 ÷ 0.2 + 6.5 ÷ 0.9) = {r_end:.3f} s; "
     f"middle office r = {2 * P['a_adult']:.3f} × (10 ÷ 0.2 + 10 ÷ 0.9) = {r_mid:.3f} s")
line(f"- Hand solution: e = 7.22 s, d = 2.22 s, s = 6.11 s (unchanged). Finish times one firefighter: "
     f"{e + c_office:.1f}, {e + 2 * c_office + d:.1f}, {e + 3 * c_office + d + s_:.1f} s; sum 3e + 6c + 2d + s = "
     f"{3 * e + 6 * c_office + 2 * d + s_:.1f} s")
line(f"- No carry-out: T = 24 ÷ 0.9 + 3 × {c_office:.1f} = {nc['T']:.1f} s; H = {w180:.4f} × 2 × {3 * e + 6 * c_office + 2 * d + s_:.1f} ÷ 60 = {nc['H']:.3f}. "
     f"{ex_time['plans_tied']} of {ex_time['plans_checked']:,} plans reach the fastest T.")
line(f"- With carry-out: T = {best['T']:.1f} s, H = {best['H']:.3f} (old 152.3 s, 0.527). Routes {best['routes']} from {best['starts']}")
line(f"- Staying together (one team of 2): T = {tog['T']:.1f} s, H = {tog['H']:.3f}  ← lower H than splitting, but slower")
line(f"- Search-speed range (v_s low {P['v_s'] and bm.PARAMS.set_index('symbol').loc['v_s','low']} to high "
     f"{bm.PARAMS.set_index('symbol').loc['v_s','high']} m/s): T from {vs_hi_T:.1f} s to {vs_lo_T:.1f} s (old 118.5 to 212.3 s)")
line()
line("Least-harm route table (with carry-out):")
line()
line("| FF | Start | Stop | Room | Arrives | Search done | Carry-out | Leaves |")
line("|---|---|---|---|---|---|---|---|")
for r in best["table"].itertuples():
    line(f"| {r.firefighter} | {r.start} | {r.order} | {r.room} | {r.arrive_s:.1f} | {r.done_s:.1f} | {r.carry_s:.1f} | {r.leave_s:.1f} |")
line()
line("Number of firefighters (Figure 1):")
line()
line("| Firefighters | H | T (s) |")
line("|---|---|---|")
for r in R.f1_units.itertuples():
    line(f"| {r.firefighters} | {r.H:.3f} | {r.T_s:.1f} |")
n1, why1 = bm.recommend_units(R.f1_units)
line(f"\n10% rule: {why1}")
line()
line("Smoke (Figure 1, 2 firefighters):")
line()
line("| Air | V (m) | u (m/s) | H split | T split | H together | T together |")
line("|---|---|---|---|---|---|---|")
for r in R.f1_strat.itertuples():
    line(f"| {r.smoke} | {r.visibility_m:g} | {r.walking_speed_m_s:.2f} | {r.H_split:.3f} | {r.T_split_s:.1f} | {r.H_together:.3f} | {r.T_together_s:.1f} |")
line()

# room-time examples (section 5.4)
line("## Section 5.4 room-time examples")
line()
ex_rows = [("Figure 1 office, clear air", 30, bm.CLEAR_AIR, "office", 1), ("Figure 1 office, smoke 5 m", 30, 5.0, "office", 1),
           ("Figure 1 office, dense smoke 0.5 m", 30, 0.5, "office", 1), ("Figure 1 office, 2 firefighters together", 30, bm.CLEAR_AIR, "office", 2),
           ("Building 2 infant room (50 m²), smoke 5 m", 50, 5.0, "infant", 1), ("Building 2 classroom (60 m²), smoke 5 m", 60, 5.0, "classroom", 1),
           ("Building 3 lab (80 m²), clear air", 80, bm.CLEAR_AIR, "lab", 1), ("Building 3 warehouse (400 m²), clear air", 400, bm.CLEAR_AIR, "warehouse", 1)]
line("| Room | wV | Calculation | c |")
line("|---|---|---|---|")
J["room_examples"] = []
for lab, A, V, use, k in ex_rows:
    w = bm.strip_width(P, V, use)
    c = bm.room_time(P, A, V, team_size=k, use=use)
    calc = f"{P['t_door']:g} + {A:g} ÷ ({k} × {w:g} × {P['v_s']}) + {P['t_mark']:g}"
    J["room_examples"].append((lab, w, calc, c))
    line(f"| {lab} | {w:g} m | {calc} | {c:.1f} s |")
line()


# ---------------- Buildings 2 and 3 ----------------
def room_rows(s):
    rt = s["best"]["scenario"].room_table
    return rt


def building_block(s, label):
    best = s["best"]
    rt = best["scenario"].room_table
    line(f"## {label}")
    line()
    F0 = bm.phi((s["t0"] - P["delay_mean"]) / P["delay_sd"])
    line(f"- Sweep starts {s['t0']} s after the alarm: F = {F0:.4f}; adult p = {P['a_adult'] + (1 - P['a_adult']) * (1 - F0):.4f}; "
         f"preschool p = {P['a_preschool'] + (1 - P['a_preschool']) * (1 - F0):.4f}")
    line(f"- Recommended firefighters (10% rule): **{s['n']}** — {s['why']}")
    line(f"- Least-harm plan, {s['n']} firefighters: H = {best['H']:.3f}, T = {best['T']:.1f} s ({best['T'] / 60:.1f} min); "
         f"bounds H ≥ {best['bounds']['H']:.3f}, T ≥ {best['bounds']['T']:.1f} s")
    line(f"- One fewer ({s['n'] - 1}): H = {s['fewer']['H']:.3f}, T = {s['fewer']['T']:.1f} s ({pct(s['fewer']['T'], best['T']):+.1f}% T)")
    line()
    line("| Room | Use | A (m²) | N | n | D (min) | ω | c (s) | r (s) |")
    line("|---|---|---|---|---|---|---|---|---|")
    for r in rt.itertuples():
        line(f"| {r.room} | {r.use} | {r.area_m2:g} | {r.headcount:g} | {r.expected_inside:.3f} | {r.minutes_unsurvivable:g} | "
             f"{r.urgency:.4f} | {r.room_time_s:.1f} | {r.carry_out_s:.1f} |")
    line()
    line("Firefighters:")
    line()
    line("| Firefighters | H | T (s) | H decrease | T decrease |")
    line("|---|---|---|---|---|")
    prev = None
    for r in s["units"].itertuples():
        dh = dt = ""
        if prev is not None:
            dh, dt = f"{100 * (1 - r.H / prev.H):.1f}%", f"{100 * (1 - r.T_s / prev.T_s):.1f}%"
        line(f"| {r.firefighters} | {r.H:.3f} | {r.T_s:.1f} | {dh} | {dt} |")
        prev = r
    line()
    line(f"Routes, least harm, {s['n']} firefighters:")
    line()
    line("| FF | Entry | Rooms in order | Exit | Exit time (s) |")
    line("|---|---|---|---|---|")
    tb = best["table"]
    for ff, g in tb.groupby("firefighter", sort=False):
        rooms = [x for x in g.room if x not in ("EW", "EE")]
        out = g[g.order == "out"].iloc[0]
        line(f"| {ff} | {g.start.iloc[0]} | {'→'.join(rooms)} | {out.room} | {out.leave_s:.1f} |")
    line()
    line("Room arrival / search-done times (least harm):")
    line()
    line("| FF | Room | Arrive (s) | Done (s) | Carry (s) | Leave (s) | Done after D? |")
    line("|---|---|---|---|---|---|---|")
    Dmap = dict(zip(rt.room, rt.minutes_unsurvivable))
    for r in tb.itertuples():
        if r.order == "out":
            continue
        late = "LATE" if r.done_s > 60 * Dmap[r.room] else ""
        line(f"| {r.firefighter} | {r.room} | {r.arrive_s:.1f} | {r.done_s:.1f} | {r.carry_s:.1f} | {r.leave_s:.1f} | {late} |")
    line()
    line("Strategies:")
    line()
    line("| Plan | H | T (s) |")
    line("|---|---|---|")
    for lab, r in (("Two firefighters, harm first", s["h2"]), ("Two firefighters, time first", s["f2"]),
                   ("Recommended, harm first", best), ("Recommended, time first", s["fast"]),
                   ("Recommended, together", s["tog"]), ("Recommended, no carry-out", s["nc"])):
        line(f"| {lab} | {r['H']:.3f} | {r['T']:.1f} |")
    line(f"\nTwo firefighters: harm-first vs time-first: H {pct(s['h2']['H'], s['f2']['H']):+.1f}%, T {pct(s['h2']['T'], s['f2']['T']):+.1f}%")
    line(f"Recommended: harm-first vs time-first: H {s['fast']['H']:.3f} → {best['H']:.3f}, T {s['fast']['T']:.1f} → {best['T']:.1f} ({best['T'] - s['fast']['T']:+.1f} s)")
    line()
    line("Smoke levels (recommended number):")
    line()
    for lab, vis, r in s["smoke"]:
        line(f"- {lab} ({vis:g} m): H = {r['H']:.3f}, T = {r['T']:.1f} s")
    line()
    sc = s["scan"]
    line("Blockage scan (every piece blocked, one at a time):")
    line()
    cols = [c for c in sc.columns if c not in ("from_node", "to_node")]
    line("| " + " | ".join(cols) + " |")
    line("|" + "---|" * len(cols))
    for r in sc[cols].itertuples(index=False):
        line("| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    line()
    J[s["key"]] = dict(n=s["n"], H=best["H"], T=best["T"], bounds=best["bounds"], fewer_T=s["fewer"]["T"],
                       units=s["units"].to_dict("records"), h2=(s["h2"]["H"], s["h2"]["T"]), f2=(s["f2"]["H"], s["f2"]["T"]),
                       fast=(s["fast"]["H"], s["fast"]["T"]), tog=(s["tog"]["H"], s["tog"]["T"]),
                       rooms=rt.to_dict("records"), table=tb.to_dict("records"))


for s in (b2, b3):
    s["t0"] = 120 if s["key"] == "b2" else 300
building_block(b2, "Building 2 (daycare/school, kitchen fire R3, smoke 5 m, sweep 120 s after alarm)")
building_block(b3, "Building 3 (warehouse/labs/offices, gas leak Lab A R3, clear air, sweep 300 s after alarm)")

# ---------------- Technology (section 9): same assumed technology effects, as relative changes ----------------
line("## Section 9 technology (relative changes on top of the new baseline)")
line()
TECH = [("Thermal imaging camera: search speed × 1.6", dict(v_s=P["v_s"] * 1.6)),
        ("Thermal camera (wider view): strip widths × 1.5 (office 2 → 3 m, daycare 1 → 1.5 m, lab 2 → 3 m)",
         dict(w_office=P["w_office"] * 1.5, w_daycare=P["w_daycare"] * 1.5, w_lab=P["w_lab"] * 1.5)),
        ("Voice alarm / training: leaving delay 165 → 89 s (46% shorter)", dict(delay_mean=89.0))]
cases = [("Basic building", f1, dict(), best), ("Building 2", b2["b"], dict(firefighters=b2["n"], hazard_room="R3", seconds_since_alarm=120, visibility_m=5.0, restarts=8), b2["best"]),
         ("Building 3", b3["b"], dict(firefighters=b3["n"], hazard_room="R3", seconds_since_alarm=300, restarts=8), b3["best"])]
line("| Technology | " + " | ".join(c[0] for c in cases) + " |")
line("|---|---|---|---|")
J["tech"] = []
for lab, ch in TECH:
    cells = []
    for name, b, o, base in cases:
        r = bm.plan_sweep(b, dict(P, **ch), **o)
        cells.append(f"{pct(r['H'], base['H']):+.1f}% H, {pct(r['T'], base['T']):+.1f}% T")
    J["tech"].append((lab, cells))
    line(f"| {lab} | " + " | ".join(cells) + " |")
line()


# ---------------- Sensitivity (section 10) ----------------
def sens(wi, label):
    w = wi.pivot_table(index=["symbol", "meaning"], columns="setting", values=["value", "H_change_pct", "T_change_pct"], aggfunc="first")
    rows = []
    for (sym, mean), r in w.iterrows():
        vals = [r[("H_change_pct", "low")], r[("H_change_pct", "high")], r[("T_change_pct", "low")], r[("T_change_pct", "high")]]
        if all(abs(v) < 0.05 for v in vals):
            continue
        rows.append((max(abs(vals[0]), abs(vals[1])), sym, mean, r[("value", "low")], r[("value", "high")], vals))
    rows.sort(key=lambda x: -x[0])
    line(f"### {label}")
    line()
    line("| Symbol | Meaning | Low / high | H at low | H at high | T at low | T at high |")
    line("|---|---|---|---|---|---|---|")
    for _, sym, mean, lo, hi, v in rows:
        line(f"| {sym} | {mean} | {lo:g} / {hi:g} | {v[0]:+.1f}% | {v[1]:+.1f}% | {v[2]:+.1f}% | {v[3]:+.1f}% |")
    line()
    return [(sym, mean, lo, hi, v) for _, sym, mean, lo, hi, v in rows]


line("## Section 10 sensitivity (each parameter at low, then high; others at baseline)")
line()
J["sens_f1"] = sens(R.f1_wi, "Figure 1 (2 firefighters)")
J["sens_b2"] = sens(b2["wi"], f"Building 2 ({b2['n']} firefighters)")
J["sens_b3"] = sens(b3["wi"], f"Building 3 ({b3['n']} firefighters)")
a06 = bm.plan_sweep(f1, dict(P, a_adult=0.06))
line(f"What-if a_adult = 0.06 (new high value), Figure 1: T = {a06['T']:.1f} s (baseline {best['T']:.1f}), H = {a06['H']:.3f} (baseline {best['H']:.3f})")
line()
os.makedirs("output_basic", exist_ok=True)
bm.plot_what_if(R.f1_wi, "T_change_pct").savefig("output_basic/figure1_what_if_T.png", dpi=200)
bm.plot_what_if(R.f1_wi, "H_change_pct").savefig("output_basic/figure1_what_if_H.png", dpi=200)
for s in (b2, b3):
    tag = "building" + s["key"][1]
    bm.plot_what_if(s["wi"], "T_change_pct").savefig(f"output_basic/buildings/{tag}_what_if_T.png", dpi=200)
    bm.plot_what_if(s["wi"], "H_change_pct").savefig(f"output_basic/buildings/{tag}_what_if_H.png", dpi=200)

# ---------------- Blocked hallway (section 11) ----------------
blk = R.blk
line("## Section 11 blocked hallway (Figure 1, J2–J3)")
line()
for r in blk["summary"].itertuples():
    line(f"- {r.plan}: H = {f(r.H, 3)}, T = {f(r.T_s)} s, H change {r.H_change_pct:+.1f}%, T change {r.T_change_pct:+.1f}%")
nr = blk["new"]
line(f"- New routes {nr['routes']} from {nr['starts']}; verdict {blk['verdict']}")
rr = blk["rooms"]
line()
line(md(rr.round(1)))
line()
line("Figure 1 scan:")
line()
line(md(R.f1_scan.drop(columns=["from_node", "to_node"]).round(2)))
line()

os.makedirs("docs", exist_ok=True)
open("docs/new_results_2026-12-13.md", "w").write("\n".join(L) + "\n")
json.dump(J, open("output_basic/new_results.json", "w"), indent=1, default=str)
print("wrote docs/new_results_2026-12-13.md and output_basic/new_results.json")
