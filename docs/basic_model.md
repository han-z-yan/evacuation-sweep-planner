# The sweep model (Requirements 2 and 3)

Written Dec 4, 2026. Code: `basic_model.py`. Visualizer: `visualizer.py`. All numbers use placeholder parameters until Person 1 freezes the sheet.

## Scope

The model answers two things:
- **Requirement 2:** how two firefighters should sweep Figure 1, and how long it takes.
- **Requirement 3:** the same questions for any building, with more than one floor, different room types and occupants, any number of firefighters, and their best starting points.

The model decides **who checks which rooms, in what order, from which entrance**. Its goal is to **minimize harm**: reach the rooms where people are most at risk first. Ties are broken by the shortest sweep time.

Not in the model yet: a second check of each room (redundancy), finding and carrying people out, smoke or fire that changes during the sweep, communication failure, and sensors. The full model (`docs/model.md`, `sweep_model.py`) already works some of these out. They are candidates for Requirement 4.

## Assumptions

1. **Figure 1 measurements.** The problem gives none, so we assume:
   - six offices of 6 m × 5 m (30 m²)
   - an 18 m hallway, 2 m wide, with an exit at each end
   - doors at 5.5 m, 9 m and 12.5 m along the hallway, each 1 m from its center line
   - two people normally in each office
2. **Start and finish.** Firefighters start at allowed points (by default, the exits) and finish by walking out through the nearest exit. The sweep time T runs from the start until the last firefighter is out.
3. **All-clear criterion.** A room is clear once a firefighter has searched its whole floor once, moving in strips, and has marked the door. Marking the door is the sweep verification. There is no second check.
4. **Hallways and stairs** are checked by eye while walking, so they need no search time.
5. **Walking.** Firefighters in gear walk at v × g on hallways and v_stair × g on stairs. Opening a door is counted separately, as t_door. Elevators are never used.
6. **Smoke.** One visibility value V for the whole building, not changing during the sweep.
   - Below vis_smoke, walking slows by the factor k_smoke.
   - A searcher sees about V meters to each side, so the search strip is 2V wide. It is never wider than the room type's clear-air width w_use and never narrower than w_min.
7. **Room types.** A room's use sets three things:
   - **Strip width:** narrower in daycare rooms (cribs, small children who may hide), wider in open warehouses.
   - **Share of people who cannot leave unaided:** all infants, some preschoolers, few adults.
   - **Vulnerability:** children count double.
8. **Who is still inside.** Able occupants start leaving after a pre-evacuation delay that follows a bell curve (NIST TN 1624: mean 165 s, spread 71 s). People who cannot leave unaided stay. Each person acts independently. The sweep starts t0 = 180 s after the alarm (placeholder).
9. **Danger.**
   - **Hazard room:** becomes unsurvivable after D_origin minutes.
   - **Nearby rooms:** rooms whose door is within near_m (10 m walking) of the hazard room's door get D_near.
   - **All other rooms:** D_far.
   - **No hazard located:** every room gets D_far.
10. **Splitting up.** Firefighters can work separately and never wait for each other. The OSHA two-in, two-out rule covers interior attack on a structural fire, not checking rooms after an alarm (`docs/sources.md`). The model also prices **staying together**: k searchers side by side cover k strips at once, but open and mark each door one after another.
11. **Finding people is not modeled.** A room takes the same time whether or not someone is in it, and nobody is carried out.

## Symbols

| Symbol | Meaning | Unit | Placeholder |
|---|---|---|---|
| v, v_stair | walking speed on hallways, on stairs (no gear, clear air) | m/s | 1.2, 0.5 |
| g | gear factor on speed | none | 0.75 |
| k_smoke | smoke factor on speed | none | 0.5 |
| vis_smoke | visibility below which the air counts as smoky | m | 10 |
| V | visibility in the building | m | 30 means clear air |
| w_use | clear-air strip width: office 2, daycare 1, lab 2, warehouse 3 | m | |
| w_min | narrowest strip, thickest smoke | m | 1 |
| v_s | search speed | m/s | 0.5 |
| A | room floor area (width × depth) | m² | |
| t_door, t_mark | time to open a door, to mark it | s | 5, 5 |
| u | walking speed used in the model | m/s | 0.9 in clear air on a hallway |
| c | time for one room | s | 40 for a Figure 1 office |
| t0 | seconds since the alarm when the sweep starts | s | 180 |
| μ, σ | pre-evacuation delay, mean and spread | s | 165, 71 |
| a | share who cannot leave unaided (by room use) | none | adults 0.02, ages 3–6 0.2, ages 0–2 1 |
| κ | vulnerability (by room use) | none | adults 1, children 2 |
| N | headcount: people normally in the room | people | |
| D | minutes until the room becomes unsurvivable | min | 3 / 6 / 15 |
| ω | urgency of a room | people per minute | |
| C | the moment a room's check finishes | s | |
| H | harm score | (see below) | |
| T | sweep time | s | |

