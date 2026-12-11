use std::collections::HashMap;

use itertools::Itertools;

use crate::model::scenario::{thorough_cost, Scenario};

pub type PlanMap = HashMap<String, Vec<String>>;

#[derive(Clone, Debug)]
pub struct RouteRow {
    pub unit: String,
    pub pass: i32,
    pub order: usize,
    pub room: String,
    pub arrive_s: f64,
    pub finish_s: f64,
}

pub struct Pass1Result {
    pub h: f64,
    pub cq: HashMap<String, f64>,
    pub who: HashMap<String, String>,
    pub end: HashMap<String, (f64, String)>,
    pub rows: Vec<RouteRow>,
}

pub fn pass1(s: &Scenario, plan1: &PlanMap, include_rescue: bool) -> Pass1Result {
    let td = s.p.get("t_door");
    let tm = s.p.get("t_mark");
    let mut cq = HashMap::new();
    let mut who = HashMap::new();
    let mut end = HashMap::new();
    let mut rows = Vec::new();

    for u in &s.units {
        let mut t = 0.0;
        let mut node = s.start[u].clone();
        if let Some(seq) = plan1.get(u) {
            for (i, r) in seq.iter().enumerate() {
                t += s.t[u][&node][&s.door[r]];
                let arrive = t;
                t += td + s.quick[u][r] + tm;
                cq.insert(r.clone(), t);
                who.insert(r.clone(), u.clone());
                rows.push(RouteRow {
                    unit: u.clone(),
                    pass: 1,
                    order: i + 1,
                    room: r.clone(),
                    arrive_s: arrive,
                    finish_s: t,
                });
                if include_rescue {
                    t += s.rescue[u][r];
                }
                node = s.door[r].clone();
            }
        }
        end.insert(u.clone(), (t, node));
    }
    let h = s
        .rooms
        .iter()
        .map(|r| s.omega[r] * cq.get(r).copied().unwrap_or(0.0))
        .sum::<f64>()
        / 60.0;
    Pass1Result {
        h,
        cq,
        who,
        end,
        rows,
    }
}

pub fn pass2(
    s: &Scenario,
    plan2: &PlanMap,
    cq: &HashMap<String, f64>,
    end: &HashMap<String, (f64, String)>,
) -> (
    f64,
    HashMap<String, f64>,
    HashMap<String, f64>,
    Vec<RouteRow>,
) {
    let td = s.p.get("t_door");
    let tm = s.p.get("t_mark");
    let mut ct = HashMap::new();
    let mut fin = HashMap::new();
    let mut rows = Vec::new();

    for u in &s.units {
        let (mut t, mut node) = end[u].clone();
        if let Some(seq) = plan2.get(u) {
            for (i, r) in seq.iter().enumerate() {
                t = (t + s.t[u][&node][&s.door[r]]).max(cq.get(r).copied().unwrap_or(0.0));
                let arrive = t;
                t += td + thorough_cost(s, u, r) + tm;
                ct.insert(r.clone(), t);
                rows.push(RouteRow {
                    unit: u.clone(),
                    pass: 2,
                    order: i + 1,
                    room: r.clone(),
                    arrive_s: arrive,
                    finish_s: t,
                });
                node = s.door[r].clone();
            }
        }
        let out = s
            .exits
            .iter()
            .map(|e| s.t[u][&node][e])
            .fold(f64::INFINITY, f64::min);
        fin.insert(u.clone(), t + out);
    }
    let tmax = fin.values().copied().fold(f64::NEG_INFINITY, f64::max);
    (tmax, ct, fin, rows)
}

pub fn eligible(s: &Scenario, who: &HashMap<String, String>, u: &str, r: &str) -> bool {
    s.units.len() == 1 || who.get(r).map(|w| w.as_str() != u).unwrap_or(true)
}

pub fn count_plans(n: usize, m: usize) -> u128 {
    fn fact(x: usize) -> u128 {
        (1..=x as u128).product::<u128>().max(1)
    }
    fn binom(a: usize, b: usize) -> u128 {
        if b > a {
            return 0;
        }
        let mut r = 1u128;
        for i in 0..b {
            r = r * (a as u128 - i as u128) / (i as u128 + 1);
        }
        r
    }
    fact(n) * binom(n + m - 1, m - 1)
}

fn ordered_partitions(items: &[String], m: usize) -> Vec<Vec<Vec<String>>> {
    let n = items.len();
    let mut out = Vec::new();
    for perm in items.iter().permutations(n) {
        let perm: Vec<String> = perm.into_iter().cloned().collect();
        for cuts in (0..=n).combinations_with_replacement(m - 1) {
            let mut parts = Vec::new();
            let mut prev = 0;
            for &c in &cuts {
                parts.push(perm[prev..c].to_vec());
                prev = c;
            }
            parts.push(perm[prev..].to_vec());
            out.push(parts);
        }
    }
    out
}

