use std::collections::HashMap;

use crate::model::building::{Building, EdgeKind, NodeKind};
use crate::model::params::{use_spec, Params};

// Abramowitz & Stegun 7.1.26, max error ~1.5e-7. Avoids the libm dependency.
fn erf(x: f64) -> f64 {
    let sign = if x >= 0.0 { 1.0 } else { -1.0 };
    let x = x.abs();
    let t = 1.0 / (1.0 + 0.3275911 * x);
    let y = 1.0
        - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t
            + 0.254829592)
            * t
            * (-x * x).exp();
    sign * y
}

fn phi(z: f64) -> f64 {
    0.5 * (1.0 + erf(z / std::f64::consts::SQRT_2))
}

fn floyd_warshall(n: usize, edges: &[(usize, usize, f64)]) -> Vec<Vec<f64>> {
    let mut d = vec![vec![f64::INFINITY; n]; n];
    for i in 0..n {
        d[i][i] = 0.0;
    }
    for &(u, v, w) in edges {
        if w < d[u][v] {
            d[u][v] = w;
        }
        if w < d[v][u] {
            d[v][u] = w;
        }
    }
    for k in 0..n {
        for i in 0..n {
            for j in 0..n {
                let via = d[i][k] + d[k][j];
                if via < d[i][j] {
                    d[i][j] = via;
                }
            }
        }
    }
    d
}

#[allow(dead_code)]
#[derive(Clone, Debug)]
pub struct RoomSheetRow {
    pub room: String,
    pub use_kind: String,
    pub headcount: i32,
    pub p_stay: f64,
    pub expected_people: f64,
    pub pi: f64,
    pub pi1: f64,
    pub s_quick: f64,
    pub s_thorough: f64,
    pub urgency: f64,
    pub rescue_time: f64,
}

