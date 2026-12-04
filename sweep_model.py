# %% [markdown]
# # Evacuation sweep model (HiMCM 2025 Problem A)
#
# This notebook holds two algorithms.
#
# * **Algorithm 1, Scenario Builder:** turns a building, a situation and a list of
#   responders into numbers (travel times, search times, urgency).
# * **Algorithm 2, Sweep Planner:** turns those numbers into a rescue-first plan
#   (pass 1, quick looks) followed by an all-clear plan (pass 2, thorough checks).
#
# **How to run:** `python sweep_model.py` runs the tests, then every analysis on the
# built-in Figure 1 building, and saves tables and charts to `output/`.
# Add `--show` to open the charts in windows. Other code can `import sweep_model`.
#
# Units: meters, seconds, people. Urgency is in people per minute.

# %%
import itertools
import math
import os
import random
import sys

import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

# %% [markdown]
# ## Parameters
#
# Placeholder values. Person 1's frozen `Parameters` sheet replaces them when
# `USE_SHEETS = True`. Columns: symbol, baseline, low, high, unit, meaning.

# %%
PARAM_ROWS = [
    ("v", 1.2, 1.0, 1.4, "m/s", "walking speed"),
    ("v_stair", 0.5, 0.4, 0.7, "m/s", "stair speed"),
    ("g", 0.75, 0.66, 0.82, "-", "gear factor on speed"),
    ("k_smoke", 0.5, 0.3, 0.7, "-", "speed factor in smoke"),
    ("vis_smoke", 10.0, None, None, "m", "visibility below which an edge counts as smoky"),
    ("w_office", 2.0, 1.5, 3.0, "m", "sweep width, office"),
    ("w_daycare", 1.0, 0.75, 1.5, "m", "sweep width, daycare"),
    ("w_warehouse", 3.0, 2.0, 4.0, "m", "sweep width, warehouse"),
    ("w_lab", 2.0, 1.5, 3.0, "m", "sweep width, lab"),
    ("w_min", 1.0, None, None, "m", "smallest sweep width in dense smoke"),
    ("v_s", 0.5, 0.3, 0.8, "m/s", "search speed"),
    ("P_q", 0.8, 0.6, 0.9, "-", "quick-look detection target"),
    ("eps", 0.01, 0.001, 0.05, "-", "all-clear threshold"),
    ("t_door", 5.0, 3.0, 10.0, "s", "door time"),
    ("t_mark", 5.0, 2.0, 10.0, "s", "marking time"),
    ("v_carry", 0.2, 0.1, 0.3, "m/s", "removal speed"),
    ("delay_mean", 165.0, 89.0, 220.0, "s", "pre-evacuation delay, mean"),
    ("delay_sd", 71.0, None, None, "s", "pre-evacuation delay, spread"),
    ("a_adult", 0.02, 0.0, 0.05, "-", "share who cannot leave unaided, adults"),
    ("a_infant", 1.0, None, None, "-", "share who cannot leave unaided, ages 0 to 2"),
    ("a_preschool", 0.2, 0.1, 0.4, "-", "share who cannot leave unaided, ages 3 to 6"),
    ("kappa_adult", 1.0, None, None, "-", "vulnerability, adults"),
    ("kappa_child", 2.0, 1.0, 3.0, "-", "vulnerability, children"),
    ("pi_cap", 0.99, None, None, "-", "largest occupancy chance used to size search times"),
    ("sensor_miss", 0.05, 0.01, 0.2, "-", "chance a sensor reads empty when occupied"),
    ("sensor_false", 0.05, 0.01, 0.2, "-", "chance a sensor reads occupied when empty"),
]
PARAMS = pd.DataFrame(PARAM_ROWS, columns=["symbol", "baseline", "low", "high", "unit", "meaning"])
P = dict(zip(PARAMS.symbol, PARAMS.baseline))

# Room use -> (sweep width, share unaided, vulnerability)
USE = {
    "office": ("w_office", "a_adult", "kappa_adult"),
    "lab": ("w_lab", "a_adult", "kappa_adult"),
    "warehouse": ("w_warehouse", "a_adult", "kappa_adult"),
    "storage": ("w_warehouse", "a_adult", "kappa_adult"),
    "kitchen": ("w_office", "a_adult", "kappa_adult"),
    "classroom": ("w_office", "a_adult", "kappa_child"),
    "infant": ("w_daycare", "a_infant", "kappa_child"),
    "preschool": ("w_daycare", "a_preschool", "kappa_child"),
}

# %% [markdown]
# ## Load inputs
#
# A building is five tables: `rooms`, `nodes`, `edges`, `situation`, `responders`.
# `building1()` is Figure 1 with assumed dimensions (six 6 m x 5 m offices, an 18 m hallway).
#
# Valid `use` values: office, lab, warehouse, storage, kitchen, classroom, infant, preschool.
# `sensor` is none, empty or occupied. `blocked`, `gear` and `thermal_camera` are 0 or 1.

