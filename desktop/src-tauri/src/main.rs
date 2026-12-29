#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod safety;

use safety::{evaluate_desktop_target, DesktopSafetyVerdict};
use serde::Serialize;

#[derive(Serialize)]
struct SafetyCheckResponse {
    allowed: bool,
    category: Option<String>,
    reason: Option<String>,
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

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![preflight_safety_check])
        .run(tauri::generate_context!())
        .expect("error while running Vayu desktop application");
}
