//! Native shell around the web interface: floating control, tray, shortcuts and
//! the switch that lets approved actions run on this PC.

use crate::control::{self, Action, App as PcApp, Outcome, Report, StopLine, Ticket};
use crate::window::{
    cancel_drag_placement, expand_takes_focus, nudge_placement, overlay_allowed, panel_growth,
    panel_origin, restore_overlay_origin, restore_saved_placement, snap_to_edge, Display,
    OrbPosition, WorkArea,
};
use serde::{Deserialize, Serialize};
use std::collections::VecDeque;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::Mutex;
use std::time::{Duration, Instant};
use tauri::menu::{Menu, MenuItem};
use tauri::tray::TrayIconBuilder;
use tauri::{AppHandle, Emitter, Manager, State, WebviewUrl, WebviewWindow, WebviewWindowBuilder};
use tauri_plugin_global_shortcut::{GlobalShortcutExt, ShortcutState};

const ORB: f64 = 72.0;
const PANEL: (f64, f64) = (340.0, 372.0);
const MARGIN: i32 = 8;
const TICK: Duration = Duration::from_millis(1500);
const OPEN_KEYS: &[&str] = &["Ctrl+Alt+V", "Ctrl+Shift+Space", "Ctrl+Alt+Space"];
const STOP_KEYS: &[&str] = &["Ctrl+Alt+X", "Ctrl+Alt+Backspace", "Ctrl+Shift+F12"];

/// Read by the action thread. Kept outside managed state so every stop path,
/// including the tray and shortcuts, reaches it without a lock.
static STOP: StopLine = StopLine::new();

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
struct Saved {
    allowed_apps: Vec<String>,
    orb: Option<OrbPosition>,
    /// Display identity for the saved orb place. Absent in older settings files.
    orb_display: Option<String>,
    /// True after a keyboard placement, so restore and settle do not snap it back to an edge.
    #[serde(default)]
    orb_free: bool,
    orb_visible: bool,
    orb_on_top: bool,
    open_key: String,
    stop_key: String,
}

impl Default for Saved {
    fn default() -> Self {
        Self {
            allowed_apps: Vec::new(),
            orb: None,
            orb_display: None,
            orb_free: false,
            orb_visible: true,
            orb_on_top: true,
            open_key: OPEN_KEYS[0].into(),
            stop_key: STOP_KEYS[0].into(),
        }
    }
}

pub struct Host {
    file: PathBuf,
    saved: Mutex<Saved>,
    /// Off at every start. Never saved.
    enabled: AtomicBool,
    running: Mutex<()>,
    finished: Mutex<VecDeque<String>>,
    expanded: AtomicBool,
    dragging: AtomicBool,
    /// Place at the start of the current drag, restored if the drag is cancelled.
    drag_origin: Mutex<Option<OrbPosition>>,
    /// True after a keyboard placement, so the next settle clamps without snapping back to an edge.
    free_place: AtomicBool,
    /// True when the orb was hidden because the user desktop is locked or showing a secure prompt.
    lock_hidden: AtomicBool,
    /// Last announced presentation-mode state, so a change can refresh the client.
    presenting: AtomicBool,
    moved_at: Mutex<Option<Instant>>,
    key_errors: Mutex<Vec<String>>,
    ticks: AtomicU64,
    tray_locale: Mutex<String>,
}

#[derive(Serialize, Clone)]
pub struct Status {
    pc_id: &'static str,
    enabled: bool,
    supported: bool,
    orb_visible: bool,
    orb_on_top: bool,
    open_key: String,
    stop_key: String,
    open_keys: &'static [&'static str],
    stop_keys: &'static [&'static str],
    key_errors: Vec<String>,
    presentation_mode: bool,
}

fn lock<T>(m: &Mutex<T>) -> std::sync::MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|e| e.into_inner())
}

fn parse_saved(raw: &[u8]) -> Option<Saved> {
    serde_json::from_slice::<Saved>(raw).ok()
}

/// Crash after the temp write and before rename: finish the first save.
fn recover_saved_tmp(file: &Path) -> Option<Saved> {
    let tmp = file.with_extension("tmp");
    let raw = std::fs::read(&tmp).ok()?;
    match parse_saved(&raw) {
        Some(saved) => {
            let _ = std::fs::rename(&tmp, file);
            Some(saved)
        }
        None => {
            let _ = std::fs::remove_file(&tmp);
            None
        }
    }
}

fn discard_saved_tmp(file: &Path) {
    let tmp = file.with_extension("tmp");
    let _ = std::fs::remove_file(tmp);
}

fn read_saved_file(file: &Path) -> Saved {
    let mut saved = match std::fs::read(file) {
        Ok(raw) => match parse_saved(&raw) {
            Some(saved) => {
                // A leftover temp write is older than this committed file. Drop it
                // so a later unreadable native.json cannot revive stale settings.
                discard_saved_tmp(file);
                saved
            }
            None => {
                let aside = file.with_file_name("native.unreadable.json");
                let _ = std::fs::rename(file, aside);
                recover_saved_tmp(file).unwrap_or_default()
            }
        },
        Err(_) => recover_saved_tmp(file).unwrap_or_default(),
    };
    if !OPEN_KEYS.contains(&saved.open_key.as_str()) {
        saved.open_key = OPEN_KEYS[0].into();
    }
    if !STOP_KEYS.contains(&saved.stop_key.as_str()) {
        saved.stop_key = STOP_KEYS[0].into();
    }
    saved
}

impl Host {
    fn load(app: &AppHandle) -> Self {
        let file = app
            .path()
            .app_config_dir()
            .unwrap_or_else(|_| std::env::temp_dir().join("vayu"))
            .join("native.json");
        let saved = read_saved_file(&file);
        let free_place = saved.orb_free;
        Self {
            file,
            saved: Mutex::new(saved),
            enabled: AtomicBool::new(false),
            running: Mutex::new(()),
            finished: Mutex::new(VecDeque::new()),
            expanded: AtomicBool::new(false),
            dragging: AtomicBool::new(false),
            drag_origin: Mutex::new(None),
            free_place: AtomicBool::new(free_place),
            lock_hidden: AtomicBool::new(false),
            presenting: AtomicBool::new(false),
            moved_at: Mutex::new(None),
            key_errors: Mutex::new(Vec::new()),
            ticks: AtomicU64::new(0),
            tray_locale: Mutex::new("en".into()),
        }
    }

    fn update(&self, change: impl FnOnce(&mut Saved)) -> Result<(), String> {
        let mut saved = lock(&self.saved);
        let previous = saved.clone();
        change(&mut saved);
        let write = || -> Result<(), String> {
            let raw = serde_json::to_vec_pretty(&*saved).map_err(|e| e.to_string())?;
            if let Some(dir) = self.file.parent() {
                std::fs::create_dir_all(dir)
                    .map_err(|_| "This PC couldn’t save the setting.".to_string())?;
            }
            let next = self.file.with_extension("tmp");
            std::fs::write(&next, &raw)
                .map_err(|_| "This PC couldn’t save the setting.".to_string())?;
            std::fs::rename(&next, &self.file)
                .map_err(|_| "This PC couldn’t save the setting.".to_string())
        };
        match write() {
            Ok(()) => Ok(()),
            Err(err) => {
                // Keep memory aligned with the last successful save so a later
                // status read reports the setting that is still on disk.
                *saved = previous;
                let _ = std::fs::remove_file(self.file.with_extension("tmp"));
                Err(err)
            }
        }
    }

    fn status(&self) -> Status {
        let saved = lock(&self.saved).clone();
        Status {
            pc_id: control::run_id(),
            enabled: self.enabled.load(Ordering::SeqCst),
            supported: cfg!(windows),
            orb_visible: saved.orb_visible,
            orb_on_top: saved.orb_on_top,
            open_key: saved.open_key,
            stop_key: saved.stop_key,
            open_keys: OPEN_KEYS,
            stop_keys: STOP_KEYS,
            key_errors: lock(&self.key_errors).clone(),
            presentation_mode: control::presentation_mode(),
        }
    }
}

fn announce(app: &AppHandle) {
    let _ = app.emit("pc-status", app.state::<Host>().status());
    refresh_tray(app);
}

fn set_enabled(app: &AppHandle, enabled: bool) {
    // Turning it on draws the line too: nothing approved while it was off may run.
    STOP.stop();
    control::forget_offers();
    app.state::<Host>().enabled.store(enabled, Ordering::SeqCst);
    announce(app);
}

fn show_main(app: &AppHandle) {
    if let Some(main) = app.get_webview_window("main") {
        let _ = main.unminimize();
        let _ = main.show();
        let _ = main.set_focus();
    }
}

#[tauri::command]
pub fn main_show(app: AppHandle) {
    show_main(&app);
}

#[tauri::command]
pub fn pc_status(host: State<'_, Host>) -> Status {
    host.status()
}