## Formulas

| Step | Formula | Example (Figure 1 office, clear air) |
|---|---|---|
| 1. Network | exits, doors, junctions and stairs are points; hallway pieces and stairs are lines | Figure 1: 11 points, 10 lines |
| 2. Speed | u = v × g on hallways, v_stair × g on stairs; × k_smoke if V < vis_smoke | 1.2 × 0.75 = 0.9 m/s |
| 2. Walking time | length / u; fastest path between any two points by Dijkstra's algorithm | 5.5 / 0.9 = 6.11 s |
| 3. Strip width | w_V = min(w_use, max(w_min, 2V)) | min(2, max(1, 60)) = 2 m |
| 3. Room time | c = t_door + A / (k × w_V × v_s) + t_mark, with k searchers | 5 + 30 / (1 × 2 × 0.5) + 5 = 40 s |
| 4a. Already out | F = Φ((t0 − μ) / σ), Φ = normal cumulative distribution | Φ((180 − 165) / 71) = Φ(0.211) = 0.584 |
| 4b. Still inside | p = a + (1 − a)(1 − F) | 0.02 + 0.98 × 0.416 = 0.428 |
| 4c. Expected people | n = N × p | 2 × 0.428 = 0.856 |
| 4d. Urgency | ω = κ × n / D | 1 × 0.856 / 15 = 0.0571 people per minute |
| 5. Harm | H = Σ ω × C / 60, over all rooms (C in seconds) | |
| 5. Sweep time | T = the latest of the firefighters' finish times, walking out included | |

Why the search time is A / (w × v_s): the searcher covers the floor in strips w meters wide. To cover A square meters, they must move along A / w meters of strip, at v_s meters per second.

**What H means.** Write ω × C/60 as κ × n × (C / D):
- n is the expected number of people still in the room.
- C/D is the share of their survivable time used up when the firefighter finishes the room.
- κ weights children double.

So H adds up, over every person likely still inside, the fraction of their survivable time that passed before someone checked their room, weighted by vulnerability. A smaller H means the people most at risk are reached sooner. Its unit is "people", weighted by vulnerability.

**The goal.** Minimize H first. Among plans with equal H, minimize T. ("Fastest" mode reverses this: minimize T, then H.)

## Finding the best plan

A plan gives each firefighter a starting point and an ordered list of rooms.

**Small buildings: try every plan.** With E allowed starting points, R rooms and m firefighters there are

```
C(E + m − 1, m) × R! × C(R + m − 1, m − 1)
```

plans:
- the ways to choose starting points,
- × the orders of the rooms,
- × the ways to cut that order into m routes.

Figure 1 with 2 firefighters: 3 × 720 × 7 = 15,120 plans, under a second. The model tries every plan when there are at most 300,000.

**Large buildings: the fast method.**
1. **Greedy start.** The firefighter who is free soonest takes the room with the most urgency per second of effort, ω / (walk + c). In fastest mode, they take the nearest room. This is done for every choice of starting points; the 3 best are kept.
2. **Small changes.** Try every single change:
   - move one room to another place in any route
   - swap two rooms
   - reverse a stretch of one route
   - move one firefighter's starting point

   Keep the best change if it lowers the goal, and repeat until no single change helps.
3. **Restarts.** Step 2 is also run from 8 random plans. The best result wins. A fixed random seed makes it repeatable.

**How good is the fast method?** On 120 random cases small enough to also try every plan, it found the true best plan every time (120 of 120). The cases:
- Figure 1 with random room types and headcounts, and 7-room parts of the test building
- 2 or 3 firefighters
- clear air or smoke
- random hazard locations
- both goals

On the 11-room test building, five times as many restarts found nothing better.

**Lower bounds (numbers no plan can beat).** Let earliest_r be the walk from the best starting point straight to room r, plus c_r: the soonest that room's check could possibly finish.
- H ≥ Σ ω_r × earliest_r / 60
- T ≥ earliest_r + the walk out, for every room
- T ≥ (total room time) / m, because someone must do at least an equal share of the room work.

