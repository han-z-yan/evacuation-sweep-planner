#[derive(Clone, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum NodeKind {
    Exit,
    Junction,
    Door,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Node {
    pub id: String,
    pub kind: NodeKind,
    pub floor: i32,
    pub x: f64,
    pub y: f64,
}

#[derive(Clone, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum EdgeKind {
    Corridor,
    Stair,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Edge {
    pub from: String,
    pub to: String,
    pub length_m: f64,
    pub kind: EdgeKind,
    pub blocked: bool,
    pub visibility_m: f64,
}

pub const ROOM_USES: &[&str] = &[
    "office",
    "lab",
    "warehouse",
    "storage",
    "kitchen",
    "classroom",
    "infant",
    "preschool",
];
pub const SENSOR_STATES: &[&str] = &["none", "empty", "occupied"];

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Room {
    pub id: String,
    pub name: String,
    pub floor: i32,
    pub area_m2: f64,
    pub use_kind: String,
    pub headcount: i32,
    pub door_node: String,
    pub visibility_m: f64,
    pub minutes_unsurvivable: f64,
    pub sensor: String,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Responder {
    pub unit_id: String,
    pub size: i32,
    pub start_node: String,
    pub gear: bool,
    pub thermal_camera: bool,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Situation {
    pub emergency_type: String,
    pub origin_room: String,
    pub seconds_since_alarm: f64,
    pub delay_multiplier: f64,
}

#[derive(Clone, Debug, serde::Serialize, serde::Deserialize)]
pub struct Building {
    pub rooms: Vec<Room>,
    pub nodes: Vec<Node>,
    pub edges: Vec<Edge>,
    pub responders: Vec<Responder>,
    pub situation: Situation,
}

impl Building {
    pub fn figure1(situation: &str) -> Self {
        let nodes = vec![
            Node {
                id: "EW".into(),
                kind: NodeKind::Exit,
                floor: 1,
                x: 0.0,
                y: 0.0,
            },
            Node {
                id: "EE".into(),
                kind: NodeKind::Exit,
                floor: 1,
                x: 18.0,
                y: 0.0,
            },
            Node {
                id: "J1".into(),
                kind: NodeKind::Junction,
                floor: 1,
                x: 5.5,
                y: 0.0,
            },
            Node {
                id: "J2".into(),
                kind: NodeKind::Junction,
                floor: 1,
                x: 9.0,
                y: 0.0,
            },
            Node {
                id: "J3".into(),
                kind: NodeKind::Junction,
                floor: 1,
                x: 12.5,
                y: 0.0,
            },
            Node {
                id: "D1".into(),
                kind: NodeKind::Door,
                floor: 1,
                x: 5.5,
                y: 1.0,
            },
            Node {
                id: "D2".into(),
                kind: NodeKind::Door,
                floor: 1,
                x: 9.0,
                y: 1.0,
            },
            Node {
                id: "D3".into(),
                kind: NodeKind::Door,
                floor: 1,
                x: 12.5,
                y: 1.0,
            },
            Node {
                id: "D4".into(),
                kind: NodeKind::Door,
                floor: 1,
                x: 5.5,
                y: -1.0,
            },
            Node {
                id: "D5".into(),
                kind: NodeKind::Door,
                floor: 1,
                x: 9.0,
                y: -1.0,
            },
            Node {
                id: "D6".into(),
                kind: NodeKind::Door,
                floor: 1,
                x: 12.5,
                y: -1.0,
            },
        ];
        let e = |a: &str, b: &str, l: f64| Edge {
            from: a.into(),
            to: b.into(),
            length_m: l,
            kind: EdgeKind::Corridor,
            blocked: false,
            visibility_m: 30.0,
        };
        let edges = vec![
            e("EW", "J1", 5.5),
            e("J1", "J2", 3.5),
            e("J2", "J3", 3.5),
            e("J3", "EE", 5.5),
            e("D1", "J1", 1.0),
            e("D2", "J2", 1.0),
            e("D3", "J3", 1.0),
            e("D4", "J1", 1.0),
            e("D5", "J2", 1.0),
            e("D6", "J3", 1.0),
        ];
        let names = [
            "Office NW",
            "Office N",
            "Office NE",
            "Office SW",
            "Office S",
            "Office SE",
        ];
        let mut rooms: Vec<Room> = (1..=6)
            .map(|i| Room {
                id: format!("R{i}"),
                name: names[i - 1].to_string(),
                floor: 1,
                area_m2: 30.0,
                use_kind: "office".into(),
                headcount: 2,
                door_node: format!("D{i}"),
                visibility_m: 30.0,
                minutes_unsurvivable: 15.0,
                sensor: "none".into(),
            })
            .collect();

        let (emergency_type, origin_room, responders) = if situation == "1a" {
            (
                "alarm_only".to_string(),
                "none".to_string(),
                vec![
                    Responder {
                        unit_id: "U1".into(),
                        size: 1,
                        start_node: "EW".into(),
                        gear: true,
                        thermal_camera: false,
                    },
                    Responder {
                        unit_id: "U2".into(),
                        size: 1,
                        start_node: "EE".into(),
                        gear: true,
                        thermal_camera: false,
                    },
                ],
            )
        } else {
            (
                "fire".to_string(),
                "R3".to_string(),
                vec![Responder {
                    unit_id: "U1".into(),
                    size: 2,
                    start_node: "EW".into(),
                    gear: true,
                    thermal_camera: false,
                }],
            )
        };
        if situation == "1b" {
            for r in rooms.iter_mut() {
                if r.id == "R3" {
                    r.visibility_m = 3.0;
                    r.minutes_unsurvivable = 3.0;
                }
                if r.id == "R2" || r.id == "R6" {
                    r.visibility_m = 10.0;
                    r.minutes_unsurvivable = 6.0;
                }
            }
        }
        Building {
            rooms,
            nodes,
            edges,
            responders,
            situation: Situation {
                emergency_type,
                origin_room,
                seconds_since_alarm: 180.0,
                delay_multiplier: 1.0,
            },
        }
    }

    pub fn add_room(&mut self) {
        let mut max_r = 0;
        for r in &self.rooms {
            if let Ok(n) = r.id[1..].parse::<usize>() {
                if n > max_r {
                    max_r = n;
                }
            }
        }
        let r_id = format!("R{}", max_r + 1);

        let mut max_d = 0;
        for n in &self.nodes {
            if n.id.starts_with('D') {
                if let Ok(num) = n.id[1..].parse::<usize>() {
                    if num > max_d {
                        max_d = num;
                    }
                }
            }
        }
        let d_id = format!("D{}", max_d + 1);

        let x = 5.5 + (max_r as f64 % 3.0) * 3.5;
        let y = if max_r % 2 == 0 { 1.0 } else { -1.0 };

        self.nodes.push(Node {
            id: d_id.clone(),
            kind: NodeKind::Door,
            floor: 1,
            x,
            y,
        });

        let mut best_j = "J1".to_string();
        let mut min_dist = f64::MAX;
        for n in &self.nodes {
            if matches!(n.kind, NodeKind::Junction) {
                let d = (n.x - x).powi(2) + (n.y - y).powi(2);
                if d < min_dist {
                    min_dist = d;
                    best_j = n.id.clone();
                }
            }
        }
        self.edges.push(Edge {
            from: d_id.clone(),
            to: best_j,
            length_m: 1.0,
            kind: EdgeKind::Corridor,
            blocked: false,
            visibility_m: 30.0,
        });

        self.rooms.push(Room {
            id: r_id.clone(),
            name: format!("Room {}", max_r + 1),
            floor: 1,
            area_m2: 30.0,
            use_kind: "office".into(),
            headcount: 2,
            door_node: d_id,
            visibility_m: 30.0,
            minutes_unsurvivable: 15.0,
            sensor: "none".into(),
        });
    }

    pub fn add_node(&mut self) {
        let mut max_j = 0;
        for n in &self.nodes {
            if n.id.starts_with('J') {
                if let Ok(num) = n.id[1..].parse::<usize>() {
                    if num > max_j {
                        max_j = num;
                    }
                }
            }
        }
        let j_id = format!("J{}", max_j + 1);
        self.nodes.push(Node {
            id: j_id,
            kind: NodeKind::Junction,
            floor: 1,
            x: 9.0,
            y: 2.0,
        });
    }

    pub fn add_edge(&mut self) {
        if self.nodes.len() < 2 {
            return;
        }
        let from = self.nodes[0].id.clone();
        let to = self.nodes[1].id.clone();
        self.edges.push(Edge {
            from,
            to,
            length_m: 1.0,
            kind: EdgeKind::Corridor,
            blocked: false,
            visibility_m: 30.0,
        });
    }

    pub fn remove_node(&mut self, id: &str) {
        self.nodes.retain(|n| n.id != id);
        self.edges.retain(|e| e.from != id && e.to != id);
        self.rooms.retain(|r| r.door_node != id);
        self.responders.retain(|r| r.start_node != id);
    }
}
