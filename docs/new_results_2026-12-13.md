# New results with Person 1's researched parameters (Dec 13, 2026)

All numbers from `basic_model.py` with the new PARAM_ROWS (carry-out on unless stated). Made by `make_new_results.py`. Old values were the placeholders (kept in TEST_PARAM_ROWS).

## Parameters used

| Symbol | Baseline | Low | High | Unit | Status |
|---|---|---|---|---|---|
| v | 1.2 | 1 | 1.36 | m/s | sourced (Person 1) |
| v_stair | 0.13 | 0.067 | 0.25 | m/s | sourced (Person 1) |
| g | 0.75 | 0.66 | 0.82 | - | sourced (Person 1) |
| k_smoke | 0.5 | 0.4 | 0.84 | - | sourced (Person 1) |
| vis_smoke | 10 | — | — | m | modeling choice |
| w_office | 2 | 1.5 | 3 | m | modeling choice |
| w_daycare | 1 | 0.75 | 1.5 | m | modeling choice |
| w_warehouse | 3 | 2 | 4 | m | modeling choice |
| w_lab | 2 | 1.5 | 3 | m | modeling choice |
| w_min | 1 | — | — | m | modeling choice |
| v_s | 0.043 | 0.014 | 0.105 | m/s | sourced (Person 1) |
| t_door | 8 | 4 | 15 | s | sourced (Person 1) |
| t_mark | 3 | 2 | 7 | s | sourced (Person 1) |
| delay_mean | 165 | 30 | 220 | s | sourced (Person 1) |
| delay_sd | 71 | — | — | s | sourced (Person 1) |
| a_adult | 0.012 | 0.003 | 0.06 | - | sourced (Person 1) |
| a_infant | 1 | — | — | - | modeling choice |
| a_preschool | 0.005 | 0.003 | 0.1 | - | sourced (Person 1) |
| kappa_adult | 1 | — | — | - | modeling choice |
| kappa_child | 2 | 1 | 3 | - | modeling choice |
| D_origin | 5 | 3.3 | 9.9 | min | sourced (Person 1) |
| D_near | 6 | 4.7 | 9.7 | min | sourced (Person 1) |
| D_far | 20 | 12.6 | 22 | min | sourced (Person 1) |
| near_m | 10 | — | — | m | modeling choice |
| v_carry | 0.2 | 0.1 | 0.3 | m/s | sourced (Person 1) |
| q_adult | 1 | — | — | people | modeling choice |
| q_preschool | 1 | 1 | 2 | people | sourced (Person 1) |
| q_infant | 2 | 1 | 5 | people | sourced (Person 1) |

## Figure 1 (basic building, 2 firefighters, alarm only, clear air, sweep 180 s after alarm)

- Walking speed u = 1.2 × 0.75 = 0.90 m/s; stairs 0.13 × 0.75 = 0.0975 m/s; smoke 0.45 m/s; smoke on stairs 0.04875 m/s
- Office room time c = 8 + 30 ÷ (1 × 2 × 0.043) + 3 = 359.8 s
- F = Φ((180 − 165) ÷ 71) = Φ(0.211) = 0.5837; p = 0.012 + 0.988 × (1 − 0.5837) = 0.4233; n = 2 × 0.4233 = 0.8467; ω = 1 × 0.8467 ÷ 20 = 0.0423 people/min
- Carry-out: a × N = 0.012 × 2 = 0.024 trips. End office r = 0.024 × (6.5 ÷ 0.2 + 6.5 ÷ 0.9) = 0.953 s; middle office r = 0.024 × (10 ÷ 0.2 + 10 ÷ 0.9) = 1.467 s
- Hand solution: e = 7.22 s, d = 2.22 s, s = 6.11 s (unchanged). Finish times one firefighter: 367.1, 729.1, 1095.1 s; sum 3e + 6c + 2d + s = 2191.2 s
- No carry-out: T = 24 ÷ 0.9 + 3 × 359.8 = 1106.2 s; H = 0.0423 × 2 × 2191.2 ÷ 60 = 3.092. 344 of 15,120 plans reach the fastest T.
- With carry-out: T = 1109.6 s, H = 3.096 (old 152.3 s, 0.527). Routes [['R1', 'R4', 'R2'], ['R3', 'R6', 'R5']] from ['EW', 'EE']
- Staying together (one team of 2): T = 1149.2 s, H = 2.824  ← lower H than splitting, but slower
- Search-speed range (v_s low 0.014 to high 0.105 m/s): T from 491.6 s to 3277.3 s (old 118.5 to 212.3 s)

Least-harm route table (with carry-out):