# %%
def building1(situation="1a"):
    """Figure 1. '1a' = alarm only, two single units. '1b' = fire in R3, one pair."""
    nodes = pd.DataFrame(
        [
            ("EW", "exit", 1, 0.0, 0.0), ("EE", "exit", 1, 18.0, 0.0),
            ("J1", "junction", 1, 5.5, 0.0), ("J2", "junction", 1, 9.0, 0.0), ("J3", "junction", 1, 12.5, 0.0),
            ("D1", "door", 1, 5.5, 1.0), ("D2", "door", 1, 9.0, 1.0), ("D3", "door", 1, 12.5, 1.0),
            ("D4", "door", 1, 5.5, -1.0), ("D5", "door", 1, 9.0, -1.0), ("D6", "door", 1, 12.5, -1.0),
        ],
        columns=["node_id", "kind", "floor", "x_m", "y_m"],
    )
    edges = pd.DataFrame(
        [
            ("EW", "J1", 5.5), ("J1", "J2", 3.5), ("J2", "J3", 3.5), ("J3", "EE", 5.5),
            ("D1", "J1", 1.0), ("D2", "J2", 1.0), ("D3", "J3", 1.0),
            ("D4", "J1", 1.0), ("D5", "J2", 1.0), ("D6", "J3", 1.0),
        ],
        columns=["from_node", "to_node", "length_m"],
    )
    edges["kind"], edges["blocked"], edges["visibility_m"] = "corridor", 0, 30.0
    names = ["Office NW", "Office N", "Office NE", "Office SW", "Office S", "Office SE"]
    rooms = pd.DataFrame(
        {
            "room_id": [f"R{i}" for i in range(1, 7)],
            "name": names,
            "floor": 1,
            "area_m2": 30.0,
            "use": "office",
            "headcount": 2,
            "door_node": [f"D{i}" for i in range(1, 7)],
            "visibility_m": 30.0,
            "minutes_unsurvivable": 15.0,
            "sensor": "none",
        }
    )
    if situation == "1a":
        sit = [("emergency_type", "alarm_only"), ("origin_room", "none"), ("seconds_since_alarm", 180)]
        resp = [("U1", 1, "EW", 1, 0), ("U2", 1, "EE", 1, 0)]
    else:
        sit = [("emergency_type", "fire"), ("origin_room", "R3"), ("seconds_since_alarm", 180)]
        resp = [("U1", 2, "EW", 1, 0)]
        rooms.loc[rooms.room_id == "R3", ["visibility_m", "minutes_unsurvivable"]] = [3.0, 3.0]
        rooms.loc[rooms.room_id.isin(["R2", "R6"]), ["visibility_m", "minutes_unsurvivable"]] = [10.0, 6.0]
    return {
        "rooms": rooms,
        "nodes": nodes,
        "edges": edges,
        "situation": pd.DataFrame(sit, columns=["key", "value"]),
        "responders": pd.DataFrame(resp, columns=["unit_id", "size", "start_node", "gear", "thermal_camera"]),
    }


def load_sheet(sheet_id):
    """Read every tab of a Google Sheet shared as 'Anyone with the link: Viewer'."""
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx"
    return pd.read_excel(url, sheet_name=None)


USE_SHEETS = False
if USE_SHEETS:
    sheet = load_sheet("PASTE_PARAMETERS_SHEET_ID")["frozen v1"]
    PARAMS = pd.concat([sheet, PARAMS[~PARAMS.symbol.isin(sheet.symbol)]], ignore_index=True)
    P = dict(zip(PARAMS.symbol, PARAMS.baseline.astype(float)))
    DATA = load_sheet("PASTE_BUILDING_SHEET_ID")
else:
    DATA = building1("1a")

# %% [markdown]
# ## Algorithm 1: Scenario Builder
#
# Steps 1 to 7 from the report. The result `S` holds everything the planner needs.

# %%
def phi(z):
    """Normal cumulative distribution."""
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


class Scenario:
    pass


