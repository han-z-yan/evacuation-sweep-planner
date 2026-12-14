# %% [markdown]
# # Sweep model (HiMCM 2025 Problem A, Requirements 2 and 3)
#
# Firefighters must check every room of a building and get out. The model finds
# who checks which rooms, in what order, from which entrance, and how long it takes.
#
# How it works:
#
# 1. **Network.** The floor plan becomes points (exits, doors, hallway junctions,
#    stairs) joined by lines (hallway pieces and stairs) with lengths in meters.
#    A building can have several floors joined by stairs.
# 2. **Walking time** on each line = length / speed. Gear slows walking, stairs are
#    slower than hallways, and smoke slows both.
# 3. **Room time** = open the door + search the room + mark the door. The search
#    covers the floor in strips; the strip width depends on the room type and on
#    smoke.
# 4. **Who might be inside.** From each room's type and headcount: how many people
#    are probably still inside, how vulnerable they are, and how many minutes
#    until the room becomes unsurvivable. Together these give the room's
#    **urgency** (people per minute).
# 5. **Carrying people out.** People who cannot leave on their own are carried to
#    the nearest exit after their room is searched. The model adds the EXPECTED
#    carry-out time (expected trips x one round trip) to the room.
# 6. **Planner.** The goal is either
#    * **minimize harm**: H = sum over rooms of urgency x the minute the room is
#      searched (urgent rooms early), then T; or
#    * **minimize sweep time** T: when the last firefighter is out.
#    Small buildings: try every plan. Large buildings: a fast method (greedy start,
#    then swaps), graded against lower bounds no plan can beat.
#
# Formulas, assumptions, hand solutions: `docs/basic_model.md`.
#
# Run: `python basic_model.py` runs the tests, then saves tables and charts to
# `output_basic/`. Add `--show` to open the charts. Visualizer: `streamlit run visualizer.py`.
#
# Units: meters, seconds, people. All parameter values are PLACEHOLDERS until
# Person 1 freezes the parameters sheet.

# %%
import itertools
import math
import os
import random
import sys
from types import SimpleNamespace

import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

# %% [markdown]
# ## Parameters
#
# Researched values from Person 1 (Aarti), frozen Dec 13, 2026, with their low and high
# values for the sensitivity analysis. Aarti holds the source for each "sourced" row.
# The rows marked "choice" are fixed modeling choices with no source (see SOURCED below).
# The same values are in `data/parameters.xlsx`.
#
# Search speed v_s: the source gives a searching RATE in seconds per square meter of floor
# (baseline 11.7 s/m2, range 4.8 to 36.4 s/m2), for bare searching (no door opening or
# marking, no smoke). Our model needs a speed in m/s, so with the 2 m office strip width:
# v_s = 1 / (2 x seconds per m2). 11.7 s/m2 -> 0.043 m/s. The ends swap: 36.4 s/m2 is the
# LOW speed (0.014 m/s), 4.8 s/m2 the HIGH speed (0.105 m/s).

# %%
PARAM_ROWS = [
    # symbol, baseline, low, high, unit, meaning
    ("v", 1.2, 1.0, 1.36, "m/s", "walking speed in clear air, without gear"),
    ("v_stair", 0.13, 0.067, 0.25, "m/s", "speed on stairs, along the slope, without gear"),
    ("g", 0.75, 0.66, 0.82, "-", "gear factor: gear slows walking to this share"),
    ("k_smoke", 0.5, 0.4, 0.84, "-", "smoke factor: smoke slows walking to this share"),
    ("vis_smoke", 10.0, None, None, "m", "visibility below which the air counts as smoky"),
    ("w_office", 2.0, 1.5, 3.0, "m", "search strip width: office, kitchen, classroom"),
    ("w_daycare", 1.0, 0.75, 1.5, "m", "search strip width: infant and preschool rooms"),
    ("w_warehouse", 3.0, 2.0, 4.0, "m", "search strip width: warehouse, storage"),
    ("w_lab", 2.0, 1.5, 3.0, "m", "search strip width: lab"),
    ("w_min", 1.0, None, None, "m", "narrowest search strip, in the thickest smoke"),
    ("v_s", 0.043, 0.014, 0.105, "m/s", "search speed: how fast a searcher moves while searching"),
    ("t_door", 8.0, 4.0, 15.0, "s", "time to open a door"),
    ("t_mark", 3.0, 2.0, 7.0, "s", "time to mark a door as cleared"),
    ("delay_mean", 165.0, 30.0, 220.0, "s", "pre-evacuation delay, mean"),
    ("delay_sd", 71.0, None, None, "s", "pre-evacuation delay, spread (standard deviation)"),
    ("a_adult", 0.012, 0.003, 0.06, "-", "share who cannot leave unaided: adults"),
    ("a_infant", 1.0, None, None, "-", "share who cannot leave unaided: ages 0 to 2"),
    ("a_preschool", 0.005, 0.003, 0.10, "-", "share who cannot leave unaided: ages 3 to 6"),
    ("kappa_adult", 1.0, None, None, "-", "vulnerability: adults"),
    ("kappa_child", 2.0, 1.0, 3.0, "-", "vulnerability: children"),
    ("D_origin", 5.0, 3.3, 9.9, "min", "minutes until unsurvivable: the hazard's room"),
    ("D_near", 6.0, 4.7, 9.7, "min", "minutes until unsurvivable: rooms near the hazard"),
    ("D_far", 20.0, 12.6, 22.0, "min", "minutes until unsurvivable: all other rooms"),
    ("near_m", 10.0, None, None, "m", "a room is 'near' the hazard if its door is this close (walking)"),
    ("v_carry", 0.2, 0.1, 0.3, "m/s", "speed when carrying someone out"),
    ("q_adult", 1.0, None, None, "people", "people one firefighter carries per trip: adults"),
    ("q_preschool", 1.0, 1.0, 2.0, "people", "people one firefighter carries per trip: ages 3 to 6"),
    ("q_infant", 2.0, 1.0, 5.0, "people", "people one firefighter carries per trip: ages 0 to 2"),
]
# Rows with a researched source (Person 1). Every other row is a fixed modeling choice.
SOURCED = {"v", "v_stair", "g", "k_smoke", "v_s", "t_door", "t_mark", "delay_mean", "delay_sd",
           "a_adult", "a_preschool", "D_origin", "D_near", "D_far", "v_carry", "q_preschool", "q_infant"}

# The OLD placeholder values (before Dec 13). Tests 1 to 23 check hand formulas that were
# worked out with these numbers, so the tests run on this frozen copy (TEST_P) and keep
# proving that the code matches the hand math. Test 24 redoes Figure 1 with the new values.
TEST_PARAM_ROWS = [
    # symbol, baseline, low, high, unit, meaning
    ("v", 1.2, 1.0, 1.4, "m/s", "walking speed in clear air, without gear"),
    ("v_stair", 0.5, 0.4, 0.7, "m/s", "speed on stairs, along the slope, without gear"),
    ("g", 0.75, 0.66, 0.82, "-", "gear factor: gear slows walking to this share"),
    ("k_smoke", 0.5, 0.3, 0.7, "-", "smoke factor: smoke slows walking to this share"),
    ("vis_smoke", 10.0, None, None, "m", "visibility below which the air counts as smoky"),
    ("w_office", 2.0, 1.5, 3.0, "m", "search strip width: office, kitchen, classroom"),
    ("w_daycare", 1.0, 0.75, 1.5, "m", "search strip width: infant and preschool rooms"),
    ("w_warehouse", 3.0, 2.0, 4.0, "m", "search strip width: warehouse, storage"),
    ("w_lab", 2.0, 1.5, 3.0, "m", "search strip width: lab"),
    ("w_min", 1.0, None, None, "m", "narrowest search strip, in the thickest smoke"),
    ("v_s", 0.5, 0.3, 0.8, "m/s", "search speed: how fast a searcher moves while searching"),
    ("t_door", 5.0, 3.0, 10.0, "s", "time to open a door"),
    ("t_mark", 5.0, 2.0, 10.0, "s", "time to mark a door as cleared"),
    ("delay_mean", 165.0, 89.0, 220.0, "s", "pre-evacuation delay, mean"),
    ("delay_sd", 71.0, None, None, "s", "pre-evacuation delay, spread (standard deviation)"),
    ("a_adult", 0.02, 0.0, 0.05, "-", "share who cannot leave unaided: adults"),
    ("a_infant", 1.0, None, None, "-", "share who cannot leave unaided: ages 0 to 2"),
    ("a_preschool", 0.2, 0.1, 0.4, "-", "share who cannot leave unaided: ages 3 to 6"),
    ("kappa_adult", 1.0, None, None, "-", "vulnerability: adults"),
    ("kappa_child", 2.0, 1.0, 3.0, "-", "vulnerability: children"),
    ("D_origin", 3.0, 2.0, 5.0, "min", "minutes until unsurvivable: the hazard's room"),
    ("D_near", 6.0, 4.0, 10.0, "min", "minutes until unsurvivable: rooms near the hazard"),
    ("D_far", 15.0, 10.0, 30.0, "min", "minutes until unsurvivable: all other rooms"),
    ("near_m", 10.0, None, None, "m", "a room is 'near' the hazard if its door is this close (walking)"),
    ("v_carry", 0.2, 0.1, 0.3, "m/s", "speed when carrying someone out"),
    ("q_adult", 1.0, None, None, "people", "people one firefighter carries per trip: adults"),
    ("q_preschool", 2.0, 1.0, 3.0, "people", "people one firefighter carries per trip: ages 3 to 6"),
    ("q_infant", 3.0, 2.0, 4.0, "people", "people one firefighter carries per trip: ages 0 to 2"),
]
TEST_P = dict((row[0], row[1]) for row in TEST_PARAM_ROWS)

PARAMS = pd.DataFrame(PARAM_ROWS, columns=["symbol", "baseline", "low", "high", "unit", "meaning"])
P = dict(zip(PARAMS.symbol, PARAMS.baseline))

# Room use -> (strip width, share who cannot leave unaided, vulnerability, people carried per trip)
USE = {
    "office": ("w_office", "a_adult", "kappa_adult", "q_adult"),
    "kitchen": ("w_office", "a_adult", "kappa_adult", "q_adult"),
    "lab": ("w_lab", "a_adult", "kappa_adult", "q_adult"),
    "warehouse": ("w_warehouse", "a_adult", "kappa_adult", "q_adult"),
    "storage": ("w_warehouse", "a_adult", "kappa_adult", "q_adult"),
    "classroom": ("w_office", "a_adult", "kappa_child", "q_adult"),
    "preschool": ("w_daycare", "a_preschool", "kappa_child", "q_preschool"),
    "infant": ("w_daycare", "a_infant", "kappa_child", "q_infant"),
}

CLEAR_AIR = 30.0       # visibility in meters used for "no smoke"
SECONDS_SINCE_ALARM = 180.0  # default: the sweep starts 3 minutes after the alarm (placeholder)


def load_params(path="data/parameters.xlsx"):
    """Read the group's parameters workbook and keep the rows this model uses.
    Returns (table, baseline dictionary)."""
    sheet = pd.read_excel(path)
    table = sheet[sheet.symbol.isin(PARAMS.symbol)][["symbol", "baseline", "low", "high", "unit", "meaning"]]
    table = pd.concat([table, PARAMS[~PARAMS.symbol.isin(table.symbol)]], ignore_index=True)
    return table, dict(zip(table.symbol, table.baseline.astype(float)))

# %% [markdown]
# ## Buildings: layout format A
#
# A building is three tables, normally three tabs of one Excel workbook:
#
# * **nodes**: `node_id, kind, floor, x_m, y_m`. `kind` is exit, door, junction or stair.
# * **edges**: `from_node, to_node`, optional `length_m` and `kind` (corridor or stair).
#   A blank length is the straight-line distance between the points. A piece that
#   joins two floors is a stair and needs its length (along the stairs).
# * **rooms**: `room_id, name, floor, x_m, y_m, width_m, depth_m, door_node, use,
#   headcount`, optional `minutes_unsurvivable`. The room is a rectangle with
#   lower-left corner (x_m, y_m). `use` is one of the keys of USE above.
#   `headcount` is how many people are normally in the room.
#
# Figure 1 has no measurements, so these are assumed: six 6 m x 5 m offices, an
# 18 m hallway 2 m wide with an exit at each end, doors at 5.5, 9 and 12.5 m,
# each 1 m from the hallway's center line, two people in each office.

# %%
NODE_KINDS = {"exit", "door", "junction", "stair"}
EDGE_KINDS = {"corridor", "stair", "outside"}
RECT = ("x_m", "y_m", "width_m", "depth_m")