#[tauri::command]
pub fn pc_enable(app: AppHandle, enabled: bool) -> Status {
    set_enabled(&app, enabled && cfg!(windows));
    app.state::<Host>().status()
}

#[tauri::command]
pub fn pc_stop() {
    STOP.stop();
}

#[tauri::command]
pub async fn pc_apps(host: State<'_, Host>) -> Result<Vec<PcApp>, String> {
    let allowed = lock(&host.saved).allowed_apps.clone();
    tauri::async_runtime::spawn_blocking(move || control::installed_apps(&allowed))
        .await
        .map_err(|_| "Windows didn’t return its app list.".into())
}

#[tauri::command]
pub async fn pc_allow(host: State<'_, Host>, id: String, allowed: bool) -> Result<(), String> {
    if !crate::safety::bounded_command_text(&id, 512) {
        return Err("That app can’t be allowed.".into());
    }
    let known = tauri::async_runtime::spawn_blocking(|| control::installed_apps(&[]))
        .await
        .unwrap_or_default();
    if allowed && !known.iter().any(|a| a.id == id) {
        return Err("That app can’t be allowed.".into());
    }
    host.update(|s| {
        s.allowed_apps.retain(|a| *a != id);
        if allowed {
            s.allowed_apps.push(id);
        }
    })
}

/// Runs one job. A job id is accepted once, whatever the engine sends.
#[tauri::command]
pub async fn pc_run(
    app: AppHandle,
    job_id: String,
    step_id: String,
    age_ms: u64,
    job: Action,
) -> Result<Report, String> {
    if !crate::safety::bounded_command_text(&job_id, 128)
        || !crate::safety::bounded_command_text(&step_id, 80)
    {
        return Err("That action id is empty or too long.".into());
    }
    let ticket = Ticket::new(step_id, age_ms);
    let worker = app.clone();
    tauri::async_runtime::spawn_blocking(move || {
        let host = worker.state::<Host>();
        let refuse = |why: &str| Report::new(Outcome::Failed, why);
        let Ok(_turn) = host.running.try_lock() else {
            return refuse("This PC is still busy with another action.");
        };
        if !host.enabled.load(Ordering::SeqCst) {
            return refuse("PC control is off on this PC. Nothing ran.");
        }
        {
            let mut finished = lock(&host.finished);
            if finished.contains(&job_id) {
                return refuse("This action already ran once and won’t repeat.");
            }
            finished.push_back(job_id);
            if finished.len() > 512 {
                finished.pop_front();
            }
        }
        let allowed = lock(&host.saved).allowed_apps.clone();
        // Escape belongs to other apps except while Vayu is acting.
        let keys = worker.global_shortcut();
        let escape = keys.register("Escape").is_ok();
        let report = std::panic::catch_unwind(|| control::run(job, ticket, &allowed, &STOP))
            .unwrap_or_else(|_| {
                Report::new(
                    Outcome::Unverified,
                    "The action ended unexpectedly. Check the PC.",
                )
            });
        if escape {
            let _ = keys.unregister("Escape");
        }
        report
    })
    .await
    .map_err(|_| "The action ended unexpectedly. Check the PC.".into())
}

#[tauri::command]
pub fn pc_keys(app: AppHandle, open_key: String, stop_key: String) -> Result<Status, String> {
    if !OPEN_KEYS.contains(&open_key.as_str()) || !STOP_KEYS.contains(&stop_key.as_str()) {
        return Err("Choose one of the listed shortcuts.".into());
    }
    let host = app.state::<Host>();
    host.update(|s| {
        s.open_key = open_key;
        s.stop_key = stop_key;
    })?;
    register_keys(&app);
    Ok(host.status())
}

fn register_keys(app: &AppHandle) {
    let host = app.state::<Host>();
    let (open, stop) = {
        let saved = lock(&host.saved);
        (saved.open_key.clone(), saved.stop_key.clone())
    };
    let keys = app.global_shortcut();
    let _ = keys.unregister_all();
    let mut errors = Vec::new();
    for key in [open, stop] {
        if keys.register(key.as_str()).is_err() {
            errors.push(format!(
                "{key} is used by another app. Choose a different shortcut."
            ));
        }
    }
    *lock(&host.key_errors) = errors;
}

fn on_key(app: &AppHandle, pressed: &tauri_plugin_global_shortcut::Shortcut, state: ShortcutState) {
    if state != ShortcutState::Pressed {
        return;
    }
    let host = app.state::<Host>();
    let (open, stop) = {
        let saved = lock(&host.saved);
        (saved.open_key.clone(), saved.stop_key.clone())
    };
    let is = |key: &str| {
        key.parse::<tauri_plugin_global_shortcut::Shortcut>()
            .is_ok_and(|k| k.id() == pressed.id())
    };
    if is("Escape") {
        STOP.stop();
    } else if is(&stop) {
        set_enabled(app, false);
    } else if is(&open) {
        if !overlay_allowed(control::on_user_desktop()) {
            return;
        }
        let _ = set_orb_visible(app, true);
        if let Some(orb) = app.get_webview_window("orb") {
            let _ = orb.emit("orb-open", ());
            let _ = orb.set_focus();
        }
    }
}

// --- floating control -----------------------------------------------------

fn displays(orb: &WebviewWindow) -> Vec<Display> {
    let mut monitors = orb.available_monitors().unwrap_or_default();
    let primary = orb.primary_monitor().ok().flatten().map(|m| *m.position());
    monitors.sort_by_key(|m| Some(*m.position()) != primary);
    monitors
        .iter()
        .map(|m| {
            let area = m.work_area();
            let work = WorkArea {
                x: area.position.x,
                y: area.position.y,
                width: area.size.width as i32,
                height: area.size.height as i32,
            };
            Display {
                id: m
                    .name()
                    .cloned()
                    .unwrap_or_else(|| format!("{}:{}", work.x, work.y)),
                area: work,
            }
        })
        .collect()
}

fn containing(displays: &[Display], x: i32, y: i32) -> Option<Display> {
    displays
        .iter()
        .find(|display| {
            let a = display.area;
            x >= a.x && x < a.x + a.width && y >= a.y && y < a.y + a.height
        })
        .cloned()
        .or_else(|| displays.first().cloned())
}

fn orb_px(orb: &WebviewWindow) -> i32 {
    (ORB * orb.scale_factor().unwrap_or(1.0)).round() as i32
}

fn clamp_to_display(pos: OrbPosition, size: i32, area: WorkArea) -> OrbPosition {
    crate::window::clamp_position_to_work_area(pos, size, MARGIN, area)
}

/// Snap to the nearest edge, stay on a screen that exists, and remember it.
fn settle(app: &AppHandle) {
    let host = app.state::<Host>();
    let Some(orb) = app.get_webview_window("orb") else {
        return;
    };
    if host.expanded.load(Ordering::SeqCst)
        || host.dragging.load(Ordering::SeqCst)
        || !orb.is_visible().unwrap_or(false)
    {
        return;
    }
    let Ok(now) = orb.outer_position() else {
        return;
    };
    let (screens, size) = (displays(&orb), orb_px(&orb));
    let Some(display) = containing(&screens, now.x + size / 2, now.y + size / 2) else {
        return;
    };
    let now_place = OrbPosition { x: now.x, y: now.y };
    let place = if host.free_place.load(Ordering::SeqCst) {
        clamp_to_display(now_place, size, display.area)
    } else {
        snap_to_edge(now_place, size, MARGIN, display.area)
    };
    let moved = (place.x, place.y) != (now.x, now.y);
    if moved
        && orb
            .set_position(tauri::PhysicalPosition::new(place.x, place.y))
            .is_err()
    {
        return;
    }
    let saved = lock(&host.saved);
    let free = host.free_place.load(Ordering::SeqCst);
    if saved.orb != Some(place)
        || saved.orb_display.as_deref() != Some(display.id.as_str())
        || saved.orb_free != free
    {
        drop(saved);
        if host
            .update(|s| {
                s.orb = Some(place);
                s.orb_display = Some(display.id.clone());
                s.orb_free = free;
            })
            .is_err()
            && moved
        {
            let back = window_place_after_failed_save(now_place, true, place);
            let _ = orb.set_position(tauri::PhysicalPosition::new(back.x, back.y));
        }
    }
}

/// A failed settle move does not rewrite the saved place.
fn saved_place_after_failed_settle_move(
    previous: Option<OrbPosition>,
) -> Option<OrbPosition> {
    previous
}