def build_scenario(data, P, detection="random", comm_failure=False):
    """detection: 'random' (conservative lower bound) or 'perfect' (systematic sweep).
    comm_failure: the thorough-check unit cannot credit the quick look."""
    S = Scenario()
    S.P, S.detection, S.comm_failure = dict(P), detection, comm_failure
    rooms, nodes, edges, resp = data["rooms"], data["nodes"], data["edges"], data["responders"]
    sit = dict(zip(data["situation"]["key"], data["situation"]["value"]))

    # Step 1: draw the network
    G = nx.Graph()
    for nd in nodes.itertuples():
        G.add_node(nd.node_id, kind=nd.kind)
    for e in edges.itertuples():
        if int(e.blocked) == 1:
            continue
        G.add_edge(e.from_node, e.to_node, length=float(e.length_m), kind=e.kind, vis=float(e.visibility_m))
    S.G = G
    S.exits = [n for n, d in G.nodes(data=True) if d["kind"] == "exit"]

    # Steps 2 and 3: time every edge, then fastest paths
    def travel(gear):
        for a, b, d in G.edges(data=True):
            speed = P["v_stair"] if d["kind"] == "stair" else P["v"]
            if gear:
                speed *= P["g"]
            if d["vis"] < P["vis_smoke"]:
                speed *= P["k_smoke"]
            d["time"] = d["length"] / speed
        return dict(nx.all_pairs_dijkstra_path_length(G, weight="time"))

    by_gear = {}
    S.dist = dict(nx.all_pairs_dijkstra_path_length(G, weight="length"))
    S.units = list(resp.unit_id)
    S.start = dict(zip(resp.unit_id, resp.start_node))
    S.size = dict(zip(resp.unit_id, resp["size"].astype(int)))
    S.gear = dict(zip(resp.unit_id, resp.gear.astype(int)))
    S.cam = dict(zip(resp.unit_id, resp.thermal_camera.astype(int)))
    S.T = {}
    for u in S.units:
        if S.gear[u] not in by_gear:
            by_gear[S.gear[u]] = travel(S.gear[u])
        S.T[u] = by_gear[S.gear[u]]

    # Steps 4 to 7: one row per room
    t0 = float(sit.get("seconds_since_alarm", 0))
    mult = float(sit.get("delay_multiplier", 1))
    F = phi((t0 - mult * P["delay_mean"]) / P["delay_sd"])
    S.F = F
    S.rooms = list(rooms.room_id)
    S.door = dict(zip(rooms.room_id, rooms.door_node))
    S.quick = {u: {} for u in S.units}
    S.thorough = {u: {} for u in S.units}
    S.rescue = {u: {} for u in S.units}
    S.trip = {u: {} for u in S.units}
    S.omega, S.pt, S.info = {}, {}, {}
    table = []
    for r in rooms.itertuples():
        w_key, a_key, k_key = USE[r.use]
        N, a, kappa = int(r.headcount), P[a_key], P[k_key]
        # Step 4: who is still inside
        p = a + (1 - a) * (1 - F)
        n = N * p
        pi = 1 - (1 - p) ** N
        if r.sensor in ("empty", "occupied") and 0 < pi < 1:
            m, f = P["sensor_miss"], P["sensor_false"]
            new = pi * m / (pi * m + (1 - pi) * (1 - f)) if r.sensor == "empty" else pi * (1 - m) / (pi * (1 - m) + (1 - pi) * f)
            n, pi = n * new / pi, new
        # Step 5: two search times
        Pq, eps = P["P_q"], P["eps"]
        pi_s = min(pi, P["pi_cap"])  # keeps search times finite when a room is certainly occupied
        pi1 = pi_s * (1 - Pq) / (1 - pi_s * Pq)
        need2 = pi1 > eps
        if detection == "random":
            c_quick = math.log(1 / (1 - Pq))
            c_thor = math.log(pi1 * (1 - eps) / (eps * (1 - pi1))) if need2 else 0.0
            pt = 1 - eps * (1 - pi1) / (pi1 * (1 - eps)) if need2 else 0.0
        else:
            p_tot = (pi_s - eps) / (pi_s * (1 - eps)) if pi_s > eps else 0.0
            c_quick = Pq
            c_thor = max(0.0, p_tot - Pq)
            pt = c_thor / (1 - Pq)
        S.pt[r.room_id] = pt
        for u in S.units:
            w = P[w_key] if S.cam[u] else min(P[w_key], max(P["w_min"], 2 * float(r.visibility_m)))
            k = float(r.area_m2) / (w * S.size[u] * P["v_s"])
            S.quick[u][r.room_id] = k * c_quick
            S.thorough[u][r.room_id] = k * c_thor
            # Step 7: expected rescue time
            ex = min(S.exits, key=lambda e: S.dist[r.door_node][e])
            trip = S.dist[r.door_node][ex] / P["v_carry"] + S.T[u][ex][r.door_node]
            S.trip[u][r.room_id] = trip
            S.rescue[u][r.room_id] = a * N * trip
        # Step 6: urgency (people per minute)
        S.omega[r.room_id] = kappa * n / float(r.minutes_unsurvivable)
        S.info[r.room_id] = dict(N=N, a=a, kappa=kappa, D=float(r.minutes_unsurvivable), need2=need2)
        u0 = S.units[0]
        table.append((r.room_id, r.use, N, round(p, 4), round(n, 3), round(pi, 4), round(pi1, 4),
                      round(S.quick[u0][r.room_id], 1), round(S.thorough[u0][r.room_id], 1),
                      round(S.omega[r.room_id], 4), round(S.rescue[u0][r.room_id], 1)))
    S.room_sheet = pd.DataFrame(table, columns=["room", "use", "headcount", "p_stay", "expected_people", "pi",
                                                "pi_after_quick", "s_quick", "s_thorough", "urgency", "rescue_time"])
    # Rooms that need a second visit
    S.rooms2 = [r for r in S.rooms if comm_failure or S.info[r]["need2"]]
    return S


def thorough_cost(S, u, r):
    return S.thorough[u][r] + (S.quick[u][r] if S.comm_failure else 0.0)

