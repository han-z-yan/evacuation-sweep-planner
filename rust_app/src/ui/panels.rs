use eframe::egui;

use crate::model::building::{Building, NodeKind, Responder, ROOM_USES, SENSOR_STATES};
use crate::model::params::{param_rows, ParamGroup, Params};
use crate::model::planner::PlanResult;
use crate::model::scenario::Scenario;
use crate::model::stress::{SensitivityRow, StressTrial};

pub fn layout_tab(ui: &mut egui::Ui, b: &mut Building, dirty: &mut bool) {
    ui.heading("Rooms");
    ui.label(
        egui::RichText::new("Tip: Double-click a node in the canvas to start drawing an edge.")
            .weak()
            .italics(),
    );

    egui::Grid::new("rooms")
        .num_columns(9)
        .spacing([12.0, 8.0])
        .striped(true)
        .show(ui, |ui| {
            for h in [
                "id", "name", "area", "use", "h", "door", "vis", "mins", "sensor",
            ] {
                ui.label(egui::RichText::new(h).strong());
            }
            ui.end_row();
            for (i, r) in b.rooms.iter_mut().enumerate() {
                ui.label(&r.id);
                if ui.text_edit_singleline(&mut r.name).changed() {
                    *dirty = true;
                }
                if ui
                    .add(
                        egui::DragValue::new(&mut r.area_m2)
                            .speed(0.5)
                            .range(1.0..=2000.0),
                    )
                    .changed()
                {
                    *dirty = true;
                }

                let mut cur = r.use_kind.clone();
                egui::ComboBox::from_id_salt(("use", i))
                    .selected_text(&cur)
                    .show_ui(ui, |ui| {
                        for u in ROOM_USES {
                            if ui.selectable_value(&mut cur, u.to_string(), *u).changed() {
                                r.use_kind = u.to_string();
                                *dirty = true;
                            }
                        }
                    });

                if ui
                    .add(egui::DragValue::new(&mut r.headcount).range(0..=1000))
                    .changed()
                {
                    *dirty = true;
                }

                let mut cur_door = r.door_node.clone();
                egui::ComboBox::from_id_salt(("door", i))
                    .selected_text(&cur_door)
                    .show_ui(ui, |ui| {
                        for n in &b.nodes {
                            if matches!(n.kind, NodeKind::Door) {
                                if ui
                                    .selectable_value(&mut cur_door, n.id.clone(), &n.id)
                                    .changed()
                                {
                                    r.door_node = n.id.clone();
                                    *dirty = true;
                                }
                            }
                        }
                    });

                if ui
                    .add(
                        egui::DragValue::new(&mut r.visibility_m)
                            .speed(0.5)
                            .range(0.0..=200.0),
                    )
                    .changed()
                {
                    *dirty = true;
                }
                if ui
                    .add(
                        egui::DragValue::new(&mut r.minutes_unsurvivable)
                            .speed(0.5)
                            .range(0.1..=180.0),
                    )
                    .changed()
                {
                    *dirty = true;
                }

                let mut cur_sensor = r.sensor.clone();
                egui::ComboBox::from_id_salt(("sensor", i))
                    .selected_text(&cur_sensor)
                    .show_ui(ui, |ui| {
                        for s in SENSOR_STATES {
                            if ui
                                .selectable_value(&mut cur_sensor, s.to_string(), *s)
                                .changed()
                            {
                                r.sensor = s.to_string();
                                *dirty = true;
                            }
                        }
                    });

                ui.end_row();
            }
        });
    if ui.button("+ Add room").clicked() {
        b.add_room();
        *dirty = true;
    }

    ui.separator();

    ui.heading("Nodes");
    let mut remove_node = None;
    egui::Grid::new("nodes")
        .num_columns(5)
        .spacing([12.0, 6.0])
        .show(ui, |ui| {
            for h in ["id", "kind", "x", "y", ""] {
                ui.label(egui::RichText::new(h).strong());
            }
            ui.end_row();
            for n in b.nodes.iter_mut() {
                ui.label(&n.id);
                ui.label(match n.kind {
                    NodeKind::Exit => "exit",
                    NodeKind::Junction => "junction",
                    NodeKind::Door => "door",
                });
                if ui.add(egui::DragValue::new(&mut n.x).speed(0.1)).changed() {
                    *dirty = true;
                }
                if ui.add(egui::DragValue::new(&mut n.y).speed(0.1)).changed() {
                    *dirty = true;
                }
                if ui.button("X").clicked() {
                    remove_node = Some(n.id.clone());
                }
                ui.end_row();
            }
        });
    if let Some(id) = remove_node {
        b.remove_node(&id);
        *dirty = true;
    }
    if ui.button("+ Add node").clicked() {
        b.add_node();
        *dirty = true;
    }

    ui.separator();

    ui.heading("Edges");
    let mut remove_edge = None;
    egui::Grid::new("edges")
        .num_columns(6)
        .spacing([12.0, 6.0])
        .striped(true)
        .show(ui, |ui| {
            for h in ["from", "to", "length", "blocked", "vis", ""] {
                ui.label(egui::RichText::new(h).strong());
            }
            ui.end_row();
            for (i, e) in b.edges.iter_mut().enumerate() {
                let mut cur_from = e.from.clone();
                egui::ComboBox::from_id_salt(("ef", i))
                    .width(50.0)
                    .selected_text(&cur_from)
                    .show_ui(ui, |ui| {
                        for n in &b.nodes {
                            if ui
                                .selectable_value(&mut cur_from, n.id.clone(), &n.id)
                                .changed()
                            {
                                e.from = n.id.clone();
                                *dirty = true;
                            }
                        }
                    });

                let mut cur_to = e.to.clone();
                egui::ComboBox::from_id_salt(("et", i))
                    .width(50.0)
                    .selected_text(&cur_to)
                    .show_ui(ui, |ui| {
                        for n in &b.nodes {
                            if ui
                                .selectable_value(&mut cur_to, n.id.clone(), &n.id)
                                .changed()
                            {
                                e.to = n.id.clone();
                                *dirty = true;
                            }
                        }
                    });

                if ui
                    .add(
                        egui::DragValue::new(&mut e.length_m)
                            .speed(0.1)
                            .range(0.1..=100.0),
                    )
                    .changed()
                {
                    *dirty = true;
                }
                if ui.checkbox(&mut e.blocked, "").changed() {
                    *dirty = true;
                }
                if ui
                    .add(
                        egui::DragValue::new(&mut e.visibility_m)
                            .speed(0.5)
                            .range(0.0..=200.0),
                    )
                    .changed()
                {
                    *dirty = true;
                }
                if ui.button("X").clicked() {
                    remove_edge = Some(i);
                }
                ui.end_row();
            }
        });
    if let Some(i) = remove_edge {
        b.edges.remove(i);
        *dirty = true;
    }
    if ui.button("+ Add edge").clicked() {
        b.add_edge();
        *dirty = true;
    }
}