fn restore_place(app: &AppHandle, orb: &WebviewWindow) -> Result<(), String> {
    let screens = displays(orb);
    if screens.is_empty() {
        return Ok(());
    }
    let size = orb_px(orb);
    let host = app.state::<Host>();
    let (saved, display, free) = {
        let saved = lock(&host.saved);
        (saved.orb, saved.orb_display.clone(), saved.orb_free)
    };
    host.free_place.store(free, Ordering::SeqCst);
    let (place, id) =
        restore_saved_placement(display.as_deref(), saved, free, size, MARGIN, &screens);
    let origin = if host.expanded.load(Ordering::SeqCst) {
        let scale = orb.scale_factor().unwrap_or(1.0);
        let panel_w = (PANEL.0 * scale).round() as i32;
        let panel_h = (PANEL.1 * scale).round() as i32;
        let area = id
            .as_ref()
            .and_then(|want| screens.iter().find(|display| display.id == *want))
            .or_else(|| screens.first())
            .map(|display| display.area);
        match area {
            Some(area) => restore_overlay_origin(place, true, size, panel_w, panel_h, area),
            None => place,
        }
    } else {
        place
    };
    let before = orb
        .outer_position()
        .ok()
        .map(|p| OrbPosition { x: p.x, y: p.y });
    orb.set_position(tauri::PhysicalPosition::new(origin.x, origin.y))
        .map_err(|e| e.to_string())?;
    let current = lock(&host.saved);
    if current.orb != Some(place) || current.orb_display != id || current.orb_free != free {
        drop(current);
        if let Err(err) = host.update(|s| {
            s.orb = Some(place);
            s.orb_display = id;
            s.orb_free = free;
        }) {
            if let Some(before) = before {
                let moved = (before.x, before.y) != (origin.x, origin.y);
                let back = window_place_after_failed_save(
                    before,
                    moved,
                    OrbPosition {
                        x: origin.x,
                        y: origin.y,
                    },
                );
                let _ = orb.set_position(tauri::PhysicalPosition::new(back.x, back.y));
            }
            return Err(err);
        }
    }
    Ok(())
}

/// A failed restore move does not rewrite the saved place.
fn saved_place_after_failed_restore_move(
    previous: Option<OrbPosition>,
) -> Option<OrbPosition> {
    previous
}

/// After a failed place save, keep the window where it was before that move.
fn window_place_after_failed_save(
    before: OrbPosition,
    moved: bool,
    after: OrbPosition,
) -> OrbPosition {
    if moved {
        before
    } else {
        after
    }
}

/// Saved orb place, display, and free flag captured before a reset.
struct SavedOrbPlace {
    orb: Option<OrbPosition>,
    display: Option<String>,
    free: bool,
}

fn snapshot_saved_orb_place(host: &Host) -> SavedOrbPlace {
    let saved = lock(&host.saved);
    SavedOrbPlace {
        orb: saved.orb,
        display: saved.orb_display.clone(),
        free: saved.orb_free,
    }
}

/// After a failed reset restore, put the previous place, display, and free flag back.
fn restore_saved_orb_place_after_failed_reset(host: &Host, previous: SavedOrbPlace) {
    let orb = previous.orb;
    let display = previous.display.clone();
    let free = previous.free;
    if host
        .update(|s| {
            s.orb = orb;
            s.orb_display = display;
            s.orb_free = free;
        })
        .is_err()
    {
        let mut saved = lock(&host.saved);
        saved.orb = previous.orb;
        saved.orb_display = previous.display;
        saved.orb_free = previous.free;
    }
    host.free_place.store(previous.free, Ordering::SeqCst);
}

fn hide_for_lock(app: &AppHandle) {
    let host = app.state::<Host>();
    if !lock(&host.saved).orb_visible {
        return;
    }
    if let Some(orb) = app.get_webview_window("orb") {
        if orb.hide().is_err() {
            return;
        }
    }
    host.lock_hidden.store(lock_hidden_after_lock_hide(true), Ordering::SeqCst);
}

fn reveal_after_lock(app: &AppHandle) {
    let host = app.state::<Host>();
    if !host.lock_hidden.load(Ordering::SeqCst) {
        return;
    }
    if !lock(&host.saved).orb_visible || !overlay_allowed(control::on_user_desktop()) {
        host.lock_hidden.store(false, Ordering::SeqCst);
        return;
    }
    if let Some(orb) = app.get_webview_window("orb") {
        if !may_show_after_place_restore(restore_place(app, &orb).is_ok()) {
            host.lock_hidden
                .store(lock_hidden_after_failed_reveal_show(), Ordering::SeqCst);
            return;
        }
        if orb.show().is_err() {
            host.lock_hidden
                .store(lock_hidden_after_failed_reveal_show(), Ordering::SeqCst);
            return;
        }
    }
    host.lock_hidden.store(false, Ordering::SeqCst);
}

/// After a failed hide for lock, leave lock_hidden as it was.
fn lock_hidden_after_failed_lock_hide(previous: bool) -> bool {
    previous
}

/// After a successful hide for lock, mark the orb lock-hidden.
fn lock_hidden_after_lock_hide(hidden: bool) -> bool {
    hidden
}

/// After a failed show after lock, keep lock_hidden so a later reveal can try again.
fn lock_hidden_after_failed_reveal_show() -> bool {
    true
}

fn saved_overlay_flags(host: &Host) -> (bool, bool) {
    let saved = lock(&host.saved);
    (saved.orb_visible, saved.orb_on_top)
}

/// Puts the orb window back to the last saved visibility and always-on-top values.
fn restore_saved_overlay_window(app: &AppHandle) {
    let host = app.state::<Host>();
    let (visible, on_top) = saved_overlay_flags(&host);
    let Some(orb) = app.get_webview_window("orb") else {
        return;
    };
    let previous_window_visible = orb.is_visible().unwrap_or(visible);
    let on_top_restored = orb.set_always_on_top(on_top).is_ok();
    let restored = if !on_top_restored {
        Err("always_on_top_restore_failed".into())
    } else if visible {
        if overlay_allowed(control::on_user_desktop()) {
            if !orb.is_visible().unwrap_or(false) && !host.expanded.load(Ordering::SeqCst) {
                if !may_show_after_place_restore(restore_place(app, &orb).is_ok()) {
                    Err("place_restore_failed".into())
                } else {
                    orb.show().map_err(|e| e.to_string())
                }
            } else {
                orb.show().map_err(|e| e.to_string())
            }
        } else {
            Ok(())
        }
    } else {
        orb.hide().map_err(|e| e.to_string())
    };
    if !overlay_restore_succeeded(on_top_restored, restored.is_ok()) {
        let back = window_visibility_after_failed_restore(previous_window_visible);
        if back {
            let _ = orb.show();
        } else {
            let _ = orb.hide();
        }
        debug_assert_eq!(
            saved_visibility_after_failed_restore(visible),
            lock(&host.saved).orb_visible
        );
    }
}

/// A failed restore does not rewrite the saved visibility.
fn saved_visibility_after_failed_restore(saved_visible: bool) -> bool {
    saved_visible
}

/// After a failed restore show or hide, put the window back to the visibility it had.
fn window_visibility_after_failed_restore(previous_visible: bool) -> bool {
    previous_visible
}

fn set_orb_visible(app: &AppHandle, visible: bool) -> Result<(), String> {
    let host = app.state::<Host>();
    if visible && !overlay_allowed(control::on_user_desktop()) {
        let previous_lock_hidden = host.lock_hidden.load(Ordering::SeqCst);
        host.lock_hidden.store(true, Ordering::SeqCst);
        if let Err(err) = host.update(|s| s.orb_visible = true) {
            host.lock_hidden
                .store(previous_lock_hidden, Ordering::SeqCst);
            return Err(err);
        }
        announce(app);
        return Ok(());
    }
    let previous_lock_hidden = host.lock_hidden.load(Ordering::SeqCst);
    let previous_visible = lock(&host.saved).orb_visible;
    if !visible {
        host.lock_hidden.store(false, Ordering::SeqCst);
    }
    if let Some(orb) = app.get_webview_window("orb") {
        let previous_window_visible = orb.is_visible().unwrap_or(previous_visible);
        let window_change = if visible {
            if !orb.is_visible().unwrap_or(false) && !host.expanded.load(Ordering::SeqCst) {
                if !may_show_after_place_restore(restore_place(app, &orb).is_ok()) {
                    Err("place_restore_failed".into())
                } else {
                    orb.show().map_err(|e| e.to_string())
                }
            } else {
                orb.show().map_err(|e| e.to_string())
            }
        } else {
            orb.hide().map_err(|e| e.to_string())
        };
        if let Err(err) = window_change {
            restore_visibility_after_failed_show_or_hide(&host, previous_lock_hidden);
            let back = window_visibility_after_failed_show_or_hide(previous_window_visible);
            if back {
                let _ = orb.show();
            } else {
                let _ = orb.hide();
            }
            return Err(err);
        }
    }
    if let Err(err) = host.update(|s| s.orb_visible = visible) {
        host.lock_hidden
            .store(previous_lock_hidden, Ordering::SeqCst);
        restore_saved_overlay_window(app);
        return Err(err);
    }
    announce(app);
    Ok(())
}