| FF | Start | Stop | Room | Arrives | Search done | Carry-out | Leaves |
|---|---|---|---|---|---|---|---|
| FF1 | EW | 1 | R1 | 7.2 | 367.1 | 1.0 | 368.0 |
| FF1 | EW | 2 | R4 | 370.2 | 730.1 | 1.0 | 731.0 |
| FF1 | EW | 3 | R2 | 737.1 | 1097.0 | 1.5 | 1098.4 |
| FF1 | EW | out | EW | 1109.6 | 1109.6 | 0.0 | 1109.6 |
| FF2 | EE | 1 | R3 | 7.2 | 367.1 | 1.0 | 368.0 |
| FF2 | EE | 2 | R6 | 370.2 | 730.1 | 1.0 | 731.0 |
| FF2 | EE | 3 | R5 | 737.1 | 1097.0 | 1.5 | 1098.4 |
| FF2 | EE | out | EW | 1109.6 | 1109.6 | 0.0 | 1109.6 |

Number of firefighters (Figure 1):

| Firefighters | H | T (s) |
|---|---|---|
| 1 | 5.414 | 2199.1 |
| 2 | 3.096 | 1109.6 |
| 3 | 2.328 | 746.5 |
| 4 | 2.072 | 738.2 |
| 5 | 1.815 | 738.2 |
| 6 | 1.559 | 383.5 |

10% rule: Every extra firefighter up to 6 still improved H or T by 10% or more; try a larger maximum.

Smoke (Figure 1, 2 firefighters):

| Air | V (m) | u (m/s) | H split | T split | H together | T together |
|---|---|---|---|---|---|---|
| Clear air | 30 | 0.90 | 3.096 | 1109.6 | 2.824 | 1149.2 |
| Smoke | 5 | 0.45 | 3.142 | 1136.8 | 2.896 | 1183.2 |
| Dense smoke | 0.5 | 0.45 | 6.096 | 2183.3 | 5.480 | 2229.7 |

## Section 5.4 room-time examples

| Room | wV | Calculation | c |
|---|---|---|---|
| Figure 1 office, clear air | 2 m | 8 + 30 ÷ (1 × 2 × 0.043) + 3 | 359.8 s |
| Figure 1 office, smoke 5 m | 2 m | 8 + 30 ÷ (1 × 2 × 0.043) + 3 | 359.8 s |
| Figure 1 office, dense smoke 0.5 m | 1 m | 8 + 30 ÷ (1 × 1 × 0.043) + 3 | 708.7 s |
| Figure 1 office, 2 firefighters together | 2 m | 8 + 30 ÷ (2 × 2 × 0.043) + 3 | 185.4 s |
| Building 2 infant room (50 m²), smoke 5 m | 1 m | 8 + 50 ÷ (1 × 1 × 0.043) + 3 | 1173.8 s |
| Building 2 classroom (60 m²), smoke 5 m | 2 m | 8 + 60 ÷ (1 × 2 × 0.043) + 3 | 708.7 s |
| Building 3 lab (80 m²), clear air | 2 m | 8 + 80 ÷ (1 × 2 × 0.043) + 3 | 941.2 s |
| Building 3 warehouse (400 m²), clear air | 3 m | 8 + 400 ÷ (1 × 3 × 0.043) + 3 | 3111.8 s |

## Building 2 (daycare/school, kitchen fire R3, smoke 5 m, sweep 120 s after alarm)

- Sweep starts 120 s after the alarm: F = 0.2631; adult p = 0.7401; preschool p = 0.7382
- Recommended firefighters (10% rule): **5** — Going from 5 to 6 improves H by 9% and T by 0%, both under 10%.
- Least-harm plan, 5 firefighters: H = 238.818, T = 2527.3 s (42.1 min); bounds H ≥ 179.863, T ≥ 1968.6 s
- One fewer (4): H = 269.688, T = 2872.2 s (+13.6% T)