# %% [markdown]
# ## Algorithm 2: Sweep Planner
#
# A plan is two dictionaries, `plan1` and `plan2`, each mapping a unit to its rooms in order.
#
# * `H` = sum of urgency x quick-look finish time (minutes). Lower is better.
# * `T` = time the last unit reaches an exit after its thorough checks (seconds).
# * A thorough check cannot start before that room's quick look has finished.

# %%
def _pass1(S, plan1, include_rescue=True):
    td, tm = S.P["t_door"], S.P["t_mark"]
    Cq, who, end, rows = {}, {}, {}, []
    for u in S.units:
        t, node = 0.0, S.start[u]
        for i, r in enumerate(plan1.get(u, [])):
            t += S.T[u][node][S.door[r]]
            arrive = t
            t += td + S.quick[u][r] + tm
            Cq[r], who[r] = t, u
            rows.append((u, 1, i + 1, r, arrive, t))
            if include_rescue:
                t += S.rescue[u][r]
            node = S.door[r]
        end[u] = (t, node)
    H = sum(S.omega[r] * Cq[r] for r in Cq) / 60.0
    return H, Cq, who, end, rows


def _pass2(S, plan2, Cq, end):
    td, tm = S.P["t_door"], S.P["t_mark"]
    Ct, Fin, rows = {}, {}, []
    for u in S.units:
        t, node = end[u]
        for i, r in enumerate(plan2.get(u, [])):
            t = max(t + S.T[u][node][S.door[r]], Cq[r])
            arrive = t
            t += td + thorough_cost(S, u, r) + tm
            Ct[r] = t
            rows.append((u, 2, i + 1, r, arrive, t))
            node = S.door[r]
        Fin[u] = t + min(S.T[u][node][e] for e in S.exits)
    return max(Fin.values()), Ct, Fin, rows


def score_plan(S, plan1, plan2, include_rescue=True):
    """Return H, T and the route table for any plan."""
    H, Cq, who, end, rows1 = _pass1(S, plan1, include_rescue)
    T, Ct, Fin, rows2 = _pass2(S, plan2, Cq, end)
    routes = pd.DataFrame(rows1 + rows2, columns=["unit", "pass", "order", "room", "arrive_s", "finish_s"]).round(1)
    return dict(H=H, T=T, Cq=Cq, Ct=Ct, finish=Fin, routes=routes, plan1=plan1, plan2=plan2)


def eligible(S, who, u, r):
    """A thorough check is done by a different unit from the quick look, if there are two or more units."""
    return len(S.units) == 1 or who[r] != u


def ordered_partitions(items, m):
    """Every way to give each of m units an ordered list of the items."""
    n = len(items)
    for perm in itertools.permutations(items):
        for cuts in itertools.combinations_with_replacement(range(n + 1), m - 1):
            parts, prev = [], 0
            for c in cuts:
                parts.append(list(perm[prev:c]))
                prev = c
            parts.append(list(perm[prev:]))
            yield parts


def pass2_plans(S, who):
    """Every thorough-check plan in which no unit re-checks its own quick look."""
    choices = [[u for u in S.units if eligible(S, who, u, r)] for r in S.rooms2]
    for assign in itertools.product(*choices):
        groups = {u: [r for r, a in zip(S.rooms2, assign) if a == u] for u in S.units}
        for orders in itertools.product(*[itertools.permutations(groups[u]) for u in S.units]):
            yield {u: list(o) for u, o in zip(S.units, orders)}


def count_plans(n, m):
    return math.factorial(n) * math.comb(n + m - 1, m - 1)


def exhaustive(S, include_rescue=True, max_ties=20):
    """Try every plan. Minimize H first; among ties, minimize T."""
    best, ties = math.inf, []
    for parts in ordered_partitions(S.rooms, len(S.units)):
        plan1 = dict(zip(S.units, parts))
        H = _pass1(S, plan1, include_rescue)[0]
        if H < best - 1e-9:
            best, ties = H, [plan1]
        elif abs(H - best) <= 1e-9 and len(ties) < max_ties:
            ties.append(plan1)
    choice = None
    for plan1 in ties:
        _, Cq, who, end, _ = _pass1(S, plan1, include_rescue)
        for plan2 in pass2_plans(S, who):
            T, Ct, _, _ = _pass2(S, plan2, Cq, end)
            key = (round(T, 6), round(sum(Ct.values()), 6))
            if choice is None or key < choice[0]:
                choice = (key, plan1, plan2)
    return choice[1], choice[2]


def _neighbors(plan, units):
    locs = [(u, i) for u in units for i in range(len(plan[u]))]
    for a in range(len(locs)):
        for b in range(a + 1, len(locs)):
            (u1, i1), (u2, i2) = locs[a], locs[b]
            new = {u: list(p) for u, p in plan.items()}
            new[u1][i1], new[u2][i2] = new[u2][i2], new[u1][i1]
            yield new
    for u1, i1 in locs:
        for u2 in units:
            for j in range(len(plan[u2]) + 1):
                if u2 == u1 and j in (i1, i1 + 1):
                    continue
                new = {u: list(p) for u, p in plan.items()}
                r = new[u1].pop(i1)
                new[u2].insert(j - 1 if (u2 == u1 and j > i1) else j, r)
                yield new