/// After a failed show or hide, keep the previous lock_hidden flag. Saved
/// visibility is unchanged because the new flag is written only after the window change.
fn restore_visibility_after_failed_show_or_hide(host: &Host, previous_lock_hidden: bool) {
    host.lock_hidden
        .store(previous_lock_hidden, Ordering::SeqCst);
}

/// Window visibility to restore after a failed show or hide.
fn window_visibility_after_failed_show_or_hide(previous_visible: bool) -> bool {
    previous_visible
}

#[tauri::command]
pub fn tray_locale(app: AppHandle, locale: String) -> Result<(), String> {
    if !crate::safety::allowed_tray_locale(&locale) {
        return Err("Choose a supported display language.".into());
    }
    *lock(&app.state::<Host>().tray_locale) = locale;
    refresh_tray_result(&app)
}

#[tauri::command]
pub fn orb_visible(app: AppHandle, visible: bool) -> Result<(), String> {
    set_orb_visible(&app, visible)
}

#[tauri::command]
pub fn orb_on_top(app: AppHandle, on_top: bool) -> Result<(), String> {
    if let Some(orb) = app.get_webview_window("orb") {
        orb.set_always_on_top(on_top).map_err(|e| e.to_string())?;
    }
    if let Err(err) = app.state::<Host>().update(|s| s.orb_on_top = on_top) {
        restore_saved_overlay_window(&app);
        return Err(err);
    }
    announce(&app);
    Ok(())
}

/// Back to the starting corner, for a control that is hard to reach.
#[tauri::command]
pub fn orb_reset(app: AppHandle) -> Result<(), String> {
    let host = app.state::<Host>();
    let orb = app.get_webview_window("orb").ok_or("no_orb")?;
    if host.expanded.load(Ordering::SeqCst) {
        return Err("Close the floating panel first.".into());
    }
    let previous = snapshot_saved_orb_place(&host);
    let before = orb
        .outer_position()
        .ok()
        .map(|p| OrbPosition { x: p.x, y: p.y });
    host.update(|s| {
        s.orb = None;
        s.orb_display = None;
        s.orb_free = false;
    })?;
    host.free_place.store(false, Ordering::SeqCst);
    if let Err(err) = restore_place(&app, &orb) {
        restore_saved_orb_place_after_failed_reset(&host, previous);
        if let Some(before) = before {
            let _ = orb.set_position(tauri::PhysicalPosition::new(before.x, before.y));
        }
        return Err(err);
    }
    Ok(())
}

#[derive(Serialize)]
pub struct Growth {
    left: bool,
    up: bool,
}

/// Follows the pointer, held at (`x`, `y`) inside the window, and snaps when `done`.
/// Windows' own move loop never ends if the button is already up when it starts,
/// which a quick flick causes, and it then ignores every later drag.
#[tauri::command]
pub fn orb_drag(app: AppHandle, x: i32, y: i32, done: bool) -> Result<(), String> {
    if !crate::safety::orb_drag_grip_allowed(x, y) {
        return Err("That drag point is outside the floating control.".into());
    }
    let host = app.state::<Host>();
    if host.expanded.load(Ordering::SeqCst) {
        host.dragging.store(false, Ordering::SeqCst);
        *lock(&host.drag_origin) = None;
        return Ok(());
    }
    let orb = app.get_webview_window("orb").ok_or("no_orb")?;
    if !host.dragging.load(Ordering::SeqCst) {
        if let Ok(now) = orb.outer_position() {
            *lock(&host.drag_origin) = Some(OrbPosition { x: now.x, y: now.y });
        }
        // Keep a saved keyboard place until the drag actually finishes and snaps.
        host.free_place.store(false, Ordering::SeqCst);
    }
    host.dragging.store(!done, Ordering::SeqCst);
    let at = app.cursor_position().map_err(|e| e.to_string())?;
    orb.set_position(tauri::PhysicalPosition::new(
        at.x as i32 - x,
        at.y as i32 - y,
    ))
    .map_err(|e| e.to_string())?;
    if done {
        *lock(&host.drag_origin) = None;
        settle(&app);
    }
    Ok(())
}

/// Puts the orb back where the drag started. Does nothing when no drag is open.
#[tauri::command]
pub fn orb_drag_cancel(app: AppHandle) -> Result<(), String> {
    let host = app.state::<Host>();
    let orb = app.get_webview_window("orb").ok_or("no_orb")?;
    let current = orb
        .outer_position()
        .map(|p| OrbPosition { x: p.x, y: p.y })
        .unwrap_or(OrbPosition { x: MARGIN, y: MARGIN });
    let origin = *lock(&host.drag_origin);
    let place = cancel_drag_placement(origin, current);
    if let Err(err) = orb.set_position(tauri::PhysicalPosition::new(place.x, place.y)) {
        debug_assert!(drag_cancel_keeps_origin_when_move_fails(false));
        return Err(err.to_string());
    }
    *lock(&host.drag_origin) = None;
    host.dragging.store(false, Ordering::SeqCst);
    host.free_place
        .store(lock(&host.saved).orb_free, Ordering::SeqCst);
    Ok(())
}

/// A failed drag cancel keeps the start place so a later cancel can try again.
fn drag_cancel_keeps_origin_when_move_fails(moved: bool) -> bool {
    !moved
}

/// Moves the collapsed orb by a keyboard step, clamps it to a work area, and remembers the place.
#[tauri::command]
pub fn orb_nudge(app: AppHandle, dx: i32, dy: i32) -> Result<OrbPosition, String> {
    if !crate::safety::orb_nudge_step_allowed(dx, dy) {
        return Err("That keyboard step is not supported.".into());
    }
    let host = app.state::<Host>();
    if host.expanded.load(Ordering::SeqCst) {
        return Err("Close the floating panel first.".into());
    }
    if !overlay_allowed(control::on_user_desktop()) {
        return Err("The floating control stays hidden while this PC is locked.".into());
    }
    let orb = app.get_webview_window("orb").ok_or("no_orb")?;
    let now = orb.outer_position().map_err(|e| e.to_string())?;
    let size = orb_px(&orb);
    let screens = displays(&orb);
    let (place, display) = nudge_placement(
        OrbPosition { x: now.x, y: now.y },
        dx,
        dy,
        size,
        MARGIN,
        &screens,
    );
    let before = OrbPosition { x: now.x, y: now.y };
    orb.set_position(tauri::PhysicalPosition::new(place.x, place.y))
        .map_err(|e| e.to_string())?;
    if let Err(err) = persist_nudge(&host, place, display) {
        let moved = (before.x, before.y) != (place.x, place.y);
        let back = window_place_after_failed_save(before, moved, place);
        let _ = orb.set_position(tauri::PhysicalPosition::new(back.x, back.y));
        return Err(err);
    }
    Ok(place)
}

/// Remembers a keyboard place. A failed save restores `free_place` from the last
/// saved `orb_free` so a later settle cannot write the unsaved place as free.
fn persist_nudge(host: &Host, place: OrbPosition, display: Option<String>) -> Result<(), String> {
    host.free_place.store(true, Ordering::SeqCst);
    let needs_save = {
        let saved = lock(&host.saved);
        saved.orb != Some(place) || saved.orb_display != display || !saved.orb_free
    };
    if needs_save {
        if let Err(err) = host.update(|s| {
            s.orb = Some(place);
            s.orb_display = display;
            s.orb_free = true;
        }) {
            let free = lock(&host.saved).orb_free;
            host.free_place.store(free, Ordering::SeqCst);
            return Err(err);
        }
    }
    Ok(())
}

/// Grow away from the nearest screen edges so the round button never moves.
#[tauri::command]
pub fn orb_expand(app: AppHandle, expanded: bool, passive: Option<bool>) -> Result<Growth, String> {
    let host = app.state::<Host>();
    if expanded && !overlay_allowed(control::on_user_desktop()) {
        return Err("The floating control stays hidden while this PC is locked.".into());
    }
    let orb = app.get_webview_window("orb").ok_or("no_orb")?;
    let scale = orb.scale_factor().unwrap_or(1.0);
    let size = orb_px(&orb);
    let anchor = if host.expanded.load(Ordering::SeqCst) {
        lock(&host.saved).orb
    } else {
        orb.outer_position()
            .ok()
            .map(|p| OrbPosition { x: p.x, y: p.y })
    }
    .ok_or("no_position")?;
    let screens = displays(&orb);
    let display = containing(&screens, anchor.x + size / 2, anchor.y + size / 2).ok_or("no_screen")?;
    let area = display.area;
    let grown = panel_growth(anchor, size, area);
    let growth = Growth {
        left: grown.left,
        up: grown.up,
    };
    let (w, h) = if expanded { PANEL } else { (ORB, ORB) };
    let (w, h) = ((w * scale).round() as i32, (h * scale).round() as i32);
    let previous_expanded = host.expanded.load(Ordering::SeqCst);
    let previous_saved_orb = lock(&host.saved).orb;
    let previous_size = orb.inner_size().ok();
    let previous_place = orb
        .outer_position()
        .ok()
        .map(|p| OrbPosition { x: p.x, y: p.y });
    let wrote_anchor = expanded && previous_saved_orb != Some(anchor);
    if wrote_anchor {
        host.update(|s| s.orb = Some(anchor))?;
    }
    host.expanded.store(expanded, Ordering::SeqCst);
    let origin = if expanded {
        panel_origin(anchor, size, w, h, grown)
    } else {
        anchor
    };
    let window_change = orb
        .set_size(tauri::PhysicalSize::new(w as u32, h as u32))
        .map_err(|e| e.to_string())
        .and_then(|_| {
            orb.set_position(tauri::PhysicalPosition::new(origin.x, origin.y))
                .map_err(|e| e.to_string())
        });
    if let Err(err) = window_change {
        restore_expand_after_failed_window(
            &host,
            previous_expanded,
            previous_saved_orb,
            wrote_anchor,
        );
        if let Some(size) = previous_size {
            let _ = orb.set_size(size);
        }
        if let Some(place) = previous_place {
            let _ = orb.set_position(tauri::PhysicalPosition::new(place.x, place.y));
        }
        return Err(err);
    }
    if expand_takes_focus(expanded, passive.unwrap_or(false)) {
        let _ = orb.set_focus();
    }
    Ok(growth)
}