pub fn params_tab(ui: &mut egui::Ui, p: &mut Params, dirty: &mut bool) {
    ui.heading("Parameters");
    for group in [
        ParamGroup::Motion,
        ParamGroup::Sensing,
        ParamGroup::Detection,
        ParamGroup::Action,
        ParamGroup::Population,
    ] {
        let rows: Vec<_> = param_rows()
            .into_iter()
            .filter(|r| r.group == group)
            .collect();
        if rows.is_empty() {
            continue;
        }
        egui::CollapsingHeader::new(format!("{:?}", group))
            .default_open(true)
            .show(ui, |ui| {
                egui::Grid::new(format!("p_{:?}", group))
                    .num_columns(4)
                    .spacing([12.0, 6.0])
                    .striped(true)
                    .show(ui, |ui| {
                        for row in rows {
                            ui.label(egui::RichText::new(&row.symbol).monospace());
                            let mut v = p.get(&row.symbol);
                            if ui
                                .add(
                                    egui::DragValue::new(&mut v)
                                        .speed(0.01 * row.baseline.max(0.1))
                                        .max_decimals(4),
                                )
                                .changed()
                            {
                                p.set(&row.symbol, v);
                                *dirty = true;
                            }
                            ui.label(&row.unit);
                            ui.label(egui::RichText::new(&row.meaning).weak());
                            ui.end_row();
                        }
                    });
            });
    }
    if ui.button("Reset to baseline").clicked() {
        *p = Params::baseline();
        *dirty = true;
    }
}

pub fn responders_tab(ui: &mut egui::Ui, b: &mut Building, dirty: &mut bool) {
    ui.heading("Responders");
    let node_ids: Vec<String> = b.nodes.iter().map(|n| n.id.clone()).collect();
    let mut remove: Option<usize> = None;
    for (i, r) in b.responders.iter_mut().enumerate() {
        ui.horizontal(|ui| {
            if ui.text_edit_singleline(&mut r.unit_id).changed() {
                *dirty = true;
            }
            ui.label("size");
            if ui
                .add(egui::DragValue::new(&mut r.size).range(1..=10))
                .changed()
            {
                *dirty = true;
            }
            egui::ComboBox::from_id_salt(("start", i))
                .selected_text(&r.start_node)
                .show_ui(ui, |ui| {
                    for id in &node_ids {
                        if ui
                            .selectable_value(&mut r.start_node, id.clone(), id)
                            .changed()
                        {
                            *dirty = true;
                        }
                    }
                });
            if ui.checkbox(&mut r.gear, "gear").changed() {
                *dirty = true;
            }
            if ui.checkbox(&mut r.thermal_camera, "thermal").changed() {
                *dirty = true;
            }
            if ui.button("X").clicked() {
                remove = Some(i);
            }
        });
    }
    if let Some(i) = remove {
        b.responders.remove(i);
        *dirty = true;
    }
    if ui.button("+ Add responder").clicked() {
        let start = b
            .nodes
            .iter()
            .find(|n| matches!(n.kind, NodeKind::Exit))
            .map(|n| n.id.clone())
            .unwrap_or_default();
        b.responders.push(Responder {
            unit_id: format!("U{}", b.responders.len() + 1),
            size: 1,
            start_node: start,
            gear: true,
            thermal_camera: false,
        });
        *dirty = true;
    }
}