#[allow(dead_code)]
pub struct Scenario {
    pub p: Params,
    pub detection: Detection,
    pub comm_failure: bool,
    pub units: Vec<String>,
    pub rooms: Vec<String>,
    pub rooms2: Vec<String>,
    pub exits: Vec<String>,
    pub node_ids: Vec<String>,
    pub node_pos: HashMap<String, (f64, f64)>,
    pub node_kind: HashMap<String, NodeKind>,
    pub door: HashMap<String, String>,
    pub start: HashMap<String, String>,
    pub size: HashMap<String, i32>,
    pub gear: HashMap<String, bool>,
    pub cam: HashMap<String, bool>,
    pub dist: HashMap<String, HashMap<String, f64>>,
    pub t: HashMap<String, HashMap<String, HashMap<String, f64>>>,
    pub quick: HashMap<String, HashMap<String, f64>>,
    pub thorough: HashMap<String, HashMap<String, f64>>,
    pub rescue: HashMap<String, HashMap<String, f64>>,
    pub trip: HashMap<String, HashMap<String, f64>>,
    pub omega: HashMap<String, f64>,
    pub info: HashMap<String, RoomInfo>,
    pub f_cdf: f64,
    pub pt: HashMap<String, f64>,
    pub room_sheet: Vec<RoomSheetRow>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Detection {
    Random,
    Perfect,
}

#[derive(Clone, Debug)]
pub struct RoomInfo {
    pub n_head: i32,
    pub alpha: f64,
    pub kappa: f64,
    pub d_min: f64,
    pub need2: bool,
}

pub fn build_scenario(
    data: &Building,
    p: &Params,
    detection: Detection,
    comm_failure: bool,
) -> Scenario {
    let units: Vec<String> = data.responders.iter().map(|r| r.unit_id.clone()).collect();
    let start: HashMap<String, String> = data
        .responders
        .iter()
        .map(|r| (r.unit_id.clone(), r.start_node.clone()))
        .collect();
    let size: HashMap<String, i32> = data
        .responders
        .iter()
        .map(|r| (r.unit_id.clone(), r.size))
        .collect();
    let gear: HashMap<String, bool> = data
        .responders
        .iter()
        .map(|r| (r.unit_id.clone(), r.gear))
        .collect();
    let cam: HashMap<String, bool> = data
        .responders
        .iter()
        .map(|r| (r.unit_id.clone(), r.thermal_camera))
        .collect();

    let node_ids: Vec<String> = data.nodes.iter().map(|n| n.id.clone()).collect();
    let idx: HashMap<String, usize> = node_ids
        .iter()
        .enumerate()
        .map(|(i, n)| (n.clone(), i))
        .collect();
    let exits: Vec<String> = data
        .nodes
        .iter()
        .filter(|n| matches!(n.kind, NodeKind::Exit))
        .map(|n| n.id.clone())
        .collect();
    let node_pos: HashMap<String, (f64, f64)> = data
        .nodes
        .iter()
        .map(|n| (n.id.clone(), (n.x, n.y)))
        .collect();
    let node_kind: HashMap<String, NodeKind> = data
        .nodes
        .iter()
        .map(|n| (n.id.clone(), n.kind.clone()))
        .collect();

    let mut length_edges = Vec::new();
    for e in &data.edges {
        if e.blocked {
            continue;
        }
        length_edges.push((idx[&e.from], idx[&e.to], e.length_m));
    }
    let length_mat = floyd_warshall(node_ids.len(), &length_edges);

    let mut by_gear: HashMap<bool, Vec<Vec<f64>>> = HashMap::new();
    for &g in &[false, true] {
        let mut tedges = Vec::new();
        for e in &data.edges {
            if e.blocked {
                continue;
            }
            let mut v = if matches!(e.kind, EdgeKind::Stair) {
                p.get("v_stair")
            } else {
                p.get("v")
            };
            if g {
                v *= p.get("g");
            }
            if e.visibility_m < p.get("vis_smoke") {
                v *= p.get("k_smoke");
            }
            tedges.push((idx[&e.from], idx[&e.to], e.length_m / v));
        }
        by_gear.insert(g, floyd_warshall(node_ids.len(), &tedges));
    }

    let mut dist: HashMap<String, HashMap<String, f64>> = HashMap::new();
    for (i, ni) in node_ids.iter().enumerate() {
        let mut row = HashMap::new();
        for (j, nj) in node_ids.iter().enumerate() {
            row.insert(nj.clone(), length_mat[i][j]);
        }
        dist.insert(ni.clone(), row);
    }
    let mut t: HashMap<String, HashMap<String, HashMap<String, f64>>> = HashMap::new();
    for u in &units {
        let m = &by_gear[&gear[u]];
        let mut per_from = HashMap::new();
        for (i, ni) in node_ids.iter().enumerate() {
            let mut row = HashMap::new();
            for (j, nj) in node_ids.iter().enumerate() {
                row.insert(nj.clone(), m[i][j]);
            }
            per_from.insert(ni.clone(), row);
        }
        t.insert(u.clone(), per_from);
    }

    let t0 = data.situation.seconds_since_alarm;
    let mult = data.situation.delay_multiplier;
    let f_cdf = phi((t0 - mult * p.get("delay_mean")) / p.get("delay_sd"));

    let mut quick: HashMap<String, HashMap<String, f64>> =
        units.iter().map(|u| (u.clone(), HashMap::new())).collect();
    let mut thorough = quick.clone();
    let mut rescue = quick.clone();
    let mut trip: HashMap<String, HashMap<String, f64>> =
        units.iter().map(|u| (u.clone(), HashMap::new())).collect();
    let mut omega = HashMap::new();
    let mut info = HashMap::new();
    let mut pt = HashMap::new();
    let mut door = HashMap::new();
    let mut room_sheet = Vec::new();
    let mut rooms = Vec::new();
    let first_unit = units.first().cloned().unwrap_or_default();

    for r in &data.rooms {
        rooms.push(r.id.clone());
        door.insert(r.id.clone(), r.door_node.clone());
        let spec = use_spec(&r.use_kind);
        let n_head = r.headcount;
        let alpha = p.get(spec.a_key);
        let kappa = p.get(spec.k_key);

        let p_stay = alpha + (1.0 - alpha) * (1.0 - f_cdf);
        let mut n_exp = n_head as f64 * p_stay;
        let mut pi_val = 1.0 - (1.0 - p_stay).powi(n_head.max(0));

        if (r.sensor == "empty" || r.sensor == "occupied") && pi_val > 0.0 && pi_val < 1.0 {
            let m = p.get("sensor_miss");
            let f = p.get("sensor_false");
            let new_pi = if r.sensor == "empty" {
                pi_val * m / (pi_val * m + (1.0 - pi_val) * (1.0 - f))
            } else {
                pi_val * (1.0 - m) / (pi_val * (1.0 - m) + (1.0 - pi_val) * f)
            };
            n_exp *= new_pi / pi_val;
            pi_val = new_pi;
        }

        let p_q = p.get("P_q");
        let eps = p.get("eps");
        let pi_s = pi_val.min(p.get("pi_cap"));
        let pi1 = pi_s * (1.0 - p_q) / (1.0 - pi_s * p_q);
        let need2 = pi1 > eps;

        let (c_quick, c_thor, pt_val) = match detection {
            Detection::Random => {
                let cq = (1.0 / (1.0 - p_q)).ln();
                if need2 {
                    let ct = (pi1 * (1.0 - eps) / (eps * (1.0 - pi1))).ln();
                    let pv = 1.0 - eps * (1.0 - pi1) / (pi1 * (1.0 - eps));
                    (cq, ct, pv)
                } else {
                    (cq, 0.0, 0.0)
                }
            }
            Detection::Perfect => {
                let p_tot = if pi_s > eps {
                    (pi_s - eps) / (pi_s * (1.0 - eps))
                } else {
                    0.0
                };
                let cq = p_q;
                let ct = (p_tot - p_q).max(0.0);
                let pv = if (1.0 - p_q).abs() > 1e-12 {
                    ct / (1.0 - p_q)
                } else {
                    0.0
                };
                (cq, ct, pv)
            }
        };
        pt.insert(r.id.clone(), pt_val);

        for u in &units {
            let w = if cam[u] {
                p.get(spec.w_key)
            } else {
                let smoke_cap = (2.0 * r.visibility_m).max(p.get("w_min"));
                p.get(spec.w_key).min(smoke_cap)
            };
            let k = r.area_m2 / (w * size[u] as f64 * p.get("v_s"));
            quick.get_mut(u).unwrap().insert(r.id.clone(), k * c_quick);
            thorough
                .get_mut(u)
                .unwrap()
                .insert(r.id.clone(), k * c_thor);

            let ex = exits
                .iter()
                .min_by(|a, b| {
                    dist[&r.door_node][*a]
                        .partial_cmp(&dist[&r.door_node][*b])
                        .unwrap()
                })
                .cloned()
                .unwrap_or_default();
            let tr = dist[&r.door_node][&ex] / p.get("v_carry") + t[u][&ex][&r.door_node];
            trip.get_mut(u).unwrap().insert(r.id.clone(), tr);
            rescue
                .get_mut(u)
                .unwrap()
                .insert(r.id.clone(), alpha * n_head as f64 * tr);
        }

        omega.insert(r.id.clone(), kappa * n_exp / r.minutes_unsurvivable);
        info.insert(
            r.id.clone(),
            RoomInfo {
                n_head,
                alpha,
                kappa,
                d_min: r.minutes_unsurvivable,
                need2,
            },
        );

        room_sheet.push(RoomSheetRow {
            room: r.id.clone(),
            use_kind: r.use_kind.clone(),
            headcount: n_head,
            p_stay,
            expected_people: n_exp,
            pi: pi_val,
            pi1,
            s_quick: *quick[&first_unit].get(&r.id).unwrap_or(&0.0),
            s_thorough: *thorough[&first_unit].get(&r.id).unwrap_or(&0.0),
            urgency: kappa * n_exp / r.minutes_unsurvivable,
            rescue_time: *rescue[&first_unit].get(&r.id).unwrap_or(&0.0),
        });
    }

    let rooms2: Vec<String> = rooms
        .iter()
        .filter(|r| comm_failure || info[*r].need2)
        .cloned()
        .collect();

    Scenario {
        p: p.clone(),
        detection,
        comm_failure,
        units,
        rooms,
        rooms2,
        exits,
        node_ids,
        node_pos,
        node_kind,
        door,
        start,
        size,
        gear,
        cam,
        dist,
        t,
        quick,
        thorough,
        rescue,
        trip,
        omega,
        info,
        f_cdf,
        pt,
        room_sheet,
    }
}

pub fn thorough_cost(s: &Scenario, u: &str, r: &str) -> f64 {
    s.thorough[u][r] + if s.comm_failure { s.quick[u][r] } else { 0.0 }
}