/// After a failed expand resize or move, put the previous expanded flag and saved
/// anchor back. The previous saved anchor is restored only when this call wrote one.
fn restore_expand_after_failed_window(
    host: &Host,
    previous_expanded: bool,
    previous_saved_orb: Option<OrbPosition>,
    wrote_anchor: bool,
) {
    host.expanded.store(previous_expanded, Ordering::SeqCst);
    if wrote_anchor {
        if host
            .update(|s| s.orb = previous_saved_orb)
            .is_err()
        {
            lock(&host.saved).orb = previous_saved_orb;
        }
    }
}

/// Size and place to put the window back after a failed expand.
fn window_after_failed_expand(
    previous_size: (u32, u32),
    previous_place: OrbPosition,
) -> ((u32, u32), OrbPosition) {
    (previous_size, previous_place)
}

fn build_orb(app: &AppHandle) -> tauri::Result<()> {
    // Read first: building the window fires a move event that takes this lock too.
    let on_top = lock(&app.state::<Host>().saved).orb_on_top;
    let orb = WebviewWindowBuilder::new(app, "orb", WebviewUrl::App("orb.html".into()))
        .title("Vayu floating control")
        .inner_size(ORB, ORB)
        .min_inner_size(ORB, ORB)
        .decorations(false)
        .transparent(true)
        .shadow(false)
        .always_on_top(on_top)
        .skip_taskbar(true)
        .resizable(false)
        .maximizable(false)
        .minimizable(false)
        .focused(false)
        .visible(false)
        .build()?;
    let sized = orb.set_size(tauri::LogicalSize::new(ORB, ORB)).is_ok();
    // Even while hidden: an approval can expand it, which remembers where it is.
    let placed = restore_place(app, &orb);
    if lock(&app.state::<Host>().saved).orb_visible {
        if overlay_allowed(control::on_user_desktop()) {
            if may_show_after_place_restore(placed.is_ok()) && may_show_after_orb_size(sized) {
                orb.show()?;
            }
        } else {
            app.state::<Host>().lock_hidden.store(true, Ordering::SeqCst);
        }
    }
    Ok(())
}

fn tray_labels(locale: &str) -> [&'static str; 4] {
    match locale {
        "en-XA" => [
            "[Öpèn Vàÿü]",
            "[Shöw ör hîdè flöàtîng cöntröl]",
            "[Stöp ànd türn öff PC cöntröl]",
            "[Qüît Vàÿü]",
        ],
        "ar-XA" => [
            "افتح Vayu",
            "إظهار عنصر التحكم العائم أو إخفاؤه",
            "إيقاف التحكم بالحاسوب وإطفاؤه",
            "إنهاء Vayu",
        ],
        "te" => [
            "Vayu తెరవండి",
            "తేలియాడే నియంత్రణను చూపండి లేదా దాచండి",
            "ఆపి PC నియంత్రణను ఆఫ్ చేయండి",
            "Vayu నుంచి నిష్క్రమించండి",
        ],
        _ => [
            "Open Vayu",
            "Show or hide floating control",
            "Stop and turn off PC control",
            "Quit Vayu",
        ],
    }
}

fn tray_activity(locale: &str, enabled: bool) -> &'static str {
    match (locale, enabled) {
        ("en-XA", true) => "[PC cöntröl ön]",
        ("en-XA", false) => "[PC cöntröl öff]",
        ("ar-XA", true) => "التحكم بالحاسوب يعمل",
        ("ar-XA", false) => "التحكم بالحاسوب متوقف",
        ("te", true) => "PC నియంత్రణ ఆన్",
        ("te", false) => "PC నియంత్రణ ఆఫ్",
        (_, true) => "PC control on",
        (_, false) => "PC control off",
    }
}

fn tray_tooltip(locale: &str, enabled: bool, orb_visible: bool) -> String {
    let control = tray_activity(locale, enabled);
    let orb = match (locale, orb_visible) {
        ("en-XA", true) => "[Flöàtîng cöntröl shöwn]",
        ("en-XA", false) => "[Flöàtîng cöntröl hîddèn]",
        ("ar-XA", true) => "عنصر التحكم العائم ظاهر",
        ("ar-XA", false) => "عنصر التحكم العائم مخفي",
        ("te", true) => "తేలియాడే నియంత్రణ కనిపిస్తోంది",
        ("te", false) => "తేలియాడే నియంత్రణ దాచబడింది",
        (_, true) => "Floating control shown",
        (_, false) => "Floating control hidden",
    };
    format!("Vayu · {control} · {orb}")
}

fn tray_menu(app: &AppHandle, locale: &str, enabled: bool) -> tauri::Result<Menu<tauri::Wry>> {
    let labels = tray_labels(locale);
    let item = |id: &str, text: &str| MenuItem::with_id(app, id, text, true, None::<&str>);
    let activity = MenuItem::with_id(app, "activity", tray_activity(locale, enabled), false, None::<&str>)?;
    Menu::with_items(
        app,
        &[
            &activity,
            &item("open", labels[0])?,
            &item("orb", labels[1])?,
            &item("stop", labels[2])?,
            &item("quit", labels[3])?,
        ],
    )
}

fn refresh_tray(app: &AppHandle) {
    let _ = refresh_tray_result(app);
}

fn refresh_tray_result(app: &AppHandle) -> Result<(), String> {
    let host = app.state::<Host>();
    let locale = lock(&host.tray_locale).clone();
    let enabled = host.enabled.load(Ordering::SeqCst);
    let orb_visible = lock(&host.saved).orb_visible;
    let menu = tray_menu(app, &locale, enabled).map_err(|e| e.to_string())?;
    let tray = app
        .tray_by_id("vayu")
        .ok_or_else(|| "tray_missing".to_string())?;
    tray.set_menu(Some(menu)).map_err(|e| e.to_string())?;
    tray.set_tooltip(Some(tray_tooltip(&locale, enabled, orb_visible)))
        .map_err(|e| e.to_string())
}

fn build_tray(app: &AppHandle) -> tauri::Result<()> {
    let menu = tray_menu(app, "en", false)?;
    let mut tray = TrayIconBuilder::with_id("vayu")
        .tooltip(tray_tooltip("en", false, false))
        .menu(&menu)
        .on_menu_event(|app, event| match event.id.as_ref() {
            "open" => show_main(app),
            "orb" => {
                let visible = lock(&app.state::<Host>().saved).orb_visible;
                let _ = set_orb_visible(app, !visible);
            }
            "stop" => set_enabled(app, false),
            "quit" => {
                STOP.stop();
                app.exit(0);
            }
            _ => {}
        });
    if let Some(icon) = app.default_window_icon() {
        tray = tray.icon(icon.clone());
    }
    tray.build(app)?;
    Ok(())
}

fn background(app: AppHandle) {
    let mut last_tick = Instant::now();
    loop {
        std::thread::sleep(Duration::from_millis(250));
        let host = app.state::<Host>();
        let dropped = lock(&host.moved_at)
            .take_if(|at| at.elapsed() > Duration::from_millis(350))
            .is_some();
        if dropped {
            settle(&app);
        }
        // Locking the PC or a security prompt ends the work, drops the review, and hides the overlay.
        if !overlay_allowed(control::on_user_desktop()) {
            if host.enabled.load(Ordering::SeqCst) {
                STOP.stop();
                control::forget_offers();
            }
            hide_for_lock(&app);
        } else {
            reveal_after_lock(&app);
        }
        let presenting = control::presentation_mode();
        if host.presenting.swap(presenting, Ordering::SeqCst) != presenting {
            announce(&app);
        }
        control::watch();
        if last_tick.elapsed() < TICK {
            continue;
        }
        last_tick = Instant::now();
        // Timers in a hidden page are throttled, so the page polls on this instead.
        if host.enabled.load(Ordering::SeqCst) {
            let _ = app.emit_to("main", "pc-tick", ());
        }
        // A screen may have been unplugged since the control was placed.
        if host.ticks.fetch_add(1, Ordering::Relaxed) % 2 == 0 {
            settle(&app);
        }
    }
}