| Room | Use | A (m²) | N | n | D (min) | ω | c (s) | r (s) |
|---|---|---|---|---|---|---|---|---|
| R1 | infant | 50 | 8 | 8.000 | 20 | 0.8000 | 1173.8 | 202.2 |
| R2 | preschool | 60 | 16 | 11.811 | 20 | 1.1811 | 1406.3 | 9.8 |
| R3 | kitchen | 30 | 1 | 0.740 | 5 | 0.1480 | 359.8 | 0.6 |
| R4 | infant | 50 | 8 | 8.000 | 20 | 0.8000 | 1173.8 | 202.2 |
| R5 | preschool | 60 | 16 | 11.811 | 20 | 1.1811 | 1406.3 | 9.8 |
| R6 | office | 20 | 1 | 0.740 | 6 | 0.1233 | 243.6 | 0.6 |
| R7 | classroom | 60 | 20 | 14.801 | 20 | 1.4801 | 708.7 | 61.1 |
| R8 | classroom | 60 | 20 | 14.801 | 20 | 1.4801 | 708.7 | 78.5 |
| R9 | office | 30 | 3 | 2.220 | 20 | 0.1110 | 359.8 | 14.4 |
| R10 | classroom | 60 | 20 | 14.801 | 20 | 1.4801 | 708.7 | 61.1 |
| R11 | classroom | 60 | 20 | 14.801 | 20 | 1.4801 | 708.7 | 78.5 |
| R12 | storage | 20 | 0 | 0.000 | 20 | 0.0000 | 166.0 | 0.0 |

Firefighters:

| Firefighters | H | T (s) | H decrease | T decrease |
|---|---|---|---|---|
| 1 | 711.373 | 10881.7 |  |  |
| 2 | 416.476 | 5829.8 | 41.5% | 46.4% |
| 3 | 317.784 | 4115.1 | 23.7% | 29.4% |
| 4 | 269.688 | 2872.2 | 15.1% | 30.2% |
| 5 | 238.817 | 2527.3 | 11.4% | 12.0% |
| 6 | 217.238 | 2527.3 | 9.0% | 0.0% |
| 7 | 201.658 | 2527.3 | 7.2% | 0.0% |
| 8 | 186.595 | 1614.0 | 7.5% | 36.1% |
| 9 | 181.727 | 1498.1 | 2.6% | 7.2% |
| 10 | 180.439 | 1491.7 | 0.7% | 0.4% |
| 11 | 179.863 | 1491.7 | 0.3% | 0.0% |
| 12 | 179.863 | 1491.7 | 0.0% | 0.0% |

Routes, least harm, 5 firefighters:

| FF | Entry | Rooms in order | Exit | Exit time (s) |
|---|---|---|---|---|
| FF1 | EW | R8→R11→R9 | EW | 2405.6 |
| FF2 | EW | R10→R1 | EW | 2527.3 |
| FF3 | EW | R7→R4 | EW | 2527.3 |
| FF4 | EW | R5→R6 | EE | 1740.3 |
| FF5 | EW | R2→R3→R12 | EW | 2506.4 |

Room arrival / search-done times (least harm):

| FF | Room | Arrive (s) | Done (s) | Carry (s) | Leave (s) | Done after D? |
|---|---|---|---|---|---|---|
| FF1 | R8 | 201.9 | 910.6 | 78.5 | 989.0 |  |
| FF1 | R11 | 993.5 | 1702.1 | 78.5 | 1780.6 | LATE |
| FF1 | R9 | 1807.2 | 2167.1 | 14.4 | 2181.4 | LATE |
| FF2 | R10 | 179.7 | 888.3 | 61.1 | 949.5 |  |
| FF2 | R1 | 1135.8 | 2309.6 | 202.2 | 2511.8 | LATE |
| FF3 | R7 | 179.7 | 888.3 | 61.1 | 949.5 |  |
| FF3 | R4 | 1135.8 | 2309.6 | 202.2 | 2511.8 | LATE |
| FF4 | R5 | 37.8 | 1444.1 | 9.8 | 1453.9 | LATE |
| FF4 | R6 | 1480.6 | 1724.2 | 0.6 | 1724.8 | LATE |
| FF5 | R2 | 37.8 | 1444.1 | 9.8 | 1453.9 | LATE |
| FF5 | R3 | 1480.6 | 1840.5 | 0.6 | 1841.1 | LATE |
| FF5 | R12 | 2116.3 | 2282.3 | 0.0 | 2282.3 | LATE |

Strategies:

| Plan | H | T (s) |
|---|---|---|
| Two firefighters, harm first | 416.476 | 5829.8 |
| Two firefighters, time first | 434.153 | 5413.0 |
| Recommended, harm first | 238.818 | 2527.3 |
| Recommended, time first | 239.245 | 2527.3 |
| Recommended, together | 191.725 | 3112.8 |
| Recommended, no carry-out | 234.918 | 2379.7 |

Two firefighters: harm-first vs time-first: H -4.1%, T +7.7%
Recommended: harm-first vs time-first: H 239.245 → 238.818, T 2527.3 → 2527.3 (+0.0 s)

Smoke levels (recommended number):

- Clear air (30 m): H = 220.284, T = 2375.9 s
- Smoke (5 m): H = 238.818, T = 2527.3 s
- Dense smoke (0.5 m): H = 338.432, T = 3360.5 s

Blockage scan (every piece blocked, one at a time):

