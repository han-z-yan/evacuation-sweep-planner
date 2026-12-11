use eframe::egui;

use crate::model::building::Building;
use crate::model::params::Params;
use crate::model::planner::{lower_bounds, plan_scenario, Method, PlanResult};
use crate::model::scenario::{build_scenario, Detection, Scenario};
use crate::model::stress::{sensitivity, stress_test, SensitivityRow, StressTrial};
use crate::ui::canvas::{draw_canvas, CanvasState};
use crate::ui::panels;

#[derive(PartialEq, Clone, Copy)]
pub enum Tab {
    Layout,
    Parameters,
    Responders,
    Results,
}

pub struct SweepApp {
    building: Building,
    params: Params,
    scenario: Option<Scenario>,
    result: Option<PlanResult>,
    trials: Vec<StressTrial>,
    sens: Vec<SensitivityRow>,
    active_tab: Tab,
    canvas: CanvasState,
    detection: Detection,
    comm_failure: bool,
    include_rescue: bool,
    stress_n: usize,
    dirty: bool,
}

impl SweepApp {
    pub fn new(cc: &eframe::CreationContext<'_>) -> Self {
        cc.egui_ctx.set_visuals(egui::Visuals::dark());
        Self {
            building: Building::figure1("1a"),
            params: Params::baseline(),
            scenario: None,
            result: None,
            trials: Vec::new(),
            sens: Vec::new(),
            active_tab: Tab::Layout,
            canvas: CanvasState::default(),
            detection: Detection::Random,
            comm_failure: false,
            include_rescue: true,
            stress_n: 500,
            dirty: true,
        }
    }

    fn mark_dirty(&mut self) {
        self.dirty = true;
        self.scenario = None;
        self.result = None;
        self.trials.clear();
        self.sens.clear();
    }

    fn run_plan(&mut self) {
        let s = build_scenario(
            &self.building,
            &self.params,
            self.detection,
            self.comm_failure,
        );
        let r = plan_scenario(&s, Method::Auto, self.include_rescue);
        self.scenario = Some(s);
        self.result = Some(r);
        self.dirty = false;
    }

    fn run_stress(&mut self) {
        if let (Some(s), Some(r)) = (&self.scenario, &self.result) {
            self.trials = stress_test(s, &r.plan1, &r.plan2, self.stress_n, 0);
        }
    }

    fn run_sensitivity(&mut self) {
        self.sens = sensitivity(
            &self.building,
            &self.params,
            self.detection,
            self.comm_failure,
        );
    }
}

impl eframe::App for SweepApp {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        egui::TopBottomPanel::top("top").show(ctx, |ui| {
            ui.horizontal(|ui| {
                if ui.button("Run plan").clicked() {
                    self.run_plan();
                }
                if ui.button("Stress test").clicked() {
                    self.run_stress();
                }
                if ui.button("Sensitivity").clicked() {
                    self.run_sensitivity();
                }
                ui.separator();
                if ui.button("Figure 1a").clicked() {
                    self.building = Building::figure1("1a");
                    self.mark_dirty();
                }
                if ui.button("Figure 1b").clicked() {
                    self.building = Building::figure1("1b");
                    self.mark_dirty();
                }
                if ui.button("Reset params").clicked() {
                    self.params = Params::baseline();
                    self.mark_dirty();
                }
                ui.separator();
                egui::ComboBox::from_id_salt("det")
                    .selected_text(match self.detection {
                        Detection::Random => "random",
                        Detection::Perfect => "perfect",
                    })
                    .show_ui(ui, |ui| {
                        if ui
                            .selectable_value(&mut self.detection, Detection::Random, "random")
                            .changed()
                        {
                            self.mark_dirty();
                        }
                        if ui
                            .selectable_value(&mut self.detection, Detection::Perfect, "perfect")
                            .changed()
                        {
                            self.mark_dirty();
                        }
                    });
                if ui
                    .checkbox(&mut self.comm_failure, "comm failure")
                    .changed()
                {
                    self.mark_dirty();
                }
                if ui
                    .checkbox(&mut self.include_rescue, "include rescue")
                    .changed()
                {
                    self.mark_dirty();
                }
                ui.add(
                    egui::DragValue::new(&mut self.stress_n)
                        .range(10..=5000)
                        .prefix("trials "),
                );
                if ui.button("Save JSON").clicked() {
                    if let Ok(s) = serde_json::to_string_pretty(&self.building) {
                        let _ = std::fs::write("building.json", s);
                    }
                }
                if self.dirty {
                    ui.colored_label(egui::Color32::from_rgb(244, 114, 48), "* modified");
                }
            });
            if let Some(r) = &self.result {
                let (lb_h, lb_t) = self
                    .scenario
                    .as_ref()
                    .map(|s| lower_bounds(s, self.include_rescue))
                    .unwrap_or((0.0, 0.0));
                ui.horizontal(|ui| {
                    ui.monospace(format!("H = {:.3}  (LB {:.3})", r.h, lb_h));
                    ui.separator();
                    ui.monospace(format!("T = {:.1} s  (LB {:.1})", r.t, lb_t));
                    ui.separator();
                    ui.monospace(format!("method = {}", r.method));
                });
            }
        });

        egui::SidePanel::left("side")
            .resizable(true)
            .default_width(480.0)
            .min_width(420.0)
            .show(ctx, |ui| {
                ui.horizontal_wrapped(|ui| {
                    ui.selectable_value(&mut self.active_tab, Tab::Layout, "Layout");
                    ui.selectable_value(&mut self.active_tab, Tab::Parameters, "Params");
                    ui.selectable_value(&mut self.active_tab, Tab::Responders, "Responders");
                    ui.selectable_value(&mut self.active_tab, Tab::Results, "Results");
                });
                ui.separator();
                egui::ScrollArea::vertical().show(ui, |ui| match self.active_tab {
                    Tab::Layout => panels::layout_tab(ui, &mut self.building, &mut self.dirty),
                    Tab::Parameters => panels::params_tab(ui, &mut self.params, &mut self.dirty),
                    Tab::Responders => {
                        panels::responders_tab(ui, &mut self.building, &mut self.dirty)
                    }
                    Tab::Results => panels::results_tab(
                        ui,
                        &self.result,
                        self.scenario.as_ref(),
                        &self.trials,
                        &self.sens,
                    ),
                });
            });

        egui::CentralPanel::default().show(ctx, |ui| {
            draw_canvas(
                ui,
                &mut self.building,
                &mut self.canvas,
                &mut self.dirty,
                self.result.as_ref(),
            );
        });
    }
}