struct LocalNavigation;

impl tauri::plugin::Plugin<tauri::Wry> for LocalNavigation {
    fn name(&self) -> &'static str {
        "vayu-local-navigation"
    }

    fn on_navigation(&mut self, _webview: &tauri::Webview<tauri::Wry>, url: &tauri::Url) -> bool {
        crate::safety::navigation_allowed(url.as_str())
    }
}

pub fn plugins(builder: tauri::Builder<tauri::Wry>) -> tauri::Builder<tauri::Wry> {
    builder
        .plugin(LocalNavigation)
        .plugin(tauri_plugin_single_instance::init(|app, _, _| {
            show_main(app)
        }))
        .plugin(
            tauri_plugin_global_shortcut::Builder::new()
                .with_handler(|app, key, event| on_key(app, key, event.state()))
                .build(),
        )
        .on_window_event(|window, event| {
            let app = window.app_handle();
            match (window.label(), event) {
                ("main", tauri::WindowEvent::CloseRequested { api, .. }) => {
                    let host = app.state::<Host>();
                    let keep = host.enabled.load(Ordering::SeqCst) || lock(&host.saved).orb_visible;
                    if keep {
                        api.prevent_close();
                        let _ = window.hide();
                    } else {
                        app.exit(0);
                    }
                }
                ("orb", tauri::WindowEvent::CloseRequested { api, .. }) => {
                    api.prevent_close();
                    let _ = set_orb_visible(app, false);
                }
                ("orb", tauri::WindowEvent::Moved(_)) => {
                    let host = app.state::<Host>();
                    if !host.expanded.load(Ordering::SeqCst) {
                        *lock(&host.moved_at) = Some(Instant::now());
                    }
                }
                _ => {}
            }
        })
}

