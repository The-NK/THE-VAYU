//! Floating orb window geometry clamping & edge snapping for multi-monitor setups.

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct WorkArea {
    pub x: i32,
    pub y: i32,
    pub width: i32,
    pub height: i32,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct OrbPosition {
    pub x: i32,
    pub y: i32,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct OrbState {
    pub position: OrbPosition,
    pub always_on_top: bool,
    pub visible: bool,
}

/// Clamps a saved orb coordinate into the nearest visible monitor work area.
/// Prevents off-screen orbs after secondary monitor removal (AT-042, AT-043).
pub fn clamp_position_to_work_area(
    pos: OrbPosition,
    orb_size: i32,
    margin: i32,
    area: WorkArea,
) -> OrbPosition {
    let min_x = area.x + margin;
    let min_y = area.y + margin;
    let max_x = (area.x + area.width - orb_size - margin).max(min_x);
    let max_y = (area.y + area.height - orb_size - margin).max(min_y);
    OrbPosition {
        x: pos.x.clamp(min_x, max_x),
        y: pos.y.clamp(min_y, max_y),
    }
}

/// Relocates an orb from a disconnected monitor onto the primary work area.
pub fn relocate_if_offscreen(
    pos: OrbPosition,
    orb_size: i32,
    margin: i32,
    monitors: &[WorkArea],
) -> OrbPosition {
    let Some(primary) = monitors.first().copied() else {
        return OrbPosition { x: margin, y: margin };
    };
    let on_any = monitors.iter().any(|m| {
        pos.x >= m.x
            && pos.y >= m.y
            && pos.x + orb_size <= m.x + m.width
            && pos.y + orb_size <= m.y + m.height
    });
    if on_any {
        pos
    } else {
        clamp_position_to_work_area(pos, orb_size, margin, primary)
    }
}

/// Snaps the orb horizontally to the nearest edge (left or right) inside the work area.
pub fn snap_to_edge(pos: OrbPosition, orb_size: i32, margin: i32, area: WorkArea) -> OrbPosition {
    let clamped = clamp_position_to_work_area(pos, orb_size, margin, area);
    let midpoint = area.x + area.width / 2;
    let snapped_x = if clamped.x + orb_size / 2 < midpoint {
        area.x + margin
    } else {
        (area.x + area.width - orb_size - margin).max(area.x + margin)
    };
    OrbPosition { x: snapped_x, y: clamped.y }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn clamps_orb_within_primary_work_area() {
        let primary = WorkArea { x: 0, y: 0, width: 1920, height: 1080 };
        let clamped = clamp_position_to_work_area(OrbPosition { x: -50, y: 2000 }, 64, 16, primary);
        assert_eq!(clamped, OrbPosition { x: 16, y: 1000 });
    }

    #[test]
    fn relocates_orb_when_secondary_monitor_removed() {
        let primary = WorkArea { x: 0, y: 0, width: 1920, height: 1080 };
        let secondary_pos = OrbPosition { x: 2400, y: 300 };
        let relocated = relocate_if_offscreen(secondary_pos, 64, 16, &[primary]);
        assert_eq!(relocated, OrbPosition { x: 1840, y: 300 });
    }

    #[test]
    fn snaps_to_nearest_horizontal_edge() {
        let primary = WorkArea { x: 0, y: 0, width: 1000, height: 800 };
        assert_eq!(snap_to_edge(OrbPosition { x: 200, y: 100 }, 64, 16, primary).x, 16);
        assert_eq!(snap_to_edge(OrbPosition { x: 700, y: 100 }, 64, 16, primary).x, 920);
    }
}
