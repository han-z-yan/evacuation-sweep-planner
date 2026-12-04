# The model

Approved by the group on Dec 3, 2026. All numbers below use the placeholder parameters in `data/parameters.xlsx`.

## Symbols

| Symbol | Meaning | Unit |
|---|---|---|
| d | edge length | m |
| v, v_stair | walking speed, stair speed | m/s |
| g, k_smoke | speed factors for gear and for smoke | none |
| t0 | seconds since the alarm | s |
| mu, sigma | pre-evacuation delay, mean and spread | s |
| F | fraction of able occupants who have already left | none |
| a | share of occupants who cannot leave unaided | none |
| N | headcount of a room | people |
| p | chance each person is still inside | none |
| n | expected people still inside | people |
| pi | chance the room is occupied | none |
| A | room area | m^2 |
| w | sweep width: the strip a searcher checks while moving | m |
| v_s | search speed | m/s |
| P_q | detection probability the quick look aims for | none |
| eps | all-clear threshold: largest acceptable chance of a missed occupant | none |
| pi1 | chance the room is occupied after a quick look found nobody | none |
| kappa | vulnerability multiplier | none |
| D | minutes until the room becomes unsurvivable | min |
| omega | urgency | people per minute |
| v_carry | removal speed when carrying someone | m/s |
| t_door, t_mark | time to open a door, time to mark a room | s |

## Algorithm 1: Scenario Builder

| Step | Formula | Worked example |
|---|---|---|
| 1. Network | rooms, doors, junctions, stairs and exits become nodes; connections become edges | Figure 1: 11 nodes, 10 edges |
| 2. Edge time | d / (v x factors) | 5.5 / (1.2 x 0.75) = 6.11 s |
| 3. Fastest paths | Dijkstra's algorithm on edge times | west exit to door 2 = 11.1 s |
| 4a. Already out | F = Phi((t0 - mu) / sigma), Phi = normal cumulative distribution | Phi((180 - 165) / 71) = 0.584 |
| 4b. Still inside | p = a + (1 - a)(1 - F) | 0.02 + 0.98 x 0.416 = 0.428 |
| 4c. Expected people | n = N x p | 2 x 0.428 = 0.856 |
| 4d. Room occupied | pi = 1 - (1 - p)^N | 1 - 0.572^2 = 0.673 |
| 5a. Quick look | s_quick = (A / (w x v_s)) x ln(1 / (1 - P_q)) | 30 x ln 5 = 48.3 s |
| 5b. After quick look | pi1 = pi(1 - P_q) / (1 - pi x P_q) | 0.673 x 0.2 / 0.462 = 0.291 |
| 5c. Thorough check | s_thorough = (A / (w x v_s)) x ln[pi1(1 - eps) / (eps(1 - pi1))], zero if pi1 <= eps | 30 x ln 40.7 = 111.2 s |
| 6. Urgency | omega = kappa x n / D | 0.856 / 15 = 0.0571 |
| 7. Rescue time | r = a x N x (exit distance / v_carry + walk back) | 0.04 x (32.5 + 7.2) = 1.6 s |

Notes.

- Step 5 uses the random-search detection formula P = 1 - e^(-w v_s s / A), which is the lower bound for an organized search. A perfect systematic sweep, P = min(1, w v_s s / A), is the upper bound and is available as `detection="perfect"`.
- s_quick + s_thorough equals the time for one search to the all-clear threshold. Splitting into two passes changes only when each room gets its first look.
- Sweep width in smoke: w = min(w_use, max(w_min, 2 x visibility)). A thermal camera restores w_use. A pair doubles w.
- A sensor reading updates pi by Bayes' rule using `sensor_miss` and `sensor_false`.
- pi is capped at `pi_cap` = 0.99 when sizing search times, so a room that is certainly occupied still gets a finite time.

## Algorithm 2: Sweep Planner

A plan gives each unit an ordered list of rooms for pass 1 and another for pass 2.

- **Pass 1 goal:** minimize H = sum over rooms of omega x C, where C is the minute the room's quick look ends.
- **Pass 2 goal:** with pass 1 fixed, minimize T, the second at which the last unit reaches an exit after its thorough checks.

Rules.

1. Every room gets a quick look. Every room with pi1 > eps gets a thorough check.
2. With two or more units, a room's thorough check is done by a different unit from its quick look.
3. A thorough check cannot start before that room's quick look has ended.
4. A pair moves and searches together.
5. Elevators are not used.
6. Expected rescue time is added after each quick look.

Method.

- **Exhaustive:** try every assignment and order. Used automatically when there are at most 6,000 pass 1 plans (six rooms with two units is 5,040).
- **Heuristic:** greedy, then swaps. In pass 1 the free unit goes to the unclaimed room with the largest omega / (travel time + quick cost). Swaps and moves are kept while H drops. Pass 2 gives each check to the eligible unit that can finish it soonest, then swaps while T drops.

Lower bounds.

- H >= sum of omega x (fastest travel from any start to the room + quick cost). No room can be looked at sooner than a unit walking straight to it.
- T >= total search work / number of units, and T >= the time for the hardest single room including the walk out.

The H bound is loose: on Figure 1 it gives 0.38 against a true best of 0.73. Use exhaustive search as the benchmark on small buildings.