pub fn results_tab(
    ui: &mut egui::Ui,
    result: &Option<PlanResult>,
    scenario: Option<&Scenario>,
    trials: &[StressTrial],
    sens: &[SensitivityRow],
) {
    ui.heading("Results");
    let Some(r) = result else {
        ui.label("Run a plan to see results.");
        return;
    };
    ui.horizontal(|ui| {
        ui.label("Method:");
        ui.monospace(&r.method);
    });
    ui.horizontal(|ui| {
        ui.label("H (urgency-minutes):");
        ui.monospace(format!("{:.3}", r.h));
    });
    ui.horizontal(|ui| {
        ui.label("T (all-clear, s):");
        ui.monospace(format!("{:.1}", r.t));
    });

    ui.separator();
    ui.label(egui::RichText::new("Route plan").strong());
    egui::Grid::new("routes")
        .num_columns(6)
        .spacing([12.0, 6.0])
        .striped(true)
        .show(ui, |ui| {
            for h in ["unit", "pass", "#", "room", "arrive_s", "finish_s"] {
                ui.label(egui::RichText::new(h).strong());
            }
            ui.end_row();
            for row in &r.routes {
                ui.label(&row.unit);
                ui.label(if row.pass == 1 { "quick" } else { "thorough" });
                ui.label(row.order.to_string());
                ui.label(&row.room);
                ui.monospace(format!("{:.1}", row.arrive_s));
                ui.monospace(format!("{:.1}", row.finish_s));
                ui.end_row();
            }
        });

    if let Some(s) = scenario {
        ui.separator();
        ui.label(egui::RichText::new("Room Sheet").strong());
        egui::Grid::new("room_sheet")
            .num_columns(7)
            .spacing([8.0, 4.0])
            .striped(true)
            .show(ui, |ui| {
                for h in [
                    "room", "use", "head", "exp_ppl", "urgency", "s_quick", "s_thor",
                ] {
                    ui.label(egui::RichText::new(h).strong());
                }
                ui.end_row();
                for row in &s.room_sheet {
                    ui.label(&row.room);
                    ui.label(&row.use_kind);
                    ui.label(row.headcount.to_string());
                    ui.monospace(format!("{:.2}", row.expected_people));
                    ui.monospace(format!("{:.2}", row.urgency));
                    ui.monospace(format!("{:.1}", row.s_quick));
                    ui.monospace(format!("{:.1}", row.s_thorough));
                    ui.end_row();
                }
            });
    }

    if !trials.is_empty() {
        ui.separator();
        ui.label(egui::RichText::new("Stress test").strong());
        let mut t_sorted: Vec<f64> = trials.iter().map(|t| t.t_s).collect();
        t_sorted.sort_by(|a, b| a.partial_cmp(b).unwrap());
        let median = t_sorted[t_sorted.len() / 2];
        let miss_rate =
            trials.iter().filter(|t| t.people_missed > 0).count() as f64 / trials.len() as f64;
        ui.monospace(format!(
            "trials = {}   median T = {:.0} s   miss rate = {:.1}%",
            trials.len(),
            median,
            miss_rate * 100.0
        ));
    }

    if !sens.is_empty() {
        ui.separator();
        ui.label(egui::RichText::new("Sensitivity (% change)").strong());
        let mut sorted: Vec<&SensitivityRow> = sens.iter().collect();
        sorted.sort_by(|a, b| {
            b.t_change_pct
                .abs()
                .partial_cmp(&a.t_change_pct.abs())
                .unwrap()
        });
        egui::Grid::new("sens")
            .num_columns(4)
            .spacing([12.0, 6.0])
            .striped(true)
            .show(ui, |ui| {
                for h in ["symbol", "setting", "H%", "T%"] {
                    ui.label(egui::RichText::new(h).strong());
                }
                ui.end_row();
                for row in sorted.iter().take(15) {
                    ui.label(&row.symbol);
                    ui.label(&row.setting);
                    ui.monospace(format!("{:+.2}", row.h_change_pct));
                    ui.monospace(format!("{:+.2}", row.t_change_pct));
                    ui.end_row();
                }
            });
    }
}
