use std::collections::HashMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum ParamGroup {
    Motion,
    Sensing,
    Detection,
    Action,
    Population,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct ParamRow {
    pub symbol: String,
    pub baseline: f64,
    pub low: Option<f64>,
    pub high: Option<f64>,
    pub unit: String,
    pub meaning: String,
    pub group: ParamGroup,
}

pub fn param_rows() -> Vec<ParamRow> {
    use ParamGroup::*;
    let r = |s: &str, b: f64, l: Option<f64>, h: Option<f64>, u: &str, m: &str, g: ParamGroup| {
        ParamRow {
            symbol: s.into(),
            baseline: b,
            low: l,
            high: h,
            unit: u.into(),
            meaning: m.into(),
            group: g,
        }
    };
    vec![
        r("v", 1.2, Some(1.0), Some(1.4), "m/s", "walking speed", Motion),
        r("v_stair", 0.5, Some(0.4), Some(0.7), "m/s", "stair speed", Motion),
        r("g", 0.75, Some(0.66), Some(0.82), "-", "gear factor on speed", Motion),
        r("k_smoke", 0.5, Some(0.3), Some(0.7), "-", "speed factor in smoke", Motion),
        r("vis_smoke", 10.0, None, None, "m", "visibility below which an edge counts as smoky", Sensing),
        r("w_office", 2.0, Some(1.5), Some(3.0), "m", "sweep width, office", Sensing),
        r("w_daycare", 1.0, Some(0.75), Some(1.5), "m", "sweep width, daycare", Sensing),
        r("w_warehouse", 3.0, Some(2.0), Some(4.0), "m", "sweep width, warehouse", Sensing),
        r("w_lab", 2.0, Some(1.5), Some(3.0), "m", "sweep width, lab", Sensing),
        r("w_min", 1.0, None, None, "m", "smallest sweep width in dense smoke", Sensing),
        r("v_s", 0.5, Some(0.3), Some(0.8), "m/s", "search speed", Sensing),
        r("P_q", 0.8, Some(0.6), Some(0.9), "-", "quick-look detection target", Detection),
        r("eps", 0.01, Some(0.001), Some(0.05), "-", "all-clear threshold", Detection),
        r("t_door", 5.0, Some(3.0), Some(10.0), "s", "door time", Action),
        r("t_mark", 5.0, Some(2.0), Some(10.0), "s", "marking time", Action),
        r("v_carry", 0.2, Some(0.1), Some(0.3), "m/s", "removal speed", Action),
        r("delay_mean", 165.0, Some(89.0), Some(220.0), "s", "pre-evacuation delay, mean", Population),
        r("delay_sd", 71.0, None, None, "s", "pre-evacuation delay, spread", Population),
        r("a_adult", 0.02, Some(0.0), Some(0.05), "-", "share who cannot leave unaided, adults", Population),
        r("a_infant", 1.0, None, None, "-", "share who cannot leave unaided, ages 0 to 2", Population),
        r("a_preschool", 0.2, Some(0.1), Some(0.4), "-", "share who cannot leave unaided, ages 3 to 6", Population),
        r("kappa_adult", 1.0, None, None, "-", "vulnerability, adults", Population),
        r("kappa_child", 2.0, Some(1.0), Some(3.0), "-", "vulnerability, children", Population),
        r("pi_cap", 0.99, None, None, "-", "largest occupancy chance used to size search times", Detection),
        r("sensor_miss", 0.05, Some(0.01), Some(0.2), "-", "chance a sensor reads empty when occupied", Detection),
        r("sensor_false", 0.05, Some(0.01), Some(0.2), "-", "chance a sensor reads occupied when empty", Detection),
    ]
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Params(pub HashMap<String, f64>);

impl Params {
    pub fn baseline() -> Self {
        let mut m = HashMap::new();
        for row in param_rows() {
            m.insert(row.symbol, row.baseline);
        }
        Params(m)
    }

    pub fn get(&self, key: &str) -> f64 {
        *self
            .0
            .get(key)
            .unwrap_or_else(|| panic!("missing parameter: {key}"))
    }

    pub fn set(&mut self, key: &str, v: f64) {
        self.0.insert(key.to_string(), v);
    }
}

pub struct UseSpec {
    pub w_key: &'static str,
    pub a_key: &'static str,
    pub k_key: &'static str,
}

pub fn use_spec(use_name: &str) -> UseSpec {
    match use_name {
        "office" | "kitchen" => UseSpec { w_key: "w_office", a_key: "a_adult", k_key: "kappa_adult" },
        "lab" => UseSpec { w_key: "w_lab", a_key: "a_adult", k_key: "kappa_adult" },
        "warehouse" | "storage" => UseSpec { w_key: "w_warehouse", a_key: "a_adult", k_key: "kappa_adult" },
        "classroom" => UseSpec { w_key: "w_office", a_key: "a_adult", k_key: "kappa_child" },
        "infant" => UseSpec { w_key: "w_daycare", a_key: "a_infant", k_key: "kappa_child" },
        "preschool" => UseSpec { w_key: "w_daycare", a_key: "a_preschool", k_key: "kappa_child" },
        _ => UseSpec { w_key: "w_office", a_key: "a_adult", k_key: "kappa_adult" },
    }
}
