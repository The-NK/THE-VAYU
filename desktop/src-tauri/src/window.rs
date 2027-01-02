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

fn hold_on(display: &Display, pos: OrbPosition, orb_size: i32, margin: i32, free: bool) -> OrbPosition {
    if free {
        clamp_position_to_work_area(pos, orb_size, margin, display.area)
    } else {
        place_on(display, pos, orb_size, margin)
    }
}

/// Restores a saved orb onto a still-present display, or recovers onto primary.
/// A docked place snaps to the nearest edge. A keyboard place stays off the edge.
/// Returns the restored position and the display identity that now holds it.
pub fn restore_placement(
    saved_display: Option<&str>,
    saved: Option<OrbPosition>,
    orb_size: i32,
    margin: i32,
    displays: &[Display],
) -> (OrbPosition, Option<String>) {
    restore_saved_placement(saved_display, saved, false, orb_size, margin, displays)
}

/// Same display recovery as [`restore_placement`]. `free` keeps a keyboard place
/// from snapping back to an edge when the orb is shown again or the app restarts.
pub fn restore_saved_placement(
    saved_display: Option<&str>,
    saved: Option<OrbPosition>,
    free: bool,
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
            return (
                hold_on(display, pos, orb_size, margin, free),
                Some(display.id.clone()),
            );
        }
        // The named display is gone. Coordinates may now belong to a replacement
        // monitor, so recover onto primary instead of staying on that substitute.
        return (
            hold_on(primary, pos, orb_size, margin, free),
            Some(primary.id.clone()),
        );
    }
    if let Some(display) = displays
        .iter()
        .find(|display| fully_on(pos, orb_size, display.area) || centre_on(pos, orb_size, display.area))
    {
        return (
            hold_on(display, pos, orb_size, margin, free),
            Some(display.id.clone()),
        );
    }
    (
        hold_on(primary, pos, orb_size, margin, free),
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

fn display_for_nudge<'a>(
    displays: &'a [Display],
    current: OrbPosition,
    next: OrbPosition,
    orb_size: i32,
) -> Option<&'a Display> {
    displays
        .iter()
        .find(|display| centre_on(next, orb_size, display.area) || fully_on(next, orb_size, display.area))
        .or_else(|| {
            displays.iter().find(|display| {
                centre_on(current, orb_size, display.area) || fully_on(current, orb_size, display.area)
            })
        })
        .or_else(|| displays.first())
}

/// Moves the orb by a keyboard step, keeps it inside a current work area, and
/// names the display that should remember the placement. Does not snap, so an
/// arrow key can leave the docked edge.
pub fn nudge_placement(
    current: OrbPosition,
    dx: i32,
    dy: i32,
    orb_size: i32,
    margin: i32,
    displays: &[Display],
) -> (OrbPosition, Option<String>) {
    let next = OrbPosition {
        x: current.x.saturating_add(dx),
        y: current.y.saturating_add(dy),
    };
    let Some(display) = display_for_nudge(displays, current, next, orb_size) else {
        return (next, None);
    };
    (
        clamp_position_to_work_area(next, orb_size, margin, display.area),
        Some(display.id.clone()),
    )
}

/// Position to restore when a drag is cancelled. A missing origin keeps the current place.
pub fn cancel_drag_placement(origin: Option<OrbPosition>, current: OrbPosition) -> OrbPosition {
    origin.unwrap_or(current)
}

/// Which way the panel grows so the collapsed orb stays put.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct PanelGrowth {
    pub left: bool,
    pub up: bool,
}

/// Grows away from the nearest screen edges, using the collapsed orb centre.
pub fn panel_growth(anchor: OrbPosition, collapsed: i32, area: WorkArea) -> PanelGrowth {
    PanelGrowth {
        left: anchor.x + collapsed / 2 > area.x + area.width / 2,
        up: anchor.y + collapsed / 2 > area.y + area.height / 2,
    }
}

/// Top-left of the expanded panel. The collapsed orb corner stays at `anchor`.
pub fn panel_origin(
    anchor: OrbPosition,
    collapsed: i32,
    width: i32,
    height: i32,
    growth: PanelGrowth,
) -> OrbPosition {
    OrbPosition {
        x: if growth.left {
            anchor.x + collapsed - width
        } else {
            anchor.x
        },
        y: if growth.up {
            anchor.y + collapsed - height
        } else {
            anchor.y
        },
    }
}

