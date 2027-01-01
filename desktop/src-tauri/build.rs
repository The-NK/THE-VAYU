fn main() {
    // Listing commands makes each one need an explicit grant per window.
    let commands = &[
        "preflight_safety_check",
        "check_app_allowed",
        "clamp_orb_position",
        "get_native_capabilities",
        "set_always_on_top",
        "set_orb_position",
        "main_show",
        "pc_status",
        "pc_enable",
        "pc_stop",
        "pc_apps",
        "pc_allow",
        "pc_run",
        "pc_keys",
        "orb_visible",
        "orb_on_top",
        "orb_reset",
        "orb_expand",
        "orb_drag",
        "orb_drag_cancel",
        "orb_nudge",
        "tray_locale",
        "session_save",
        "session_load",
        "session_clear",
    ];
    // Without this, a cached build keeps the previous icon in the exe.
    println!("cargo:rerun-if-changed=icons");
    tauri_build::try_build(
        tauri_build::Attributes::new()
            .app_manifest(tauri_build::AppManifest::new().commands(commands)),
    )
    .expect("failed to run tauri-build");
}