These bounds are loose: on Figure 1, H ≥ 0.277 against a true best of 0.518. On small buildings, trying every plan is the benchmark.

**Ordering rule (Smith's rule).** For one firefighter with no walking between rooms, H is smallest when the rooms are taken in order of ω / c, largest first.

Proof:
1. Take two neighbors, i then j, starting at time t.
2. Their harm is ω_i(t + c_i) + ω_j(t + c_i + c_j).
3. Swapped, it is ω_j(t + c_j) + ω_i(t + c_j + c_i).
4. The difference (first minus second) is ω_j c_i − ω_i c_j. So i should go first when ω_i / c_i ≥ ω_j / c_j.

The greedy start uses this ratio, with the walk added to c.

## Number of firefighters and starting points

`compare_units` finds the best plan for 1, 2, …, m firefighters. Each firefighter's starting point is chosen by the planner from the allowed points.

The group's rule picks the smallest number for which **one more firefighter improves both H and T by less than 10%**. "Fewer than optimal responders" (Requirement 4) is the row above the recommended one.

## Hand solutions for Figure 1

Let u = 0.9 m/s and c = 40 s, and define three walking times:
- e = 6.5/u: an exit to the nearest door
- d = 2/u: across the hallway between facing doors
- s = 5.5/u: from an end door to the middle door on the same side

**Fastest (T): split by side.** The best possible T is 24/u + 3c = 146.7 s. Proof:
1. Some firefighter checks at least 3 rooms.
2. Any 3 rooms include a door at 9 m or beyond, and a door at 9 m or before. So that firefighter walks at least 18 m of hallway, plus 2 m in and out of each door's stub: 24 m in total.
3. Four or more rooms means at least 26 m and 4c, which is worse.

Many plans tie (344 of 15,120).

**Least harm (H): split by end.** Every office has the same urgency ω = 0.0571, so the least-harm plan is the one with the smallest sum of finish times.
- FF1 enters west and checks R1, then crosses to R4, then goes to R2.
- FF2 does the same from the east: R3, R6, R5.
- Each firefighter's finish times are e + c, then e + 2c + d, then e + 3c + d + s. Their sum is 3e + 6c + 2d + s = 272.2 s.
- So H = ω × 2 × 272.2 / 60 = **0.518**.

This plan is also as fast as the fastest plan: T = 146.7 s. Each firefighter still walks 24 m. So in Figure 1, putting people first costs no time. Trying every plan confirms both numbers.

**Staying together.** T = 30/u + 6c_pair = 183.3 s, with c_pair = 25 s. Splitting up wins by 6/u + 3(t_door + t_mark) for any parameter values.

**Smoke.** T = 24/u(V) + 3c(V). In dense smoke (V = 0.5 m), u = 0.45 and c = 70, so T = 263.3 s.

**Stairs (test 7).** An office of 20 m² sits up 8 m of stairs: 5 m of hallway to the stairs, then 2 m from the stair top to the door. One firefighter takes T = 2 × (5/0.9 + 8/(0.5 × 0.75) + 2/0.9) + 30 = 88.2 s.

## Results (placeholder parameters)

**Figure 1, clear air, no hazard:**

| Firefighters | Best starts | H | T |
|---|---|---|---|
| 1 | west exit | 0.894 | 273.3 s |
| 2 | one at each exit | 0.518 | 146.7 s |
| 3 | two west, one east | 0.397 | 104.4 s |
| 4 | one west, three east | 0.357 | 96.7 s |

Going from 3 to 4 firefighters improves T by 7% but H by 10.1%, which is just over the 10% line. So the rule does not settle on a number up to 4 here.

**Figure 1, smoke (2 firefighters, split up / together):**

| Smoke | H split | T split | H together | T together |
|---|---|---|---|---|
| Clear air | 0.518 | 146.7 s | 0.595 | 183.3 s |
| Smoke (5 m) | 0.579 | 173.3 s | 0.690 | 216.7 s |
| Dense smoke (0.5 m) | 0.922 | 263.3 s | 0.989 | 306.7 s |

**Test building (two floors, kitchen fire in R104, 2 firefighters).** This is a made-up building for checking the code, not Person 4's buildings.

| Goal | H | T |
|---|---|---|
| Least harm | **16.64** | 500.9 s |
| Fastest | 25.88 | **447.6 s** |

- The least-harm plan checks the infant room, both preschool rooms and the kitchen first.
- Putting people first costs 53 s of sweep time (+12%) and cuts harm by 36%.
- It gives the report a clear trade-off: in Figure 1, safety costs nothing; in a building with a daycare and a fire, it costs about a minute.

## Building layouts (format A)

A building is three tables, usually three tabs of one workbook. `data/template_building.xlsx` is Figure 1 with instructions.

| Tab | Columns | Notes |
|---|---|---|
| nodes | node_id, kind, floor, x_m, y_m | kind is exit, door, junction or stair. A stairwell has the same x, y on each floor. |
| edges | from_node, to_node, length_m, kind | A blank length is the straight-line distance. Stairs (pieces joining two floors) need their walking length. |
| rooms | room_id, name, floor, x_m, y_m, width_m, depth_m, door_node, use, headcount, minutes_unsurvivable | The room is a rectangle; area = width × depth. minutes_unsurvivable is optional, to override D for one room. |

The building check reports, in plain words:
- missing tabs or columns
- unknown point, piece or room kinds
- pieces that name missing points
- a stair with no length
- a typed length more than 10% off the coordinates
- a door that is not in nodes, is on the wrong floor, is more than 1.5 m from its room's outline, or cannot reach an exit
- negative headcounts
- points joined to nothing
- a building with no people at all

## The visualizer

`visualizer.py` only displays results from this model:
- **Plan:** the floors side by side, with the animated sweep.
- **How many firefighters:** the 10% rule and its chart.
- **Smoke comparison and What-if:** effects on H and T.
- **Building check:** editable tables with the drawing.
- **Export:** tables, charts and the building workbook.

The animation replays a plan second by second. That is bookkeeping, not new math (test 13).

## Tests in `run_tests()`

1. Walking speed 0.9 m/s; the 5.5 m hallway piece takes 6.11 s.
2. Room times: 40 s (office), 70 s (dense smoke), 25 s (pair), 70 s (preschool room, 1 m strip).
3. Split by side scores 24/0.9 + 3 × 40 = 146.67 s.
4. Trying every plan (fastest mode) finds nothing better than 146.67 s.
5. Together: 30/0.9 + 6 × 25 = 183.33 s.
6. Dense smoke: 24/0.45 + 3 × 70 = 263.33 s.
7. Stairs: the hand formula above, 88.2 s.
8. Urgency of a Figure 1 office: 0.0571 people per minute.
9. Hazard in R3: R3 gets D = 3 min; R1 (door 9 m away by walking) gets D = 6 min.
10. Least harm in Figure 1 equals the split-by-end hand formula, H = 0.518, with T = 146.67 s.
11. Smith's rule: rooms with (urgency, time) (1, 60), (3, 60), (2, 30) go in order C, B, A, with H = 8.
12. The fast method matches trying every plan on Figure 1 (both goals, with and without a hazard); the lower bounds sit below the best.
13. The animation replay puts FF1 in the right place at three moments.
14. The building check catches a door with no way out and a stair with no length, and passes Figure 1 and the test building.
15. The 10% rule picks 2 on a made-up table.

## Choices to confirm (these belong to the group)

1. The Figure 1 measurements and two people per office.
2. One systematic search per room, with door marking as the only verification.
3. Firefighters may split up during an alarm; k searchers together search k times as fast.
4. Smoke as one visibility value for the whole building, with a sudden walking slowdown below 10 m.
5. The strip width 2V in smoke, between w_min and w_use.
6. T includes walking out.
7. **Harm first, then time**, as the goal.
8. The harm score's parts:
   - urgency = vulnerability × expected people inside ÷ minutes until unsurvivable
   - children count double
   - danger set by walking distance from the hazard (3 / 6 / 15 minutes, with "near" meaning 10 m)
9. The sweep starts 180 s after the alarm; occupants leave independently.
10. Firefighters start at exits unless told otherwise.
11. The 10% rule for the number of firefighters.

## Weaknesses to mention in the report

- Nobody is ever found or carried out, so a room full of people takes as long as an empty one.
- Smoke and danger do not change during the sweep, and the fire does not spread.
- Urgency uses expected values. A room with a 50% chance of one person counts the same as half a person.
- H grows in a straight line with time, even after a room has become unsurvivable.
- The fast method has no guarantee for big buildings; the lower bounds are loose.
- Every parameter is a placeholder until Person 1 freezes the sheet. Search speed and strip width drive the results most.