def greedy_pass1(S, include_rescue=True):
    """Send each free unit to the room with the most urgency per second of effort."""
    td, tm = S.P["t_door"], S.P["t_mark"]
    free = {u: 0.0 for u in S.units}
    pos = dict(S.start)
    plan = {u: [] for u in S.units}
    left = list(S.rooms)
    while left:
        u = min(S.units, key=lambda x: free[x])
        effort = {r: S.T[u][pos[u]][S.door[r]] + td + S.quick[u][r] + tm for r in left}
        r = max(left, key=lambda x: (S.omega[x] / effort[x], -effort[x]))
        free[u] += effort[r] + (S.rescue[u][r] if include_rescue else 0.0)
        pos[u] = S.door[r]
        plan[u].append(r)
        left.remove(r)
    return plan


def improve_pass1(S, plan, include_rescue=True):
    """Swap or move rooms while H keeps dropping."""
    best = _pass1(S, plan, include_rescue)[0]
    while True:
        cand = min(_neighbors(plan, S.units), key=lambda p: _pass1(S, p, include_rescue)[0], default=None)
        if cand is None:
            return plan
        H = _pass1(S, cand, include_rescue)[0]
        if H < best - 1e-9:
            plan, best = cand, H
        else:
            return plan


def greedy_pass2(S, Cq, who, end):
    """Give the next thorough check to whichever eligible unit can finish it soonest."""
    td, tm = S.P["t_door"], S.P["t_mark"]
    free = {u: end[u][0] for u in S.units}
    pos = {u: end[u][1] for u in S.units}
    plan = {u: [] for u in S.units}
    left = list(S.rooms2)
    while left:
        options = []
        for u in S.units:
            for r in left:
                if eligible(S, who, u, r):
                    start = max(free[u] + S.T[u][pos[u]][S.door[r]], Cq[r])
                    options.append((start + td + thorough_cost(S, u, r) + tm, u, r))
        fin, u, r = min(options)
        free[u], pos[u] = fin, S.door[r]
        plan[u].append(r)
        left.remove(r)
    return plan


def improve_pass2(S, plan, Cq, who, end):
    """Swap or move rooms while T (then total finish time) keeps dropping."""
    def key(p):
        T, Ct, _, _ = _pass2(S, p, Cq, end)
        return (round(T, 6), round(sum(Ct.values()), 6))

    best = key(plan)
    while True:
        ok = [p for p in _neighbors(plan, S.units) if all(eligible(S, who, u, r) for u in S.units for r in p[u])]
        if not ok:
            return plan
        cand = min(ok, key=key)
        if key(cand) < best:
            plan, best = cand, key(cand)
        else:
            return plan


def heuristic(S, include_rescue=True):
    plan1 = improve_pass1(S, greedy_pass1(S, include_rescue), include_rescue)
    _, Cq, who, end, _ = _pass1(S, plan1, include_rescue)
    plan2 = improve_pass2(S, greedy_pass2(S, Cq, who, end), Cq, who, end)
    return plan1, plan2


def plan_scenario(S, method="auto", include_rescue=True):
    """method: 'exhaustive', 'heuristic', or 'auto' (exhaustive when the building is small)."""
    if method == "auto":
        method = "exhaustive" if count_plans(len(S.rooms), len(S.units)) <= 6000 else "heuristic"
    plan1, plan2 = exhaustive(S, include_rescue) if method == "exhaustive" else heuristic(S, include_rescue)
    result = score_plan(S, plan1, plan2, include_rescue)
    result["method"] = method
    return result


def lower_bounds(S, include_rescue=True):
    """Numbers no plan can beat. H in urgency-minutes, T in seconds."""
    td, tm = S.P["t_door"], S.P["t_mark"]
    first = {r: min(S.T[u][S.start[u]][S.door[r]] + td + S.quick[u][r] + tm for u in S.units) for r in S.rooms}
    second = {r: (min(td + thorough_cost(S, u, r) + tm for u in S.units) if r in S.rooms2 else 0.0) for r in S.rooms}
    out = {r: min(S.T[u][S.door[r]][e] for u in S.units for e in S.exits) for r in S.rooms}
    lb_H = sum(S.omega[r] * first[r] for r in S.rooms) / 60.0
    work = sum(min(td + S.quick[u][r] + tm for u in S.units) + second[r] for r in S.rooms)
    if include_rescue:
        work += sum(min(S.rescue[u][r] for u in S.units) for r in S.rooms)
    lb_T = max(work / len(S.units), max(first[r] + second[r] + out[r] for r in S.rooms))
    return dict(H=lb_H, T=lb_T)

# %% [markdown]
# ## Choosing the number of units and where they start