def figure1():
    """Figure 1 in format A."""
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
        [("EW", "J1"), ("J1", "J2"), ("J2", "J3"), ("J3", "EE"),
         ("D1", "J1"), ("D2", "J2"), ("D3", "J3"), ("D4", "J1"), ("D5", "J2"), ("D6", "J3")],
        columns=["from_node", "to_node"],
    )
    rooms = pd.DataFrame(
        [
            ("R1", "Office NW", 1, 0.0, 1.0, 6.0, 5.0, "D1", "office", 2),
            ("R2", "Office N", 1, 6.0, 1.0, 6.0, 5.0, "D2", "office", 2),
            ("R3", "Office NE", 1, 12.0, 1.0, 6.0, 5.0, "D3", "office", 2),
            ("R4", "Office SW", 1, 0.0, -6.0, 6.0, 5.0, "D4", "office", 2),
            ("R5", "Office S", 1, 6.0, -6.0, 6.0, 5.0, "D5", "office", 2),
            ("R6", "Office SE", 1, 12.0, -6.0, 6.0, 5.0, "D6", "office", 2),
        ],
        columns=["room_id", "name", "floor", *RECT, "door_node", "use", "headcount"],
    )
    return prepare_building({"nodes": nodes, "edges": edges, "rooms": rooms})


def test_building():
    """A two-floor TEST building for checking the code: a daycare downstairs, offices
    and a lab upstairs, one stairwell. It is not Person 4's building 2 or 3.

    Floor 1: hallway y = 0 from the west exit (x = 0) to the east exit (x = 24),
    stairs at x = 22. Floor 2: the same hallway, reached only by the stairs (10 m)."""
    nodes = [("EW", "exit", 1, 0, 0), ("EE", "exit", 1, 24, 0),
             ("J11", "junction", 1, 4, 0), ("J12", "junction", 1, 12, 0), ("J13", "junction", 1, 18, 0),
             ("J14", "junction", 1, 20, 0), ("ST1", "stair", 1, 22, 0),
             ("D101", "door", 1, 4, 1), ("D102", "door", 1, 12, 1), ("D103", "door", 1, 20, 1),
             ("D104", "door", 1, 4, -1), ("D105", "door", 1, 12, -1), ("D106", "door", 1, 18, -1),
             ("ST2", "stair", 2, 22, 0), ("J21", "junction", 2, 4, 0), ("J22", "junction", 2, 12, 0),
             ("J23", "junction", 2, 20, 0),
             ("D201", "door", 2, 4, 1), ("D202", "door", 2, 12, 1), ("D203", "door", 2, 20, 1),
             ("D204", "door", 2, 4, -1), ("D205", "door", 2, 12, -1)]
    edges = [("EW", "J11"), ("J11", "J12"), ("J12", "J13"), ("J13", "J14"), ("J14", "ST1"), ("ST1", "EE"),
             ("D101", "J11"), ("D104", "J11"), ("D102", "J12"), ("D105", "J12"), ("D106", "J13"), ("D103", "J14"),
             ("J21", "J22"), ("J22", "J23"), ("J23", "ST2"),
             ("D201", "J21"), ("D204", "J21"), ("D202", "J22"), ("D205", "J22"), ("D203", "J23")]
    edges = pd.DataFrame(edges, columns=["from_node", "to_node"])
    edges["length_m"], edges["kind"] = None, None
    edges = pd.concat([edges, pd.DataFrame([("ST1", "ST2", 10.0, "stair")], columns=edges.columns)],
                      ignore_index=True)
    rooms = [("R101", "Infant room", 1, 0, 1, 8, 6, "D101", "infant", 6),
             ("R102", "Preschool A", 1, 8, 1, 8, 6, "D102", "preschool", 10),
             ("R103", "Office", 1, 16, 1, 8, 6, "D103", "office", 2),
             ("R104", "Kitchen", 1, 0, -7, 8, 6, "D104", "kitchen", 1),
             ("R105", "Preschool B", 1, 8, -7, 8, 6, "D105", "preschool", 10),
             ("R106", "Storage", 1, 16, -5, 4, 4, "D106", "storage", 0),
             ("R201", "Office", 2, 0, 1, 8, 6, "D201", "office", 3),
             ("R202", "Office", 2, 8, 1, 8, 6, "D202", "office", 3),
             ("R203", "Lab", 2, 16, 1, 8, 6, "D203", "lab", 2),
             ("R204", "Office", 2, 0, -7, 8, 6, "D204", "office", 3),
             ("R205", "Storage", 2, 8, -7, 8, 6, "D205", "storage", 0)]
    return prepare_building({
        "nodes": pd.DataFrame(nodes, columns=["node_id", "kind", "floor", "x_m", "y_m"]),
        "edges": edges,
        "rooms": pd.DataFrame(rooms, columns=["room_id", "name", "floor", *RECT, "door_node", "use", "headcount"]),
    })


def _blank(value):
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return isinstance(value, str) and (not value.strip() or value.strip().lower() in ("nan", "none"))


def _yes(value):
    """True for yes / y / true / x / blocked / any nonzero number (how 'blocked' is typed)."""
    if _blank(value):
        return False
    text = str(value).strip().lower()
    if text in ("yes", "y", "true", "x", "blocked"):
        return True
    try:
        return float(text) != 0
    except ValueError:
        return False


def prepare_building(raw):
    """Tidy a building's tables and fill in what can be worked out: ids as text,
    floor 1 when blank, edge lengths from coordinates, stairs where a piece joins two
    floors, room areas from rectangles, use 'office' and headcount 0 when blank,
    blocked = no when blank.
    Does not look for mistakes (check_building does that)."""
    nodes, edges, rooms = raw["nodes"].copy(), raw["edges"].copy(), raw["rooms"].copy()
    nodes["node_id"] = nodes["node_id"].astype(str).str.strip()
    nodes["kind"] = nodes["kind"].astype(str).str.strip().str.lower()
    nodes["floor"] = (nodes["floor"] if "floor" in nodes else 1)
    nodes["floor"] = pd.Series(nodes["floor"]).fillna(1).astype(int).values
    for col in ("from_node", "to_node"):
        edges[col] = edges[col].astype(str).str.strip()
    for col in ("room_id", "door_node"):
        rooms[col] = rooms[col].astype(str).str.strip()

    # Edges: length from coordinates when blank; stair when the two ends are on different floors
    xy = {n.node_id: (float(n.x_m), float(n.y_m)) for n in nodes.itertuples()}
    floor_of = dict(zip(nodes.node_id, nodes.floor))
    if "length_m" not in edges:
        edges["length_m"] = None
    if "kind" not in edges:
        edges["kind"] = None
    edges["coord_length_m"] = [math.dist(xy[a], xy[b]) if a in xy and b in xy else float("nan")
                               for a, b in zip(edges.from_node, edges.to_node)]
    edges["length_given"] = [not _blank(v) for v in edges.length_m]
    edges["length_m"] = [c if _blank(v) else float(v) for v, c in zip(edges.length_m, edges.coord_length_m)]
    edges["kind"] = [
        str(k).strip().lower() if not _blank(k)
        else ("stair" if floor_of.get(a) is not None and floor_of.get(a) != floor_of.get(b) else "corridor")
        for k, a, b in zip(edges.kind, edges.from_node, edges.to_node)
    ]
    edges["blocked"] = [_yes(v) for v in (edges["blocked"] if "blocked" in edges else [None] * len(edges))]

    # Rooms
    if "name" not in rooms:
        rooms["name"] = rooms["room_id"]
    rooms["name"] = [str(n) if not _blank(n) else r for r, n in zip(rooms.room_id, rooms["name"])]
    rooms["floor"] = rooms["floor"] if "floor" in rooms else [floor_of.get(d, 1) for d in rooms.door_node]
    rooms["floor"] = pd.Series(rooms["floor"]).fillna(1).astype(int).values
    rooms["use"] = [str(u).strip().lower() if not _blank(u) else "office"
                    for u in (rooms["use"] if "use" in rooms else [None] * len(rooms))]
    rooms["headcount"] = [0.0 if _blank(h) else float(h)
                          for h in (rooms["headcount"] if "headcount" in rooms else [None] * len(rooms))]
    if "area_m2" not in rooms:
        rooms["area_m2"] = None
    if all(c in rooms for c in RECT):
        rect = [float(w) * float(d) if not (_blank(w) or _blank(d)) else float("nan")
                for w, d in zip(rooms.width_m, rooms.depth_m)]
        rooms["area_m2"] = [ra if _blank(a) else float(a) for a, ra in zip(rooms.area_m2, rect)]
    rooms["area_m2"] = [float("nan") if _blank(a) else float(a) for a in rooms.area_m2]
    if "minutes_unsurvivable" not in rooms:
        rooms["minutes_unsurvivable"] = None
    return {"nodes": nodes, "edges": edges, "rooms": rooms}


def load_building(path):
    """Read a building workbook (tabs nodes, edges, rooms; other tabs are ignored)."""
    tabs = pd.read_excel(path, sheet_name=None)
    missing = [t for t in ("nodes", "edges", "rooms") if t not in tabs]
    if missing:
        raise ValueError(f"The workbook has no tab named {', '.join(missing)}. "
                         "It needs three tabs: nodes, edges, rooms.")
    return prepare_building({"nodes": tabs["nodes"], "edges": tabs["edges"], "rooms": tabs["rooms"]})


LAYOUT_HELP = [
    ("tab", "column", "what to type"),
    ("nodes", "node_id", "A short unique name for a point, e.g. EW, J1, D1, ST1."),
    ("nodes", "kind", "exit, door, junction (a bend or branch in a hallway) or stair (top or bottom of a stairwell)."),
    ("nodes", "floor", "Floor number, 1 for the ground floor. Blank means 1."),
    ("nodes", "x_m, y_m", "Position in meters from a fixed corner. Use the same corner on every floor, so a "
                          "stairwell has the same x and y on both floors."),
    ("edges", "from_node, to_node", "Two points joined by a straight piece of hallway, or by a flight of stairs."),
    ("edges", "length_m", "Leave blank for hallways: it is worked out from the coordinates. REQUIRED for stairs "
                          "(the walking length along the stairs, e.g. about 10 m per floor)."),
    ("edges", "kind", "Optional: corridor or stair. Blank: stair if the two points are on different floors. "
                      "(outside = a path outside the building, walked in clear air; rarely needed.)"),
    ("edges", "blocked", "Optional: yes if this piece is blocked and cannot be used (debris, fire, locked). "
                         "Blank means open."),
    ("rooms", "room_id", "A short unique name, e.g. R101."),
    ("rooms", "name", "Any label, e.g. Infant room. Optional."),
    ("rooms", "floor", "Floor number. Blank means 1."),
    ("rooms", "x_m, y_m", "Lower-left corner of the room's rectangle, in meters."),
    ("rooms", "width_m, depth_m", "Size of the rectangle along x and along y. Area = width x depth."),
    ("rooms", "door_node", "The node_id of the room's door. It should sit on the room's outline."),
    ("rooms", "use", "office, kitchen, lab, warehouse, storage, classroom, preschool (ages 3-6) or infant (0-2)."),
    ("rooms", "headcount", "How many people are normally in the room. 0 for an empty storage room."),
    ("rooms", "minutes_unsurvivable", "Optional. Leave blank: it is set from the hazard's location "
                                      "(D_origin, D_near, D_far). Fill in only to override one room."),
    ("rooms", "area_m2", "Optional. Only for a room that is not a rectangle: give its area and leave the "
                         "rectangle blank; it will not be drawn."),
    ("", "", "Tip: upload the workbook in the visualizer and open the Building check tab. It draws the plan "
             "and lists problems in plain words."),
]


def save_building(building, path, with_help=False):
    """Write a building to a workbook in format A (a file name or a file-like object)."""
    with pd.ExcelWriter(path, engine="openpyxl") as xl:
        if with_help:
            pd.DataFrame(LAYOUT_HELP[1:], columns=LAYOUT_HELP[0]).to_excel(xl, sheet_name="how to fill in", index=False)
        building["nodes"].to_excel(xl, sheet_name="nodes", index=False)
        edges = building["edges"].copy()
        if "length_given" in edges:  # keep typed lengths only, so blanks stay blank
            edges["length_m"] = [l if g else None for l, g in zip(edges.length_m, edges.length_given)]
        edges.drop(columns=["coord_length_m", "length_given"], errors="ignore").to_excel(xl, sheet_name="edges",
                                                                                        index=False)
        building["rooms"].to_excel(xl, sheet_name="rooms", index=False)


REQUIRED = {"nodes": ["node_id", "kind", "x_m", "y_m"], "edges": ["from_node", "to_node"],
            "rooms": ["room_id", "door_node"]}