fn pass2_plans(s: &Scenario, who: &HashMap<String, String>) -> Vec<PlanMap> {
    let rooms = &s.rooms2;
    if rooms.is_empty() {
        return vec![s.units.iter().map(|u| (u.clone(), Vec::new())).collect()];
    }
    let choices: Vec<Vec<usize>> = rooms
        .iter()
        .map(|r| {
            (0..s.units.len())
                .filter(|&i| eligible(s, who, &s.units[i], r))
                .collect()
        })
        .collect();
    let total: usize = choices.iter().map(|c| c.len().max(1)).product();
    let mut out = Vec::new();

    for code in 0..total {
        let mut assign = Vec::with_capacity(rooms.len());
        let mut rem = code;
        for c in &choices {
            assign.push(c[rem % c.len()]);
            rem /= c.len();
        }
        let mut groups: Vec<Vec<String>> = vec![Vec::new(); s.units.len()];
        for (i, &u) in assign.iter().enumerate() {
            groups[u].push(rooms[i].clone());
        }
        let perms: Vec<Vec<Vec<String>>> = groups
            .iter()
            .map(|g| {
                if g.is_empty() {
                    vec![Vec::new()]
                } else {
                    g.iter()
                        .permutations(g.len())
                        .map(|p| p.into_iter().cloned().collect())
                        .collect()
                }
            })
            .collect();
        let combos: usize = perms.iter().map(|p| p.len()).product();
        for cc in 0..combos {
            let mut r = cc;
            let mut plan = HashMap::new();
            for (ui, pp) in perms.iter().enumerate() {
                let idx = r % pp.len();
                r /= pp.len();
                plan.insert(s.units[ui].clone(), pp[idx].clone());
            }
            out.push(plan);
        }
    }
    out
}

pub fn exhaustive(s: &Scenario, include_rescue: bool, max_ties: usize) -> (PlanMap, PlanMap) {
    let mut best = f64::INFINITY;
    let mut ties: Vec<PlanMap> = Vec::new();
    for parts in ordered_partitions(&s.rooms, s.units.len()) {
        let p1: PlanMap = s.units.iter().cloned().zip(parts.into_iter()).collect();
        let r = pass1(s, &p1, include_rescue);
        if r.h < best - 1e-9 {
            best = r.h;
            ties = vec![p1];
        } else if (r.h - best).abs() <= 1e-9 && ties.len() < max_ties {
            ties.push(p1);
        }
    }
    let mut choice: Option<((i64, i64), PlanMap, PlanMap)> = None;
    for p1 in &ties {
        let pr = pass1(s, p1, include_rescue);
        for p2 in pass2_plans(s, &pr.who) {
            let (tmax, ct, _, _) = pass2(s, &p2, &pr.cq, &pr.end);
            let key = (
                (tmax * 1e6).round() as i64,
                (ct.values().sum::<f64>() * 1e6).round() as i64,
            );
            if choice.as_ref().map(|(k, _, _)| key < *k).unwrap_or(true) {
                choice = Some((key, p1.clone(), p2));
            }
        }
    }
    match choice {
        Some((_, p1, p2)) => (p1, p2),
        None => (ties.pop().unwrap_or_default(), HashMap::new()),
    }
}

pub fn greedy_pass1(s: &Scenario, include_rescue: bool) -> PlanMap {
    let td = s.p.get("t_door");
    let tm = s.p.get("t_mark");
    let mut free: HashMap<String, f64> = s.units.iter().map(|u| (u.clone(), 0.0)).collect();
    let mut pos: HashMap<String, String> = s.start.clone();
    let mut plan: PlanMap = s.units.iter().map(|u| (u.clone(), Vec::new())).collect();
    let mut left = s.rooms.clone();

    while !left.is_empty() {
        let u = s
            .units
            .iter()
            .min_by(|a, b| free[*a].partial_cmp(&free[*b]).unwrap())
            .cloned()
            .unwrap();
        let mut best_room = String::new();
        let mut best_score = f64::NEG_INFINITY;
        let mut best_effort = f64::INFINITY;
        for r in &left {
            let effort = s.t[&u][&pos[&u]][&s.door[r]] + td + s.quick[&u][r] + tm;
            let score = s.omega[r] / effort;
            if score > best_score + 1e-12
                || ((score - best_score).abs() < 1e-12 && effort < best_effort)
            {
                best_score = score;
                best_effort = effort;
                best_room = r.clone();
            }
        }
        let rescue = if include_rescue {
            s.rescue[&u][&best_room]
        } else {
            0.0
        };
        *free.get_mut(&u).unwrap() += best_effort + rescue;
        pos.insert(u.clone(), s.door[&best_room].clone());
        plan.get_mut(&u).unwrap().push(best_room.clone());
        left.retain(|x| x != &best_room);
    }
    plan
}