/// Window origin after restore. A collapsed orb uses the saved place. An expanded
/// panel is grown from that place, so a lock hide does not park the panel on the
/// collapsed coordinates and push it off the work area.
pub fn restore_overlay_origin(
    anchor: OrbPosition,
    expanded: bool,
    collapsed: i32,
    panel_w: i32,
    panel_h: i32,
    area: WorkArea,
) -> OrbPosition {
    if !expanded {
        return anchor;
    }
    panel_origin(
        anchor,
        collapsed,
        panel_w,
        panel_h,
        panel_growth(anchor, collapsed, area),
    )
}

/// Expanding for a user action may take focus. A passive size change must not.
pub fn expand_takes_focus(expanded: bool, passive: bool) -> bool {
    expanded && !passive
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
    fn restore_keeps_a_keyboard_place_off_the_docked_edge() {
        let displays = [display("primary", 0, 0, 1000, 800)];
        let saved = OrbPosition { x: 200, y: 120 };
        let (place, id) =
            restore_saved_placement(Some("primary"), Some(saved), true, 64, 16, &displays);
        assert_eq!(id.as_deref(), Some("primary"));
        assert_eq!(place, saved);
        let (snapped, _) =
            restore_saved_placement(Some("primary"), Some(saved), false, 64, 16, &displays);
        assert_eq!(snapped, OrbPosition { x: 16, y: 120 });
    }

    #[test]
    fn restore_clamps_a_keyboard_place_without_snapping_it() {
        let displays = [display("primary", 0, 0, 1000, 800)];
        let (place, id) = restore_saved_placement(
            Some("primary"),
            Some(OrbPosition { x: 980, y: 790 }),
            true,
            64,
            16,
            &displays,
        );
        assert_eq!(id.as_deref(), Some("primary"));
        assert_eq!(place, OrbPosition { x: 920, y: 720 });
    }

    #[test]
    fn expanded_restore_grows_from_the_collapsed_anchor() {
        let area = WorkArea {
            x: 0,
            y: 0,
            width: 1000,
            height: 800,
        };
        let collapsed = 72;
        let panel = (340, 372);
        let anchor = OrbPosition { x: 920, y: 720 };
        let origin = restore_overlay_origin(anchor, true, collapsed, panel.0, panel.1, area);
        assert_eq!(origin, OrbPosition { x: 652, y: 420 });
        assert!(origin.x >= area.x);
        assert!(origin.y >= area.y);
        assert!(origin.x + panel.0 <= area.x + area.width);
        assert!(origin.y + panel.1 <= area.y + area.height);
        // Using the collapsed place as the expanded origin hangs the panel off the screen.
        let wrong = restore_overlay_origin(anchor, false, collapsed, panel.0, panel.1, area);
        assert_eq!(wrong, anchor);
        assert!(wrong.x + panel.0 > area.x + area.width);
        assert!(wrong.y + panel.1 > area.y + area.height);
        assert_eq!(
            restore_overlay_origin(anchor, false, collapsed, collapsed, collapsed, area),
            anchor
        );
    }

    #[test]
    fn expanded_restore_keeps_a_left_docked_panel_on_screen() {
        let area = WorkArea {
            x: 0,
            y: 0,
            width: 1000,
            height: 800,
        };
        let anchor = OrbPosition { x: 8, y: 8 };
        let origin = restore_overlay_origin(anchor, true, 72, 340, 372, area);
        assert_eq!(origin, anchor);
        assert!(origin.x + 340 <= area.width);
        assert!(origin.y + 372 <= area.height);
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

    #[test]
    fn keyboard_nudge_clamps_inside_the_work_area_and_keeps_display_identity() {
        let displays = [display("primary", 0, 0, 1000, 800)];
        let (place, id) = nudge_placement(
            OrbPosition { x: 16, y: 120 },
            -32,
            900,
            64,
            16,
            &displays,
        );
        assert_eq!(id.as_deref(), Some("primary"));
        assert_eq!(place, OrbPosition { x: 16, y: 720 });
    }

    #[test]
    fn cancelled_drag_restores_the_position_from_the_start() {
        let origin = OrbPosition { x: 16, y: 120 };
        let dragged = OrbPosition { x: 400, y: 300 };
        assert_eq!(cancel_drag_placement(Some(origin), dragged), origin);
        assert_eq!(cancel_drag_placement(None, dragged), dragged);
    }

    #[test]
    fn passive_expand_does_not_take_focus() {
        assert!(expand_takes_focus(true, false));
        assert!(!expand_takes_focus(true, true));
        assert!(!expand_takes_focus(false, false));
    }
}