def check_building(raw):
    """List the problems in a building in plain words. Returns (errors, warnings).
    Errors stop the model; warnings are worth a look."""
    errors, warnings = [], []
    for tab, cols in REQUIRED.items():
        if tab not in raw:
            errors.append(f"There is no '{tab}' table.")
            continue
        errors += [f"The '{tab}' table has no '{c}' column." for c in cols if c not in raw[tab]]
    if errors:
        return errors, warnings
    try:
        b = prepare_building(raw)
    except Exception as exc:  # e.g. text where a number should be
        return [f"Could not read the tables: {exc}"], warnings
    nodes, edges, rooms = b["nodes"], b["edges"], b["rooms"]

    ids = set(nodes.node_id)
    errors += [f"Point {d} appears more than once in nodes." for d in nodes.node_id[nodes.node_id.duplicated()].unique()]
    for n in nodes.itertuples():
        if n.kind not in NODE_KINDS:
            errors.append(f"Point {n.node_id} has kind '{n.kind}'; it must be exit, door, junction or stair.")
        if _blank(n.x_m) or _blank(n.y_m):
            errors.append(f"Point {n.node_id} is missing a coordinate.")
    if not (nodes.kind == "exit").any():
        errors.append("There is no exit. Give at least one point the kind 'exit'.")

    floor_of = dict(zip(nodes.node_id, nodes.floor))
    for e in edges.itertuples():
        name = f"{e.from_node}-{e.to_node}"
        missing = [end for end in (e.from_node, e.to_node) if end not in ids]
        errors += [f"Hallway piece {name} names point {m}, which is not in nodes." for m in missing]
        if missing:
            continue
        if e.kind not in EDGE_KINDS:
            errors.append(f"Piece {name} has kind '{e.kind}'; it must be corridor or stair.")
        same_floor = floor_of[e.from_node] == floor_of[e.to_node]
        if not same_floor and not e.length_given:
            errors.append(f"Piece {name} joins floors {floor_of[e.from_node]} and {floor_of[e.to_node]}; "
                          "give its length_m (the walking length along the stairs).")
        elif same_floor and e.length_given and e.coord_length_m > 0 and abs(e.length_m / e.coord_length_m - 1) > 0.10:
            warnings.append(f"Hallway piece {name} is {e.length_m:g} m in the table, but the coordinates say "
                            f"{e.coord_length_m:.1f} m.")
        if e.length_m <= 0:
            errors.append(f"Piece {name} has zero length (two points in the same spot?).")

    errors += [f"Room {d} appears more than once in rooms." for d in rooms.room_id[rooms.room_id.duplicated()].unique()]
    kind_of = dict(zip(nodes.node_id, nodes.kind))
    xy = {n.node_id: (float(n.x_m), float(n.y_m)) for n in nodes.itertuples()}
    has_rect = all(c in rooms for c in RECT)
    for r in rooms.itertuples():
        if r.door_node not in ids:
            errors.append(f"Room {r.room_id}'s door {r.door_node} is not in nodes.")
        elif kind_of[r.door_node] != "door":
            warnings.append(f"Room {r.room_id}'s door {r.door_node} has kind '{kind_of[r.door_node]}', not 'door'.")
        elif floor_of[r.door_node] != r.floor:
            warnings.append(f"Room {r.room_id} is on floor {r.floor} but its door {r.door_node} is on floor "
                            f"{floor_of[r.door_node]}.")
        if _blank(r.area_m2) or r.area_m2 <= 0:
            errors.append(f"Room {r.room_id} has no area: give width_m and depth_m (or area_m2).")
        if r.use not in USE:
            errors.append(f"Room {r.room_id} has use '{r.use}'; it must be one of {', '.join(USE)}.")
        if r.headcount < 0:
            errors.append(f"Room {r.room_id} has a negative headcount.")
        if not _blank(r.minutes_unsurvivable) and float(r.minutes_unsurvivable) <= 0:
            errors.append(f"Room {r.room_id} has minutes_unsurvivable of {r.minutes_unsurvivable}; it must be above 0.")
        if has_rect and r.door_node in xy and not _blank(r.width_m):
            x, y = xy[r.door_node]
            dx = max(r.x_m - x, 0, x - (r.x_m + r.width_m))
            dy = max(r.y_m - y, 0, y - (r.y_m + r.depth_m))
            if math.hypot(dx, dy) > 1.5:
                warnings.append(f"Room {r.room_id}'s door {r.door_node} is {math.hypot(dx, dy):.1f} m from the "
                                "room's outline. Check the coordinates.")
    if len(rooms) and rooms.headcount.sum() == 0:
        warnings.append("No room has any people (headcount). Every room's harm is zero, so the plan only "
                        "minimizes the sweep time.")

    G = nx.Graph()
    G.add_nodes_from(ids)
    G.add_edges_from((e.from_node, e.to_node) for e in edges.itertuples() if e.from_node in ids and e.to_node in ids)
    exits = set(nodes.node_id[nodes.kind == "exit"])
    for r in rooms.itertuples():
        if r.door_node in ids and exits and not any(nx.has_path(G, r.door_node, x) for x in exits):
            errors.append(f"Room {r.room_id}'s door {r.door_node} cannot reach any exit. A hallway piece is missing.")
    # Pieces marked blocked: a room they cut off is worth a warning, not an error
    shut = {frozenset((e.from_node, e.to_node)) for e in edges.itertuples() if e.blocked}
    if shut:
        open_G = nx.Graph()
        open_G.add_nodes_from(ids)
        open_G.add_edges_from(tuple(p) for p in ({frozenset(e) for e in G.edges()} - shut) if len(p) == 2)
        for r in rooms.itertuples():
            if (r.door_node in ids and exits and any(nx.has_path(G, r.door_node, x) for x in exits)
                    and not any(nx.has_path(open_G, r.door_node, x) for x in exits)):
                warnings.append(f"Room {r.room_id} is cut off by the blocked hallway piece(s): no exit can be "
                                "reached from its door, so it is left out of the plan.")
    warnings += [f"Point {n} is not joined to anything." for n in sorted(ids) if G.degree(n) == 0]
    return errors, warnings

# %% [markdown]
# ## Steps 1 to 4: the scenario
#
# `build()` turns a building and a situation into every number the planner needs.

# %%
def walking_speed(P, visibility_m, stair=False):
    """Step 2. Speed in m/s: v (or v_stair on stairs) x g, times k_smoke if smoky."""
    speed = (P["v_stair"] if stair else P["v"]) * P["g"]
    if visibility_m < P["vis_smoke"]:
        speed *= P["k_smoke"]
    return speed


def strip_width(P, visibility_m, use="office"):
    """How wide a strip a searcher checks while moving. In clear air it depends on the
    room type (w_use). In smoke a searcher sees about the visibility distance to each
    side (2 x visibility), but never less than w_min (feeling with hands and a tool)."""
    w_use = P[USE[use][0]]
    return min(w_use, max(P["w_min"], 2 * visibility_m))


def room_time(P, area_m2, visibility_m, team_size=1, use="office"):
    """Step 3. Open the door + search the room + mark the door, in seconds.
    Search time = area / (strip width x search speed). A team of k searchers side by
    side covers k strips at once."""
    search = area_m2 / (team_size * strip_width(P, visibility_m, use) * P["v_s"])
    return P["t_door"] + search + P["t_mark"]


def phi(z):
    """Normal cumulative distribution: the share of a bell curve below z."""
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def share_left(P, seconds_since_alarm):
    """F: share of able occupants who have already left when the sweep starts.
    People start leaving after a pre-evacuation delay that follows a bell curve
    (mean delay_mean, spread delay_sd)."""
    return phi((seconds_since_alarm - P["delay_mean"]) / P["delay_sd"])


class _Reach(dict):
    """A table of shortest walking times (or distances) from one point. A point that
    cannot be reached at all (a blocked hallway cut the way) counts as infinitely far."""
    def __missing__(self, key):
        return math.inf


def _shortest(G, weight):
    return {a: _Reach(d) for a, d in nx.all_pairs_dijkstra_path_length(G, weight=weight)}


def piece_label(a, b):
    return f"{a}–{b}"


def blocked_pieces(building):
    """The hallway pieces marked blocked in the building's edges table, as (from, to) pairs."""
    e = building["edges"]
    if "blocked" not in e:
        return []
    return [(a, b) for a, b, x in zip(e.from_node, e.to_node, e.blocked) if _yes(x)]


def set_blocked(building, pieces=()):
    """A copy of the building in which exactly these pieces are blocked (none by default)."""
    want = {frozenset(p) for p in pieces}
    b = {k: v.copy() for k, v in building.items()}
    b["edges"]["blocked"] = [frozenset((a, c)) in want for a, c in zip(b["edges"].from_node, b["edges"].to_node)]
    return b


def hallway_pieces(building):
    """Pieces worth testing for a blockage: hallways and stairs, but not the short piece
    from a room's door to the hallway (blocking that just shuts the room) and not
    outside paths."""
    doors = set(building["rooms"].door_node)
    e = building["edges"]
    return [(a, b) for a, b, k in zip(e.from_node, e.to_node, e.kind)
            if k != "outside" and a not in doors and b not in doors]


def _around(box, p, q):
    """The shorter way around a rectangle box = (x0, x1, y0, y1) from point p to point q:
    step out to the nearest point of the outline, follow the outline past its corners,
    step in to q. Returns the list of points."""
    x0, x1, y0, y1 = box
    w, h = x1 - x0, y1 - y0
    L = 2 * (w + h)

    def onto(pt):  # nearest point on the outline
        x, y = pt
        cx, cy = min(max(x, x0), x1), min(max(y, y0), y1)
        options = [(cx, y0), (x1, cy), (cx, y1), (x0, cy)]
        return min(options, key=lambda c: math.dist(c, pt))

    def pos(c):    # distance along the outline, counterclockwise from (x0, y0)
        x, y = c
        if abs(y - y0) < 1e-9:
            return x - x0
        if abs(x - x1) < 1e-9:
            return w + (y - y0)
        if abs(y - y1) < 1e-9:
            return w + h + (x1 - x)
        return 2 * w + h + (y1 - y)

    cp, cq = onto(p), onto(q)
    sp, sq = pos(cp), pos(cq)
    ahead = (sq - sp) % L
    corners = [((x0, y0), 0.0), ((x1, y0), w), ((x1, y1), w + h), ((x0, y1), 2 * w + h)]
    if ahead <= L - ahead:   # counterclockwise is shorter (or equal)
        mid = sorted((c for c, s in corners if 0 < (s - sp) % L < ahead), key=lambda c: (pos(c) - sp) % L)
    else:
        mid = sorted((c for c, s in corners if 0 < (sp - s) % L < L - ahead), key=lambda c: (sp - pos(c)) % L)
    path = []
    for pt in [tuple(p), cp, *mid, cq, tuple(q)]:
        if not path or math.dist(path[-1], pt) > 1e-9:
            path.append(pt)
    return path


OUTSIDE_MARGIN = 1.0   # m: the outside path keeps this far from the building's walls


def outside_paths(building, margin=OUTSIDE_MARGIN):
    """Paths around the OUTSIDE of the building between every two exits on the same
    floor: out of one exit, around the building's bounding rectangle (margin m from the
    walls) the shorter way, in at the other exit. Returns (exit_a, exit_b, length_m, points)."""
    nodes, rooms = building["nodes"], building["rooms"]
    has_rect = all(c in rooms for c in RECT)
    out = []
    for f, ex in nodes[nodes.kind == "exit"].groupby("floor"):
        if len(ex) < 2:
            continue
        on = nodes[nodes.floor == f]
        xs, ys = list(on.x_m.astype(float)), list(on.y_m.astype(float))
        if has_rect:
            rf = rooms[(rooms.floor == f) & rooms.width_m.notna()]
            xs += list(rf.x_m.astype(float)) + list((rf.x_m + rf.width_m).astype(float))
            ys += list(rf.y_m.astype(float)) + list((rf.y_m + rf.depth_m).astype(float))
        box = (min(xs) - margin, max(xs) + margin, min(ys) - margin, max(ys) + margin)
        pts = {n.node_id: (float(n.x_m), float(n.y_m)) for n in ex.itertuples()}
        for a, b in itertools.combinations(sorted(pts), 2):
            via = _around(box, pts[a], pts[b])
            out.append((a, b, sum(math.dist(u, v) for u, v in zip(via, via[1:])), via))
    return out


