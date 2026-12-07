# %% [markdown]
# # Built-in example scenarios
#
# Made-up buildings with realistic sizes, for trying the model. They are NOT the
# group's buildings 2 and 3 (Person 4), and no number here is sourced: room sizes
# and headcounts are typical guesses.
#
# Every building is a straight hallway along y = 0 with rooms on the north side
# (y > 1) and the south side (y < -1), doors on the hallway walls at y = +1 or -1,
# and the same layout format A as everything else (nodes, edges, rooms). No new
# math: these only produce input tables for `basic_model.py`.

# %%
import pandas as pd

import basic_model as bm


def corridor_building(floors, length, stairs_x=(), stair_length=10.0):
    """Build a format A building from a simple description.

    floors: {floor number: [(room_id, name, side, x0, width, depth, use, headcount), ...]}
            side is "N" or "S"; the room spans x0 .. x0 + width along the hallway.
    length: hallway length in m. Floor 1 has an exit at each end (EW at x = 0,
            EE at x = length). Upper floors are reached only by the stairs.
    stairs_x: x positions of stairwells; each joins every floor to the next.
    stair_length: walking length of the stairs between two floors (m)."""
    nodes, edges, rooms = [], [], []
    for f, room_list in sorted(floors.items()):
        points = {}                                   # x along the hallway -> node id
        if f == 1:
            points[0.0], points[float(length)] = "EW", "EE"
            nodes += [("EW", "exit", 1, 0.0, 0.0), ("EE", "exit", 1, float(length), 0.0)]
        for k, sx in enumerate(stairs_x):
            sid = f"S{chr(65 + k)}{f}"                # SA1, SB1, SA2, ...
            points[float(sx)] = sid
            nodes.append((sid, "stair", f, float(sx), 0.0))
        for rid, name, side, x0, width, depth, use, people in room_list:
            cx = x0 + width / 2
            if cx not in points:
                points[cx] = f"J{f}_{cx:g}"
                nodes.append((points[cx], "junction", f, cx, 0.0))
            y_door = 1.0 if side == "N" else -1.0
            nodes.append((f"D{rid}", "door", f, cx, y_door))
            edges.append((f"D{rid}", points[cx], None, None))
            y0 = 1.0 if side == "N" else -1.0 - depth
            rooms.append((rid, name, f, x0, y0, width, depth, f"D{rid}", use, people))
        xs = sorted(points)
        edges += [(points[a], points[b], None, None) for a, b in zip(xs, xs[1:])]
    for k, _ in enumerate(stairs_x):
        for f in sorted(floors)[:-1]:
            edges.append((f"S{chr(65 + k)}{f}", f"S{chr(65 + k)}{f + 1}", stair_length, "stair"))
    return bm.prepare_building({
        "nodes": pd.DataFrame(nodes, columns=["node_id", "kind", "floor", "x_m", "y_m"]),
        "edges": pd.DataFrame(edges, columns=["from_node", "to_node", "length_m", "kind"]),
        "rooms": pd.DataFrame(rooms, columns=["room_id", "name", "floor", *bm.RECT, "door_node", "use",
                                              "headcount"]),
    })


# %% [markdown]
# ## The scenarios

# %%
def daycare():
    """One-floor daycare center, 30 m hallway. Kitchen fire."""
    return corridor_building({1: [
        ("INF", "Infant room", "N", 0, 10, 7, "infant", 8),
        ("TOD", "Toddler room", "N", 10, 10, 7, "preschool", 12),
        ("PRE", "Preschool room", "N", 20, 10, 7, "preschool", 16),
        ("KIT", "Kitchen", "S", 0, 6, 6, "kitchen", 2),
        ("OFF", "Director's office", "S", 6, 6, 6, "office", 2),
        ("NAP", "Nap room", "S", 12, 9, 7, "preschool", 10),
        ("STO", "Storage", "S", 21, 9, 5, "storage", 0),
    ]}, length=30)


def school_wing():
    """One-floor elementary school wing, 60 m hallway. Cafeteria kitchen fire."""
    return corridor_building({1: [
        ("C1", "Classroom 1", "N", 0, 15, 8, "classroom", 22),
        ("C2", "Classroom 2", "N", 15, 15, 8, "classroom", 22),
        ("C3", "Classroom 3", "N", 30, 15, 8, "classroom", 22),
        ("C4", "Classroom 4", "N", 45, 15, 8, "classroom", 22),
        ("C5", "Classroom 5", "S", 0, 15, 8, "classroom", 22),
        ("C6", "Classroom 6", "S", 15, 15, 8, "classroom", 22),
        ("LIB", "Library", "S", 30, 15, 8, "classroom", 15),
        ("CAF", "Cafeteria kitchen", "S", 45, 9, 8, "kitchen", 4),
        ("NUR", "Nurse and office", "S", 54, 6, 8, "office", 3),
    ]}, length=60)