| piece | kind | length_m | plan_uses_it | H | T_s | H_change_pct | T_change_pct | rooms_cut_off | verdict |
|---|---|---|---|---|---|---|---|---|---|
| J21–J22 | corridor | 10.00 | True | 154.60 | 2527.34 | -35.27 | 0.00 | R8, R9, R11, R12 | severe |
| J22–J23 | corridor | 10.00 | True | 234.81 | 2527.34 | -1.68 | 0.00 | R9, R12 | severe |
| SW2–J21 | corridor | 4.00 | True | 90.64 | 1491.73 | -62.04 | -40.98 | R7, R8, R9, R10, R11, R12 | severe |
| SW1–SW2 | stair | 8.00 | True | 90.64 | 1491.73 | -62.04 | -40.98 | R7, R8, R9, R10, R11, R12 | severe |
| SW1–J11 | corridor | 4.00 | True | 248.01 | 3494.41 | 3.85 | 38.26 |  | meaningful |
| J12–J13 | corridor | 10.00 | True | 260.87 | 3402.64 | 9.24 | 34.63 |  | meaningful |
| EW–SW1 | corridor | 2.00 | True | 249.40 | 3260.32 | 4.43 | 29.00 |  | meaningful |
| J11–J12 | corridor | 10.00 | True | 238.82 | 2576.03 | 0.00 | 1.93 |  | minor |
| J13–EE | corridor | 6.00 | True | 238.82 | 2527.34 | 0.00 | 0.00 |  | minor |

## Building 3 (warehouse/labs/offices, gas leak Lab A R3, clear air, sweep 300 s after alarm)

- Sweep starts 300 s after the alarm: F = 0.9714; adult p = 0.0403; preschool p = 0.0335
- Recommended firefighters (10% rule): **5** — Going from 5 to 6 improves H by 6% and T by 0%, both under 10%.
- Least-harm plan, 5 firefighters: H = 2.476, T = 3633.4 s (60.6 min); bounds H ≥ 1.857, T ≥ 3129.4 s
- One fewer (4): H = 2.739, T = 4253.7 s (+17.1% T)

| Room | Use | A (m²) | N | n | D (min) | ω | c (s) | r (s) |
|---|---|---|---|---|---|---|---|---|
| R1 | warehouse | 400 | 4 | 0.161 | 20 | 0.0081 | 3111.8 | 2.1 |
| R2 | office | 40 | 2 | 0.081 | 20 | 0.0040 | 476.1 | 2.3 |
| R3 | lab | 80 | 4 | 0.161 | 5 | 0.0322 | 941.2 | 7.9 |
| R4 | lab | 80 | 4 | 0.161 | 6 | 0.0269 | 941.2 | 9.7 |
| R5 | lab | 80 | 4 | 0.161 | 20 | 0.0081 | 941.2 | 10.6 |
| R6 | storage | 24 | 0 | 0.000 | 20 | 0.0000 | 197.0 | 0.0 |
| R7 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 3.4 |
| R8 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 3.4 |
| R9 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 3.9 |
| R10 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 3.9 |
| R11 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 4.1 |
| R12 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 4.1 |
| R13 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 3.4 |
| R14 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 3.6 |
| R15 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 4.9 |
| R16 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 5.3 |
| R17 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 5.3 |
| R18 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 5.6 |
| R19 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 4.8 |
| R20 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 4.8 |
| R21 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 4.8 |
| R22 | office | 20 | 1 | 0.040 | 20 | 0.0020 | 243.6 | 5.1 |

Firefighters:

| Firefighters | H | T (s) | H decrease | T decrease |
|---|---|---|---|---|
| 1 | 6.696 | 11519.5 |  |  |
| 2 | 3.979 | 6698.3 | 40.6% | 41.9% |
| 3 | 3.135 | 5236.2 | 21.2% | 21.8% |
| 4 | 2.739 | 4253.7 | 12.6% | 18.8% |
| 5 | 2.476 | 3633.4 | 9.6% | 14.6% |
| 6 | 2.316 | 3633.4 | 6.4% | 0.0% |
| 7 | 2.202 | 3129.4 | 4.9% | 13.9% |
| 8 | 2.118 | 3129.4 | 3.8% | 0.0% |

Routes, least harm, 5 firefighters:

| FF | Entry | Rooms in order | Exit | Exit time (s) |
|---|---|---|---|---|
| FF1 | EE | R5→R13→R14→R21→R6 | EE | 2461.4 |
| FF2 | EE | R2→R1 | EW | 3633.4 |
| FF3 | EW | R3→R11→R12→R22 | EE | 2255.4 |
| FF4 | EW | R7→R8→R10→R9→R19→R20→R18 | EE | 2310.4 |
| FF5 | EW | R4→R15→R16→R17 | EW | 2247.3 |

