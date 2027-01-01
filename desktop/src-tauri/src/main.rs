#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod control;
mod host;
mod safety;
mod session_store;
mod window;

use safety::{
    bounded_command_text, evaluate_desktop_target, validate_app_target, work_area_size_allowed,
    DesktopSafetyVerdict,
};
use serde::Serialize;
use window::{clamp_position_to_work_area, restore_placement, Display, OrbPosition, WorkArea};

#[derive(Serialize)]
struct SafetyCheckResponse {
    allowed: bool,
    category: Option<String>,
    reason: Option<String>,
}

#[derive(Serialize)]
struct NativeCapabilities {
    platform: &'static str,
    floating_orb: bool,
    always_on_top: bool,
    arbitrary_shell: bool,
    unrestricted_fs: bool,
}

#[tauri::command]
fn preflight_safety_check(target: String) -> SafetyCheckResponse {
    if !bounded_command_text(&target, 2048) {
        return SafetyCheckResponse {
            allowed: false,
            category: Some("invalid_target".into()),
            reason: Some("That target is empty or too long.".into()),
        };
    }
    match evaluate_desktop_target(&target) {
        DesktopSafetyVerdict::Allowed => SafetyCheckResponse {
            allowed: true,
            category: None,
            reason: None,
        },
        DesktopSafetyVerdict::HardBlocked { category, reason } => SafetyCheckResponse {
            allowed: false,
            category: Some(category.to_string()),
            reason: Some(reason.to_string()),
        },
    }
}

#[tauri::command]
fn check_app_allowed(app_id: String) -> Result<&'static str, &'static str> {
    validate_app_target(&app_id)
}

#[tauri::command]
fn clamp_orb_position(x: i32, y: i32, width: i32, height: i32) -> Result<OrbPosition, &'static str> {
    if !work_area_size_allowed(width, height) {
        return Err("invalid_work_area");
    }
    Ok(clamp_position_to_work_area(
        OrbPosition { x, y },
        72,
        8,
        WorkArea {
            x: 0,
            y: 0,
            width,
            height,
        },
    ))
}

#[tauri::command]
fn get_native_capabilities() -> NativeCapabilities {
    NativeCapabilities {
        platform: std::env::consts::OS,
        floating_orb: true,
        always_on_top: true,
        arbitrary_shell: false,
        unrestricted_fs: false,
    }
}

#[tauri::command]
fn set_always_on_top(window: tauri::Window, enabled: bool) -> Result<(), String> {
    window.set_always_on_top(enabled).map_err(|e| e.to_string())
}

fn session_dir(app: &tauri::AppHandle) -> Result<std::path::PathBuf, String> {
    use tauri::Manager;
    app.path()
        .app_data_dir()
        .map_err(|e| e.to_string())
}

#[tauri::command]
fn session_save(app: tauri::AppHandle, token: String) -> Result<(), String> {
    session_store::save(&session_dir(&app)?, &token)
}

#[tauri::command]
fn session_load(app: tauri::AppHandle) -> Result<Option<String>, String> {
    session_store::load(&session_dir(&app)?)
}

#[tauri::command]
fn session_clear(app: tauri::AppHandle) -> Result<(), String> {
    session_store::clear(&session_dir(&app)?)
}

#[tauri::command]
fn set_orb_position(window: tauri::Window, x: i32, y: i32) -> Result<(), String> {
    let size = (72.0 * window.scale_factor().unwrap_or(1.0)).round() as i32;
    let mut monitors = window.available_monitors().map_err(|e| e.to_string())?;
    let primary = window
        .primary_monitor()
        .ok()
        .flatten()
        .map(|monitor| *monitor.position());
    monitors.sort_by_key(|monitor| Some(*monitor.position()) != primary);
    let displays: Vec<Display> = monitors
        .iter()
        .map(|monitor| {
            let area = monitor.work_area();
            let work = WorkArea {
                x: area.position.x,
                y: area.position.y,
                width: area.size.width as i32,
                height: area.size.height as i32,
            };
            Display {
                id: monitor
                    .name()
                    .cloned()
                    .unwrap_or_else(|| format!("{}:{}", work.x, work.y)),
                area: work,
            }
        })
        .collect();
    let (place, _) = restore_placement(None, Some(OrbPosition { x, y }), size, 8, &displays);
    window
        .set_position(tauri::Position::Physical(tauri::PhysicalPosition {
            x: place.x,
            y: place.y,
        }))
        .map_err(|e| e.to_string())
}

fn main() {
    host::plugins(tauri::Builder::default())
        .setup(host::setup)
        .invoke_handler(tauri::generate_handler![
            preflight_safety_check,
            check_app_allowed,
            clamp_orb_position,
            get_native_capabilities,
            set_always_on_top,
            set_orb_position,
            session_save,
            session_load,
            session_clear,
            host::main_show,
            host::pc_status,
            host::pc_enable,
            host::pc_stop,
            host::pc_apps,
            host::pc_allow,
            host::pc_run,
            host::pc_keys,
            host::orb_visible,
            host::orb_on_top,
            host::orb_reset,
            host::orb_expand,
            host::orb_drag,
            host::orb_drag_cancel,
            host::orb_nudge,
            host::tray_locale
        ])
        .run(tauri::generate_context!())
        .expect("error while running Vayu desktop application");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn native_capabilities_refuse_shell_and_unrestricted_files() {
        let caps = get_native_capabilities();
        assert!(!caps.arbitrary_shell);
        assert!(!caps.unrestricted_fs);
        assert!(caps.floating_orb);
    }

    #[test]
    fn webview_privileges_omit_shell_filesystem_and_open_network() {
        let cargo = include_str!("../Cargo.toml");
        assert!(!cargo.contains("tauri-plugin-shell"));
        assert!(!cargo.contains("tauri-plugin-fs"));
        assert!(!cargo.contains("tauri-plugin-http"));
        for capability in [
            include_str!("../capabilities/default.json"),
            include_str!("../capabilities/orb.json"),
        ] {
            assert!(!capability.contains("fs:"));
            assert!(!capability.contains("shell:"));
            assert!(!capability.contains("http:"));
        }
        let conf = include_str!("../tauri.conf.json");
        assert!(conf.contains("\"withGlobalTauri\": false"));
        let csp = conf
            .split("\"csp\": \"")
            .nth(1)
            .and_then(|rest| rest.split('"').next())
            .expect("csp");
        assert!(csp.contains("http://127.0.0.1:8420"));
        assert!(!csp.split_whitespace().any(|part| part == "https:" || part == "wss:"));
    }

    #[test]
    fn clamp_command_rejects_an_invalid_work_area() {
        assert_eq!(clamp_orb_position(10, 10, 0, 768), Err("invalid_work_area"));
        assert!(clamp_orb_position(10, 10, 1024, 768).is_ok());
    }

    #[test]
    fn preflight_rejects_an_empty_or_oversized_target() {
        assert!(!preflight_safety_check(String::new()).allowed);
        assert!(!preflight_safety_check("a".repeat(2049)).allowed);
        assert!(preflight_safety_check("calendar".into()).allowed);
    }
}