fn neighbors(plan: &PlanMap, units: &[String]) -> Vec<PlanMap> {
    let mut out = Vec::new();
    let mut locs: Vec<(usize, usize)> = Vec::new();
    for (ui, u) in units.iter().enumerate() {
        for i in 0..plan[u].len() {
            locs.push((ui, i));
        }
    }
    for a in 0..locs.len() {
        for b in (a + 1)..locs.len() {
            let (u1, i1) = locs[a];
            let (u2, i2) = locs[b];
            let mut new = plan.clone();
            let r1 = new[&units[u1]][i1].clone();
            let r2 = new[&units[u2]][i2].clone();
            new.get_mut(&units[u1]).unwrap()[i1] = r2;
            new.get_mut(&units[u2]).unwrap()[i2] = r1;
            out.push(new);
        }
    }
    for &(u1, i1) in &locs {
        for u2 in 0..units.len() {
            for j in 0..=plan[&units[u2]].len() {
                if u2 == u1 && (j == i1 || j == i1 + 1) {
                    continue;
                }
                let mut new = plan.clone();
                let r = new.get_mut(&units[u1]).unwrap().remove(i1);
                let jj = if u2 == u1 && j > i1 { j - 1 } else { j };
                let len = new[&units[u2]].len();
                new.get_mut(&units[u2]).unwrap().insert(jj.min(len), r);
                out.push(new);
            }
        }
    }
    out
}

pub fn improve_pass1(s: &Scenario, mut plan: PlanMap, include_rescue: bool) -> PlanMap {
    let mut best = pass1(s, &plan, include_rescue).h;
    loop {
        let mut chosen: Option<(PlanMap, f64)> = None;
        for cand in neighbors(&plan, &s.units) {
            let h = pass1(s, &cand, include_rescue).h;
            if h < best - 1e-9 && chosen.as_ref().map(|(_, bh)| h < *bh).unwrap_or(true) {
                chosen = Some((cand, h));
            }
        }
        match chosen {
            Some((p, h)) => {
                plan = p;
                best = h;
            }
            None => return plan,
        }
    }
}

pub fn greedy_pass2(
    s: &Scenario,
    cq: &HashMap<String, f64>,
    who: &HashMap<String, String>,
    end: &HashMap<String, (f64, String)>,
) -> PlanMap {
    let td = s.p.get("t_door");
    let tm = s.p.get("t_mark");
    let mut free: HashMap<String, f64> = end.iter().map(|(u, (t, _))| (u.clone(), *t)).collect();
    let mut pos: HashMap<String, String> = end
        .iter()
        .map(|(u, (_, n))| (u.clone(), n.clone()))
        .collect();
    let mut plan: PlanMap = s.units.iter().map(|u| (u.clone(), Vec::new())).collect();
    let mut left = s.rooms2.clone();

    while !left.is_empty() {
        let mut best: Option<(f64, String, String)> = None;
        for u in &s.units {
            for r in &left {
                if !eligible(s, who, u, r) {
                    continue;
                }
                let start = (free[u] + s.t[u][&pos[u]][&s.door[r]]).max(*cq.get(r).unwrap_or(&0.0));
                let fin = start + td + thorough_cost(s, u, r) + tm;
                if best.as_ref().map(|(bf, _, _)| fin < *bf).unwrap_or(true) {
                    best = Some((fin, u.clone(), r.clone()));
                }
            }
        }
        let (fin, u, r) = best.unwrap();
        free.insert(u.clone(), fin);
        pos.insert(u.clone(), s.door[&r].clone());
        plan.get_mut(&u).unwrap().push(r.clone());
        left.retain(|x| x != &r);
    }
    plan
}