Room arrival / search-done times (least harm):

| FF | Room | Arrive (s) | Done (s) | Carry (s) | Leave (s) | Done after D? |
|---|---|---|---|---|---|---|
| FF1 | R5 | 99.8 | 1041.1 | 10.6 | 1051.6 |  |
| FF1 | R13 | 1155.9 | 1399.4 | 3.4 | 1402.8 | LATE |
| FF1 | R14 | 1408.4 | 1651.9 | 3.6 | 1655.5 | LATE |
| FF1 | R21 | 1752.0 | 1995.6 | 4.8 | 2000.4 | LATE |
| FF1 | R6 | 2175.6 | 2372.7 | 0.0 | 2372.7 | LATE |
| FF2 | R2 | 17.8 | 493.9 | 2.3 | 496.2 |  |
| FF2 | R1 | 511.8 | 3623.6 | 2.1 | 3625.6 | LATE |
| FF3 | R3 | 89.8 | 1031.1 | 7.9 | 1039.0 | LATE |
| FF3 | R11 | 1145.5 | 1389.0 | 4.1 | 1393.1 | LATE |
| FF3 | R12 | 1395.4 | 1638.9 | 4.1 | 1643.0 | LATE |
| FF3 | R22 | 1750.6 | 1994.2 | 5.1 | 1999.2 | LATE |
| FF4 | R7 | 171.9 | 415.4 | 3.4 | 418.9 |  |
| FF4 | R8 | 421.1 | 664.7 | 3.4 | 668.1 |  |
| FF4 | R10 | 677.0 | 920.6 | 3.9 | 924.4 |  |
| FF4 | R9 | 926.7 | 1170.2 | 3.9 | 1174.1 |  |
| FF4 | R19 | 1285.0 | 1528.6 | 4.8 | 1533.4 | LATE |
| FF4 | R20 | 1535.7 | 1779.2 | 4.8 | 1784.0 | LATE |
| FF4 | R18 | 1797.4 | 2040.9 | 5.6 | 2046.5 | LATE |
| FF5 | R4 | 96.5 | 1037.7 | 9.7 | 1047.4 | LATE |
| FF5 | R15 | 1229.3 | 1472.8 | 4.9 | 1477.7 | LATE |
| FF5 | R16 | 1486.6 | 1730.2 | 5.3 | 1735.5 | LATE |
| FF5 | R17 | 1737.8 | 1981.3 | 5.3 | 1986.7 | LATE |

Strategies:

| Plan | H | T (s) |
|---|---|---|
| Two firefighters, harm first | 3.979 | 6698.3 |
| Two firefighters, time first | 4.475 | 5767.1 |
| Recommended, harm first | 2.476 | 3633.4 |
| Recommended, time first | 2.844 | 3129.4 |
| Recommended, together | 1.779 | 3226.2 |
| Recommended, no carry-out | 2.469 | 3629.0 |

Two firefighters: harm-first vs time-first: H -11.1%, T +16.1%
Recommended: harm-first vs time-first: H 2.844 → 2.476, T 3129.4 → 3633.4 (+504.0 s)

Smoke levels (recommended number):

- Clear air (30 m): H = 2.476, T = 3633.4 s
- Smoke (5 m): H = 2.721, T = 3675.3 s
- Dense smoke (0.5 m): H = 5.328, T = 10342.0 s

Blockage scan (every piece blocked, one at a time):

