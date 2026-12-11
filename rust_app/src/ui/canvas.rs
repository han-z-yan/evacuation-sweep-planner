use eframe::egui;

use crate::model::building::{Building, Edge, EdgeKind, NodeKind};
use crate::model::planner::PlanResult;

pub struct CanvasState {
    pub pan: egui::Vec2,
    pub zoom: f32,
    pub selected: Option<String>,
    pub edge_start: Option<String>,
}

impl Default for CanvasState {
    fn default() -> Self {
        Self {
            pan: egui::vec2(100.0, 300.0),
            zoom: 35.0,
            selected: None,
            edge_start: None,
        }
    }
}

pub fn draw_canvas(
    ui: &mut egui::Ui,
    b: &mut Building,
    state: &mut CanvasState,
    dirty: &mut bool,
    result: Option<&PlanResult>,
) {
    let (response, painter) =
        ui.allocate_painter(ui.available_size(), egui::Sense::click_and_drag());
    let rect = response.rect;

    let pan = state.pan;
    let zoom = state.zoom;
    let to_screen = move |x: f64, y: f64| -> egui::Pos2 {
        rect.min + egui::vec2(x as f32, -y as f32) * zoom + pan
    };

    painter.rect_filled(rect, 0.0, egui::Color32::from_rgb(22, 24, 28));

    // ---- Edges ----
    for e in &b.edges {
        if let (Some(a), Some(c)) = (
            b.nodes.iter().find(|n| n.id == e.from),
            b.nodes.iter().find(|n| n.id == e.to),
        ) {
            let col = if e.blocked {
                egui::Color32::from_rgb(120, 40, 40)
            } else {
                egui::Color32::from_rgb(120, 120, 130)
            };
            painter.line_segment(
                [to_screen(a.x, a.y), to_screen(c.x, c.y)],
                egui::Stroke::new(1.5_f32, col),
            );
            let mid = (to_screen(a.x, a.y) + to_screen(c.x, c.y).to_vec2()) / 2.0;
            painter.text(
                mid,
                egui::Align2::CENTER_BOTTOM,
                format!("{:.1}m", e.length_m),
                egui::FontId::proportional(9.0),
                egui::Color32::from_rgb(180, 180, 200),
            );
        }
    }

    // ---- Rooms ----
    for r in &b.rooms {
        if let Some(dn) = b.nodes.iter().find(|n| n.id == r.door_node) {
            let p = to_screen(dn.x, dn.y);
            let w = 2.5 * zoom;
            let h = 2.0 * zoom;

            // Anchor the box directly to the door node.
            // If the node is positive Y, the room is drawn above it; if negative, below.
            let is_top = dn.y >= 0.0;
            let (y_min, y_max) = if is_top {
                (p.y - h, p.y)
            } else {
                (p.y, p.y + h)
            };
            let rr = egui::Rect::from_min_max(
                egui::pos2(p.x - w / 2.0, y_min),
                egui::pos2(p.x + w / 2.0, y_max),
            );

            let selected = state.selected.as_deref() == Some(&r.id);
            let fill = if selected {
                egui::Color32::from_rgb(244, 114, 48)
            } else {
                egui::Color32::from_rgb(42, 78, 128)
            };
            painter.rect_filled(rr, 4.0, fill);
            painter.rect_stroke(
                rr,
                4.0,
                egui::Stroke::new(1.0_f32, egui::Color32::from_rgb(220, 220, 220)),
            );
            painter.text(
                rr.center(),
                egui::Align2::CENTER_CENTER,
                format!("{}\n{}p", r.id, r.headcount),
                egui::FontId::proportional(12.0),
                egui::Color32::WHITE,
            );
        }
    }

    // ---- Nodes ----
    for n in &b.nodes {
        let p = to_screen(n.x, n.y);
        let (color, radius) = match n.kind {
            NodeKind::Exit => (egui::Color32::from_rgb(37, 125, 224), 8.0_f32),
            NodeKind::Junction => (egui::Color32::from_rgb(180, 180, 200), 5.0_f32),
            NodeKind::Door => (egui::Color32::from_rgb(244, 114, 48), 4.5_f32),
        };
        let selected = state.selected.as_deref() == Some(&n.id);
        if selected {
            painter.circle_stroke(
                p,
                radius + 4.0,
                egui::Stroke::new(2.0, egui::Color32::WHITE),
            );
        }
        painter.circle_filled(p, radius, color);
        painter.text(
            p + egui::vec2(0.0, -12.0),
            egui::Align2::CENTER_BOTTOM,
            &n.id,
            egui::FontId::proportional(9.0),
            egui::Color32::from_rgb(220, 220, 220),
        );
    }

    // ---- Draw Edge Creation Line ----
    if let Some(start_id) = &state.edge_start {
        if let Some(n1) = b.nodes.iter().find(|n| n.id == *start_id) {
            if let Some(pointer) = ui.input(|i| i.pointer.hover_pos()) {
                painter.line_segment(
                    [to_screen(n1.x, n1.y), pointer],
                    egui::Stroke::new(2.0, egui::Color32::from_rgb(255, 255, 100)),
                );
            }
        }
    }

    // ---- Paths ----
    if let Some(res) = result {
        let colors = [
            egui::Color32::from_rgb(50, 255, 50),
            egui::Color32::from_rgb(255, 200, 50),
            egui::Color32::from_rgb(50, 200, 255),
            egui::Color32::from_rgb(255, 100, 255),
        ];
        for (i, u) in res.plan1.keys().enumerate() {
            let color = colors[i % colors.len()];
            let mut current_node = b
                .responders
                .iter()
                .find(|x| x.unit_id == *u)
                .map(|x| x.start_node.clone());

            if let Some(seq) = res.plan1.get(u) {
                for room in seq {
                    if let (Some(from), Some(to_node)) =
                        (&current_node, b.rooms.iter().find(|x| x.id == *room))
                    {
                        if let (Some(n1), Some(n2)) = (
                            b.nodes.iter().find(|n| n.id == *from),
                            b.nodes.iter().find(|n| n.id == to_node.door_node),
                        ) {
                            painter.line_segment(
                                [to_screen(n1.x, n1.y), to_screen(n2.x, n2.y)],
                                egui::Stroke::new(2.5, color),
                            );
                            painter.circle_filled(to_screen(n2.x, n2.y), 5.0, color);
                        }
                        current_node = Some(to_node.door_node.clone());
                    }
                }
            }
            if let Some(seq) = res.plan2.get(u) {
                for room in seq {
                    if let (Some(from), Some(to_node)) =
                        (&current_node, b.rooms.iter().find(|x| x.id == *room))
                    {
                        if let (Some(n1), Some(n2)) = (
                            b.nodes.iter().find(|n| n.id == *from),
                            b.nodes.iter().find(|n| n.id == to_node.door_node),
                        ) {
                            let pts = [to_screen(n1.x, n1.y), to_screen(n2.x, n2.y)];
                            painter.extend(egui::Shape::dashed_line(
                                &pts,
                                egui::Stroke::new(2.5, color),
                                6.0,
                                6.0,
                            ));
                            painter.circle_filled(to_screen(n2.x, n2.y), 5.0, color);
                        }
                        current_node = Some(to_node.door_node.clone());
                    }
                }
            }
            if let Some(from) = &current_node {
                if let Some(n1) = b.nodes.iter().find(|n| n.id == *from) {
                    let exits: Vec<_> = b
                        .nodes
                        .iter()
                        .filter(|n| matches!(n.kind, NodeKind::Exit))
                        .collect();
                    if let Some(ex) = exits.iter().min_by(|a, b| {
                        let d1 = (n1.x - a.x).abs() + (n1.y - a.y).abs();
                        let d2 = (n1.x - b.x).abs() + (n1.y - b.y).abs();
                        d1.partial_cmp(&d2).unwrap()
                    }) {
                        painter.line_segment(
                            [to_screen(n1.x, n1.y), to_screen(ex.x, ex.y)],
                            egui::Stroke::new(2.5, color),
                        );
                        painter.circle_filled(to_screen(ex.x, ex.y), 5.0, color);
                    }
                }
            }
        }
    }

    // ---- Interaction ----

    // Right click pans
    if response.dragged_by(egui::PointerButton::Secondary) {
        state.pan += response.drag_delta();
    }

    // Left click drags elements
    if response.dragged_by(egui::PointerButton::Primary) {
        if let Some(sel) = state.selected.clone() {
            let delta = response.drag_delta() / state.zoom;
            if let Some(n) = b.nodes.iter_mut().find(|n| n.id == sel) {
                n.x += delta.x as f64;
                n.y -= delta.y as f64;
                *dirty = true;
            }
        }
    }

    // Node selection and edge creation
    let mut target_node = None;
    if response.clicked() || response.double_clicked() {
        if let Some(pos) = response.interact_pointer_pos() {
            let mut best: Option<(String, f32)> = None;
            for n in &b.nodes {
                let d = to_screen(n.x, n.y).distance(pos);
                if d < 14.0 && best.as_ref().map(|(_, bd)| d < *bd).unwrap_or(true) {
                    best = Some((n.id.clone(), d));
                }
            }
            target_node = best.map(|(s, _)| s);
        }
    }

    if response.double_clicked() {
        if let Some(node_id) = target_node {
            state.edge_start = Some(node_id);
            state.selected = None; // Clear selection to avoid confusion
        }
    } else if response.clicked() {
        if let Some(node_id) = target_node {
            if let Some(start_id) = state.edge_start.clone() {
                if start_id != node_id {
                    // Check if edge already exists
                    let exists = b.edges.iter().any(|e| {
                        (e.from == start_id && e.to == node_id)
                            || (e.from == node_id && e.to == start_id)
                    });
                    if !exists {
                        // Compute length from coordinates
                        let n1 = b.nodes.iter().find(|n| n.id == start_id).unwrap();
                        let n2 = b.nodes.iter().find(|n| n.id == node_id).unwrap();
                        let len = ((n1.x - n2.x).powi(2) + (n1.y - n2.y).powi(2)).sqrt();

                        b.edges.push(Edge {
                            from: start_id,
                            to: node_id,
                            length_m: len.max(0.1),
                            kind: EdgeKind::Corridor,
                            blocked: false,
                            visibility_m: 30.0,
                        });
                        *dirty = true;
                    }
                }
                state.edge_start = None; // Reset regardless of success
            } else {
                state.selected = Some(node_id);
            }
        } else {
            // Clicked empty space
            if state.edge_start.is_some() {
                state.edge_start = None;
            } else {
                state.selected = None;
            }
        }
    }

    // Zoom (cursor-anchored)
    if response.hovered() {
        let scroll = ui.input(|i| i.smooth_scroll_delta.y);
        if scroll != 0.0 {
            if let Some(pointer) = ui.input(|i| i.pointer.hover_pos()) {
                let factor = (scroll * 0.0015_f32).exp();
                let new_zoom = (state.zoom * factor).clamp(4.0, 200.0);
                let f = new_zoom / state.zoom;
                state.pan = state.pan * f + (pointer - rect.min) * (1.0 - f);
                state.zoom = new_zoom;
            }
        }
    }

    // Text hints
    if let Some(sel) = &state.selected {
        painter.text(
            rect.min + egui::vec2(12.0, 12.0),
            egui::Align2::LEFT_TOP,
            format!("Selected: {sel}  (left drag to move, right drag to pan)"),
            egui::FontId::proportional(14.0),
            egui::Color32::from_rgb(244, 114, 48),
        );
    } else if let Some(start) = &state.edge_start {
        painter.text(
            rect.min + egui::vec2(12.0, 12.0),
            egui::Align2::LEFT_TOP,
            format!("Drawing edge from {start}. Click another node to connect, or empty space to cancel."),
            egui::FontId::proportional(14.0),
            egui::Color32::from_rgb(255, 255, 100),
        );
    }
}