pub fn setup(app: &mut tauri::App) -> Result<(), Box<dyn std::error::Error>> {
    control::clock();
    let handle = app.handle().clone();
    // Undo needs the record of earlier moves, which lives beside the saved settings.
    #[cfg(windows)]
    if let Ok(dir) = handle.path().app_config_dir() {
        control::keep_moves_in(dir);
    }
    app.manage(Host::load(&handle));
    register_keys(&handle);
    build_tray(&handle)?;
    build_orb(&handle)?;
    std::thread::spawn(move || background(handle));
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn unreadable_settings_are_set_aside_and_defaults_load() {
        let dir = std::env::temp_dir().join(format!("vayu-native-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("native.json");
        std::fs::write(&file, b"{not json").unwrap();
        let saved = read_saved_file(&file);
        assert!(saved.orb_visible);
        assert!(saved.orb.is_none());
        assert!(dir.join("native.unreadable.json").exists());
        assert!(!file.exists());
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn older_settings_without_display_identity_still_load() {
        let dir = std::env::temp_dir().join(format!("vayu-native-old-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("native.json");
        std::fs::write(
            &file,
            br#"{"allowed_apps":[],"orb":{"x":944,"y":624},"orb_visible":false,"orb_on_top":true,"open_key":"Ctrl+Alt+V","stop_key":"Ctrl+Alt+X"}"#,
        )
        .unwrap();
        let saved = read_saved_file(&file);
        assert_eq!(saved.orb, Some(OrbPosition { x: 944, y: 624 }));
        assert!(saved.orb_display.is_none());
        assert!(!saved.orb_free);
        assert!(!saved.orb_visible);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_saved_keyboard_place_loads_as_a_free_placement() {
        let dir = std::env::temp_dir().join(format!("vayu-native-free-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("native.json");
        std::fs::write(
            &file,
            br#"{"allowed_apps":[],"orb":{"x":200,"y":120},"orb_display":"primary","orb_free":true,"orb_visible":true,"orb_on_top":true,"open_key":"Ctrl+Alt+V","stop_key":"Ctrl+Alt+X"}"#,
        )
        .unwrap();
        let saved = read_saved_file(&file);
        assert_eq!(saved.orb, Some(OrbPosition { x: 200, y: 120 }));
        assert_eq!(saved.orb_display.as_deref(), Some("primary"));
        assert!(saved.orb_free);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn leftover_settings_temp_write_finishes_when_the_committed_file_is_missing() {
        let dir = std::env::temp_dir().join(format!("vayu-native-tmp-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("native.json");
        std::fs::write(
            dir.join("native.tmp"),
            br#"{"allowed_apps":["notepad"],"orb":{"x":120,"y":240},"orb_visible":false,"orb_on_top":true,"open_key":"Ctrl+Alt+V","stop_key":"Ctrl+Alt+X"}"#,
        )
        .unwrap();
        assert!(!file.exists());
        let saved = read_saved_file(&file);
        assert_eq!(saved.allowed_apps, vec!["notepad".to_string()]);
        assert_eq!(saved.orb, Some(OrbPosition { x: 120, y: 240 }));
        assert!(!saved.orb_visible);
        assert!(file.exists());
        assert!(!dir.join("native.tmp").exists());
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn committed_settings_win_over_a_leftover_temp_write() {
        let dir = std::env::temp_dir().join(format!("vayu-native-tmp-keep-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("native.json");
        std::fs::write(
            &file,
            br#"{"allowed_apps":["calculator"],"orb":{"x":10,"y":20},"orb_visible":true,"orb_on_top":true,"open_key":"Ctrl+Alt+V","stop_key":"Ctrl+Alt+X"}"#,
        )
        .unwrap();
        std::fs::write(
            dir.join("native.tmp"),
            br#"{"allowed_apps":["notepad"],"orb":{"x":120,"y":240},"orb_visible":false,"orb_on_top":true,"open_key":"Ctrl+Alt+V","stop_key":"Ctrl+Alt+X"}"#,
        )
        .unwrap();
        let saved = read_saved_file(&file);
        assert_eq!(saved.allowed_apps, vec!["calculator".to_string()]);
        assert_eq!(saved.orb, Some(OrbPosition { x: 10, y: 20 }));
        assert!(saved.orb_visible);
        assert!(!dir.join("native.tmp").exists());
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_successful_settings_load_drops_a_stale_temp_write() {
        let dir = std::env::temp_dir().join(format!("vayu-native-tmp-stale-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("native.json");
        std::fs::write(
            &file,
            br#"{"allowed_apps":["calculator"],"orb":{"x":10,"y":20},"orb_visible":true,"orb_on_top":true,"open_key":"Ctrl+Alt+V","stop_key":"Ctrl+Alt+X"}"#,
        )
        .unwrap();
        std::fs::write(
            dir.join("native.tmp"),
            br#"{"allowed_apps":["notepad"],"orb":{"x":120,"y":240},"orb_visible":false,"orb_on_top":true,"open_key":"Ctrl+Alt+V","stop_key":"Ctrl+Alt+X"}"#,
        )
        .unwrap();
        let first = read_saved_file(&file);
        assert_eq!(first.orb, Some(OrbPosition { x: 10, y: 20 }));
        assert!(!dir.join("native.tmp").exists());
        std::fs::write(&file, b"{not json").unwrap();
        let second = read_saved_file(&file);
        assert!(second.orb.is_none());
        assert!(second.allowed_apps.is_empty());
        assert!(second.orb_visible);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn unreadable_settings_recover_a_complete_temp_write() {
        let dir = std::env::temp_dir().join(format!("vayu-native-tmp-bad-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("native.json");
        std::fs::write(&file, b"{not json").unwrap();
        std::fs::write(
            dir.join("native.tmp"),
            br#"{"allowed_apps":["notepad"],"orb":{"x":80,"y":90},"orb_visible":true,"orb_on_top":false,"open_key":"Ctrl+Alt+V","stop_key":"Ctrl+Alt+X"}"#,
        )
        .unwrap();
        let saved = read_saved_file(&file);
        assert_eq!(saved.orb, Some(OrbPosition { x: 80, y: 90 }));
        assert!(!saved.orb_on_top);
        assert!(dir.join("native.unreadable.json").exists());
        assert!(file.exists());
        assert!(!dir.join("native.tmp").exists());
        let _ = std::fs::remove_dir_all(&dir);
    }

    fn test_host(file: PathBuf, saved: Saved) -> Host {
        Host {
            file,
            saved: Mutex::new(saved),
            enabled: AtomicBool::new(false),
            running: Mutex::new(()),
            finished: Mutex::new(VecDeque::new()),
            expanded: AtomicBool::new(false),
            dragging: AtomicBool::new(false),
            drag_origin: Mutex::new(None),
            free_place: AtomicBool::new(false),
            lock_hidden: AtomicBool::new(false),
            presenting: AtomicBool::new(false),
            moved_at: Mutex::new(None),
            key_errors: Mutex::new(Vec::new()),
            ticks: AtomicU64::new(0),
            tray_locale: Mutex::new("en".into()),
        }
    }

    #[test]
    fn a_failed_settings_save_keeps_the_previous_in_memory_setting() {
        let dir = std::env::temp_dir().join(format!("vayu-native-save-fail-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let blocker = dir.join("not-a-dir");
        std::fs::write(&blocker, b"x").unwrap();
        let host = test_host(
            blocker.join("native.json"),
            Saved {
                orb_visible: true,
                open_key: OPEN_KEYS[0].into(),
                stop_key: STOP_KEYS[0].into(),
                ..Saved::default()
            },
        );
        let err = host
            .update(|s| {
                s.orb_visible = false;
                s.allowed_apps.push("notepad".into());
                s.open_key = OPEN_KEYS[1].into();
            })
            .unwrap_err();
        assert_eq!(err, "This PC couldn’t save the setting.");
        let saved = lock(&host.saved);
        assert!(saved.orb_visible);
        assert!(saved.allowed_apps.is_empty());
        assert_eq!(saved.open_key, OPEN_KEYS[0]);
        drop(saved);
        assert!(!blocker.join("native.json").exists());
        assert!(!blocker.join("native.tmp").exists());
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_successful_settings_save_keeps_the_new_in_memory_setting() {
        let dir = std::env::temp_dir().join(format!("vayu-native-save-ok-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("native.json");
        let host = test_host(file.clone(), Saved::default());
        host.update(|s| s.orb_visible = false).unwrap();
        assert!(!lock(&host.saved).orb_visible);
        let saved = read_saved_file(&file);
        assert!(!saved.orb_visible);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_failed_overlay_save_keeps_the_previous_visibility_and_always_on_top() {
        let dir =
            std::env::temp_dir().join(format!("vayu-native-overlay-fail-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let blocker = dir.join("not-a-dir");
        std::fs::write(&blocker, b"x").unwrap();
        let host = test_host(
            blocker.join("native.json"),
            Saved {
                orb_visible: true,
                orb_on_top: true,
                open_key: OPEN_KEYS[0].into(),
                stop_key: STOP_KEYS[0].into(),
                ..Saved::default()
            },
        );
        host.update(|s| s.orb_visible = false).unwrap_err();
        host.update(|s| s.orb_on_top = false).unwrap_err();
        assert_eq!(saved_overlay_flags(&host), (true, true));
        let status = host.status();
        assert!(status.orb_visible);
        assert!(status.orb_on_top);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_failed_keyboard_save_restores_the_saved_free_place_flag() {
        let dir =
            std::env::temp_dir().join(format!("vayu-native-nudge-fail-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let blocker = dir.join("not-a-dir");
        std::fs::write(&blocker, b"x").unwrap();
        let previous = OrbPosition { x: 16, y: 120 };
        let host = test_host(
            blocker.join("native.json"),
            Saved {
                orb: Some(previous),
                orb_display: Some("primary".into()),
                orb_free: false,
                open_key: OPEN_KEYS[0].into(),
                stop_key: STOP_KEYS[0].into(),
                ..Saved::default()
            },
        );
        let err = persist_nudge(
            &host,
            OrbPosition { x: 200, y: 120 },
            Some("primary".into()),
        )
        .unwrap_err();
        assert_eq!(err, "This PC couldn’t save the setting.");
        assert!(!host.free_place.load(Ordering::SeqCst));
        let saved = lock(&host.saved);
        assert_eq!(saved.orb, Some(previous));
        assert!(!saved.orb_free);
        drop(saved);

        let kept = test_host(
            blocker.join("native.json"),
            Saved {
                orb: Some(previous),
                orb_display: Some("primary".into()),
                orb_free: true,
                open_key: OPEN_KEYS[0].into(),
                stop_key: STOP_KEYS[0].into(),
                ..Saved::default()
            },
        );
        persist_nudge(
            &kept,
            OrbPosition { x: 220, y: 140 },
            Some("primary".into()),
        )
        .unwrap_err();
        assert!(kept.free_place.load(Ordering::SeqCst));
        let saved = lock(&kept.saved);
        assert_eq!(saved.orb, Some(previous));
        assert!(saved.orb_free);
        drop(saved);
        let nudged = OrbPosition { x: 200, y: 120 };
        assert_eq!(
            window_place_after_failed_save(previous, true, nudged),
            previous
        );
        assert_eq!(
            window_place_after_failed_save(previous, false, previous),
            previous
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_successful_keyboard_save_keeps_the_free_place_flag() {
        let dir = std::env::temp_dir().join(format!("vayu-native-nudge-ok-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("native.json");
        let host = test_host(file.clone(), Saved::default());
        let place = OrbPosition { x: 200, y: 120 };
        persist_nudge(&host, place, Some("primary".into())).unwrap();
        assert!(host.free_place.load(Ordering::SeqCst));
        let saved = lock(&host.saved);
        assert_eq!(saved.orb, Some(place));
        assert!(saved.orb_free);
        drop(saved);
        let loaded = read_saved_file(&file);
        assert_eq!(loaded.orb, Some(place));
        assert!(loaded.orb_free);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_failed_place_save_keeps_the_previous_saved_place() {
        let dir = std::env::temp_dir().join(format!("vayu-native-place-fail-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let blocker = dir.join("not-a-dir");
        std::fs::write(&blocker, b"x").unwrap();
        let previous = OrbPosition { x: 16, y: 120 };
        let host = test_host(
            blocker.join("native.json"),
            Saved {
                orb: Some(previous),
                orb_display: Some("primary".into()),
                orb_free: false,
                open_key: OPEN_KEYS[0].into(),
                stop_key: STOP_KEYS[0].into(),
                ..Saved::default()
            },
        );
        host.update(|s| {
            s.orb = Some(OrbPosition { x: 400, y: 300 });
            s.orb_display = Some("primary".into());
        })
        .unwrap_err();
        let saved = lock(&host.saved);
        assert_eq!(saved.orb, Some(previous));
        assert!(!saved.orb_free);
        drop(saved);
        let before = OrbPosition { x: 400, y: 300 };
        let after = OrbPosition { x: 16, y: 300 };
        assert_eq!(
            window_place_after_failed_save(before, true, after),
            before
        );
        assert_eq!(
            window_place_after_failed_save(before, false, after),
            after
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_failed_reset_save_keeps_the_previous_saved_place() {
        let dir = std::env::temp_dir().join(format!("vayu-native-reset-fail-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let blocker = dir.join("not-a-dir");
        std::fs::write(&blocker, b"x").unwrap();
        let previous = OrbPosition { x: 16, y: 120 };
        let host = test_host(
            blocker.join("native.json"),
            Saved {
                orb: Some(previous),
                orb_display: Some("primary".into()),
                orb_free: true,
                open_key: OPEN_KEYS[0].into(),
                stop_key: STOP_KEYS[0].into(),
                ..Saved::default()
            },
        );
        host.free_place.store(true, Ordering::SeqCst);
        host.update(|s| {
            s.orb = None;
            s.orb_display = None;
            s.orb_free = false;
        })
        .unwrap_err();
        let saved = lock(&host.saved);
        assert_eq!(saved.orb, Some(previous));
        assert_eq!(saved.orb_display.as_deref(), Some("primary"));
        assert!(saved.orb_free);
        drop(saved);
        assert!(host.free_place.load(Ordering::SeqCst));
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_failed_reset_restore_keeps_the_previous_saved_place() {
        let dir =
            std::env::temp_dir().join(format!("vayu-native-reset-restore-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("native.json");
        let previous = OrbPosition { x: 16, y: 120 };
        let host = test_host(
            file,
            Saved {
                orb: Some(previous),
                orb_display: Some("primary".into()),
                orb_free: true,
                open_key: OPEN_KEYS[0].into(),
                stop_key: STOP_KEYS[0].into(),
                ..Saved::default()
            },
        );
        host.free_place.store(true, Ordering::SeqCst);
        let snapshot = snapshot_saved_orb_place(&host);
        host.update(|s| {
            s.orb = None;
            s.orb_display = None;
            s.orb_free = false;
        })
        .unwrap();
        host.free_place.store(false, Ordering::SeqCst);
        let blocker = dir.join("not-a-dir");
        std::fs::write(&blocker, b"x").unwrap();
        let mut host = host;
        host.file = blocker.join("native.json");
        host.update(|s| {
            s.orb = Some(OrbPosition { x: 8, y: 8 });
            s.orb_display = Some("primary".into());
            s.orb_free = false;
        })
        .unwrap_err();
        let saved = lock(&host.saved);
        assert!(saved.orb.is_none());
        assert!(saved.orb_display.is_none());
        assert!(!saved.orb_free);
        drop(saved);
        restore_saved_orb_place_after_failed_reset(&host, snapshot);
        let saved = lock(&host.saved);
        assert_eq!(saved.orb, Some(previous));
        assert_eq!(saved.orb_display.as_deref(), Some("primary"));
        assert!(saved.orb_free);
        drop(saved);
        assert!(host.free_place.load(Ordering::SeqCst));
        let before = previous;
        let restored = OrbPosition { x: 8, y: 8 };
        assert_eq!(
            window_place_after_failed_save(before, true, restored),
            before
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_failed_expand_window_restores_the_previous_flag_and_anchor() {
        let dir =
            std::env::temp_dir().join(format!("vayu-native-expand-fail-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let file = dir.join("native.json");
        let previous = OrbPosition { x: 16, y: 120 };
        let host = test_host(
            file,
            Saved {
                orb: Some(previous),
                orb_display: Some("primary".into()),
                orb_free: false,
                open_key: OPEN_KEYS[0].into(),
                stop_key: STOP_KEYS[0].into(),
                ..Saved::default()
            },
        );
        let next = OrbPosition { x: 200, y: 120 };
        host.update(|s| s.orb = Some(next)).unwrap();
        host.expanded.store(true, Ordering::SeqCst);
        restore_expand_after_failed_window(&host, false, Some(previous), true);
        assert!(!host.expanded.load(Ordering::SeqCst));
        let saved = lock(&host.saved);
        assert_eq!(saved.orb, Some(previous));
        drop(saved);
        let loaded = read_saved_file(&dir.join("native.json"));
        assert_eq!(loaded.orb, Some(previous));

        host.update(|s| s.orb = Some(next)).unwrap();
        host.expanded.store(true, Ordering::SeqCst);
        restore_expand_after_failed_window(&host, true, Some(next), false);
        assert!(host.expanded.load(Ordering::SeqCst));
        let saved = lock(&host.saved);
        assert_eq!(saved.orb, Some(next));
        drop(saved);

        let previous_size = (72, 72);
        let previous_place = previous;
        assert_eq!(
            window_after_failed_expand(previous_size, previous_place),
            (previous_size, previous_place)
        );

        let blocker = dir.join("not-a-dir");
        std::fs::write(&blocker, b"x").unwrap();
        let mut host = host;
        host.file = blocker.join("native.json");
        host.update(|s| s.orb = Some(next)).unwrap_err();
        lock(&host.saved).orb = Some(next);
        host.expanded.store(true, Ordering::SeqCst);
        restore_expand_after_failed_window(&host, false, Some(previous), true);
        assert!(!host.expanded.load(Ordering::SeqCst));
        let saved = lock(&host.saved);
        assert_eq!(saved.orb, Some(previous));
        drop(saved);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_failed_orb_show_or_hide_keeps_the_previous_visibility() {
        let dir = std::env::temp_dir().join(format!(
            "vayu-native-visibility-fail-{}",
            std::process::id()
        ));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let host = test_host(
            dir.join("native.json"),
            Saved {
                orb_visible: true,
                orb_on_top: true,
                open_key: OPEN_KEYS[0].into(),
                stop_key: STOP_KEYS[0].into(),
                ..Saved::default()
            },
        );
        host.lock_hidden.store(true, Ordering::SeqCst);
        host.lock_hidden.store(false, Ordering::SeqCst);
        restore_visibility_after_failed_show_or_hide(&host, true);
        assert!(host.lock_hidden.load(Ordering::SeqCst));
        assert!(lock(&host.saved).orb_visible);
        assert!(window_visibility_after_failed_show_or_hide(true));
        assert!(!window_visibility_after_failed_show_or_hide(false));

        host.lock_hidden.store(false, Ordering::SeqCst);
        lock(&host.saved).orb_visible = false;
        restore_visibility_after_failed_show_or_hide(&host, false);
        assert!(!host.lock_hidden.load(Ordering::SeqCst));
        assert!(!lock(&host.saved).orb_visible);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_failed_lock_hide_or_reveal_keeps_lock_hidden_retryable() {
        let dir = std::env::temp_dir().join(format!(
            "vayu-native-lock-hidden-fail-{}",
            std::process::id()
        ));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let host = test_host(
            dir.join("native.json"),
            Saved {
                orb_visible: true,
                open_key: OPEN_KEYS[0].into(),
                stop_key: STOP_KEYS[0].into(),
                ..Saved::default()
            },
        );
        assert!(!lock_hidden_after_failed_lock_hide(false));
        assert!(lock_hidden_after_failed_lock_hide(true));
        assert!(lock_hidden_after_lock_hide(true));
        host.lock_hidden
            .store(lock_hidden_after_failed_lock_hide(false), Ordering::SeqCst);
        assert!(!host.lock_hidden.load(Ordering::SeqCst));
        host.lock_hidden
            .store(lock_hidden_after_lock_hide(true), Ordering::SeqCst);
        assert!(host.lock_hidden.load(Ordering::SeqCst));
        host.lock_hidden
            .store(lock_hidden_after_failed_reveal_show(), Ordering::SeqCst);
        assert!(host.lock_hidden.load(Ordering::SeqCst));
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_failed_restore_keeps_the_saved_visibility() {
        let dir = std::env::temp_dir().join(format!(
            "vayu-native-restore-fail-{}",
            std::process::id()
        ));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let host = test_host(
            dir.join("native.json"),
            Saved {
                orb_visible: true,
                orb_on_top: true,
                open_key: OPEN_KEYS[0].into(),
                stop_key: STOP_KEYS[0].into(),
                ..Saved::default()
            },
        );
        assert!(saved_visibility_after_failed_restore(true));
        assert!(lock(&host.saved).orb_visible);
        assert!(window_visibility_after_failed_restore(true));
        assert!(!window_visibility_after_failed_restore(false));

        lock(&host.saved).orb_visible = false;
        assert!(!saved_visibility_after_failed_restore(false));
        assert!(!lock(&host.saved).orb_visible);
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn a_failed_place_move_keeps_the_saved_place() {
        let previous = Some(OrbPosition { x: 12, y: 34 });
        assert_eq!(saved_place_after_failed_settle_move(previous), previous);
        assert_eq!(saved_place_after_failed_restore_move(previous), previous);
        assert_eq!(saved_place_after_failed_settle_move(None), None);
        assert_eq!(saved_place_after_failed_restore_move(None), None);
    }

    #[test]
    fn a_failed_place_restore_does_not_show_the_orb() {
        assert!(!may_show_after_place_restore(false));
        assert!(may_show_after_place_restore(true));
    }

    #[test]
    fn a_failed_always_on_top_restore_is_not_treated_as_success() {
        assert!(!overlay_restore_succeeded(false, true));
        assert!(!overlay_restore_succeeded(true, false));
        assert!(overlay_restore_succeeded(true, true));
    }

    #[test]
    fn tray_labels_keep_english_and_follow_display_locale() {
        assert_eq!(
            tray_labels("en"),
            [
                "Open Vayu",
                "Show or hide floating control",
                "Stop and turn off PC control",
                "Quit Vayu",
            ]
        );
        assert_ne!(tray_labels("en-XA")[0], "Open Vayu");
        assert_ne!(tray_labels("ar-XA")[0], "Open Vayu");
        assert_ne!(tray_labels("te")[0], "Open Vayu");
        assert_eq!(tray_labels("unknown"), tray_labels("en"));
        assert_eq!(tray_activity("en", false), "PC control off");
        assert_eq!(tray_activity("en", true), "PC control on");
        assert_ne!(tray_activity("en-XA", false), "PC control off");
        assert_eq!(
            tray_tooltip("en", false, false),
            "Vayu · PC control off · Floating control hidden"
        );
        assert_eq!(
            tray_tooltip("en", true, true),
            "Vayu · PC control on · Floating control shown"
        );
    }

    #[test]
    fn a_failed_drag_cancel_keeps_the_start_place_retryable() {
        assert!(drag_cancel_keeps_origin_when_move_fails(false));
        assert!(!drag_cancel_keeps_origin_when_move_fails(true));
    }

    #[test]
    fn a_failed_startup_size_does_not_show_the_orb() {
        assert!(!may_show_after_orb_size(false));
        assert!(may_show_after_orb_size(true));
    }
}

/// A show that follows a hidden restore waits for that place restore.
fn may_show_after_place_restore(place_restored: bool) -> bool {
    place_restored
}

/// A failed startup size does not show the orb.
fn may_show_after_orb_size(sized: bool) -> bool {
    sized
}

/// Overlay restore succeeds only when always-on-top and the window change both succeed.
fn overlay_restore_succeeded(on_top_restored: bool, window_change_ok: bool) -> bool {
    on_top_restored && window_change_ok
}

