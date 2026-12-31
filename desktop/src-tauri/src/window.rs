//! Floating orb window geometry clamping & edge snapping for multi-monitor setups.

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct WorkArea {
    pub x: i32,
    pub y: i32,
    pub width: i32,
    pub height: i32,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Display {
    pub id: String,
    pub area: WorkArea,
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

fn fully_on(pos: OrbPosition, orb_size: i32, area: WorkArea) -> bool {
    pos.x >= area.x
        && pos.y >= area.y
        && pos.x + orb_size <= area.x + area.width
        && pos.y + orb_size <= area.y + area.height
}

fn centre_on(pos: OrbPosition, orb_size: i32, area: WorkArea) -> bool {
    let cx = pos.x + orb_size / 2;
    let cy = pos.y + orb_size / 2;
    cx >= area.x && cx < area.x + area.width && cy >= area.y && cy < area.y + area.height
}

fn displays_from_areas(monitors: &[WorkArea]) -> Vec<Display> {
    monitors
        .iter()
        .enumerate()
        .map(|(i, area)| Display {
            id: format!("area-{i}"),
            area: *area,
        })
        .collect()
}

fn starting_corner(area: WorkArea, orb_size: i32, margin: i32) -> OrbPosition {
    OrbPosition {
        x: area.x + area.width - orb_size - margin,
        y: area.y + area.height - orb_size - margin * 4,
    }
}

fn place_on(display: &Display, pos: OrbPosition, orb_size: i32, margin: i32) -> OrbPosition {
    snap_to_edge(
        clamp_position_to_work_area(pos, orb_size, margin, display.area),
        orb_size,
        margin,
        display.area,
    )
}

/// Restores a saved orb onto a still-present display, or recovers onto primary.
/// Returns the snapped position and the display identity that now holds it.
pub fn restore_placement(
    saved_display: Option<&str>,
    saved: Option<OrbPosition>,
    orb_size: i32,
    margin: i32,
    displays: &[Display],
) -> (OrbPosition, Option<String>) {
    let Some(primary) = displays.first() else {
        return (OrbPosition { x: margin, y: margin }, None);
    };
    let Some(pos) = saved else {
        let place = place_on(primary, starting_corner(primary.area, orb_size, margin), orb_size, margin);
        return (place, Some(primary.id.clone()));
    };
    if let Some(id) = saved_display.filter(|id| !id.is_empty()) {
        if let Some(display) = displays.iter().find(|display| display.id == id) {
            return (place_on(display, pos, orb_size, margin), Some(display.id.clone()));
        }
        // The named display is gone. Coordinates may now belong to a replacement
        // monitor, so recover onto primary instead of staying on that substitute.
        return (
            place_on(primary, pos, orb_size, margin),
            Some(primary.id.clone()),
        );
    }
    if let Some(display) = displays
        .iter()
        .find(|display| fully_on(pos, orb_size, display.area) || centre_on(pos, orb_size, display.area))
    {
        return (place_on(display, pos, orb_size, margin), Some(display.id.clone()));
    }
    (
        place_on(primary, pos, orb_size, margin),
        Some(primary.id.clone()),
    )
}

/// Relocates an orb from a disconnected monitor onto the primary work area.
pub fn relocate_if_offscreen(
    pos: OrbPosition,
    orb_size: i32,
    margin: i32,
    monitors: &[WorkArea],
) -> OrbPosition {
    restore_placement(None, Some(pos), orb_size, margin, &displays_from_areas(monitors)).0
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

/// The floating overlay may appear only on the interactive user desktop.
pub fn overlay_allowed(on_user_desktop: bool) -> bool {
    on_user_desktop
}

/// Private transcript and task previews stay off the screen in presentation mode.
pub fn private_preview_allowed(presenting: bool) -> bool {
    !presenting
}

#[cfg(test)]
mod tests {
    use super::*;

    fn display(id: &str, x: i32, y: i32, width: i32, height: i32) -> Display {
        Display {
            id: id.into(),
            area: WorkArea { x, y, width, height },
        }
    }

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

    #[test]
    fn clamps_onto_surviving_secondary_instead_of_jumping_to_primary() {
        let displays = [
            display("primary", 0, 0, 1920, 1080),
            display("secondary", 1920, 0, 1920, 1080),
        ];
        let slipped = OrbPosition { x: 3800, y: 300 };
        let (place, id) = restore_placement(None, Some(slipped), 64, 16, &displays);
        assert_eq!(id.as_deref(), Some("secondary"));
        assert_eq!(place, OrbPosition { x: 3760, y: 300 });
    }

    #[test]
    fn restores_onto_the_saved_display_when_it_remains() {
        let displays = [
            display("primary", 0, 0, 1920, 1080),
            display("secondary", 1920, 0, 1920, 1080),
        ];
        let saved = OrbPosition { x: 2000, y: 240 };
        let (place, id) = restore_placement(Some("secondary"), Some(saved), 64, 16, &displays);
        assert_eq!(id.as_deref(), Some("secondary"));
        assert_eq!(place.x, 1936);
        assert_eq!(place.y, 240);
    }

    #[test]
    fn recovers_to_primary_when_the_saved_display_is_gone() {
        let displays = [
            display("primary", 0, 0, 1920, 1080),
            display("replacement", 1920, 0, 1920, 1080),
        ];
        let saved = OrbPosition { x: 2400, y: 300 };
        let (place, id) = restore_placement(Some("secondary"), Some(saved), 64, 16, &displays);
        assert_eq!(id.as_deref(), Some("primary"));
        assert_eq!(place, OrbPosition { x: 1840, y: 300 });
    }

    #[test]
    fn restore_snaps_a_reopened_orb_to_the_nearest_edge() {
        let displays = [display("primary", 0, 0, 1000, 800)];
        let (place, id) = restore_placement(
            Some("primary"),
            Some(OrbPosition { x: 200, y: 120 }),
            64,
            16,
            &displays,
        );
        assert_eq!(id.as_deref(), Some("primary"));
        assert_eq!(place, OrbPosition { x: 16, y: 120 });
    }

    #[test]
    fn overlay_stays_off_when_the_user_desktop_is_unavailable() {
        assert!(overlay_allowed(true));
        assert!(!overlay_allowed(false));
    }

    #[test]
    fn private_previews_stay_hidden_in_presentation_mode() {
        assert!(private_preview_allowed(false));
        assert!(!private_preview_allowed(true));
    }
}