| piece | kind | length_m | plan_uses_it | H | T_s | H_change_pct | T_change_pct | rooms_cut_off | verdict |
|---|---|---|---|---|---|---|---|---|---|
| SE2–J26 | corridor | 4.00 | True | 2.48 | 3633.40 | -0.03 | 0.00 | R6 | severe |
| SE3–J36 | corridor | 4.00 | True | 2.34 | 3633.40 | -5.33 | 0.00 | R13, R14 | severe |
| J36–J37 | corridor | 3.00 | True | 2.41 | 3633.40 | -2.64 | 0.00 | R14 | severe |
| SE4–J46 | corridor | 4.00 | True | 2.34 | 3633.40 | -5.55 | 0.00 | R21, R22 | severe |
| J46–J47 | corridor | 3.00 | True | 2.41 | 3633.40 | -2.78 | 0.00 | R22 | severe |
| J11–J12 | corridor | 6.00 | True | 2.50 | 3837.51 | 1.12 | 5.62 |  | minor |
| J12–J13 | corridor | 6.00 | True | 2.50 | 3837.51 | 1.12 | 5.62 |  | minor |
| SW2–J21 | corridor | 4.00 | True | 2.50 | 3633.40 | 0.95 | 0.00 |  | minor |
| EW–SW1 | corridor | 2.00 | True | 2.50 | 3662.90 | 0.93 | 0.81 |  | minor |
| SW1–SW2 | stair | 8.00 | True | 2.50 | 3633.40 | 0.88 | 0.00 |  | minor |
| SW1–J11 | corridor | 4.00 | True | 2.48 | 3662.90 | 0.00 | 0.81 |  | minor |
| SW3–J31 | corridor | 4.00 | True | 2.48 | 3633.40 | 0.18 | 0.00 |  | minor |
| J21–J22 | corridor | 6.00 | True | 2.48 | 3633.40 | 0.16 | 0.00 |  | minor |
| SW2–SW3 | stair | 8.00 | True | 2.48 | 3633.40 | 0.15 | 0.00 |  | minor |
| J23–J24 | corridor | 6.00 | True | 2.48 | 3633.40 | 0.12 | 0.00 |  | minor |
| J24–J25 | corridor | 4.00 | True | 2.48 | 3633.40 | 0.12 | 0.00 |  | minor |
| J25–SE2 | corridor | 4.00 | True | 2.48 | 3633.40 | 0.12 | 0.00 |  | minor |
| J13–J14 | corridor | 6.00 | True | 2.48 | 3637.18 | 0.03 | 0.10 |  | minor |
| J14–J15 | corridor | 4.00 | True | 2.48 | 3637.18 | 0.03 | 0.10 |  | minor |
| J15–SE1 | corridor | 4.00 | True | 2.48 | 3637.18 | 0.03 | 0.10 |  | minor |
| EE–SE1 | corridor | 1.00 | True | 2.48 | 3637.18 | -0.01 | 0.10 |  | minor |
| SW4–J41 | corridor | 4.00 | True | 2.48 | 3633.40 | 0.09 | 0.00 |  | minor |
| SW3–SW4 | stair | 8.00 | True | 2.48 | 3633.40 | 0.09 | 0.00 |  | minor |
| SE3–SE4 | stair | 8.00 | True | 2.48 | 3633.40 | 0.07 | 0.00 |  | minor |
| SE2–SE3 | stair | 8.00 | True | 2.48 | 3633.40 | 0.07 | 0.00 |  | minor |
| J41–J42 | corridor | 6.00 | True | 2.48 | 3633.40 | 0.07 | 0.00 |  | minor |
| J31–J32 | corridor | 6.00 | True | 2.48 | 3633.40 | 0.05 | 0.00 |  | minor |
| J32–J33 | corridor | 6.00 | True | 2.48 | 3633.40 | 0.03 | 0.00 |  | minor |
| J45–SE4 | corridor | 4.00 | True | 2.48 | 3633.40 | 0.03 | 0.00 |  | minor |
| J33–J34 | corridor | 6.00 | True | 2.47 | 3633.40 | -0.07 | 0.00 |  | minor |
| J34–J35 | corridor | 4.00 | True | 2.47 | 3633.40 | -0.07 | 0.00 |  | minor |
| J35–SE3 | corridor | 4.00 | True | 2.47 | 3633.40 | -0.07 | 0.00 |  | minor |
| J43–J44 | corridor | 6.00 | True | 2.47 | 3633.40 | -0.07 | 0.00 |  | minor |
| J44–J45 | corridor | 4.00 | True | 2.47 | 3633.40 | -0.07 | 0.00 |  | minor |
| SE1–SE2 | stair | 8.00 | True | 2.47 | 3633.40 | -0.04 | 0.00 |  | minor |
| SE1–J16 | corridor | 4.00 | False | 2.48 | 3633.40 | 0.00 | 0.00 |  | no effect |
| J16–J17 | corridor | 3.00 | False | 2.48 | 3633.40 | 0.00 | 0.00 |  | no effect |
| J22–J23 | corridor | 6.00 | False | 2.48 | 3633.40 | 0.00 | 0.00 |  | no effect |
| J26–J27 | corridor | 3.00 | False | 2.48 | 3633.40 | 0.00 | 0.00 |  | no effect |
| J42–J43 | corridor | 6.00 | False | 2.48 | 3633.40 | 0.00 | 0.00 |  | no effect |

## Section 9 technology (relative changes on top of the new baseline)

