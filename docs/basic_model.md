# The sweep model (Requirements 2 and 3)

Written Dec 4, 2026; carrying people out added Dec 7; blocked hallways added Dec 8. Code: `basic_model.py`. Visualizer: `visualizer.py`. Parameters: Person 1's researched values since Dec 13, 2026 (see the next section). The Results and Hand solutions sections further down still show the OLD placeholder numbers that tests 1 to 23 check; the new numbers are in `docs/new_results_2026-12-13.md`.

## Scope

The model answers two things:
- **Requirement 2:** how two firefighters should sweep Figure 1, and how long it takes.
- **Requirement 3:** the same questions for any building, with more than one floor, different room types and occupants, any number of firefighters, and their best starting points.

The model decides **who checks which rooms, in what order, from which entrance**. Its goal is to **minimize harm**: reach the rooms where people are most at risk first. Ties are broken by the shortest sweep time.

Carrying out people who cannot leave on their own is in the model as an **expected** time (added Dec 7; it can be switched off with `carry=False`).

A **blocked hallway** found just before the sweep (Requirement 4's twist) is handled by taking that piece out of the network and re-planning (added Dec 8; see "Blocked hallways" below).

Not in the model yet: a second check of each room (redundancy), smoke or fire that changes during the sweep, communication failure, and sensors. The full model (`docs/model.md`, `sweep_model.py`) already works some of these out. They are candidates for Requirement 4.

## Researched parameters (Dec 13, 2026)

Person 1 froze the researched values on Dec 13; they are `PARAM_ROWS` in `basic_model.py` and `data/parameters.xlsx` (column `status`: sourced or modeling choice). The old placeholders are kept as `TEST_PARAM_ROWS` so tests 1 to 23 still check the old hand formulas; test 24 redoes Figure 1 with the new values.

**Search speed conversion (show this by hand).** The source gives a bare searching RATE in seconds per square meter of floor: 11.7 s/m² (range 4.8 to 36.4 s/m²). It does not include opening or marking the door (those are t_door and t_mark) or smoke (the smoke rules still apply on top). Our formula needs a speed v_s in m/s. A searcher covering a strip of width w at speed v_s clears w × v_s m² each second, so seconds per m² = 1 ÷ (w × v_s), and v_s = 1 ÷ (w × seconds per m²). With the 2 m office strip: v_s = 1 ÷ (2 × 11.7) = 0.043 m/s. The ends swap, because more seconds per m² means a slower searcher: 36.4 s/m² is the LOW speed (0.014 m/s) and 4.8 s/m² the HIGH speed (0.105 m/s).

**Other notes.** v_stair (0.13 m/s) is along the slope, without gear; the gear factor g still multiplies it. a_preschool (0.005) is lower than a_adult (0.012): this comes from Person 1's source and is kept; the report gives a one-line reason (Person 1 supplies it). There is no t0 row: each building keeps its own start time (Figure 1 180 s, building 2 120 s, building 3 300 s). Fixed modeling choices (no source, no range unless stated): a_infant 1, kappa_adult 1, kappa_child 2 (range 1 to 3 kept for the sensitivity analysis), q_adult 1, w_office 2, w_daycare 1, w_lab 2, w_warehouse 3, w_min 1, vis_smoke 10, near_m 10.

**Figure 1 by hand with the new values (test 24).** u = 1.2 × 0.75 = 0.9 m/s. Office c = 8 + 30 ÷ (2 × 0.043) + 3 = 359.84 s. F = Φ((180 − 165) ÷ 71) = Φ(0.211) = 0.5837; p = 0.012 + 0.988 × (1 − 0.5837) = 0.4233; n = 2p = 0.8467; D = 20 min, so ω = 0.8467 ÷ 20 = 0.04233 people per minute. Carry-out: 0.012 × 2 = 0.024 trips; end office r = 0.024 × (6.5 ÷ 0.2 + 6.5 ÷ 0.9) = 0.953 s, middle office r = 0.024 × (10 ÷ 0.2 + 10 ÷ 0.9) = 1.467 s. Same plan as before (each firefighter does end office, across the hall, middle office): finish times 367.1, 729.1, 1095.1 s (no carry-out). T = 24 ÷ 0.9 + 3 × 359.84 + 2 × 0.953 + 1.467 = 1109.6 s; H = 0.04233 × 2 × (3e + 6c + 2d + s + 3 r_end) ÷ 60 = 3.096. Without carry-out: T = 1106.2 s, H = 3.092. Trying all 15,120 plans agrees.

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
9. **Danger.** D (minutes until unsurvivable) is counted from the START OF THE SWEEP, not from the alarm.
   - **Hazard room:** becomes unsurvivable after D_origin minutes.
   - **Nearby rooms:** rooms whose door is within near_m (10 m walking) of the hazard room's door get D_near.
   - **All other rooms:** D_far.
   - **No hazard located:** every room gets D_far.
10. **Splitting up.** Firefighters can work separately and never wait for each other. The OSHA two-in, two-out rule covers interior attack on a structural fire, not checking rooms after an alarm (`docs/sources.md`). The model also prices **staying together**: k searchers side by side cover k strips at once, but open and mark each door one after another.
11. **Searching** takes the same time whether or not someone is in the room.
12. **Carrying people out** (added Dec 7).
    - Only people who **cannot leave on their own** are carried: a × N of them, and they are all still inside. People who can walk are told to leave and cost no time.
    - One firefighter carries q people per trip (adults 1, preschoolers 2, infants 3: placeholders). A team of k together carries k × q.
    - A trip goes from the room's door to the nearest exit at the carrying speed v_carry, then the firefighter walks back to the same door (a **round trip**) and goes on to the next room.
    - The model adds the **expected** carry-out time: expected trips × one round trip. Expected trips can be a fraction (0.04 of a trip).
    - Carrying speed is the same on stairs and in smoke (it is already slow).
    - The carry-out comes **after** the room's search. The room's own harm stops when its search ends (the people have been found), so the carry-out delays only the rooms after it.
13. **Blocked hallways** (added Dec 8). A blocked piece is known before the sweep starts and stays blocked; it cannot be used at all. Nearness to the hazard still counts it (debris does not stop smoke). By default firefighters cannot walk around the outside; when allowed, the outside path follows the building's rectangle 1 m from the walls at the clear-air speed.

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
| v_carry | speed when carrying someone out | m/s | 0.2 |
| q | people one firefighter carries per trip (by room use) | people | adults 1, ages 3–6 2, ages 0–2 3 |
| d_exit | walking distance from a room's door to the nearest exit | m | 6.5 for a Figure 1 end office |
| n_carry | expected people carried out of a room | people | |
| r | expected carry-out time for a room | s | 1.6 for a Figure 1 end office |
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
| 5a. Carried out | n_carry = a × N | 0.02 × 2 = 0.04 people |
| 5b. Trips | trips = n_carry / (k × q) | 0.04 / (1 × 1) = 0.04 |
| 5c. Carry-out time | r = trips × (d_exit / v_carry + walk back from the exit) | 0.04 × (6.5/0.2 + 6.5/0.9) = 1.59 s |
| 6. Harm | H = Σ ω × C / 60, over all rooms (C = when the room's search ends, in seconds) | |
| 6. Sweep time | T = the latest of the firefighters' finish times, carry-outs and walking out included | |

How time runs for one firefighter: walk to the door, do the room (c), **C is now**, carry out (r), walk to the next door, and so on, then walk out. A daycare example: 6 infants, exit 15 m away: 6 / 3 = 2 trips of 15/0.2 + 15/0.9 = 91.7 s, so r = 183 s.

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
1. **Greedy start.** The firefighter who is free soonest takes the room with the most urgency per second of effort, ω / (walk + c + r). In fastest mode, they take the nearest room. This is done for every choice of starting points; the 3 best are kept.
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
- T ≥ earliest_r + r_r + the walk out, for every room
- T ≥ (total room time + total carry-out time) / m, because someone must do at least an equal share of that work.

These bounds are loose: on Figure 1, H ≥ 0.277 against a true best of 0.518. On small buildings, trying every plan is the benchmark.

**Ordering rule (Smith's rule).** For one firefighter with no walking between rooms, H is smallest when the rooms are taken in order of ω / (c + r), largest first. (Without carry-out, r = 0 and the rule is ω / c.)

Proof:
1. Take two neighbors, i then j, starting at time t. A room's harm counts at the end of its search; its carry-out delays the next room.
2. Their harm is ω_i(t + c_i) + ω_j(t + c_i + r_i + c_j).
3. Swapped, it is ω_j(t + c_j) + ω_i(t + c_j + r_j + c_i).
4. The difference (first minus second) is ω_j(c_i + r_i) − ω_i(c_j + r_j). So i should go first when ω_i / (c_i + r_i) ≥ ω_j / (c_j + r_j).

The greedy start uses this ratio, with the walk added to c.

## Number of firefighters and starting points

`compare_units` finds the best plan for 1, 2, …, m firefighters. Each firefighter's starting point is chosen by the planner from the allowed points.

The group's rule picks the smallest number for which **one more firefighter improves both H and T by less than 10%**. "Fewer than optimal responders" (Requirement 4) is the row above the recommended one.

## Hand solutions for Figure 1

The first hand solutions leave out carry-out (the model with `carry=False`); "With carry-out" then adds it. Staying together, smoke and stairs below are also without carry-out.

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

**With carry-out.** Each end office (doors at 5.5 m and 12.5 m, 6.5 m from an exit) adds r_end = 0.04 × (6.5/0.2 + 6.5/0.9) = 1.589 s; each middle office (door at 9 m, 10 m from either exit) adds r_mid = 0.04 × (10/0.2 + 10/0.9) = 2.444 s. Split by end is still the best plan (trying every plan agrees). The harm clock stops at the end of each search, so each firefighter's finish times are e + c, then e + 2c + d + r_end, then e + 3c + d + s + 2r_end:
- H = ω × 2 × (3e + 6c + 2d + s + 3r_end) / 60 = **0.527**
- T = 24/u + 3c + 2r_end + r_mid = **152.3 s**

**Staying together.** T = 30/u + 6c_pair = 183.3 s, with c_pair = 25 s. Splitting up wins by 6/u + 3(t_door + t_mark) for any parameter values.

**Smoke.** T = 24/u(V) + 3c(V). In dense smoke (V = 0.5 m), u = 0.45 and c = 70, so T = 263.3 s.

**Stairs (test 7).** An office of 20 m² sits up 8 m of stairs: 5 m of hallway to the stairs, then 2 m from the stair top to the door. One firefighter takes T = 2 × (5/0.9 + 8/(0.5 × 0.75) + 2/0.9) + 30 = 88.2 s.

## Results (placeholder parameters, carry-out included unless stated)

**Figure 1, clear air, no hazard:**

| Firefighters | Best starts | H | T | H, no carry-out | T, no carry-out |
|---|---|---|---|---|---|
| 1 | west exit | 0.921 | 284.6 s | 0.894 | 273.3 s |
| 2 | one at each exit | 0.527 | 152.3 s | 0.518 | 146.7 s |
| 3 | two west, one east | 0.402 | 108.5 s | 0.397 | 104.4 s |
| 4 | one west, three east | 0.360 | 99.8 s | 0.357 | 96.7 s |

Going from 3 to 4 firefighters improves T by 8% but H by 10.4%, which is just over the 10% line. So the rule does not settle on a number up to 4 here. Carry-out barely matters in Figure 1 (offices of adults).

**Figure 1, smoke (2 firefighters, split up / together):**

| Smoke | H split | T split | H together | T together |
|---|---|---|---|---|
| Clear air | 0.527 | 152.3 s | 0.608 | 189.0 s |
| Smoke (5 m) | 0.590 | 180.0 s | 0.705 | 223.3 s |
| Dense smoke (0.5 m) | 0.932 | 270.0 s | 1.005 | 313.3 s |

**Test building (two floors, kitchen fire in R104, 2 firefighters).** This is a made-up building for checking the code, not Person 4's buildings.

| Goal | H | T | H, no carry-out | T, no carry-out |
|---|---|---|---|---|
| Least harm | **19.42** | 632.7 s | **16.64** | 500.9 s |
| Fastest | 28.74 | **588.5 s** | 25.88 | **447.6 s** |

- The least-harm plan checks the infant room and both preschool rooms first, then the kitchen.
- With carry-out, putting people first costs 44 s of sweep time (+7.5%) and cuts harm by 32%. Without carry-out it was +12% time and −36% harm.
- Carry-out matters here: the infant room (6 infants, 2 trips) adds 61 s and each preschool room (2 children likely carried, 1 trip, exit 13 m away) adds 79 s. The sweep takes about 2 minutes longer than without carry-out.
- It gives the report a clear trade-off: in Figure 1, safety costs nothing; in a building with a daycare and a fire, it costs under a minute.

## Building layouts (format A)

A building is three tables, usually three tabs of one workbook. `data/template_building.xlsx` is Figure 1 with instructions.

| Tab | Columns | Notes |
|---|---|---|
| nodes | node_id, kind, floor, x_m, y_m | kind is exit, door, junction or stair. A stairwell has the same x, y on each floor. |
| edges | from_node, to_node, length_m, kind, blocked | A blank length is the straight-line distance. Stairs (pieces joining two floors) need their walking length. blocked is optional: yes means the piece can't be used. |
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
- (a warning) a room cut off from every exit by a piece marked blocked

## Blocked hallways (added Dec 8)

**The question.** Just before the sweep starts, responders find a hallway piece blocked (debris, fire, a locked door). Which piece would hurt the plan, why, and how do the plan and the time change?

**How the model changes.** Almost nothing new:
1. The blocked piece is **removed from the network**. Every walking time is the shortest path (Dijkstra), so all of them are worked out again without it. A walk that used the piece now takes the next-best way around, or becomes impossible.
2. Carry-outs go to the nearest exit that can **still be reached**, so they can get much longer.
3. The planner makes a **new plan from scratch** with the new times. The responders know before they go in, so this is a full re-plan, not a change halfway through.
4. Nearness to the hazard (for D) still uses the whole building, blocked piece included: debris does not stop smoke and heat.

Two new situations can happen:
- **A room is cut off:** no entrance can reach its door, or its door can reach no exit. It can't be swept from inside, so it is reported and left out of the plan, H and T.
- **No workable plan:** the building is cut into parts, each with its own exit, and there are fewer firefighters than parts (for example one firefighter). From inside, nobody can reach every part. The model reports this instead of a number.

**Walking around the outside (an option, off by default).** A firefighter may leave by one exit, walk around the outside of the building, and come in at another exit. The path goes around the building's bounding rectangle, 1 m from the walls, the shorter way round, at the clear-air speed u = v × g (no smoke outside). In Figure 1 it is 1 + 7 + 20 + 7 + 1 = 36 m (40 s), compared with 18 m (20 s) through the hallway, so it changes nothing unless the hallway is blocked. Whether to allow it is a modeling choice for the group (choice 13).

**What counts as a meaningful disruption.** Two tests:
1. **The original plan uses the piece:** a firefighter walks through it, or an expected carry-out trip does.
2. **The best new plan is at least 10% worse** in T or in H. This is the same 10% line as the team-size rule.

| Verdict | When |
|---|---|
| No effect | Fails test 1 |
| Minor | Passes test 1, fails test 2 |
| Meaningful | Passes both |
| Severe | A room is cut off, or there is no workable plan |

**Why "no effect" is exactly right (a short proof).** Removing a piece can only make walking times longer or the same, never shorter, so no plan gets better: the new best is at least the old best. If the original plan never uses the piece, all its walking times are unchanged, so it is still possible at the same cost: the new best is at most the old best. So the new best equals the old best. This is why the scan below skips pieces the plan does not use (test 20 checks it by re-planning anyway).

**Our choice for Figure 1: J2–J3**, the middle stretch of the hallway between the middle doors (R2, R5) and the east doors (R3, R6). Two firefighters, clear air, no hazard, carry-out on.

| Plan | Routes | H | T |
|---|---|---|---|
| Original | FF1 from EW: R1, R4, R2. FF2 from EE: R3, R6, R5 | 0.527 | 152.3 s |
| Original kept as is | Impossible: FF2 can't reach R5 | | |
| Revised | FF1 from EW: R1, R4, R2, R5. FF2 from EE: R3, R6 | 0.569 (+8%) | 197.0 s (+29%) |

- Why it disrupts: the blockage cuts the hallway in two. R2 and R5 can only be reached from the west, R3 and R6 only from the east. FF2's route to R5 is gone, so R5 moves to FF1, who now has four rooms against FF2's two.
- By hand (test 18): FF1's search finish times are e + c, e + 2c + d + r_end, e + 3c + d + s + 2r_end and e + 4c + 2d + s + 2r_end + r_mid. FF2's are e + c and e + 2c + d + r_end. H = w × (sum of the six) / 60 = 0.569. T = FF1's last finish + r_mid + 10/u = 197.0 s.
- Only R5 changes firefighter. It is cleared 44.7 s later than before.

**The contrast.** Block the piece next to an exit (EW–J1 or J3–EE) instead. The original plan uses it, but both firefighters simply enter at the other exit, and the plan is only 6% slower (161.8 s) and 3% more harmful (0.543). That is **minor**. What matters is not whether a piece is in the way, but whether blocking it splits the work unevenly.

| Figure 1 piece blocked | H | T | Verdict |
|---|---|---|---|
| J1–J2 or J2–J3 (middle) | 0.569 (+8%) | 197.0 s (+29%) | meaningful |
| EW–J1 or J3–EE (by an exit) | 0.543 (+3%) | 161.8 s (+6%) | minor |

With **one firefighter**, blocking J2–J3 leaves no workable plan from inside. With the outside path allowed, the plan works again: H = 1.020 (+11%) and T = 336.8 s (+18%), against 0.921 and 284.6 s with nothing blocked.

**Scan of the example scenarios** (each hallway piece blocked on its own, the scenario's suggested hazard and team, outside path off):

| Scenario | Most disruptive piece | Effect | Verdicts |
|---|---|---|---|
| Daycare | Between the kitchen door and the infant room door, next to the west exit | H +122%, T +140% | 7 meaningful, 1 minor |
| School wing | Between Classroom 4's door and the nurse's office door, next to the east exit | H +54%, T +59% | 7 meaningful |
| Office and labs | Floor 1 hallway between the doors of offices O11 and O12 | H +4%, T +11% | 1 meaningful, 13 minor |
| Warehouse | Between Warehouse B's door and the break room's door | H +27%, T +41% | 3 meaningful, 4 minor |

The daycare result is the strongest one for the report: the infant room sits next to the west exit, so its eight infants are carried out that way. Block the hallway between the infant room and that exit and every carry-out trip goes the long way, at the slow carrying speed, to the east exit.

**In the code:** `plan_sweep(..., blocked=[("J2", "J3")], outside=False)`, `compare_blockage()` (original against revised, the verdict, a room-by-room table), `blockage_scan()` (every piece in turn), `pieces_used()`, `outside_paths()`. In the app: the **Blocked hallway** choice in the sidebar, the **Allow walking around the outside** switch, and the **Blocked hallway** tab.

## Built-in example scenarios (`examples.py`, added Dec 7)

Made-up buildings with typical sizes, for trying the model. They are **not** buildings 2 and 3, and their sizes and headcounts are guesses, not sourced values. Each is a straight hallway with rooms on both sides, built by `corridor_building()` in layout format A. The app offers them as "Realistic scenario: …" and fills in the suggested hazard, team and smoke.

| Scenario | Floors, rooms, people | Suggested situation | Method | Least harm H | T |
|---|---|---|---|---|---|
| Daycare center | 1, 7, 50 (8 infants) | kitchen fire, 2 firefighters | try every plan (120,960) | 23.5 | 10.1 min |
| School wing | 1, 9, 154 | cafeteria kitchen fire, 3 firefighters | fast method | 46.1 | 9.9 min |
| Office and labs | 2, 12, 34 | gas leak in the chemistry lab, 2 firefighters | fast method | 6.6 | 11.6 min |
| Warehouse | 1, 6, 19 | fire in warehouse A, 5 m visibility, 2 firefighters | try every plan | 9.4 | 19.6 min |
| 10-story office tower | 10, 59, 402 | break room fire on floor 6, 4 firefighters | fast method, quick setting | 278.0 | 56.8 min |

All with carry-out and placeholder parameters.

**How long the tower takes to plan (Dec 7, this Mac).** There are about 10^85 possible plans, so only the fast method works.

| Firefighters | 8 random restarts | No restarts (quick setting) | Everyone out |
|---|---|---|---|
| 2 | 37 s, H = 522.0 | 5.2 s, H = 525.3 | 105 min |
| 4 | 11.4 min, H = 277.4 | 7.7 s, H = 278.0 | 56 min |

The random restarts are almost all of the time and improve H by under 1% here. So for buildings with more than 20 rooms the app skips them (quick setting), and its Team size, Smoke and Sensitivity tabs wait for a switch, because each re-plans the building many times. Carrying people down from high floors is slow (about 100 m at 0.2 m/s from floor 10), so v_carry matters a lot in tall buildings.

## The visualizer

`visualizer.py` only displays results from this model:
- **Plan:** the floors side by side, with the animated sweep. A sidebar switch turns carry-out on or off; the timeline shows carry-outs as pale bars and the plan cards show each room's carry-out time. Blocked pieces are drawn red with a cross; cut-off rooms are grey.
- **Blocked hallway:** the verdict, original and revised plans side by side, a room-by-room table, and a scan of every hallway piece.
- **How many firefighters:** the 10% rule and its chart.
- **Smoke comparison and What-if:** effects on H and T.
- **Building check:** editable tables with the drawing.
- **Export:** tables, charts and the building workbook.

The animation replays a plan second by second. That is bookkeeping, not new math (test 13).

## Tests in `run_tests()`

1. Walking speed 0.9 m/s; the 5.5 m hallway piece takes 6.11 s.
2. Room times: 40 s (office), 70 s (dense smoke), 25 s (pair), 70 s (preschool room, 1 m strip).
Tests 1 to 13 run with `carry=False`, to match the hand solutions without carry-out.

3. Split by side scores 24/0.9 + 3 × 40 = 146.67 s.
4. Trying every plan (fastest mode) finds nothing better than 146.67 s.
5. Together: 30/0.9 + 6 × 25 = 183.33 s.
6. Dense smoke: 24/0.45 + 3 × 70 = 263.33 s.
7. Stairs: the hand formula above, 88.2 s.
8. Urgency of a Figure 1 office: 0.0571 people per minute.
9. Hazard in R3: R3 gets D = 3 min; R1 (door 9 m away by walking) gets D = 6 min.
10. Least harm in Figure 1 equals the split-by-end hand formula, H = 0.518, with T = 146.67 s.
11. Smith's rule: rooms with (urgency, time) (1, 60), (3, 60), (2, 30) go in order C, B, A, with H = 8.
12. The fast method matches trying every plan on Figure 1 (both goals, with and without a hazard, with and without carry-out); the lower bounds sit below the best.
13. The animation replay puts FF1 in the right place at three moments.
14. The building check catches a door with no way out and a stair with no length, and passes Figure 1 and the test building.
15. The 10% rule picks 2 on a made-up table.
16. Carry-out times: 1.589 s (Figure 1 end office), 2.444 s (middle office), 79.44 s (6 infants, 2 trips), 39.72 s for a pair (1 trip), 0 with carry-out off.
17. Figure 1 with carry-out: split by end, H = 0.527 and T = 152.3 s, as by hand.
18. Figure 1 with J2–J3 blocked: the revised plan, H = 0.569 and T = 197.0 s, as by hand; verdict meaningful; only R5 changes firefighter; the original plan is impossible.
19. Blocking EW–J1 (by an exit) is minor.
20. A piece the plan never uses changes nothing (Figure 1, three firefighters, J2–J3), checked by re-planning in full.
21. One firefighter with J2–J3 blocked has no workable plan; the outside path is 36 m and makes the plan work.
22. Blocking a door piece cuts the room off (left out of the plan; the building check warns); the blocked column survives saving and loading a workbook.
23. The fast method matches trying every plan with each Figure 1 piece blocked, both goals; the lower bounds still hold.

On Dec 7 the fast method was also checked against trying every plan on 80 random Figure 1 cases with carry-out (random room types including daycare rooms, headcounts 0–12, hazards, smoke, 2 or 3 firefighters, both goals): it matched all 80.

On Dec 8 the same check with blockages (random room types and headcounts, one or two blocked pieces, 1 or 2 firefighters, hazards, outside path on or off, both goals): it matched all 80.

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
12. Carry-out (decided by Han on Dec 7): only people who cannot leave on their own are carried; q = 1 / 2 / 3 per trip for adults / preschoolers / infants; the harm clock stops when the search ends; trips are round trips back to the same door. Still to source: v_carry and q.
13. Blocked hallways (Dec 8): "meaningful" means the original plan uses the piece and the best new plan is at least 10% worse in T or H; walking around the outside is off by default and, when on, follows the building's rectangle 1 m out at clear-air speed; nearness to the hazard ignores the blockage.

## Weaknesses to mention in the report

- Searching takes as long in a full room as in an empty one.
- Carry-out uses expected trips (a fraction of a trip can happen), always walks back to the same door instead of going straight on to the next room (slightly too slow), and ignores the few meters inside the room and slower carrying on stairs. The time spent being carried through a smoky hallway does not count as harm.
- Smoke and danger do not change during the sweep, and the fire does not spread.
- Urgency uses expected values. A room with a 50% chance of one person counts the same as half a person.
- H grows in a straight line with time, even after a room has become unsurvivable.
- The fast method has no guarantee for big buildings; the lower bounds are loose.
- A blockage is known before the sweep and stays the same. A blockage found halfway through (re-planning from where everyone is) is not modeled. A blocked piece is all or nothing: a hallway that is only narrowed or slowed is not modeled.
- The outside path is a rough guess (a rectangle 1 m from the walls); real buildings have fences, parked engines and doors on other sides.
- Every parameter is a placeholder until Person 1 freezes the sheet. Search speed and strip width drive the results most.