def build(building, P, visibility_m=CLEAR_AIR, team_size=1, seconds_since_alarm=SECONDS_SINCE_ALARM,
          hazard_room=None, starts=None, carry=True, blocked=(), outside=False):
    """Steps 1 to 5. Returns everything the planner needs.
    starts: the points firefighters may start from (default: every exit).
    carry: add the expected time to carry out people who cannot leave on their own.
    blocked: hallway pieces (from, to) that cannot be used, on top of any marked
             blocked in the edges table. They are left out of the network.
    outside: firefighters may walk around the outside of the building between exits."""
    nodes, edges, rooms = building["nodes"], building["edges"], building["rooms"]
    shut = {frozenset(p) for p in [*blocked_pieces(building), *blocked]}

    # Steps 1 and 2: the network, with a walking time on every piece. Blocked pieces are
    # left out. Outside there is no smoke, so outside paths use the clear-air speed.
    G = nx.Graph()
    for nd in nodes.itertuples():
        G.add_node(nd.node_id, kind=nd.kind, xy=(float(nd.x_m), float(nd.y_m)), floor=int(nd.floor))
    full = G.copy()                                    # every piece, blocked or not (for the hazard)
    for e in edges.itertuples():
        vis = CLEAR_AIR if e.kind == "outside" else visibility_m
        speed = walking_speed(P, vis, stair=(e.kind == "stair"))
        attrs = dict(length=float(e.length_m), kind=e.kind, time=float(e.length_m) / speed)
        full.add_edge(e.from_node, e.to_node, **attrs)
        if frozenset((e.from_node, e.to_node)) not in shut:
            G.add_edge(e.from_node, e.to_node, **attrs)
    if outside:
        for a, b, length, via in outside_paths(building):
            if not G.has_edge(a, b):
                G.add_edge(a, b, length=length, kind="outside", time=length / walking_speed(P, CLEAR_AIR),
                           via=via, via_from=a)
    time = _shortest(G, "time")
    exits = [n for n, d in G.nodes(data=True) if d["kind"] == "exit"]

    S = SimpleNamespace(G=G, P=dict(P), building=building, visibility=visibility_m, team_size=team_size,
                        time=time, exits=exits, starts=list(starts) if starts else list(exits),
                        rooms=list(rooms.room_id), door=dict(zip(rooms.room_id, rooms.door_node)),
                        hazard_room=hazard_room, seconds_since_alarm=seconds_since_alarm, carry=carry,
                        blocked=[(a, b) for a, b in zip(edges.from_node, edges.to_node)
                                 if frozenset((a, b)) in shut],
                        outside=outside)
    S.exit_time = {n: min((time[n][e] for e in exits), default=math.inf) for n in G.nodes}
    S.exit_of = {n: min(exits, key=lambda e: time[n][e]) for n in G.nodes}

    # A room is CUT OFF when no firefighter can reach its door from an allowed starting
    # point, or no exit can be reached from its door. It cannot be swept from inside, so it
    # is reported and left out of the plan.
    S.cut_off = [r for r in S.rooms if S.exit_time[S.door[r]] == math.inf
                 or min(time[s][S.door[r]] for s in S.starts) == math.inf]
    S.rooms = [r for r in S.rooms if r not in S.cut_off]

    # Step 3: room times
    S.cost = {r.room_id: room_time(P, float(r.area_m2), visibility_m, team_size, r.use) for r in rooms.itertuples()}

    # Step 4: who might be inside, and how urgent the room is. Nearness to the hazard uses
    # the whole building, blocked pieces included: smoke and heat are not stopped by debris.
    F = share_left(P, seconds_since_alarm)
    dist = _shortest(G, "length")
    dist_full = _shortest(full, "length")
    S.F, S.omega, S.rescue, S.carry_exit, rows = F, {}, {}, {}, []
    for r in rooms.itertuples():
        _, a_key, k_key, q_key = USE[r.use]
        a, kappa, N = P[a_key], P[k_key], float(r.headcount)
        p = a + (1 - a) * (1 - F)          # chance each person is still inside
        n = N * p                           # expected people still inside
        if not _blank(r.minutes_unsurvivable):
            D = float(r.minutes_unsurvivable)
        elif hazard_room is None:
            D = P["D_far"]
        elif r.room_id == hazard_room:
            D = P["D_origin"]
        elif dist_full[r.door_node][S.door[hazard_room]] <= P["near_m"]:
            D = P["D_near"]
        else:
            D = P["D_far"]
        S.omega[r.room_id] = kappa * n / D  # urgency, people per minute

        # Step 5: carrying out. The a x N people who cannot leave on their own are all
        # still inside. Each trip carries q people (team_size x q for a team) to the
        # nearest exit at v_carry, then the firefighter walks back to the room's door.
        # Expected carry-out time = expected trips x one round trip.
        door = r.door_node
        exit_near = min(exits, key=lambda x: dist[door][x])
        d_exit = dist[door][exit_near]
        n_carry = a * N
        trips = n_carry / (team_size * P[q_key])
        trip = d_exit / P["v_carry"] + time[door][exit_near]
        cut = r.room_id in S.cut_off
        S.carry_exit[r.room_id] = exit_near
        S.rescue[r.room_id] = trips * trip if carry and not cut and trips > 0 else 0.0
        rows.append((r.room_id, r.name, r.floor, r.use, N, r.area_m2,
                     team_size * strip_width(P, visibility_m, r.use), S.cost[r.room_id] - P["t_door"] - P["t_mark"],
                     S.cost[r.room_id], p, n, kappa, D, S.omega[r.room_id],
                     n_carry, trips, d_exit, S.rescue[r.room_id], cut))
    S.room_table = pd.DataFrame(rows, columns=[
        "room", "name", "floor", "use", "headcount", "area_m2", "strip_width_m", "search_s", "room_time_s",
        "p_still_inside", "expected_inside", "vulnerability", "minutes_unsurvivable", "urgency",
        "expected_carried", "expected_trips", "exit_distance_m", "carry_out_s", "cut_off"]).round(4)
    return S

# %% [markdown]
# ## Step 6: scoring a plan
#
# A plan = a starting point for each firefighter + an ordered list of rooms for each.
# Each firefighter walks to the first room's door, does the room, carries out anyone
# who cannot leave (expected time), walks to the next door, and so on, then walks out
# by the nearest exit.
#
# * T = when the last firefighter is out (seconds).
# * H = sum over rooms of urgency x the minute the room's search finishes (the people
#   are found then). The carry-out comes after, so it delays the LATER rooms only.
#
# Goal "harm": smallest H, then smallest T. Goal "time": smallest T, then smallest
# total of the finish times, then smallest H.

# %%
def evaluate(S, starts, routes):
    """The fast scorer used inside every search: returns (T, total of finish times, H)."""
    T = total = H = 0.0
    for start, rooms in zip(starts, routes):
        t, here = 0.0, start
        for r in rooms:
            t += S.time[here][S.door[r]] + S.cost[r]   # walk to the door, then open, search, mark
            H += S.omega[r] * t                        # the room's people are found now
            t += S.rescue[r]                           # expected carry-out: to the exit and back
            here = S.door[r]
        t += S.exit_time[here]                         # walk out by the nearest exit
        if t == math.inf:                              # a blocked hallway makes this route impossible
            return math.inf, math.inf, math.inf
        T = max(T, t)
        total += t
    return T, total, H / 60.0


def plan_key(S, starts, routes, goal):
    T, total, H = evaluate(S, starts, routes)
    if goal == "harm":
        return (round(H, 9), round(T, 6), round(total, 6))
    return (round(T, 6), round(total, 6), round(H, 9))


def score(S, starts, routes):
    """Full scoring of one plan, with the route table."""
    names = [f"FF{i + 1}" for i in range(len(starts))] if S.team_size == 1 else ["Team"]
    finish, table = {}, []
    for name, start, rooms in zip(names, starts, routes):
        t, here = 0.0, start
        for k, r in enumerate(rooms):
            t += S.time[here][S.door[r]]
            arrive = t
            t += S.cost[r]
            done = t
            t += S.rescue[r]
            table.append((name, start, k + 1, r, arrive, done, S.rescue[r], t))
            here = S.door[r]
        out = S.exit_of[here]
        t += S.exit_time[here]
        finish[name] = t
        table.append((name, start, "out", out, t, t, 0.0, t))
    T, total, H = evaluate(S, starts, routes)
    routes_table = pd.DataFrame(table, columns=["firefighter", "start", "order", "room", "arrive_s", "done_s",
                                                "carry_s", "leave_s"])
    return dict(T=T, H=H, total=total, finish=finish, starts=list(starts), routes=[list(r) for r in routes],
                names=names, table=routes_table.round(1), scenario=S, feasible=T < math.inf,
                cut_off=list(S.cut_off), blocked=list(S.blocked))

# %% [markdown]
# ## Step 6a: trying every plan (small buildings)

# %%
def ordered_splits(rooms, n):
    """Every way to give each of n firefighters an ordered list of rooms
    (some lists may be empty). For 6 rooms and 2 firefighters: 6! x 7 = 5,040."""
    for perm in itertools.permutations(rooms):
        for cuts in itertools.combinations_with_replacement(range(len(rooms) + 1), n - 1):
            parts, prev = [], 0
            for c in cuts:
                parts.append(list(perm[prev:c]))
                prev = c
            parts.append(list(perm[prev:]))
            yield parts


def count_plans(n_rooms, n_units, n_starts):
    """How many plans 'try every plan' checks."""
    return (math.comb(n_starts + n_units - 1, n_units) * math.factorial(n_rooms)
            * math.comb(n_rooms + n_units - 1, n_units - 1))


EXHAUSTIVE_LIMIT = 300_000   # above this, 'auto' uses the fast method


def exhaustive(S, n, goal="harm"):
    """Try every plan. Returns the best, how many were checked and how many tie on the goal."""
    best_key, best_plan, ties, checked = None, None, 0, 0
    for starts in itertools.combinations_with_replacement(S.starts, n):
        for parts in ordered_splits(S.rooms, n):
            checked += 1
            key = plan_key(S, starts, parts, goal)
            if best_key is None or key[0] < best_key[0]:
                ties = 0
            if best_key is None or key < best_key:
                best_key, best_plan = key, (starts, parts)
            if key[0] == best_key[0]:
                ties += 1
    best = score(S, *best_plan)
    best.update(plans_checked=checked, plans_tied=ties, method="try every plan")
    return best

# %% [markdown]
# ## Step 6b: the fast method (large buildings)
#
# 1. **Greedy start.** The firefighter who is free soonest takes the next room:
#    for the harm goal, the room with the most urgency per second of effort
#    (urgency / (walk + room time + carry-out)); for the time goal, the nearest room.
#    Repeated for each choice of starting points.
# 2. **Improve by small changes.** Try every single change: move one room to
#    another place in any route, swap two rooms, reverse a stretch of one route, or
#    move one firefighter's starting point. Keep the best change if it helps.
#    Repeat until no single change helps.
# 3. **Restarts.** Steps 1-2 are repeated from several random plans; the best
#    result wins. (A fixed random seed makes the answer repeatable.)

# %%
def greedy(S, starts, goal):
    free, pos = [0.0] * len(starts), list(starts)
    routes = [[] for _ in starts]
    left = list(S.rooms)
    while left:
        # The firefighter who is free soonest and can still reach a room takes the next one
        # (after a blockage some rooms may be out of a firefighter's reach).
        for u in sorted(range(len(starts)), key=lambda i: free[i]):
            reach = [r for r in left if S.time[pos[u]][S.door[r]] < math.inf]
            if reach:
                break
        else:                                  # nobody can reach what is left: no workable plan
            routes[0].extend(left)
            break
        def rank(r):
            walk = S.time[pos[u]][S.door[r]]
            if goal == "harm":
                return (-S.omega[r] / (walk + S.cost[r] + S.rescue[r]), walk)
            return (walk, 0)
        r = min(reach, key=rank)
        free[u] += S.time[pos[u]][S.door[r]] + S.cost[r] + S.rescue[r]
        pos[u] = S.door[r]
        routes[u].append(r)
        left.remove(r)
    return list(starts), routes


def neighbors(S, starts, routes):
    """Every plan one small change away."""
    m = len(routes)
    spots = [(u, i) for u in range(m) for i in range(len(routes[u]))]
    for u, i in spots:                                  # move one room somewhere else
        for v in range(m):
            for j in range(len(routes[v]) + (0 if v == u else 1)):
                if v == u and j == i:
                    continue
                new = [list(r) for r in routes]
                room = new[u].pop(i)
                new[v].insert(j, room)
                yield starts, new
    for a in range(len(spots)):                         # swap two rooms
        for b in range(a + 1, len(spots)):
            (u, i), (v, j) = spots[a], spots[b]
            new = [list(r) for r in routes]
            new[u][i], new[v][j] = new[v][j], new[u][i]
            yield starts, new
    for u in range(m):                                  # reverse a stretch of one route
        for i in range(len(routes[u])):
            for j in range(i + 2, len(routes[u]) + 1):
                new = [list(r) for r in routes]
                new[u][i:j] = reversed(new[u][i:j])
                yield starts, new
    for u in range(m):                                  # change one starting point
        for s in S.starts:
            if s != starts[u]:
                new_starts = list(starts)
                new_starts[u] = s
                yield new_starts, routes


def improve(S, starts, routes, goal):
    key = plan_key(S, starts, routes, goal)
    while True:
        best = min(((plan_key(S, s, r, goal), s, r) for s, r in neighbors(S, starts, routes)),
                   key=lambda x: x[0], default=None)
        if best is None or best[0] >= key:
            return starts, routes
        key, starts, routes = best


def fast_method(S, n, goal="harm", restarts=8, seed=0):
    rng = random.Random(seed)
    combos = list(itertools.combinations_with_replacement(S.starts, n))
    if len(combos) > 40:
        combos = rng.sample(combos, 40)
    seeds = sorted((greedy(S, c, goal) for c in combos), key=lambda sr: plan_key(S, *sr, goal))[:3]
    for _ in range(restarts):
        order = list(S.rooms)
        rng.shuffle(order)
        cuts = sorted(rng.randint(0, len(order)) for _ in range(n - 1))
        parts = [order[a:b] for a, b in zip([0] + cuts, cuts + [len(order)])]
        seeds.append(([rng.choice(S.starts) for _ in range(n)], parts))
    best_key, best = None, None
    for s, r in seeds:
        s, r = improve(S, s, r, goal)
        k = plan_key(S, s, r, goal)
        if best_key is None or k < best_key:
            best_key, best = k, (s, r)
    result = score(S, *best)
    result.update(plans_checked=None, plans_tied=None, method="fast method")
    return result