| Technology | Basic building | Building 2 | Building 3 |
|---|---|---|---|
| Thermal imaging camera: search speed × 1.6 | -35.8% H, -35.4% T | -31.6% H, -27.6% T | -33.2% H, -36.8% T |
| Thermal camera (wider view): strip widths × 1.5 (office 2 → 3 m, daycare 1 → 1.5 m, lab 2 → 3 m) | -31.8% H, -31.4% T | -28.1% H, -24.5% T | -23.9% H, -4.3% T |
| Voice alarm / training: leaving delay 165 → 89 s (46% shorter) | -73.8% H, +0.0% T | -44.5% H, +3.3% T | -66.6% H, +0.0% T |

## Section 10 sensitivity (each parameter at low, then high; others at baseline)

### Figure 1 (2 firefighters)

| Symbol | Meaning | Low / high | H at low | H at high | T at low | T at high |
|---|---|---|---|---|---|---|
| v_s | search speed: how fast a searcher moves while searching | 0.014 / 0.105 | +197.6% | -56.3% | +195.4% | -55.7% |
| delay_mean | pre-evacuation delay, mean | 30 / 220 | -93.1% | +69.3% | +0.0% | +0.0% |
| D_far | minutes until unsurvivable: all other rooms | 12.6 / 22 | +58.7% | -9.1% | +0.0% | +0.0% |
| w_office | search strip width: office, kitchen, classroom | 1.5 / 3 | +31.8% | -31.8% | +31.4% | -31.4% |
| a_adult | share who cannot leave unaided: adults | 0.003 / 0.06 | -1.3% | +7.2% | -0.2% | +1.2% |
| t_door | time to open a door | 4 / 15 | -1.1% | +1.9% | -1.1% | +1.9% |
| t_mark | time to mark a door as cleared | 2 / 7 | -0.3% | +1.1% | -0.3% | +1.1% |
| v | walking speed in clear air, without gear | 1 / 1.36 | +0.3% | -0.2% | +0.5% | -0.3% |
| g | gear factor: gear slows walking to this share | 0.66 / 0.82 | +0.2% | -0.1% | +0.3% | -0.2% |
| v_carry | speed when carrying someone out | 0.1 / 0.3 | +0.1% | -0.0% | +0.2% | -0.1% |

### Building 2 (5 firefighters)

| Symbol | Meaning | Low / high | H at low | H at high | T at low | T at high |
|---|---|---|---|---|---|---|
| v_s | search speed: how fast a searcher moves while searching | 0.014 / 0.105 | +170.6% | -50.7% | +174.9% | -46.1% |
| delay_mean | pre-evacuation delay, mean | 30 / 220 | -72.9% | +18.2% | +3.3% | +0.0% |
| D_far | minutes until unsurvivable: all other rooms | 12.6 / 22 | +56.7% | -8.8% | +0.0% | +0.0% |
| kappa_child | vulnerability: children | 1 / 3 | -47.7% | +47.5% | +0.0% | +0.0% |
| w_office | search strip width: office, kitchen, classroom | 1.5 / 3 | +15.1% | -15.2% | +10.5% | -9.2% |
| w_daycare | search strip width: infant and preschool rooms | 0.75 / 1.5 | +12.9% | -14.4% | +15.3% | -20.1% |
| v_stair | speed on stairs, along the slope, without gear | 0.067 / 0.25 | +10.2% | -6.0% | +13.7% | -3.6% |
| a_adult | share who cannot leave unaided: adults | 0.003 / 0.06 | -1.4% | +6.4% | -1.8% | +13.6% |
| k_smoke | smoke factor: smoke slows walking to this share | 0.4 / 0.84 | +3.5% | -6.1% | +4.8% | -4.2% |
| g | gear factor: gear slows walking to this share | 0.66 / 0.82 | +1.9% | -1.2% | +2.6% | -1.6% |
| a_preschool | share who cannot leave unaided: ages 3 to 6 | 0.003 / 0.1 | -0.0% | +1.2% | +0.0% | +1.9% |
| D_origin | minutes until unsurvivable: the hazard's room | 3.3 / 9.9 | +1.0% | -0.9% | +0.0% | +0.0% |
| t_door | time to open a door | 4 / 15 | -0.4% | +0.7% | -0.3% | +0.6% |
| D_near | minutes until unsurvivable: rooms near the hazard | 4.7 / 9.7 | +0.4% | -0.6% | +0.0% | +0.0% |
| v_carry | speed when carrying someone out | 0.1 / 0.3 | +0.6% | -0.2% | +6.3% | -2.1% |
| v | walking speed in clear air, without gear | 1 / 1.36 | +0.5% | -0.3% | +0.9% | -0.6% |
| t_mark | time to mark a door as cleared | 2 / 7 | -0.1% | +0.4% | -0.1% | +0.3% |
| q_infant | people one firefighter carries per trip: ages 0 to 2 | 1 / 5 | +0.0% | +0.0% | +8.0% | -4.8% |