# %%
def compare_units(data, P, max_units, candidate_starts, size=1, gear=1, thermal_camera=0, **kwargs):
    """Best plan for 1..max_units units, trying every combination of start nodes."""
    rows = []
    for m in range(1, max_units + 1):
        best = None
        for starts in itertools.combinations_with_replacement(candidate_starts, m):
            d = dict(data)
            d["responders"] = pd.DataFrame(
                [(f"U{i + 1}", size, s, gear, thermal_camera) for i, s in enumerate(starts)],
                columns=["unit_id", "size", "start_node", "gear", "thermal_camera"],
            )
            res = plan_scenario(build_scenario(d, P, **kwargs))
            key = (round(res["H"], 6), round(res["T"], 6))
            if best is None or key < best[0]:
                best = (key, starts, res)
        rows.append((m, ", ".join(best[1]), round(best[2]["H"], 3), round(best[2]["T"], 1), best[2]["method"]))
    return pd.DataFrame(rows, columns=["units", "starts", "H", "T_s", "method"])

# %% [markdown]
# ## Stress test and sensitivity

# %%
def stress_test(S, plan1, plan2, trials=500, seed=0):
    """Rerun a plan with random occupants. Returns one row per simulated trial."""
    rng = random.Random(seed)
    td, tm, Pq = S.P["t_door"], S.P["t_mark"], S.P["P_q"]
    out = []
    for _ in range(trials):
        unaided, present, found1, found2 = {}, {}, {}, {}
        for r in S.rooms:
            N, a = S.info[r]["N"], S.info[r]["a"]
            U = sum(rng.random() < a for _ in range(N))
            V = sum(rng.random() < (1 - S.F) for _ in range(N - U))
            unaided[r], present[r] = U, U + V
            found1[r] = present[r] > 0 and rng.random() < Pq
            found2[r] = present[r] > 0 and not found1[r] and rng.random() < S.pt[r]
        Cq, end, reach = {}, {}, {}
        for u in S.units:
            t, node = 0.0, S.start[u]
            for r in plan1.get(u, []):
                t += S.T[u][node][S.door[r]] + td + S.quick[u][r] + tm
                Cq[r] = t
                if found1[r]:
                    reach[r] = t
                    t += unaided[r] * S.trip[u][r]
                node = S.door[r]
            end[u] = (t, node)
        Fin = {}
        for u in S.units:
            t, node = end[u]
            for r in plan2.get(u, []):
                t = max(t + S.T[u][node][S.door[r]], Cq[r]) + td + thorough_cost(S, u, r) + tm
                if found2[r]:
                    reach[r] = t
                    t += unaided[r] * S.trip[u][r]
                node = S.door[r]
            Fin[u] = t + min(S.T[u][node][e] for e in S.exits)
        harm = sum(S.info[r]["kappa"] * present[r] * reach[r] / 60.0 / S.info[r]["D"] for r in reach)
        missed = sum(present[r] for r in S.rooms if present[r] > 0 and r not in reach)
        out.append((harm, max(Fin.values()), sum(present.values()), missed))
    return pd.DataFrame(out, columns=["harm", "T_s", "people_present", "people_missed"])


def sensitivity(data, P, params=None, **kwargs):
    """Set each parameter to its low and high value in turn and re-plan."""
    params = PARAMS if params is None else params
    base = plan_scenario(build_scenario(data, P, **kwargs))
    rows = []
    for row in params.itertuples():
        for label in ("low", "high"):
            val = getattr(row, label)
            if val is None or pd.isna(val):
                continue
            P2 = dict(P)
            P2[row.symbol] = float(val)
            res = plan_scenario(build_scenario(data, P2, **kwargs))
            rows.append((row.symbol, label, val, res["H"], res["T"],
                         100 * (res["H"] / base["H"] - 1), 100 * (res["T"] / base["T"] - 1)))
    return pd.DataFrame(rows, columns=["symbol", "setting", "value", "H", "T_s", "H_change_pct", "T_change_pct"])

# %% [markdown]
# ## Charts
#
# Blue and orange are the two series colors. Text stays dark so labels never depend on color.

# %%
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"


