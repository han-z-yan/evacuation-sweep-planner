mod app;
mod model;
mod ui;

fn main() -> eframe::Result<()> {
    let opts = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_inner_size([1400.0, 900.0])
            .with_title("Sweep Model (HiMCM 2025 A) — Rust/egui"),
        ..Default::default()
    };
    eframe::run_native(
        "sweep_model_rs",
        opts,
        Box::new(|cc| Ok(Box::new(app::SweepApp::new(cc)))),
    )
}