pub fn improve_pass2(
    s: &Scenario,
    mut plan: PlanMap,
    cq: &HashMap<String, f64>,
    who: &HashMap<String, String>,
    end: &HashMap<String, (f64, String)>,
) -> PlanMap {
    let key = |p: &PlanMap| -> (i64, i64) {
        let (t, ct, _, _) = pass2(s, p, cq, end);
        (
            (t * 1e6).round() as i64,
            (ct.values().sum::<f64>() * 1e6).round() as i64,
        )
    };
    let mut best = key(&plan);
    loop {
        let mut chosen: Option<(PlanMap, (i64, i64))> = None;
        for cand in neighbors(&plan, &s.units) {
            if !s
                .units
                .iter()
                .all(|u| cand[u].iter().all(|r| eligible(s, who, u, r)))
            {
                continue;
            }
            let k = key(&cand);
            if k < best && chosen.as_ref().map(|(_, bk)| k < *bk).unwrap_or(true) {
                chosen = Some((cand, k));
            }
        }
        match chosen {
            Some((p, k)) => {
                plan = p;
                best = k;
            }
            None => return plan,
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Method {
    Auto,
    Exhaustive,
    Heuristic,
}

#[allow(dead_code)]
pub struct PlanResult {
    pub plan1: PlanMap,
    pub plan2: PlanMap,
    pub h: f64,
    pub t: f64,
    pub cq: HashMap<String, f64>,
    pub ct: HashMap<String, f64>,
    pub finish: HashMap<String, f64>,
    pub routes: Vec<RouteRow>,
    pub method: String,
}

pub fn score_plan(
    s: &Scenario,
    plan1: &PlanMap,
    plan2: &PlanMap,
    include_rescue: bool,
) -> PlanResult {
    let p1 = pass1(s, plan1, include_rescue);
    let (tmax, ct, fin, rows2) = pass2(s, plan2, &p1.cq, &p1.end);
    let mut routes = p1.rows.clone();
    routes.extend(rows2);
    routes.sort_by(|a, b| (a.unit.clone(), a.pass).cmp(&(b.unit.clone(), b.pass)));
    PlanResult {
        plan1: plan1.clone(),
        plan2: plan2.clone(),
        h: p1.h,
        t: tmax,
        cq: p1.cq,
        ct,
        finish: fin,
        routes,
        method: String::new(),
    }
}

pub fn plan_scenario(s: &Scenario, method: Method, include_rescue: bool) -> PlanResult {
    let m = match method {
        Method::Auto => {
            if count_plans(s.rooms.len(), s.units.len()) <= 6000 {
                Method::Exhaustive
            } else {
                Method::Heuristic
            }
        }
        other => other,
    };
    let (p1, p2) = match m {
        Method::Exhaustive => exhaustive(s, include_rescue, 20),
        _ => {
            let p1 = improve_pass1(s, greedy_pass1(s, include_rescue), include_rescue);
            let pr = pass1(s, &p1, include_rescue);
            let p2 = improve_pass2(
                s,
                greedy_pass2(s, &pr.cq, &pr.who, &pr.end),
                &pr.cq,
                &pr.who,
                &pr.end,
            );
            (p1, p2)
        }
    };
    let mut r = score_plan(s, &p1, &p2, include_rescue);
    r.method = match m {
        Method::Exhaustive => "exhaustive".to_string(),
        _ => "heuristic".to_string(),
    };
    r
}

pub fn lower_bounds(s: &Scenario, include_rescue: bool) -> (f64, f64) {
    let td = s.p.get("t_door");
    let tm = s.p.get("t_mark");
    let first: HashMap<String, f64> = s
        .rooms
        .iter()
        .map(|r| {
            let f = s
                .units
                .iter()
                .map(|u| s.t[u][&s.start[u]][&s.door[r]] + td + s.quick[u][r] + tm)
                .fold(f64::INFINITY, f64::min);
            (r.clone(), f)
        })
        .collect();
    let second: HashMap<String, f64> = s
        .rooms
        .iter()
        .map(|r| {
            let f = if s.rooms2.contains(r) {
                s.units
                    .iter()
                    .map(|u| td + thorough_cost(s, u, r) + tm)
                    .fold(f64::INFINITY, f64::min)
            } else {
                0.0
            };
            (r.clone(), f)
        })
        .collect();
    let out: HashMap<String, f64> = s
        .rooms
        .iter()
        .map(|r| {
            let f = s
                .units
                .iter()
                .flat_map(|u| s.exits.iter().map(move |e| s.t[u][&s.door[r]][e]))
                .fold(f64::INFINITY, f64::min);
            (r.clone(), f)
        })
        .collect();

    let lb_h = s.rooms.iter().map(|r| s.omega[r] * first[r]).sum::<f64>() / 60.0;
    let mut work: f64 = s
        .rooms
        .iter()
        .map(|r| {
            let q = s
                .units
                .iter()
                .map(|u| td + s.quick[u][r] + tm)
                .fold(f64::INFINITY, f64::min);
            q + second[r]
        })
        .sum();
    if include_rescue {
        work += s
            .rooms
            .iter()
            .map(|r| {
                s.units
                    .iter()
                    .map(|u| s.rescue[u][r])
                    .fold(f64::INFINITY, f64::min)
            })
            .sum::<f64>();
    }
    let chain = s
        .rooms
        .iter()
        .map(|r| first[r] + second[r] + out[r])
        .fold(f64::NEG_INFINITY, f64::max);
    let lb_t = (work / s.units.len() as f64).max(chain);
    (lb_h, lb_t)
}
