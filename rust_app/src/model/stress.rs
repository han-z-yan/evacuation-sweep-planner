use std::collections::HashMap;

use rand::rngs::StdRng;
use rand::{Rng, SeedableRng};

use crate::model::building::Building;
use crate::model::params::{param_rows, Params};
use crate::model::planner::{plan_scenario, Method, PlanMap};
use crate::model::scenario::{build_scenario, thorough_cost, Detection, Scenario};

#[allow(dead_code)]
#[derive(Clone, Debug)]
pub struct StressTrial {
    pub harm: f64,
    pub t_s: f64,
    pub people_present: i32,
    pub people_missed: i32,
}

pub fn stress_test(
    s: &Scenario,
    plan1: &PlanMap,
    plan2: &PlanMap,
    trials: usize,
    seed: u64,
) -> Vec<StressTrial> {
    let mut rng = StdRng::seed_from_u64(seed);
    let td = s.p.get("t_door");
    let tm = s.p.get("t_mark");
    let p_q = s.p.get("P_q");
    let mut out = Vec::with_capacity(trials);

    let roll =
        |rng: &mut StdRng, p: f64| -> bool { rng.gen_range(0.0f64..1.0) < p.clamp(0.0, 1.0) };

    for _ in 0..trials {
        let mut unaided: HashMap<String, i32> = HashMap::new();
        let mut present: HashMap<String, i32> = HashMap::new();
        let mut found1: HashMap<String, bool> = HashMap::new();
        let mut found2: HashMap<String, bool> = HashMap::new();

        for r in &s.rooms {
            let info = &s.info[r];
            let mut u = 0;
            for _ in 0..info.n_head {
                if roll(&mut rng, info.alpha) {
                    u += 1;
                }
            }
            let mut v = 0;
            for _ in 0..(info.n_head - u) {
                if roll(&mut rng, 1.0 - s.f_cdf) {
                    v += 1;
                }
            }
            unaided.insert(r.clone(), u);
            present.insert(r.clone(), u + v);
            found1.insert(r.clone(), present[r] > 0 && roll(&mut rng, p_q));
            let pt_r = *s.pt.get(r).unwrap_or(&0.0);
            found2.insert(
                r.clone(),
                present[r] > 0 && !found1[r] && roll(&mut rng, pt_r),
            );
        }

        let mut cq: HashMap<String, f64> = HashMap::new();
        let mut end: HashMap<String, (f64, String)> = HashMap::new();
        let mut reach: HashMap<String, f64> = HashMap::new();

        for u in &s.units {
            let mut t = 0.0;
            let mut node = s.start[u].clone();
            if let Some(seq) = plan1.get(u) {
                for r in seq {
                    t += s.t[u][&node][&s.door[r]] + td + s.quick[u][r] + tm;
                    cq.insert(r.clone(), t);
                    if found1[r] {
                        reach.insert(r.clone(), t);
                        t += unaided[r] as f64 * s.trip[u][r];
                    }
                    node = s.door[r].clone();
                }
            }
            end.insert(u.clone(), (t, node));
        }

        let mut fin: HashMap<String, f64> = HashMap::new();
        for u in &s.units {
            let (mut t, mut node) = end[u].clone();
            if let Some(seq) = plan2.get(u) {
                for r in seq {
                    t = (t + s.t[u][&node][&s.door[r]]).max(*cq.get(r).unwrap_or(&0.0));
                    t += td + thorough_cost(s, u, r) + tm;
                    if found2[r] {
                        reach.insert(r.clone(), t);
                        t += unaided[r] as f64 * s.trip[u][r];
                    }
                    node = s.door[r].clone();
                }
            }
            let out_t = s
                .exits
                .iter()
                .map(|e| s.t[u][&node][e])
                .fold(f64::INFINITY, f64::min);
            fin.insert(u.clone(), t + out_t);
        }

        let t_max = fin.values().copied().fold(f64::NEG_INFINITY, f64::max);
        let harm = reach
            .iter()
            .map(|(r, t)| {
                let info = &s.info[r];
                info.kappa * present[r] as f64 * t / 60.0 / info.d_min
            })
            .sum::<f64>();
        let missed: i32 = s
            .rooms
            .iter()
            .filter(|r| present[*r] > 0 && !reach.contains_key(*r))
            .map(|r| present[r])
            .sum();
        let total_present: i32 = present.values().sum();

        out.push(StressTrial {
            harm,
            t_s: t_max,
            people_present: total_present,
            people_missed: missed,
        });
    }
    out
}

#[allow(dead_code)]
#[derive(Clone, Debug)]
pub struct SensitivityRow {
    pub symbol: String,
    pub setting: String,
    pub value: f64,
    pub h: f64,
    pub t: f64,
    pub h_change_pct: f64,
    pub t_change_pct: f64,
}

pub fn sensitivity(
    data: &Building,
    p: &Params,
    detection: Detection,
    comm_failure: bool,
) -> Vec<SensitivityRow> {
    let base = plan_scenario(
        &build_scenario(data, p, detection, comm_failure),
        Method::Auto,
        true,
    );
    let (base_h, base_t) = (base.h, base.t);
    let mut out = Vec::new();
    for row in param_rows() {
        for (label, val) in [("low", row.low), ("high", row.high)] {
            let Some(v) = val else { continue };
            let mut p2 = p.clone();
            p2.set(&row.symbol, v);
            let res = plan_scenario(
                &build_scenario(data, &p2, detection, comm_failure),
                Method::Auto,
                true,
            );
            out.push(SensitivityRow {
                symbol: row.symbol.clone(),
                setting: label.into(),
                value: v,
                h: res.h,
                t: res.t,
                h_change_pct: 100.0 * (res.h / base_h - 1.0),
                t_change_pct: 100.0 * (res.t / base_t - 1.0),
            });
        }
    }
    out
}
