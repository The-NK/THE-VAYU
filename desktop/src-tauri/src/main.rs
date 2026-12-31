#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod control;
mod host;
mod safety;
mod session_store;
mod window;

use safety::{evaluate_desktop_target, validate_app_target, DesktopSafetyVerdict};
use serde::Serialize;
use window::{clamp_position_to_work_area, OrbPosition, WorkArea};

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
fn clamp_orb_position(x: i32, y: i32, width: i32, height: i32) -> OrbPosition {
    clamp_position_to_work_area(
        OrbPosition { x, y },
        64,
        16,
        WorkArea {
            x: 0,
            y: 0,
            width,
            height,
        },
    )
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
    window
        .set_position(tauri::Position::Physical(tauri::PhysicalPosition { x, y }))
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
            host::orb_drag
        ])
        .run(tauri::generate_context!())
        .expect("error while running Vayu desktop application");
}