def _style(ax, xlabel, title):
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    ax.set_xlabel(xlabel, color=MUTED)
    ax.tick_params(colors=MUTED, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_axisbelow(True)


def plot_timeline(result, title="Sweep timeline"):
    """One row per unit. Blue = quick look (pass 1), orange = thorough check (pass 2)."""
    routes = result["routes"]
    units = list(dict.fromkeys(routes.unit))
    fig, ax = plt.subplots(figsize=(9, 0.9 * len(units) + 1.4))
    for y, u in enumerate(units):
        for row in routes[routes.unit == u].itertuples():
            color = BLUE if row[2] == 1 else ORANGE
            ax.barh(y, row.finish_s - row.arrive_s, left=row.arrive_s, height=0.42, color=color,
                    edgecolor="white", linewidth=2)
            if row.finish_s - row.arrive_s > 0.035 * routes.finish_s.max():
                ax.text((row.arrive_s + row.finish_s) / 2, y - 0.26, row.room, ha="center", va="bottom",
                        color=INK, fontsize=8)
    ax.set_yticks(range(len(units)))
    ax.set_yticklabels(units, color=INK)
    ax.set_ylim(-0.6, len(units) - 0.2)
    ax.invert_yaxis()
    ax.grid(axis="x", color=GRID, linewidth=1)
    handles = [plt.Rectangle((0, 0), 1, 1, color=BLUE), plt.Rectangle((0, 0), 1, 1, color=ORANGE)]
    ax.legend(handles, ["Quick look (pass 1)", "Thorough check (pass 2)"], frameon=False, ncol=2,
              loc="upper left", bbox_to_anchor=(0, -0.28 if len(units) > 1 else -0.45), labelcolor=INK)
    _style(ax, "Seconds since the sweep started (gaps are travel and rescue trips)", title)
    fig.tight_layout()
    return fig


def plot_units(table, title="Effect of adding units"):
    """Two panels with separate axes: harm score and all-clear time against number of units."""
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.2))
    for ax, col, name in ((axes[0], "H", "Harm score H"), (axes[1], "T_s", "All-clear time T (s)")):
        ax.plot(table.units, table[col], color=BLUE, linewidth=2, marker="o", markersize=8,
                markeredgecolor="white", markeredgewidth=2)
        ax.set_xticks(list(table.units))
        ax.set_ylim(0, 1.15 * table[col].max())
        ax.grid(axis="y", color=GRID, linewidth=1)
        ax.annotate(f"{table[col].iloc[-1]:.3g}", (table.units.iloc[-1], table[col].iloc[-1]),
                    textcoords="offset points", xytext=(0, 8), ha="center", color=INK, fontsize=9)
        _style(ax, "Number of units", name)
    fig.suptitle(title, x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout()
    return fig


def plot_sensitivity(table, metric="T_change_pct", top=10, title=None):
    """Horizontal bars, largest effect first. Blue = parameter at low, orange = at high."""
    wide = table.pivot(index="symbol", columns="setting", values=metric).fillna(0.0)
    wide = wide.loc[wide.abs().max(axis=1).sort_values(ascending=False).index[:top]]
    fig, ax = plt.subplots(figsize=(8, 0.42 * len(wide) + 1.6))
    y = list(range(len(wide)))
    for off, col, color in ((-0.17, "low", BLUE), (0.17, "high", ORANGE)):
        if col in wide:
            ax.barh([v + off for v in y], wide[col], height=0.3, color=color, edgecolor="white", linewidth=1)
    ax.axvline(0, color=MUTED, linewidth=1)
    ax.set_yticks(y)
    ax.set_yticklabels(wide.index, color=INK)
    ax.invert_yaxis()
    ax.grid(axis="x", color=GRID, linewidth=1)
    handles = [plt.Rectangle((0, 0), 1, 1, color=BLUE), plt.Rectangle((0, 0), 1, 1, color=ORANGE)]
    ax.legend(handles, ["Parameter at its low value", "Parameter at its high value"], frameon=False,
              loc="lower right", labelcolor=INK)
    what = "all-clear time T" if metric.startswith("T") else "harm score H"
    _style(ax, f"Change in {what} (%)", title or f"Which parameters move the {what} most")
    fig.tight_layout()
    return fig


def plot_stress(trials, title="Stress test: all-clear time across simulated trials"):
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.hist(trials.T_s, bins=25, color=BLUE, edgecolor="white", linewidth=1)
    med = trials.T_s.median()
    ax.set_ylim(0, ax.get_ylim()[1] * 1.18)
    ax.axvline(med, color=INK, linewidth=1)
    ax.text(med, ax.get_ylim()[1], f" median {med:.0f} s", va="top", ha="left", color=INK, fontsize=9)
    ax.grid(axis="y", color=GRID, linewidth=1)
    ax.set_ylabel("Simulated trials", color=MUTED)
    _style(ax, "All-clear time T (s)", title)
    fig.tight_layout()
    return fig

# %% [markdown]
# ## Tests against hand answers
#
# These must pass before any result is used. Test 3 is the Figure 1 hand solution
# (split by end) with the placeholder parameters.

# %%
def run_tests():
    # Test 1: one room, search times
    k = 30 / (2 * 0.5)
    s_quick = k * math.log(1 / (1 - 0.8))
    pi1 = 0.3 * 0.2 / (1 - 0.3 * 0.8)
    s_thor = k * math.log(pi1 * 0.99 / (0.01 * (1 - pi1)))
    assert round(s_quick, 1) == 48.3 and round(s_thor, 1) == 64.2

    # Test 2: one unit, no travel, order by urgency / cost
    T2 = type("S", (), {})()
    T2.P = dict(t_door=0, t_mark=0)
    T2.units, T2.start, T2.rooms = ["U"], {"U": "X"}, ["A", "B", "C"]
    T2.door = {"A": "X", "B": "X", "C": "X"}
    T2.T = {"U": {"X": {"X": 0.0}}}
    T2.quick = {"U": {"A": 60, "B": 60, "C": 30}}
    T2.rescue = {"U": {"A": 0, "B": 0, "C": 0}}
    T2.omega = {"A": 60, "B": 180, "C": 120}  # per minute, so H comes out in the hand units
    best = min(itertools.permutations(T2.rooms), key=lambda o: _pass1(T2, {"U": list(o)})[0])
    assert list(best) == ["C", "B", "A"] and round(_pass1(T2, {"U": list(best)})[0]) == 480

    # Test 3: Figure 1, alarm only, hand formulas for split by end
    S = build_scenario(building1("1a"), P)
    u = P["v"] * P["g"]
    e, d, dl = 6.5 / u, 3.5 / u, 2.0 / u
    q = P["t_door"] + S.quick["U1"]["R1"] + P["t_mark"]
    h = P["t_door"] + S.thorough["U1"]["R1"] + P["t_mark"]
    w = S.omega["R1"]
    H_hand = w * (6 * e + 2 * d + 6 * dl + 12 * q) / 60
    T_hand = 2 * e + 2 * d + 5 * dl + 3 * q + 3 * h
    res = score_plan(S, {"U1": ["R1", "R4", "R2"], "U2": ["R3", "R6", "R5"]},
                     {"U1": ["R5", "R6", "R3"], "U2": ["R2", "R1", "R4"]}, include_rescue=False)
    assert abs(res["H"] - H_hand) < 1e-9 and abs(res["T"] - T_hand) < 1e-9
    best = plan_scenario(S, "exhaustive", include_rescue=False)
    assert abs(best["H"] - H_hand) < 1e-9 and best["T"] <= T_hand + 1e-9
    lb = lower_bounds(S, include_rescue=False)
    assert lb["H"] <= best["H"] + 1e-9 and lb["T"] <= best["T"] + 1e-9
    print("All tests passed.")
    print(f"Figure 1 (alarm only): H = {best['H']:.3f}, all-clear T = {best['T']:.1f} s")


# %% [markdown]
# ## Demo run
#
# `demo()` runs every analysis on one building. From the command line it saves its
# tables and charts to `output/` so nothing blocks waiting for a window to close.

# %%
def load_xlsx(path):
    """Read a building workbook (five tabs) or a parameters workbook from disk."""
    return pd.read_excel(path, sheet_name=None)


def demo(data=None, params=None, save_dir=None, show=False, label="Figure 1, alarm only"):
    data = DATA if data is None else data
    params = P if params is None else params
    S = build_scenario(data, params)
    result = plan_scenario(S)
    bounds = lower_bounds(S)
    print(S.room_sheet.to_string(index=False))
    print(f"Method: {result['method']}   H = {result['H']:.3f}   all-clear T = {result['T']:.1f} s")
    print("Lower bounds:", {k: round(v, 3) for k, v in bounds.items()})
    print(result["routes"].to_string(index=False))
    units = compare_units(data, params, max_units=4, candidate_starts=S.exits)
    print(units.to_string(index=False))
    trials = stress_test(S, result["plan1"], result["plan2"], trials=500)
    print(trials.describe(percentiles=[0.05, 0.5, 0.95]).round(2))
    print("Share of trials with someone missed:", (trials.people_missed > 0).mean())
    sens = sensitivity(data, params)
    figs = {
        "timeline": plot_timeline(result, f"{label}: who is where and when"),
        "units": plot_units(units),
        "stress": plot_stress(trials),
        "sensitivity_T": plot_sensitivity(sens, "T_change_pct"),
        "sensitivity_H": plot_sensitivity(sens, "H_change_pct"),
    }
    if save_dir:
        os.makedirs(save_dir, exist_ok=True)
        S.room_sheet.to_csv(os.path.join(save_dir, "room_sheet.csv"), index=False)
        result["routes"].to_csv(os.path.join(save_dir, "routes.csv"), index=False)
        units.to_csv(os.path.join(save_dir, "units.csv"), index=False)
        sens.to_csv(os.path.join(save_dir, "sensitivity.csv"), index=False)
        trials.to_csv(os.path.join(save_dir, "stress_trials.csv"), index=False)
        for name, fig in figs.items():
            fig.savefig(os.path.join(save_dir, f"{name}.png"), dpi=200)
        print(f"Saved tables and charts to {save_dir}/")
    if show:
        plt.show()
    return dict(scenario=S, result=result, bounds=bounds, units=units, trials=trials, sensitivity=sens, figures=figs)


# %% [markdown]
# ## Options for the extensions and the technology section
#
# * `build_scenario(DATA, P, detection="perfect")`: optimistic systematic-sweep search times.
# * `build_scenario(DATA, P, comm_failure=True)`: the thorough-check unit repeats the quick look.
# * Sensors: set the `sensor` column of a room to `empty` or `occupied`.
# * Thermal camera: set `thermal_camera` to 1 for a unit.
# * Pairs: set `size` to 2 for a unit.
# * `plan_scenario(S, "heuristic")` or `plan_scenario(S, "exhaustive")` forces a method.
#
# Not built yet: re-planning when the hazard spreads, and occupants leaving during the sweep.

# %%
if __name__ == "__main__":
    show = "--show" in sys.argv
    if not show:
        plt.switch_backend("Agg")
    run_tests()
    demo(save_dir="output", show=show)