def lower_bounds(S, n):
    """Numbers no plan can beat.
    * Each room's check cannot finish before a firefighter walks straight to it from
      the best starting point and does it: earliest_r.  H >= sum of urgency x earliest_r.
    * T >= earliest_r + carry-out + walk out, for every room.  T >= total room work
      (room times + carry-outs) / n, because someone must do at least an equal share."""
    earliest = {r: min(S.time[s][S.door[r]] for s in S.starts) + S.cost[r] for r in S.rooms}
    H = sum(S.omega[r] * earliest[r] for r in S.rooms) / 60.0
    T = max(max((earliest[r] + S.rescue[r] + S.exit_time[S.door[r]] for r in S.rooms), default=0.0),
            sum(S.cost[r] + S.rescue[r] for r in S.rooms) / n)
    return dict(H=H, T=T)


def plan_sweep(building, P, visibility_m=CLEAR_AIR, together=False, firefighters=2, goal="harm",
               method="auto", starts=None, seconds_since_alarm=SECONDS_SINCE_ALARM, hazard_room=None, restarts=8,
               carry=True, blocked=(), outside=False):
    """The whole model in one call.
    together: all firefighters work as one team.  goal: 'harm' or 'time'.
    method: 'auto', 'exhaustive' or 'fast'.  starts: allowed starting points (default: exits).
    carry: include the expected time to carry out people who cannot leave on their own.
    blocked: hallway pieces (from, to) that cannot be used.  outside: allow walking around
    the outside of the building between exits.
    If a blockage leaves no workable plan (e.g. one firefighter, a hallway cut in two, no
    outside path), the result has feasible = False and T = H = infinity."""
    team = firefighters if together else 1
    units = 1 if together else firefighters
    S = build(building, P, visibility_m, team, seconds_since_alarm, hazard_room, starts, carry, blocked, outside)
    n_plans = count_plans(len(S.rooms), units, len(S.starts))
    if method == "auto":
        method = "exhaustive" if n_plans <= EXHAUSTIVE_LIMIT else "fast"
    result = exhaustive(S, units, goal) if method == "exhaustive" else fast_method(S, units, goal, restarts)
    result["bounds"] = lower_bounds(S, units)
    result["goal"] = goal
    return result

# %% [markdown]
# ## Where everyone is at a given moment (for the animation)
#
# No new math: this replays a plan second by second. Walking follows the fastest
# path; while searching, a firefighter is shown in the middle of the room; during the
# (expected) carry-out, at the room's door.

# %%
def room_center(S, room):
    rooms = S.building["rooms"].set_index("room_id")
    r = rooms.loc[room]
    if all(c in rooms.columns for c in RECT) and not _blank(r.width_m):
        return (float(r.x_m) + float(r.width_m) / 2, float(r.y_m) + float(r.depth_m) / 2, int(r.floor))
    x, y = S.G.nodes[S.door[room]]["xy"]
    return (x, y, S.G.nodes[S.door[room]]["floor"])


def movements(result):
    """For each firefighter, segments in time order: ("walk", start_s, end_s, waypoints)
    with waypoints (time, x, y, floor), ("room", start_s, end_s, room_id) or
    ("carry", start_s, end_s, room_id)."""
    S = result["scenario"]
    moves = {}
    for name, start, rooms in zip(result["names"], result["starts"], result["routes"]):
        segs, t, here = [], 0.0, start
        stops = [S.door[r] for r in rooms]
        out = S.exit_of[stops[-1] if stops else start]
        for k, target in enumerate(stops + [out]):
            path = nx.shortest_path(S.G, here, target, weight="time")
            t0 = t
            x, y = S.G.nodes[path[0]]["xy"]
            pts = [(t, x, y, S.G.nodes[path[0]]["floor"])]
            for a, b in zip(path, path[1:]):
                ed = S.G.edges[a, b]
                if "via" in ed:              # outside path: follow its corners, at a steady speed
                    via = ed["via"] if ed["via_from"] == a else ed["via"][::-1]
                    fl = S.G.nodes[a]["floor"]
                    for (xa, ya), (xb, yb) in zip(via, via[1:]):
                        t += ed["time"] * math.dist((xa, ya), (xb, yb)) / ed["length"]
                        pts.append((t, xb, yb, fl))
                    continue
                t += ed["time"]
                x, y = S.G.nodes[b]["xy"]
                pts.append((t, x, y, S.G.nodes[b]["floor"]))
            segs.append(("walk", t0, t, pts))
            here = target
            if k < len(rooms):
                segs.append(("room", t, t + S.cost[rooms[k]], rooms[k]))
                t += S.cost[rooms[k]]
                if S.rescue[rooms[k]] > 1e-9:
                    segs.append(("carry", t, t + S.rescue[rooms[k]], rooms[k]))
                    t += S.rescue[rooms[k]]
        moves[name] = segs
    return moves


def position_at(result, moves, t):
    """Where each firefighter is at time t: {name: (x, y, floor, what they are doing)}."""
    S = result["scenario"]
    where = {}
    for name, segs in moves.items():
        if t >= segs[-1][2] - 1e-9:
            _, x, y, fl = segs[-1][3][-1]
            where[name] = (x, y, fl, "out")
            continue
        for kind, t0, t1, info in segs:
            if t0 <= t <= t1:
                if kind == "room":
                    x, y, fl = room_center(S, info)
                    where[name] = (x, y, fl, f"searching {info}")
                elif kind == "carry":
                    x, y = S.G.nodes[S.door[info]]["xy"]
                    where[name] = (x, y, S.G.nodes[S.door[info]]["floor"], f"carrying people out of {info}")
                else:
                    for (ta, xa, ya, fa), (tb, xb, yb, fb) in zip(info, info[1:]):
                        if ta <= t <= tb:
                            f = 0.0 if tb == ta else (t - ta) / (tb - ta)
                            where[name] = (xa + f * (xb - xa), ya + f * (yb - ya), fa if f < 0.5 else fb,
                                           "on the stairs" if fa != fb else "walking")
                            break
                    else:
                        _, x, y, fl = info[0]
                        where[name] = (x, y, fl, "walking")
                break
    return where


def room_status_at(result, t):
    """Each room's state at time t: 'unchecked', 'searching', 'cleared', or 'cut_off'
    (a blockage means no firefighter can reach it from inside)."""
    status = {r: "unchecked" for r in result["scenario"].rooms}
    status.update({r: "cut_off" for r in result["scenario"].cut_off})
    for row in result["table"].itertuples():
        if row.order == "out":
            continue
        if t >= row.done_s:
            status[row.room] = "cleared"
        elif t >= row.arrive_s:
            status[row.room] = "searching"
    return status

# %% [markdown]
# ## Analyses: number of firefighters, smoke, what-if

# %%
def compare_units(building, P, max_units=4, **options):
    """Best plan for 1, 2, ..., max_units firefighters (split up). Each row also says
    where they start. options go to plan_sweep (goal, visibility_m, starts, ...)."""
    rows, plans = [], {}
    for m in range(1, max_units + 1):
        res = plan_sweep(building, P, firefighters=m, together=False, **options)
        plans[m] = res
        rows.append((m, ", ".join(res["starts"]), round(res["H"], 4), round(res["T"], 1), res["method"]))
    return pd.DataFrame(rows, columns=["firefighters", "starts", "H", "T_s", "method"]), plans


def recommend_units(table, threshold=0.10):
    """The group's rule: the smallest number of firefighters for which one more would
    improve BOTH H and T by less than 10%. Returns (number, reason)."""
    for i in range(len(table) - 1):
        a, b = table.iloc[i], table.iloc[i + 1]
        if a.T_s == math.inf:      # no workable plan with this few (a blockage): keep adding
            continue
        gain_H = (a.H - b.H) / a.H if a.H > 0 else 0.0
        gain_T = (a.T_s - b.T_s) / a.T_s
        if gain_H < threshold and gain_T < threshold:
            return int(a.firefighters), (f"Going from {int(a.firefighters)} to {int(b.firefighters)} improves H by "
                                         f"{100 * gain_H:.0f}% and T by {100 * gain_T:.0f}%, both under "
                                         f"{100 * threshold:.0f}%.")
    last = table.iloc[-1]
    return int(last.firefighters), (f"Every extra firefighter up to {int(last.firefighters)} still improved H or T by "
                                    f"{100 * threshold:.0f}% or more; try a larger maximum.")


SMOKE_LEVELS = [("Clear air", CLEAR_AIR), ("Smoke", 5.0), ("Dense smoke", 0.5)]


def compare_strategies(building, P, levels=SMOKE_LEVELS, **options):
    """H and T for split-up and stay-together, at each smoke level."""
    rows = []
    for label, vis in levels:
        split = plan_sweep(building, P, vis, together=False, **options)
        team = plan_sweep(building, P, vis, together=True, **options)
        rows.append((label, vis, round(walking_speed(P, vis), 3), round(split["H"], 4), round(split["T"], 1),
                     round(team["H"], 4), round(team["T"], 1)))
    return pd.DataFrame(rows, columns=["smoke", "visibility_m", "walking_speed_m_s", "H_split", "T_split_s",
                                       "H_together", "T_together_s"])


def smoke_grid(P, fine=True):
    """Visibility values for the smoke chart, packed where the results change: just
    below vis_smoke (walking slows) and between w_min/2 and the widest strip/2 (the
    search strip narrows)."""
    lo, hi = P["w_min"] / 2, max(P["w_office"], P["w_warehouse"], P["w_lab"], P["w_daycare"]) / 2
    pts = {0.25, 3.0, 5.0, P["vis_smoke"] - 0.01, P["vis_smoke"], 20.0, CLEAR_AIR}
    steps = 10 if fine else 4
    pts.update(lo + (hi - lo) * i / steps for i in range(steps + 1))
    return sorted(p for p in pts if 0.25 <= p <= CLEAR_AIR)


def smoke_curve(building, P, visibilities=None, **options):
    """H and T for split-up and stay-together across many visibility values."""
    visibilities = smoke_grid(P) if visibilities is None else visibilities
    rows = []
    for v in visibilities:
        split = plan_sweep(building, P, v, together=False, **options)
        team = plan_sweep(building, P, v, together=True, **options)
        rows.append((v, split["H"], split["T"], team["H"], team["T"]))
    return pd.DataFrame(rows, columns=["visibility_m", "H_split", "T_split_s", "H_together", "T_together_s"])


def what_if(building, P, params=PARAMS, **options):
    """Set each parameter to its low and then its high value, one at a time, and see
    how much H and T change. options go to plan_sweep."""
    base = plan_sweep(building, P, **options)
    rows = []
    for row in params.itertuples():
        for setting in ("low", "high"):
            value = getattr(row, setting)
            if value is None or pd.isna(value):
                continue
            P2 = dict(P)
            P2[row.symbol] = float(value)
            res = plan_sweep(building, P2, **options)
            dH = 100 * (res["H"] / base["H"] - 1) if base["H"] > 0 else 0.0
            rows.append((row.symbol, row.meaning, setting, value, round(res["H"], 4), round(res["T"], 1),
                         round(dH, 1), round(100 * (res["T"] / base["T"] - 1), 1)))
    return pd.DataFrame(rows, columns=["symbol", "meaning", "setting", "value", "H", "T_s",
                                       "H_change_pct", "T_change_pct"])

# %% [markdown]
# ## Blocked hallways
#
# Just before the sweep, responders find a hallway piece blocked. The piece is taken
# out of the network, every walking time and carry-out is worked out again with
# Dijkstra, and the planner makes a new plan from scratch.
#
# **Does the blockage meaningfully disrupt the plan?** Two tests:
# 1. The original plan *uses* the piece: some firefighter's walk (or an expected
#    carry-out trip) goes through it. If not, nothing changes at all: the old plan is
#    still possible at the same cost, and removing a piece can never make any plan
#    faster, so the old plan is still the best.
# 2. The new best plan is at least 10% worse in T or in H (the group's 10% rule).
# Verdicts: "no effect" (fails test 1), "minor" (passes 1, fails 2), "meaningful"
# (passes both), "severe" (a room is cut off, or no plan can reach every room).

# %%
def pieces_used(result):
    """Every hallway piece the plan walks through: each walk on the fastest path, and
    each expected carry-out trip (shortest path to the nearest exit and back)."""
    S = result["scenario"]
    used = set()

    def add(a, b, weight):
        p = nx.shortest_path(S.G, a, b, weight=weight)
        used.update(frozenset(e) for e in zip(p, p[1:]))

    for start, rooms in zip(result["starts"], result["routes"]):
        here = start
        for r in rooms:
            d = S.door[r]
            add(here, d, "time")
            if S.rescue[r] > 0:
                add(d, S.carry_exit[r], "length")
                add(S.carry_exit[r], d, "time")
            here = d
        add(here, S.exit_of[here], "time")
    return used