def office_lab():
    """Two-floor office and lab building, 36 m hallway, two stairwells. Gas leak in
    the chemistry lab upstairs."""
    return corridor_building({
        1: [("REC", "Reception", "N", 0, 12, 7, "office", 3),
            ("O11", "Office", "N", 12, 12, 7, "office", 4),
            ("O12", "Office", "N", 24, 12, 7, "office", 4),
            ("BRK", "Break room", "S", 0, 10, 6, "kitchen", 3),
            ("O13", "Office", "S", 10, 14, 6, "office", 4),
            ("MAIL", "Mail and storage", "S", 24, 12, 6, "storage", 0)],
        2: [("CHEM", "Chemistry lab", "N", 0, 12, 8, "lab", 4),
            ("BIO", "Biology lab", "N", 12, 12, 8, "lab", 3),
            ("PREP", "Lab prep room", "N", 24, 12, 8, "lab", 1),
            ("O21", "Office", "S", 0, 12, 6, "office", 4),
            ("O22", "Office", "S", 12, 12, 6, "office", 4),
            ("SRV", "Server room", "S", 24, 12, 6, "storage", 0)],
    }, length=36, stairs_x=(2, 34))


def warehouse():
    """One-floor warehouse with offices, 60 m hallway. Fire in warehouse A, smoke."""
    return corridor_building({1: [
        ("WA", "Warehouse A", "N", 0, 30, 25, "warehouse", 4),
        ("WB", "Warehouse B", "N", 30, 30, 25, "warehouse", 3),
        ("DOCK", "Loading dock", "S", 0, 20, 10, "warehouse", 2),
        ("O1", "Office", "S", 20, 12, 7, "office", 3),
        ("O2", "Office", "S", 32, 12, 7, "office", 3),
        ("BRK", "Break room", "S", 44, 16, 7, "kitchen", 4),
    ]}, length=60)


def office_tower(n_floors=10):
    """A 10-story office tower: 42 m hallway on every floor, two stairwells (x = 3 and
    x = 39), 10 m of stairs between floors. Ground floor: lobby, cafe, security, mail.
    Every upper floor: five offices and a break room. Break room fire on floor 6."""
    floors = {1: [("L", "Lobby", "N", 0, 28, 10, "office", 6),
                  ("CAFE", "Cafe", "N", 28, 14, 10, "kitchen", 5),
                  ("SEC", "Security", "S", 0, 14, 7, "office", 2),
                  ("MAIL", "Mail room", "S", 14, 14, 7, "storage", 0),
                  ("FAC", "Facilities office", "S", 28, 14, 7, "office", 2)]}
    for f in range(2, n_floors + 1):
        floors[f] = [(f"{f}01", "Office", "N", 0, 14, 8, "office", 8),
                     (f"{f}02", "Office", "N", 14, 14, 8, "office", 8),
                     (f"{f}03", "Office", "N", 28, 14, 8, "office", 8),
                     (f"{f}04", "Office", "S", 0, 14, 8, "office", 8),
                     (f"{f}05", "Office", "S", 14, 14, 8, "office", 8),
                     (f"{f}06", "Break room", "S", 28, 14, 8, "kitchen", 3)]
    return corridor_building(floors, length=42, stairs_x=(3, 39))


# Each scenario: label for the app, the building, and the suggested situation.
SCENARIOS = {
    "daycare": dict(label="Realistic scenario: daycare center, kitchen fire", build=daycare,
                    hazard="KIT", firefighters=2, visibility=bm.CLEAR_AIR,
                    about="One floor, 7 rooms, 46 children in 4 rooms (8 infants). Kitchen fire."),
    "school": dict(label="Realistic scenario: school wing, cafeteria fire", build=school_wing,
                   hazard="CAF", firefighters=3, visibility=bm.CLEAR_AIR,
                   about="One floor, 60 m hallway, 9 rooms, about 150 students. Fire in the cafeteria kitchen."),
    "office_lab": dict(label="Realistic scenario: office and labs, gas leak", build=office_lab,
                       hazard="CHEM", firefighters=2, visibility=bm.CLEAR_AIR,
                       about="Two floors, two stairwells, 12 rooms. Gas leak in the chemistry lab upstairs."),
    "warehouse": dict(label="Realistic scenario: warehouse fire in smoke", build=warehouse,
                      hazard="WA", firefighters=2, visibility=5.0,
                      about="One floor, two 750 m² warehouse halls, 6 rooms. Fire in warehouse A, 5 m visibility."),
    "tower": dict(label="Realistic scenario: 10-story office tower", build=office_tower,
                  hazard="606", firefighters=4, visibility=bm.CLEAR_AIR,
                  about="10 floors, two stairwells, 59 rooms, about 380 people. Break room fire on floor 6."),
}