Ordering rule (Smith's rule). For one unit with no travel, sorting rooms by omega / s, largest first, minimizes H. Proof: take neighbors i then j starting at time t. Their cost is omega_i(t + s_i) + omega_j(t + s_i + s_j). Swapped, it is omega_j(t + s_j) + omega_i(t + s_j + s_i). The difference is omega_j s_i - omega_i s_j, so i goes first when omega_i / s_i >= omega_j / s_j.

## Figure 1 hand solution (alarm only)

Geometry (assumed, since the problem gives none): six offices of 6 m by 5 m, an 18 m hallway with exits at both ends, doors at 5.5, 9 and 12.5 m, each door 1 m from the hallway centerline. North offices are N1, N2, N3 (R1, R2, R3). South offices are S1, S2, S3 (R4, R5, R6).

| Symbol | Meaning | Value |
|---|---|---|
| e | an exit to the nearest door | 7.22 s |
| d | between neighboring junctions | 3.89 s |
| delta | across the hallway between facing doors | 2.22 s |
| q | quick cost = t_door + s_quick + t_mark | 58.28 s |
| h | thorough cost = t_door + s_thorough + t_mark | 121.20 s |
| q', h' | the same costs for a pair | 34.14 s, 65.60 s |
| omega_1, omega_2, omega_3 | urgency at the west, middle and east doors | 0.0571 each |

Quick-look finish times, in route order.

| Strategy | Routes | Finish times |
|---|---|---|
| Split by side | A: N1, N2, N3. B: S3, S2, S1 | e + q; e + d + delta + 2q; e + 2d + 2delta + 3q |
| Split by end | A: N1, S1, N2. B: N3, S3, S2 | e + q; e + delta + 2q; e + d + 2delta + 3q |
| Paired | N1, S1, N2, S2, N3, S3 | e + q'; e + delta + 2q'; e + d + 2delta + 3q'; e + d + 3delta + 4q'; e + 2d + 4delta + 5q'; e + 2d + 5delta + 6q' |

Thorough-check routes.

- Split by side: A does S3, S2, S1 and exits west. B does N1, N2, N3 and exits east.
- Split by end: A does S2, S3, N3 and exits east. B does N2, N1, S1 and exits west.
- Paired: S3, N3, N2, S2, S1, N1, then exits west.

Formulas.

```
H_side = (w1 + w2 + w3)(2e + 2d + 2delta + 4q) / 60
H_end  = [(w1 + w3)(2e + delta + 3q) + w2(2e + 2d + 4delta + 6q)] / 60
H_pair = [w1(2e + delta + 3q') + w2(2e + 2d + 5delta + 7q') + w3(2e + 4d + 9delta + 11q')] / 60

T_side = 2e + 4d + 5delta + 3q + 3h
T_end  = 2e + 2d + 5delta + 3q + 3h
T_pair = 2e + 4d + 10delta + 6q' + 6h'
```

| Strategy | H | T |
|---|---|---|
| Split by side | 0.741 | 579.6 s |
| Split by end | 0.727 | 571.8 s |
| Paired | 0.777 | 650.7 s |

Split by end wins on both, by 4 d omega / 60 on H and 2d on T. It beats split by side on H whenever (w1 + w3)(2d + delta + q) > 2 w2 (delta + q). Exhaustive search confirms it is the best possible H. These hand values exclude expected rescue time; with it the code gives H = 0.736 and T = 577.4 s.

## Tests in `run_tests()`

1. One room with A = 30, w = 2, v_s = 0.5, pi = 0.3, P_q = 0.8, eps = 0.01 gives s_quick = 48.3 s and s_thorough = 64.2 s.
2. One unit, no travel, rooms with (urgency, quick cost) of (1, 60), (3, 60), (2, 30): best order is room 3, room 2, room 1 with H = 480.
3. Figure 1: the code reproduces H_end and T_end to nine decimal places, exhaustive search matches H_end, and both lower bounds sit below the optimum.

## Results so far (placeholders)

| Figure 1 case | H | T |
|---|---|---|
| Alarm only, 1 unit | 1.286 | 1,140 s |
| Alarm only, 2 units, one at each exit | 0.736 | 577 s |
| Alarm only, 3 units | 0.558 | 392 s |
| Alarm only, 4 units | 0.499 | 329 s |
| Fire in R3, one pair from the west exit | 1.343 | 670 s |
| Fire in R3, one pair from the east exit | 1.247 | 662 s |

In the fire case the pair goes to the fire room first, which matches fire-service practice.

Heuristic quality: on 25 random six-room cases, within 2% of the exhaustive H and 9% of the exhaustive T.

## Findings the group needs to know

- **Search parameters drive everything.** Search speed, the all-clear threshold, pre-evacuation delay and sweep width each move T by 25 to 55%. Walking speed moves it under 2%.
- **The detection model is the biggest single choice.** Random search gives T = 577 s on Figure 1; a perfect systematic sweep gives 188 s.
- **Pairing costs time.** One pair is about 14% slower than two single responders on Figure 1.

## Choices to confirm (these belong to the group)

1. Random-search detection as the baseline, with the perfect sweep reported as the optimistic end.
2. A thorough check cannot start before the room's quick look ends.
3. A room already below eps after its quick look gets no second visit.
4. A pair searches twice as fast and walks at the same speed.
5. The occupancy chance is capped at 0.99 when sizing search times.
6. Expected rescue time is added after each quick look.
7. Finish time includes walking to the nearest exit.
8. Occupants leave independently of each other.
9. How D depends on distance from the hazard, and its value when there is no located hazard.

## Extensions

| Extension | Specification | Status |
|---|---|---|
| Communication failure | The thorough-check unit cannot credit the quick look, so it spends s_quick + s_thorough in every room | Built: `comm_failure=True` |
| Fewer responders | Rerun with one unit fewer than the chosen number | Built: `compare_units` |
| Spreading hazard | 120 s into the sweep, rooms within 10 m of the fire drop one level of D and visibility halves; compare H with and without re-planning from current positions | Not built |
| Occupants moving | Compute F at the moment each room is reached, not at the start | Not built |