def _stops(result):
    """{room: (firefighter, stop number, search done at)} for a plan."""
    t = result["table"]
    t = t[t.order != "out"]
    return {row.room: (row.firefighter, int(row.order), float(row.done_s)) for row in t.itertuples()}


def _pct(new, old):
    if old == 0:
        return 0.0
    return 100 * (new / old - 1)


def compare_blockage(building, P, blocked=(), threshold=0.10, base=None, **options):
    """Original plan (nothing blocked) against the re-planned sweep with `blocked`
    pieces (plus any marked blocked in the building) taken out. options go to
    plan_sweep. Returns a dict with both results, the verdict and two tables."""
    options.pop("blocked", None)
    clean = set_blocked(building, ())
    pieces = sorted({tuple(p) for p in [*blocked_pieces(building), *blocked]})
    if base is None:
        base = plan_sweep(clean, P, **options)
    new = plan_sweep(clean, P, blocked=pieces, **options)
    S_new = new["scenario"]
    used = pieces_used(base)
    uses = [p for p in pieces if frozenset(p) in used]

    # The original plan kept as it is, walking around the blockage (cut-off rooms dropped)
    kept_routes = [[r for r in route if r not in S_new.cut_off] for route in base["routes"]]
    kept_T, _, kept_H = evaluate(S_new, base["starts"], kept_routes)
    dH, dT = _pct(new["H"], base["H"]), _pct(new["T"], base["T"])
    names = ", ".join(piece_label(*p) for p in pieces)
    if not new["feasible"]:
        verdict = "severe"
        reason = (f"With {names} blocked, no plan reaches every room from inside: the building is cut into parts "
                  "and there are fewer firefighters than parts. Allow walking around outside between exits, or "
                  "add firefighters.")
    elif new["cut_off"]:
        verdict = "severe"
        reason = (f"With {names} blocked, {', '.join(new['cut_off'])} can't be reached from any entrance, so it "
                  "can't be swept from inside (left out of H and T).")
    elif not uses:
        verdict = "no effect"
        reason = (f"The original plan never goes through {names}, so it is still possible at the same cost, and it "
                  "is still the best plan.")
    elif dT >= 100 * threshold or dH >= 100 * threshold:
        verdict = "meaningful"
        reason = (f"The original plan goes through {', '.join(piece_label(*p) for p in uses)}, and the best new "
                  f"plan is {dT:+.0f}% in T and {dH:+.0f}% in H: at least {100 * threshold:.0f}% worse.")
    else:
        verdict = "minor"
        reason = (f"The original plan goes through {', '.join(piece_label(*p) for p in uses)}, but the best new "
                  f"plan is only {dT:+.0f}% in T and {dH:+.0f}% in H: under {100 * threshold:.0f}% worse.")

    def routes_text(res):
        return "; ".join(f"{n} from {s}: {' → '.join(r) if r else '(nothing)'}"
                         for n, s, r in zip(res["names"], res["starts"], res["routes"]))

    summary = pd.DataFrame([
        ("Original plan, nothing blocked", base["H"], base["T"], 0.0, 0.0, routes_text(base)),
        ("Original plan kept, walking around the blockage", kept_H, kept_T, _pct(kept_H, base["H"]),
         _pct(kept_T, base["T"]), routes_text(base) if kept_T < math.inf else "impossible: a route is cut"),
        ("Revised plan (re-planned)", new["H"], new["T"], dH, dT, routes_text(new)),
    ], columns=["plan", "H", "T_s", "H_change_pct", "T_change_pct", "routes"])

    before, after = _stops(base), _stops(new)
    rows = []
    for r in building["rooms"].room_id:
        b, a = before.get(r), after.get(r)
        rows.append((r, b[0] if b else "", b[1] if b else None, b[2] if b else None,
                     a[0] if a else ("cut off" if r in new["cut_off"] else ""), a[1] if a else None,
                     a[2] if a else None, (a[2] - b[2]) if a and b else None,
                     bool(a and b and a[0] != b[0])))
    rooms = pd.DataFrame(rows, columns=["room", "before_by", "before_stop", "before_done_s", "after_by",
                                        "after_stop", "after_done_s", "done_change_s", "changed_hands"])
    return dict(base=base, new=new, clean=clean, pieces=pieces, uses=uses, verdict=verdict, reason=reason,
                H_change_pct=dH, T_change_pct=dT, kept_H=kept_H, kept_T=kept_T,
                summary=summary, rooms=rooms, cut_off=list(new["cut_off"]))


VERDICT_ORDER = {"severe": 0, "meaningful": 1, "minor": 2, "no effect": 3}


def blockage_scan(building, P, pieces=None, threshold=0.10, **options):
    """Block each hallway piece on its own and re-plan. A piece the original plan never
    uses cannot change anything (see above), so it is not re-planned. Returns a table,
    the most disruptive pieces first."""
    options.pop("blocked", None)
    clean = set_blocked(building, ())
    base = plan_sweep(clean, P, **options)
    used = pieces_used(base)
    pieces = hallway_pieces(clean) if pieces is None else pieces
    length = {frozenset((a, b)): (k, l) for a, b, k, l in zip(clean["edges"].from_node, clean["edges"].to_node,
                                                               clean["edges"].kind, clean["edges"].length_m)}
    rows = []
    for a, b in pieces:
        kind, metres = length.get(frozenset((a, b)), ("", float("nan")))
        if frozenset((a, b)) not in used:
            rows.append((piece_label(a, b), a, b, kind, metres, False, base["H"], base["T"], 0.0, 0.0, "",
                         "no effect"))
            continue
        c = compare_blockage(clean, P, [(a, b)], threshold, base=base, **options)
        rows.append((piece_label(a, b), a, b, kind, metres, True, c["new"]["H"], c["new"]["T"],
                     c["H_change_pct"], c["T_change_pct"], ", ".join(c["cut_off"]), c["verdict"]))
    table = pd.DataFrame(rows, columns=["piece", "from_node", "to_node", "kind", "length_m", "plan_uses_it", "H",
                                        "T_s", "H_change_pct", "T_change_pct", "rooms_cut_off", "verdict"])
    table["rank"] = table.verdict.map(VERDICT_ORDER)
    worst = table[["H_change_pct", "T_change_pct"]].replace(math.inf, 1e18).max(axis=1)
    table = table.assign(worst=worst).sort_values(["rank", "worst"], ascending=[True, False])
    return table.drop(columns=["rank", "worst"]).reset_index(drop=True), base

# %% [markdown]
# ## Charts
#
# Same style as the full model: blue and orange for two series, dark text.

# %%
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
CARRY = "#9cc4f2"   # light blue: carrying people out


def _style(ax, xlabel, title):
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    ax.set_xlabel(xlabel, color=MUTED)
    ax.tick_params(colors=MUTED, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_axisbelow(True)


def floor_shifts(building, gap=4.0):
    """Floors are drawn side by side. Returns {floor: x shift}."""
    nodes, rooms = building["nodes"], building["rooms"]
    xs = list(nodes.x_m.astype(float))
    if all(c in rooms for c in RECT):
        r = rooms.dropna(subset=["width_m"])
        xs += list(r.x_m.astype(float)) + list((r.x_m + r.width_m).astype(float))
    span = max(xs) - min(xs)
    floors = sorted(set(nodes.floor) | set(rooms.floor))
    return {f: i * (span + gap) for i, f in enumerate(floors)}


def plot_timeline(result, title="Who is where, and when"):
    """One row per firefighter. Blue = inside a room, light blue = carrying people out
    (expected time), orange = walking."""
    table, names = result["table"], result["names"]
    fig, ax = plt.subplots(figsize=(10, 0.9 * len(names) + 1.5))
    for y, name in enumerate(names):
        t = 0.0
        for row in table[table.firefighter == name].itertuples():
            if row.arrive_s > t:
                ax.barh(y, row.arrive_s - t, left=t, height=0.16, color=ORANGE)
            if row.order != "out":
                ax.barh(y, row.done_s - row.arrive_s, left=row.arrive_s, height=0.42, color=BLUE,
                        edgecolor="white", linewidth=2)
                ax.text((row.arrive_s + row.done_s) / 2, y - 0.26, row.room, ha="center", va="bottom",
                        color=INK, fontsize=8)
                if row.carry_s > 0:
                    ax.barh(y, row.carry_s, left=row.done_s, height=0.42, color=CARRY, edgecolor="white", linewidth=1)
            else:
                ax.text(row.done_s, y, f"  out at {row.done_s:.0f} s", va="center", color=INK, fontsize=8)
            t = row.leave_s
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, color=INK)
    ax.set_ylim(-0.7, len(names) - 0.3)
    ax.set_xlim(0, table.done_s.max() * 1.15)
    ax.invert_yaxis()
    ax.grid(axis="x", color=GRID, linewidth=1)
    handles = [plt.Rectangle((0, 0), 1, 1, color=BLUE), plt.Rectangle((0, 0), 1, 1, color=CARRY),
               plt.Rectangle((0, 0), 1, 1, color=ORANGE)]
    ax.legend(handles, ["In a room (open, search, mark)", "Carrying people out (expected)", "Walking"],
              frameon=False, ncol=3,
              loc="upper left", bbox_to_anchor=(0, -0.3 if len(names) > 1 else -0.5), labelcolor=INK)
    _style(ax, "Seconds since the sweep started", title)
    fig.tight_layout()
    return fig


def plot_route_map(result, title="Routes on the floor plan"):
    """Rooms, hallways and each firefighter's path; floors side by side. Each room is
    labeled with who checks it and in which order."""
    S = result["scenario"]
    b = S.building
    shift = floor_shifts(b)
    G = S.G
    xy = {n: (d["xy"][0] + shift[d["floor"]], d["xy"][1]) for n, d in G.nodes(data=True)}
    fig, ax = plt.subplots(figsize=(4 + 6 * len(shift), 4.2))
    rooms = b["rooms"]
    has_rect = all(c in rooms for c in RECT)
    who = {r: (name, k + 1) for name, route in zip(result["names"], result["routes"]) for k, r in enumerate(route)}
    for r in rooms.itertuples():
        if has_rect and not _blank(r.width_m):
            x0 = float(r.x_m) + shift[r.floor]
            ax.add_patch(plt.Rectangle((x0, r.y_m), r.width_m, r.depth_m, fill=False, edgecolor=INK, linewidth=1))
            cx, cy = x0 + r.width_m / 2, r.y_m + r.depth_m / 2
        else:
            cx, cy = xy[r.door_node]
        label = f"{who[r.room_id][0]} #{who[r.room_id][1]}" if r.room_id in who else "cut off"
        ax.text(cx, cy, f"{r.room_id}\n{label}", ha="center", va="center", color=INK, fontsize=8)
    for a, c in G.edges():
        ed = G.edges[a, c]
        if ed["kind"] == "outside":      # drawn along its corners, outside the walls
            via = ed.get("via", [G.nodes[a]["xy"], G.nodes[c]["xy"]])
            fl = G.nodes[a]["floor"]
            ax.plot([x + shift[fl] for x, _ in via], [y for _, y in via], ":", color=MUTED, linewidth=1.2, zorder=1)
            continue
        style = "--" if ed["kind"] == "stair" else "-"
        ax.plot([xy[a][0], xy[c][0]], [xy[a][1], xy[c][1]], style, color=GRID, linewidth=5, zorder=1)
    for k, (a, c) in enumerate(S.blocked):   # blocked pieces: red, with a cross in the middle
        ax.plot([xy[a][0], xy[c][0]], [xy[a][1], xy[c][1]], "-", color="#d64545", linewidth=5, zorder=1.5,
                label="blocked" if k == 0 else None)
        ax.scatter((xy[a][0] + xy[c][0]) / 2, (xy[a][1] + xy[c][1]) / 2, s=110, marker="X", color="#d64545",
                   edgecolors="white", zorder=4)
    for n, d in G.nodes(data=True):
        if d["kind"] == "exit":
            ax.scatter(*xy[n], s=60, marker="s", color=INK, zorder=3)
            ax.text(xy[n][0], xy[n][1] - 0.6, f"Exit {n}", ha="center", va="top", color=INK, fontsize=8)
    colors = [BLUE, ORANGE, INK, MUTED]
    moves = movements(result)
    for i, name in enumerate(result["names"]):
        off = 0.15 * (i - (len(result["names"]) - 1) / 2)
        for kind, _, _, info in moves[name]:
            if kind == "walk":
                ax.plot([x + shift[fl] + off for _, x, y, fl in info], [y + off for _, x, y, fl in info],
                        color=colors[i % 4], linewidth=2, zorder=2,
                        label=f"{name}: starts at {result['starts'][i]}" if info is moves[name][0][3] else None)
    for f, s in shift.items():
        if len(shift) > 1:
            ax.text(s, ax.get_ylim()[1] if ax.get_ylim()[1] > 0 else 8, f"Floor {f}", color=INK, fontsize=10,
                    fontweight="bold")
    ax.set_aspect("equal")
    ax.autoscale_view()
    ax.axis("off")
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 0), ncol=4, labelcolor=INK)
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    fig.tight_layout()
    return fig