### Building 3 (5 firefighters)

| Symbol | Meaning | Low / high | H at low | H at high | T at low | T at high |
|---|---|---|---|---|---|---|
| delay_mean | pre-evacuation delay, mean | 30 / 220 | -70.0% | +248.5% | +0.0% | +0.0% |
| v_s | search speed: how fast a searcher moves while searching | 0.014 / 0.105 | +183.3% | -52.3% | +203.3% | -58.0% |
| a_adult | share who cannot leave unaided: adults | 0.003 / 0.06 | -21.9% | +118.2% | -0.1% | +0.5% |
| D_far | minutes until unsurvivable: all other rooms | 12.6 / 22 | +34.6% | -5.4% | +0.0% | +0.0% |
| w_lab | search strip width: lab | 1.5 / 3 | +16.9% | -18.0% | +0.0% | +0.0% |
| D_origin | minutes until unsurvivable: the hazard's room | 3.3 / 9.9 | +11.5% | -11.1% | +0.0% | +0.0% |
| w_warehouse | search strip width: warehouse, storage | 2 / 4 | +8.4% | -4.2% | +42.7% | -21.3% |
| v_stair | speed on stairs, along the slope, without gear | 0.067 / 0.25 | +7.8% | -4.0% | +0.0% | +0.0% |
| D_near | minutes until unsurvivable: rooms near the hazard | 4.7 / 9.7 | +5.2% | -7.2% | +0.0% | +0.0% |
| w_office | search strip width: office, kitchen, classroom | 1.5 / 3 | +6.0% | -7.1% | +4.3% | -4.3% |
| g | gear factor: gear slows walking to this share | 0.66 / 0.82 | +1.4% | -0.8% | +0.2% | -0.1% |
| t_door | time to open a door | 4 / 15 | -0.5% | +0.9% | -0.2% | +0.4% |
| t_mark | time to mark a door as cleared | 2 / 7 | -0.1% | +0.5% | -0.1% | +0.2% |
| v | walking speed in clear air, without gear | 1 / 1.36 | +0.3% | -0.2% | +0.2% | -0.1% |
| v_carry | speed when carrying someone out | 0.1 / 0.3 | +0.1% | -0.0% | +0.1% | -0.0% |

What-if a_adult = 0.06 (new high value), Figure 1: T = 1123.0 s (baseline 1109.6), H = 3.318 (baseline 3.096)

## Section 11 blocked hallway (Figure 1, J2–J3)

- Original plan, nothing blocked: H = 3.096, T = 1,109.6 s, H change +0.0%, T change +0.0%
- Original plan kept, walking around the blockage: H = no workable plan, T = no workable plan s, H change +inf%, T change +inf%
- Revised plan (re-planned): H = 3.353, T = 1,473.1 s, H change +8.3%, T change +32.8%
- New routes [['R1', 'R4', 'R2', 'R5'], ['R3', 'R6']] from ['EW', 'EE']; verdict meaningful

| room | before_by | before_stop | before_done_s | after_by | after_stop | after_done_s | done_change_s | changed_hands |
|---|---|---|---|---|---|---|---|---|
| R1 | FF1 | 1 | 367.10 | FF1 | 1 | 367.10 | 0.00 | False |
| R2 | FF1 | 3 | 1097.00 | FF1 | 3 | 1097.00 | 0.00 | False |
| R3 | FF2 | 1 | 367.10 | FF2 | 1 | 367.10 | 0.00 | False |
| R4 | FF1 | 2 | 730.10 | FF1 | 2 | 730.10 | 0.00 | False |
| R5 | FF2 | 3 | 1097.00 | FF1 | 4 | 1460.50 | 363.50 | True |
| R6 | FF2 | 2 | 730.10 | FF2 | 2 | 730.10 | 0.00 | False |

Figure 1 scan:

| piece | kind | length_m | plan_uses_it | H | T_s | H_change_pct | T_change_pct | rooms_cut_off | verdict |
|---|---|---|---|---|---|---|---|---|---|
| J1–J2 | corridor | 3.50 | True | 3.35 | 1473.08 | 8.28 | 32.76 |  | meaningful |
| J2–J3 | corridor | 3.50 | True | 3.35 | 1473.08 | 8.28 | 32.76 |  | meaningful |
| EW–J1 | corridor | 5.50 | True | 3.11 | 1118.36 | 0.38 | 0.79 |  | minor |
| J3–EE | corridor | 5.50 | True | 3.11 | 1118.36 | 0.38 | 0.79 |  | minor |