def plot_units(table, title="Effect of adding firefighters"):
    """Two panels with separate axes: harm H and sweep time T against the number of firefighters."""
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.2))
    for ax, col, name in ((axes[0], "H", "Harm H"), (axes[1], "T_s", "Sweep time T (s)")):
        ax.plot(table.firefighters, table[col], color=BLUE, linewidth=2, marker="o", markersize=8,
                markeredgecolor="white", markeredgewidth=2)
        ax.set_xticks(list(table.firefighters))
        finite = table[col].replace(math.inf, float("nan"))   # no workable plan = infinite: left off
        ax.set_ylim(0, 1.15 * max(finite.max() if finite.notna().any() else 0, 1e-9))
        ax.grid(axis="y", color=GRID, linewidth=1)
        for x, y in zip(table.firefighters, table[col]):
            ax.annotate(f"{y:.3g}", (x, y), textcoords="offset points", xytext=(0, 8), ha="center", color=INK,
                        fontsize=8)
        _style(ax, "Number of firefighters", name)
    fig.suptitle(title, x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout()
    return fig


def plot_smoke(curve, title="How smoke changes the sweep"):
    """Two panels: H and T against visibility, split up vs together."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    for ax, (a, b, name) in zip(axes, (("H_split", "H_together", "Harm H"),
                                       ("T_split_s", "T_together_s", "Sweep time T (s)"))):
        ax.plot(curve.visibility_m, curve[a], color=BLUE, linewidth=2, label="Split up")
        ax.plot(curve.visibility_m, curve[b], color=ORANGE, linewidth=2, label="Stay together")
        finite = curve[[a, b]].replace(math.inf, float("nan"))
        ax.set_ylim(0, 1.15 * max(finite.max().max() if finite.notna().any().any() else 0, 1e-9))
        ax.grid(axis="y", color=GRID, linewidth=1)
        _style(ax, "Visibility (m): smaller means thicker smoke", name)
    axes[1].legend(frameon=False, labelcolor=INK)
    fig.suptitle(title, x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout()
    return fig


def plot_what_if(table, metric="T_change_pct", title=None, top=12):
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
    what = "sweep time T" if metric.startswith("T") else "harm H"
    _style(ax, f"Change in {what} (%)", title or f"Which parameters move the {what} most")
    fig.tight_layout()
    return fig

# %% [markdown]
# ## Tests against hand answers
#
# Hand formulas from `docs/basic_model.md`. u = walking speed, c = time per room.

# %%
def run_tests():
    P = TEST_P          # tests 1 to 23 use the frozen old values (see TEST_PARAM_ROWS)
    B = figure1()

    # Tests 1 to 13 check the model WITHOUT carrying people out (carry=False), so they
    # match the simpler hand solutions. Tests 16 and 17 add the carry-out time.

    # Test 1: walking speed and one hallway piece: 1.2 x 0.75 = 0.9 m/s; 5.5 m takes 6.11 s.
    assert abs(walking_speed(P, CLEAR_AIR) - 0.9) < 1e-12
    S = build(B, P, carry=False)
    assert abs(S.time["EW"]["J1"] - 5.5 / 0.9) < 1e-12

    # Test 2: room time. Office, clear air: 5 + 30/(2 x 0.5) + 5 = 40 s. Dense smoke (0.5 m):
    # 5 + 60 + 5 = 70 s. A pair: 5 + 30/(4 x 0.5) + 5 = 25 s. Daycare room (strip 1 m): 70 s.
    assert abs(room_time(P, 30, CLEAR_AIR) - 40) < 1e-12
    assert abs(room_time(P, 30, 0.5) - 70) < 1e-12
    assert abs(room_time(P, 30, CLEAR_AIR, team_size=2) - 25) < 1e-12
    assert abs(room_time(P, 30, CLEAR_AIR, use="preschool") - 70) < 1e-12

    # Test 3: split by side by hand, T = 24/0.9 + 3 x 40 (each firefighter walks 24 m).
    hand_T = 24 / 0.9 + 3 * 40
    side = score(S, ["EW", "EE"], [["R1", "R2", "R3"], ["R6", "R5", "R4"]])
    assert abs(side["T"] - hand_T) < 1e-9

    # Test 4: trying every plan for the time goal cannot beat the hand answer.
    best_T = plan_sweep(B, P, goal="time", method="exhaustive", carry=False)
    assert abs(best_T["T"] - hand_T) < 1e-9

    # Test 5: together, T = 30/0.9 + 6 x 25.  Test 6: dense smoke, T = 24/0.45 + 3 x 70.
    assert abs(plan_sweep(B, P, together=True, goal="time", carry=False)["T"] - (30 / 0.9 + 6 * 25)) < 1e-9
    assert abs(plan_sweep(B, P, visibility_m=0.5, goal="time", carry=False)["T"] - (24 / 0.45 + 3 * 70)) < 1e-9

    # Test 7: stairs. Exit X -- 5 m hall -- stair bottom -- 8 m stairs -- stair top -- 2 m -- door
    # of a 20 m^2 office upstairs. One firefighter: T = 2 x (5/0.9 + 8/(0.5 x 0.75) + 2/0.9) + c,
    # with c = 5 + 20/(2 x 0.5) + 5 = 30 s.
    tiny = prepare_building({
        "nodes": pd.DataFrame([("X", "exit", 1, 0, 0), ("SA", "stair", 1, 5, 0), ("SB", "stair", 2, 5, 0),
                               ("DR", "door", 2, 7, 0)], columns=["node_id", "kind", "floor", "x_m", "y_m"]),
        "edges": pd.DataFrame([("X", "SA", None), ("SA", "SB", 8.0), ("SB", "DR", None)],
                              columns=["from_node", "to_node", "length_m"]),
        "rooms": pd.DataFrame([("R", 2, 7, -2, 5, 4, "DR", "office", 1)],
                              columns=["room_id", "floor", *RECT, "door_node", "use", "headcount"]),
    })
    assert check_building(tiny) == ([], [])
    hand_stairs = 2 * (5 / 0.9 + 8 / (0.5 * 0.75) + 2 / 0.9) + 30
    assert abs(plan_sweep(tiny, P, firefighters=1, carry=False)["T"] - hand_stairs) < 1e-9

    # Test 8: urgency of a Figure 1 office, 180 s after the alarm, no hazard:
    # F = phi((180 - 165)/71) = 0.584; p = 0.02 + 0.98 x 0.416 = 0.428; n = 2p = 0.855;
    # urgency = 1 x 0.855 / 15 = 0.0570 people per minute.
    F = phi(15 / 71)
    w = 2 * (0.02 + 0.98 * (1 - F)) / 15
    assert abs(S.omega["R1"] - w) < 1e-12 and round(w, 3) == 0.057

    # Test 9: hazard in R3. R3 gets D_origin = 3 min; R1's door is 9 m from R3's (1 + 7 + 1),
    # under near_m = 10 m, so R1 gets D_near = 6 min.
    Sh = build(B, P, hazard_room="R3")
    assert abs(Sh.omega["R3"] - 2 * (0.02 + 0.98 * (1 - F)) / 3) < 1e-12
    assert abs(Sh.omega["R1"] - 2 * (0.02 + 0.98 * (1 - F)) / 6) < 1e-12

    # Test 10: harm, Figure 1, no hazard: every office has the same urgency w, so the best
    # plan has the smallest sum of finish times. Split by end from both exits: each firefighter
    # finishes rooms at e + c, then + d + c, then + s + c (e = 6.5/u, d = 2/u across the hall,
    # s = 5.5/u to the middle door), so sum = 3e + 6c + 2d + s per firefighter.
    u, c = 0.9, 40
    e, d, s = 6.5 / u, 2 / u, 5.5 / u
    hand_H = w * 2 * (3 * e + 6 * c + 2 * d + s) / 60
    best_H = plan_sweep(B, P, goal="harm", method="exhaustive", carry=False)
    assert abs(best_H["H"] - hand_H) < 1e-9
    assert abs(best_H["T"] - hand_T) < 1e-9          # and it is just as fast as the fastest plan
    end = score(S, ["EW", "EE"], [["R1", "R4", "R2"], ["R3", "R6", "R5"]])
    assert abs(end["H"] - hand_H) < 1e-9

    # Test 11: ordering rule. One firefighter, rooms with no walking between them: best order
    # is largest urgency / room time first (Smith's rule). Rooms (urgency, time) = (1, 60),
    # (3, 60), (2, 30): ratios 1/60, 3/60, 2/30 -> order C, B, A; H = (2x30 + 3x90 + 1x150)/60 = 8.
    T11 = SimpleNamespace(starts=["X"], rooms=["A", "B", "C"], door={"A": "X", "B": "X", "C": "X"},
                          time={"X": {"X": 0.0}}, exit_time={"X": 0.0},
                          cost={"A": 60, "B": 60, "C": 30}, omega={"A": 1, "B": 3, "C": 2},
                          rescue={"A": 0, "B": 0, "C": 0})
    order = min(itertools.permutations(T11.rooms), key=lambda o: evaluate(T11, ["X"], [list(o)])[2])
    assert list(order) == ["C", "B", "A"] and abs(evaluate(T11, ["X"], [list(order)])[2] - 8) < 1e-12

    # Test 12: the fast method finds the same best plan as trying every plan on Figure 1,
    # for both goals, with and without a hazard and carry-out, and the lower bounds sit
    # below the best.
    for goal in ("harm", "time"):
        for hz in (None, "R3"):
            for cy in (False, True):
                ex = plan_sweep(B, P, goal=goal, hazard_room=hz, method="exhaustive", carry=cy)
                fa = plan_sweep(B, P, goal=goal, hazard_room=hz, method="fast", carry=cy)
                assert plan_key(ex["scenario"], ex["starts"], ex["routes"], goal) == \
                    plan_key(fa["scenario"], fa["starts"], fa["routes"], goal)
                assert ex["bounds"]["H"] <= ex["H"] + 1e-9 and ex["bounds"]["T"] <= ex["T"] + 1e-9

    # Test 13: the animation replay (split by side). Halfway along the first 5.5 m piece FF1
    # is at x = 2.75; at 20 s FF1 is in the middle of R1; at T FF1 is out at the east exit.
    moves = movements(side)
    x, y, _, doing = position_at(side, moves, (5.5 / 0.9) / 2)["FF1"]
    assert abs(x - 2.75) < 1e-9 and abs(y) < 1e-9 and doing == "walking"
    assert position_at(side, moves, 20)["FF1"][:2] == (3.0, 3.5)
    assert position_at(side, moves, hand_T)["FF1"] == (18.0, 0.0, 1, "out")
    status = room_status_at(side, 20)
    assert status["R1"] == "searching" and status["R2"] == "unchecked"

    # Test 14: the building check catches a door that reaches no exit and a stair with no
    # length, and finds nothing wrong with Figure 1 or the test building.
    broken = figure1()
    broken["edges"] = broken["edges"][broken["edges"].from_node != "D6"]
    assert any("D6 cannot reach any exit" in m for m in check_building(broken)[0])
    no_len = test_building()
    no_len["edges"].loc[no_len["edges"].from_node == "ST1", "length_given"] = False
    raw = {k: v.copy() for k, v in no_len.items()}
    raw["edges"]["length_m"] = [l if g else None for l, g in zip(raw["edges"].length_m, raw["edges"].length_given)]
    raw["edges"] = raw["edges"].drop(columns=["coord_length_m", "length_given"])
    assert any("ST1-ST2 joins floors" in m for m in check_building(raw)[0])
    assert check_building(figure1()) == ([], []) and check_building(test_building()) == ([], [])

    # Test 15: the 10% rule for the number of firefighters.
    t = pd.DataFrame({"firefighters": [1, 2, 3], "H": [1.0, 0.6, 0.57], "T_s": [300, 150, 140]})
    assert recommend_units(t)[0] == 2

    # Test 16: carry-out time. Expected people carried = a x N; trips = that / (team x q);
    # one trip = exit distance / v_carry + walk back. Figure 1 office (2 adults, a = 0.02,
    # q = 1): 0.04 trips. End door R1, 6.5 m from an exit: 0.04 x (6.5/0.2 + 6.5/0.9) = 1.589 s.
    # Middle door R2, 10 m: 0.04 x (10/0.2 + 10/0.9) = 2.444 s. Infant room with 6 babies
    # (a = 1, q = 3): 2 trips, 2 x 39.72 = 79.44 s; a pair together carries 6 per trip: 1 trip.
    Sc = build(B, P)
    r_end, r_mid = 0.04 * (6.5 / 0.2 + 6.5 / 0.9), 0.04 * (10 / 0.2 + 10 / 0.9)
    assert abs(Sc.rescue["R1"] - r_end) < 1e-12 and abs(Sc.rescue["R2"] - r_mid) < 1e-12
    baby = figure1()
    baby["rooms"].loc[baby["rooms"].room_id == "R1", ["use", "headcount"]] = ["infant", 6]
    assert abs(build(baby, P).rescue["R1"] - 2 * (6.5 / 0.2 + 6.5 / 0.9)) < 1e-12
    assert abs(build(baby, P, team_size=2).rescue["R1"] - 1 * (6.5 / 0.2 + 6.5 / 0.9)) < 1e-12
    assert build(B, P, carry=False).rescue["R1"] == 0

    # Test 17: Figure 1 with carry-out, by hand. Split by end is still best. The harm clock
    # stops when a room's search ends, so each firefighter's finish times become e + c,
    # then e + 2c + d + r_end, then e + 3c + d + s + 2 r_end: sum = 3e + 6c + 2d + s + 3 r_end.
    # T = 24/u + 3c + 2 r_end + r_mid.
    hand_H_carry = w * 2 * (3 * e + 6 * c + 2 * d + s + 3 * r_end) / 60
    hand_T_carry = hand_T + 2 * r_end + r_mid
    best_C = plan_sweep(B, P, goal="harm", method="exhaustive")
    assert abs(best_C["H"] - hand_H_carry) < 1e-9 and abs(best_C["T"] - hand_T_carry) < 1e-9
    assert best_C["routes"] == [["R1", "R4", "R2"], ["R3", "R6", "R5"]]
    row = best_C["table"].iloc[1]                     # FF1's second room, R4
    assert row.room == "R4" and abs(row.leave_s - row.done_s - round(r_end, 1)) < 0.11

    # Tests 18 to 23: blocked hallways (all with carry-out, as in Test 17).
    # Test 18: Figure 1 with J2-J3 (the hallway between the middle and east doors) blocked.
    # The hallway is cut in two: R2, R5 only from the west, R3, R6 only from the east. The
    # original plan's FF2 needs J2-J3 to reach R5, so it is impossible. The east firefighter
    # can only do R3, R6: finish times e + c and e + 2c + d + r_end. The west firefighter does
    # the other four, R1, R4, R2, R5: finish times e + c, e + 2c + d + r_end,
    # e + 3c + d + s + 2 r_end, e + 4c + 2d + s + 2 r_end + r_mid; then R5's carry-out and the
    # walk out by EW, 10 m away. T is the west firefighter's finish.
    blk = compare_blockage(B, P, [("J2", "J3")])
    new = blk["new"]
    assert new["routes"] == [["R1", "R4", "R2", "R5"], ["R3", "R6"]] and new["starts"] == ["EW", "EE"]
    west = [e + c, e + 2 * c + d + r_end, e + 3 * c + d + s + 2 * r_end, e + 4 * c + 2 * d + s + 2 * r_end + r_mid]
    east = [e + c, e + 2 * c + d + r_end]
    assert abs(new["H"] - w * (sum(west) + sum(east)) / 60) < 1e-9
    assert abs(new["T"] - (west[-1] + r_mid + 10 / u)) < 1e-9
    assert blk["verdict"] == "meaningful" and blk["kept_T"] == math.inf
    assert blk["rooms"].set_index("room").changed_hands.sum() == 1          # only R5 changes hands

    # Test 19: blocking next to an exit (EW-J1) breaks the plan too, but both firefighters
    # simply enter from EE: under 10% worse, so "minor".
    assert compare_blockage(B, P, [("EW", "J1")])["verdict"] == "minor"

    # Test 20: a piece the original plan never uses changes nothing. Figure 1 with three
    # firefighters never walks J2-J3 (two enter from the west, one from the east); blocking
    # it and re-planning in full gives the same H and T, and the verdict "no effect".
    base3 = plan_sweep(B, P, firefighters=3, hazard_room="R3")
    unused = [p for p in hallway_pieces(B) if frozenset(p) not in pieces_used(base3)]
    assert unused == [("J2", "J3")]
    res = plan_sweep(B, P, firefighters=3, hazard_room="R3", blocked=unused)
    assert abs(res["H"] - base3["H"]) < 1e-9 and abs(res["T"] - base3["T"]) < 1e-9
    assert compare_blockage(B, P, unused, firefighters=3, hazard_room="R3")["verdict"] == "no effect"

    # Test 21: one firefighter cannot cover a hallway cut in two from inside: no workable
    # plan. With the outside path (out of one exit, around the building 1 m from the walls,
    # in at the other: 1 + 7 + 20 + 7 + 1 = 36 m) the plan works again.
    assert not plan_sweep(B, P, firefighters=1, blocked=[("J2", "J3")])["feasible"]
    assert [round(l, 9) for *_, l, _ in outside_paths(B)] == [36.0]
    one = plan_sweep(B, P, firefighters=1, blocked=[("J2", "J3")], outside=True)
    assert one["feasible"] and math.isfinite(one["T"])
    assert any(G_kind == "outside" for *_, G_kind in one["scenario"].G.edges(data="kind"))

    # Test 22: blocking a door piece cuts the room off: it is listed, left out of the plan,
    # and the building check warns (not an error). The 'blocked' column survives a save.
    shut = set_blocked(B, [("D6", "J3")])
    res = plan_sweep(shut, P)
    assert res["cut_off"] == ["R6"] and all("R6" not in r for r in res["routes"])
    errs, warns = check_building(shut)
    assert errs == [] and any("R6 is cut off" in m for m in warns)
    import io
    buf = io.BytesIO()
    save_building(shut, buf)
    assert blocked_pieces(load_building(io.BytesIO(buf.getvalue()))) == [("D6", "J3")]

    # Test 23: with blockages, the fast method still finds the best plan on Figure 1 for every
    # single blocked hallway piece, both goals, and the lower bounds still hold.
    for p in hallway_pieces(B):
        for goal in ("harm", "time"):
            ex_ = plan_sweep(B, P, goal=goal, method="exhaustive", blocked=[p])
            fa = plan_sweep(B, P, goal=goal, method="fast", blocked=[p])
            assert plan_key(ex_["scenario"], ex_["starts"], ex_["routes"], goal) == \
                plan_key(fa["scenario"], fa["starts"], fa["routes"], goal)
            assert ex_["bounds"]["H"] <= ex_["H"] + 1e-9 and ex_["bounds"]["T"] <= ex_["T"] + 1e-9

    # Test 24: Figure 1 by hand with the NEW researched values (Dec 13), carry-out on.
    # u = 1.2 x 0.75 = 0.9 m/s. Office: c = 8 + 30/(2 x 0.043) + 3 = 359.84 s.
    # F = phi((180 - 165)/71) = 0.5837; p = 0.012 + 0.988 x (1 - F) = 0.4233; n = 2p = 0.8467;
    # D = 20 min (alarm only), so urgency w = 1 x 0.8467 / 20 = 0.04233 people per minute.
    # Carry-out (2 adults, a = 0.012, q = 1, so 0.024 trips): end office 0.024 x (6.5/0.2 + 6.5/0.9)
    # = 0.953 s; middle office 0.024 x (10/0.2 + 10/0.9) = 1.467 s.
    # Same plan as Test 17 (split by end), same formulas:
    # T = 24/u + 3c + 2 r_end + r_mid;  H = w x 2 x (3e + 6c + 2d + s + 3 r_end) / 60.
    PN = dict(zip(PARAMS.symbol, PARAMS.baseline))
    uN, cN = 1.2 * 0.75, 8 + 30 / (2 * 0.043) + 3
    assert abs(walking_speed(PN, CLEAR_AIR) - uN) < 1e-12 and abs(room_time(PN, 30, CLEAR_AIR) - cN) < 1e-9
    FN = phi(15 / 71)
    wN = 2 * (0.012 + 0.988 * (1 - FN)) / 20
    eN, dN, sN = 6.5 / uN, 2 / uN, 5.5 / uN
    rN_end, rN_mid = 0.024 * (6.5 / 0.2 + 6.5 / uN), 0.024 * (10 / 0.2 + 10 / uN)
    SN = build(B, PN)
    assert abs(SN.omega["R1"] - wN) < 1e-12 and abs(SN.rescue["R1"] - rN_end) < 1e-12 \
        and abs(SN.rescue["R2"] - rN_mid) < 1e-12
    hand_TN = 24 / uN + 3 * cN + 2 * rN_end + rN_mid
    hand_HN = wN * 2 * (3 * eN + 6 * cN + 2 * dN + sN + 3 * rN_end) / 60
    best_N = plan_sweep(B, PN, goal="harm", method="exhaustive")
    assert best_N["routes"] == [["R1", "R4", "R2"], ["R3", "R6", "R5"]]
    assert abs(best_N["H"] - hand_HN) < 1e-9 and abs(best_N["T"] - hand_TN) < 1e-9

    print("All basic-model tests passed.")
    print(f"Figure 1, clear air, no carry-out: fastest T = {best_T['T']:.1f} s; least harm H = {best_H['H']:.3f} "
          f"with T = {best_H['T']:.1f} s; together T = {30 / 0.9 + 150:.1f} s")
    print(f"Figure 1, clear air, with carry-out: least harm H = {best_C['H']:.3f} with T = {best_C['T']:.1f} s")
    print(f"Figure 1, J2-J3 blocked: least harm H = {new['H']:.3f} with T = {new['T']:.1f} s "
          f"({blk['T_change_pct']:+.0f}% T, {blk['H_change_pct']:+.0f}% H: {blk['verdict']})")
    print("(Tests 1 to 23 and the three lines above use the OLD placeholder values, frozen in TEST_P.)")
    print("Figure 1 by hand, NEW values (Test 24): u = 0.9 m/s; c = 8 + 30/(2 x 0.043) + 3 = "
          f"{cN:.2f} s; F = {FN:.4f}; n = {2 * (0.012 + 0.988 * (1 - FN)):.4f}; w = {wN:.5f}/min; "
          f"r_end = {rN_end:.3f} s; r_mid = {rN_mid:.3f} s")
    print(f"  T = 24/0.9 + 3c + 2 r_end + r_mid = {hand_TN:.1f} s;  H = {hand_HN:.3f}  (matches trying all 15,120 plans)")

# %% [markdown]
# ## Demo run

# %%
def demo(save_dir=None, show=False):
    out = {}
    for label, building, hazard in (("figure1", figure1(), None), ("test_building", test_building(), "R104")):
        best = plan_sweep(building, P, hazard_room=hazard)
        print(f"\n=== {label} (hazard: {hazard}) ===")
        print(best["scenario"].room_table[["room", "use", "headcount", "room_time_s", "expected_inside",
                                           "minutes_unsurvivable", "urgency", "carry_out_s"]].to_string(index=False))
        print(f"Least-harm plan ({best['method']}): H = {best['H']:.3f}, T = {best['T']:.1f} s; "
              f"bounds H >= {best['bounds']['H']:.3f}, T >= {best['bounds']['T']:.1f} s")
        print(best["table"].to_string(index=False))
        units, _ = compare_units(building, P, max_units=4, hazard_room=hazard, restarts=4)
        n, why = recommend_units(units)
        print(units.to_string(index=False))
        print(f"Recommended: {n} firefighters. {why}")
        figs = {f"{label}_timeline": plot_timeline(best, f"{label}: who is where, and when"),
                f"{label}_route_map": plot_route_map(best, f"{label}: least-harm routes"),
                f"{label}_units": plot_units(units)}
        tables = {f"{label}_rooms": best["scenario"].room_table, f"{label}_routes": best["table"],
                  f"{label}_units": units}
        if label == "figure1":
            strategies = compare_strategies(building, P)
            curve = smoke_curve(building, P)
            wi = what_if(building, P)
            print(strategies.to_string(index=False))
            figs.update({"figure1_smoke": plot_smoke(curve), "figure1_what_if_T": plot_what_if(wi, "T_change_pct"),
                         "figure1_what_if_H": plot_what_if(wi, "H_change_pct")})
            tables.update({"figure1_strategies": strategies, "figure1_what_if": wi})
            blk = compare_blockage(building, P, [("J2", "J3")])
            scan, _ = blockage_scan(building, P)
            print(f"\nBlocked J2-J3: {blk['verdict']}. {blk['reason']}")
            print(blk["summary"].drop(columns="routes").round(3).to_string(index=False))
            print(scan.drop(columns=["from_node", "to_node"]).round(2).to_string(index=False))
            figs.update({"figure1_blocked_route_map": plot_route_map(blk["new"], "figure1: J2–J3 blocked, re-planned")})
            tables.update({"figure1_blockage_comparison": blk["summary"], "figure1_blockage_rooms": blk["rooms"],
                           "figure1_blockage_scan": scan})
        if save_dir:
            os.makedirs(save_dir, exist_ok=True)
            for name, tbl in tables.items():
                tbl.to_csv(os.path.join(save_dir, f"{name}.csv"), index=False)
            for name, fig in figs.items():
                fig.savefig(os.path.join(save_dir, f"{name}.png"), dpi=200)
        out[label] = dict(best=best, units=units, figures=figs)
    if save_dir:
        print(f"\nSaved tables and charts to {save_dir}/")
    if show:
        plt.show()
    return out


# %%
if __name__ == "__main__":
    show = "--show" in sys.argv
    if not show:
        plt.switch_backend("Agg")
    run_tests()
    demo(save_dir="output_basic", show=show)
