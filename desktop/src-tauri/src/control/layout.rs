//! Two windows side by side: look, place, put back, and say what happened.
//!
//! A look hands out one-use names bound to a window and its process. A place accepts
//! only those names, never takes focus, and writes a receipt that a check or an undo
//! reads later. Names live in memory only. Receipts are also kept in a file, so Undo
//! still works after Vayu closes and opens again, while the moved windows stay open.

use super::win::{
    app_windows_of, focus_back, half, installed_apps, on_user_desktop, own_window, process_info,
    set_frame, top_level_windows, visible_frame, wait_until,
};
use super::{
    fail, find_app, program_stem, App, Outcome, Report, Seen, SeenWindow, Side, Step, Stop, Ticket,
};
use serde::{Deserialize, Serialize};
use std::collections::{HashSet, VecDeque};
use std::mem::size_of;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering};
use std::sync::{Mutex, MutexGuard, Once};
use std::time::Duration;
use windows::core::GUID;
use windows::Win32::Foundation::{CloseHandle, FILETIME, HWND, POINT, RECT};
use windows::Win32::Graphics::Gdi::{
    GetMonitorInfoW, MonitorFromRect, MonitorFromWindow, HMONITOR, MONITORINFO, MONITORINFOEXW,
    MONITOR_DEFAULTTONEAREST, MONITOR_DEFAULTTONULL,
};
use windows::Win32::System::Threading::{
    GetProcessTimes, OpenProcess, PROCESS_QUERY_LIMITED_INFORMATION,
};
use windows::Win32::UI::Accessibility::{SetWinEventHook, HWINEVENTHOOK};
use windows::Win32::UI::Input::KeyboardAndMouse::IsWindowEnabled;
use windows::Win32::UI::WindowsAndMessaging::{
    DispatchMessageW, GetAncestor, GetForegroundWindow, GetMessageW, GetSystemMetrics, GetWindow,
    GetWindowLongW, GetWindowPlacement, GetWindowRect, GetWindowThreadProcessId, IsIconic, IsWindow,
    IsZoomed, SetWindowPlacement, SetWindowPos, ShowWindowAsync, TranslateMessage,
    EVENT_OBJECT_DESTROY, EVENT_OBJECT_LOCATIONCHANGE, EVENT_SYSTEM_MINIMIZESTART,
    EVENT_SYSTEM_MOVESIZEEND, GA_ROOT, GWL_EXSTYLE, GWL_STYLE, GW_HWNDPREV, HWND_TOP, MSG,
    OBJID_WINDOW, SM_CMONITORS, SWP_ASYNCWINDOWPOS, SWP_NOACTIVATE, SWP_NOMOVE, SWP_NOSIZE,
    SW_SHOWMAXIMIZED, SW_SHOWMINNOACTIVE, SW_SHOWNOACTIVATE, WINDOWPLACEMENT, WINDOWPLACEMENT_FLAGS,
    WINEVENT_OUTOFCONTEXT, WINEVENT_SKIPOWNPROCESS, WPF_ASYNCWINDOWPLACEMENT, WPF_RESTORETOMAXIMIZED,
    WS_EX_TOPMOST, WS_THICKFRAME,
};

const BROWSERS: &[&str] = &[
    "brave", "chrome", "firefox", "iexplore", "msedge", "opera", "vivaldi",
];
const NOTES: &[&str] = &[
    "notepad",
    "onenote",
    "onenote for windows 10",
    "sticky notes",
];
const LIMIT: Duration = Duration::from_secs(3);
/// Far below the invisible resize border, so an old position never passes as the new one.
const SLACK: i32 = 2;
const KEEP: usize = 64;

/// A handle can be reused after a window closes, so its process is part of the identity.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
struct Identity {
    hwnd: isize,
    pid: u32,
    started: u64,
}

impl Identity {
    fn of(hwnd: HWND) -> Option<Self> {
        unsafe {
            let mut pid = 0;
            GetWindowThreadProcessId(hwnd, Some(&mut pid));
            let process = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid).ok()?;
            let [mut started, mut a, mut b, mut c] = [FILETIME::default(); 4];
            let read = GetProcessTimes(process, &mut started, &mut a, &mut b, &mut c);
            let _ = CloseHandle(process);
            read.ok()?;
            Some(Self {
                hwnd: hwnd.0 as isize,
                pid,
                started: (started.dwHighDateTime as u64) << 32 | started.dwLowDateTime as u64,
            })
        }
    }

    fn window(self) -> HWND {
        HWND(self.hwnd as *mut _)
    }

    fn alive(self) -> bool {
        unsafe { IsWindow(Some(self.window())) }.as_bool() && Self::of(self.window()) == Some(self)
    }
}

#[derive(Debug, Clone, PartialEq)]
struct Screen {
    monitor: isize,
    device: String,
    work: RECT,
}

impl Screen {
    fn read(monitor: HMONITOR) -> Option<Self> {
        let mut info = MONITORINFOEXW::default();
        info.monitorInfo.cbSize = size_of::<MONITORINFOEXW>() as u32;
        let read =
            unsafe { GetMonitorInfoW(monitor, &mut info as *mut _ as *mut MONITORINFO) }.as_bool();
        read.then(|| Self {
            monitor: monitor.0 as isize,
            device: String::from_utf16_lossy(&info.szDevice)
                .trim_end_matches('\0')
                .into(),
            work: info.monitorInfo.rcWork,
        })
    }

    fn of(hwnd: HWND) -> Option<Self> {
        Self::read(unsafe { MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST) })
    }

    fn unchanged(&self) -> bool {
        Self::read(HMONITOR(self.monitor as *mut _)).as_ref() == Some(self)
    }

    /// The number Windows shows in its display settings.
    fn number(&self) -> u8 {
        let digits = self
            .device
            .trim_start_matches(|c: char| !c.is_ascii_digit());
        digits.parse().unwrap_or(1).clamp(1, 16)
    }
}

struct Offer {
    token: String,
    app: String,
    window: Identity,
    screen: Screen,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
enum State {
    /// Refused before anything moved.
    NotRun,
    Moved,
    Restored,
    /// Something was sent and its effect was not observed.
    Unsure,
}

/// Plain numbers, because the Windows structures can't be written to a file as they are.
type Frame = [i32; 4];

fn frame(r: RECT) -> Frame {
    [r.left, r.top, r.right, r.bottom]
}

fn rect([left, top, right, bottom]: Frame) -> RECT {
    RECT {
        left,
        top,
        right,
        bottom,
    }
}

#[derive(Clone, Serialize, Deserialize)]
struct Before {
    flags: u32,
    show: u32,
    min: [i32; 2],
    max: [i32; 2],
    normal: Frame,
    outer: Frame,
    above: isize,
}

impl Before {
    fn placement(&self) -> WINDOWPLACEMENT {
        WINDOWPLACEMENT {
            length: size_of::<WINDOWPLACEMENT>() as u32,
            flags: WINDOWPLACEMENT_FLAGS(self.flags),
            showCmd: self.show,
            ptMinPosition: POINT {
                x: self.min[0],
                y: self.min[1],
            },
            ptMaxPosition: POINT {
                x: self.max[0],
                y: self.max[1],
            },
            rcNormalPosition: rect(self.normal),
        }
    }
}

#[derive(Serialize, Deserialize)]
struct Receipt {
    step: String,
    window: Identity,
    before: Before,
    after: Frame,
    state: State,
    /// The person moved, resized or minimized it after Vayu placed it.
    touched: bool,
}

struct Book {
    receipts: VecDeque<Receipt>,
    /// Steps this PC has said never ran. They are refused if they turn up late.
    closed: HashSet<String>,
    /// Nothing before this moment is certain to be in the book.
    since: u64,
    /// The file that keeps receipts across a restart, once Vayu has named it.
    path: Option<PathBuf>,
    kept: bool,
    /// False when part of the saved record could not be read. Then a missing receipt is not proof.
    whole: bool,
    run: Option<String>,
}

/// What the file holds. `since` is a Windows time, so a new run can compare it.
/// Receipts are read one by one, so one damaged receipt does not hide the others.
#[derive(Serialize, Deserialize)]
struct Kept {
    version: u32,
    run: String,
    since: u64,
    receipts: Vec<serde_json::Value>,
    closed: Vec<String>,
    /// False once any part of the record was dropped. Missing that stays false on the next open.
    #[serde(default = "whole_by_default")]
    whole: bool,
}

fn whole_by_default() -> bool {
    true
}

const FILE_LIMIT: u64 = 1_000_000;

static OFFERS: Mutex<Vec<Offer>> = Mutex::new(Vec::new());
/// Windows named in the last look. A place uses up the offer, and the name stays so a later
/// move in the same layout can still see that the window is the one that was reviewed.
static NAMED: Mutex<Vec<(String, Identity)>> = Mutex::new(Vec::new());
static BOOK: Mutex<Option<Book>> = Mutex::new(None);
/// Windows that moved after Vayu placed them. Geometry alone cannot prove ownership
/// when a later edit returns the window to the approved rectangle.
static SEEN: Mutex<Vec<Identity>> = Mutex::new(Vec::new());
/// Placed windows whose later edits Undo must notice. Other desktop events are ignored.
static WATCHED: Mutex<Vec<Identity>> = Mutex::new(Vec::new());
static HOOK: Once = Once::new();
static OUR_MOVE: AtomicBool = AtomicBool::new(false);
static HOOK_HANDLE: Mutex<isize> = Mutex::new(0);
static SEEN_OVERFLOW: AtomicBool = AtomicBool::new(false);
static MOVE_DONE: AtomicU32 = AtomicU32::new(0);
const SEEN_CAP: usize = 2048;

/// Milliseconds since Windows started. Written with the record so a later reader can see when it was saved.
fn wall() -> u64 {
    unsafe { windows::Win32::System::SystemInformation::GetTickCount64() }
}

/// With no file, as in tests, the record in memory is all there is.
fn saved(book: &Book) -> bool {
    book.path.is_none() || book.kept
}

fn fresh() -> Book {
    Book {
        receipts: VecDeque::new(),
        closed: HashSet::new(),
        // The process started at 0, and an empty book is complete from then on.
        since: 0,
        path: None,
        kept: false,
        whole: true,
        run: None,
    }
}

fn usable(receipt: &Receipt) -> bool {
    let size = |f: Frame| f[2] > f[0] && f[3] > f[1];
    !receipt.step.is_empty()
        && receipt.step.len() <= 80
        && receipt.window.hwnd != 0
        && receipt.window.pid != 0
        && receipt.window.started != 0
        && size(receipt.before.normal)
        && size(receipt.before.outer)
        && size(receipt.after)
}

/// Reads a saved record. `None` means nothing in the file can be trusted.
/// The flag is false when any receipt or closed step was dropped.
fn read_kept(raw: &[u8]) -> Option<(Kept, Vec<Receipt>, bool)> {
    let kept = serde_json::from_slice::<Kept>(raw).ok()?;
    if kept.version != 1 || kept.run.len() != 32 || !kept.run.bytes().all(|b| b.is_ascii_hexdigit())
    {
        return None;
    }
    if kept.receipts.len() > KEEP || kept.closed.len() > 512 {
        return None;
    }
    let mut receipts = Vec::new();
    let mut whole = true;
    for value in &kept.receipts {
        match serde_json::from_value::<Receipt>(value.clone()) {
            Ok(receipt)
                if usable(&receipt)
                    && receipts.iter().all(|r: &Receipt| r.step != receipt.step) =>
            {
                receipts.push(receipt);
            }
            _ => whole = false,
        }
    }
    let closed_ok = kept
        .closed
        .iter()
        .all(|step| !step.is_empty() && step.len() <= 80);
    if !closed_ok {
        whole = false;
    }
    Some((kept, receipts, whole))
}

/// Keeps receipts in `dir` from now on, starting from those an earlier run of Vayu left.
/// A file that can't be read is kept for inspection, and nothing in it is trusted.
pub fn keep_in(dir: PathBuf) {
    {
        let mut slot = hold(&BOOK);
        let book = slot.get_or_insert_with(fresh);
        let path = dir.join("moves.json");
        let _ = std::fs::create_dir_all(&dir);
        let too_big = std::fs::metadata(&path).is_ok_and(|m| m.len() > FILE_LIMIT);
        match std::fs::read(&path) {
            Ok(raw) if !too_big => match read_kept(&raw) {
                Some((kept, receipts, whole)) => {
                    // After a restart an old approval's age no longer fits this run's clock,
                    // so a missing receipt stays unknown. The receipts that loaded still answer.
                    book.since = 0;
                    book.receipts = receipts.into();
                    book.closed = kept
                        .closed
                        .into_iter()
                        .filter(|step| !step.is_empty() && step.len() <= 80)
                        .collect();
                    // A leftover write means the last save may not have replaced the file.
                    book.whole = whole && kept.whole && !path.with_extension("tmp").exists();
                    book.run = Some(kept.run);
                }
                None => {
                    let aside = dir.join("moves.unreadable.json");
                    if std::fs::rename(&path, &aside).is_err() {
                        book.path = Some(path.clone());
                        book.kept = false;
                        book.whole = false;
                    } else {
                        // The earlier record is gone, so a missing receipt is not proof it never ran.
                        book.whole = false;
                        book.since = super::clock();
                    }
                }
            },
            Ok(_) => {
                let aside = dir.join("moves.unreadable.json");
                let _ = std::fs::rename(&path, &aside);
                book.whole = false;
                book.since = super::clock();
            }
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {
                // A leftover write means the last save may not have finished.
                if path.with_extension("tmp").exists() {
                    book.whole = false;
                    book.since = super::clock();
                }
            }
            Err(_) => {
                book.path = Some(path.clone());
                book.kept = false;
                book.whole = false;
            }
        }
        if book.kept || book.path.is_none() {
            book.path = Some(path);
            book.kept = true;
            book.run.get_or_insert_with(|| super::fresh_run());
            save(book);
        }
    }
    // A new process has an empty watch list. Arm loaded receipts before the next user edit.
    watch();
}

/// Isolated live workers only. A matching cut ends this test process after the
/// named receipt point, so the parent can reopen the saved record.
#[cfg(test)]
fn cut_if(name: &str) {
    if std::env::var_os("VAYU_CUT_WORKER").is_none() {
        return;
    }
    if std::env::var("VAYU_CUT").ok().as_deref() != Some(name) {
        return;
    }
    let code = match name {
        "I" => 71,
        "W" => 72,
        _ => 73,
    };
    std::process::exit(code);
}

#[cfg(not(test))]
fn cut_if(_name: &str) {}

/// Drops the in-memory record so the next open reads the file again. Tests only.
/// Watch state is cleared with it, the way a new process starts.
#[cfg(test)]
pub fn reset_book() {
    *hold(&BOOK) = None;
    hold(&WATCHED).clear();
    hold(&SEEN).clear();
    SEEN_OVERFLOW.store(false, Ordering::SeqCst);
}

/// The name of this run's record. It stays the same while the record does.
pub fn kept_run() -> Option<String> {
    hold(&BOOK).as_ref().and_then(|b| b.run.clone())
}

fn save(book: &mut Book) {
    let Some(path) = book.path.clone() else {
        return;
    };
    let Some(run) = book.run.clone() else {
        return;
    };
    let kept = Kept {
        version: 1,
        run,
        since: wall(),
        receipts: book
            .receipts
            .iter()
            .filter_map(|r| serde_json::to_value(clone_receipt(r)).ok())
            .collect(),
        closed: book.closed.iter().cloned().collect(),
        whole: book.whole,
    };
    let next = path.with_extension("tmp");
    let wrote = serde_json::to_vec(&kept)
        .map_err(|_| ())
        .and_then(|raw| std::fs::write(&next, raw).map_err(|_| ()))
        .and_then(|()| std::fs::rename(&next, &path).map_err(|_| ()));
    book.kept = wrote.is_ok();
}

fn clone_receipt(r: &Receipt) -> Receipt {
    Receipt {
        step: r.step.clone(),
        window: r.window,
        before: r.before.clone(),
        after: r.after,
        state: r.state,
        touched: r.touched,
    }
}

fn hold<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|e| e.into_inner())
}

fn with_book<T>(read: impl FnOnce(&mut Book) -> T) -> T {
    read(hold(&BOOK).get_or_insert_with(fresh))
}

fn write(receipt: Receipt) {
    with_book(|book| {
        book.receipts.push_back(receipt);
        if book.receipts.len() > KEEP {
            book.receipts.pop_front();
            book.since = super::clock();
        }
        save(book);
    });
}

fn update(step: &str, state: State, after: RECT) {
    with_book(|book| {
        if let Some(r) = book.receipts.iter_mut().find(|r| r.step == step) {
            r.state = state;
            r.after = frame(after);
        }
        save(book);
    });
}

/// Names handed out for a review stop working. Called when the PC locks, shows a
/// security prompt, or has PC control turned off.
pub fn forget_offers() {
    hold(&OFFERS).clear();
    hold(&NAMED).clear();
}

/// Notes which placed windows the person has since moved. Runs a few times a second.
fn arm(window: Identity) {
    let mut watched = hold(&WATCHED);
    if watched.iter().any(|item| *item == window) {
        return;
    }
    watched.retain(|item| item.alive());
    watched.push(window);
    hold(&SEEN).retain(|item| *item != window);
}

fn arm_receipts() {
    let windows = with_book(|book| {
        book.receipts
            .iter()
            .filter(|r| matches!(r.state, State::Moved | State::Unsure) && !r.touched)
            .map(|r| r.window)
            .collect::<Vec<_>>()
    });
    for window in windows {
        if window.alive() {
            arm(window);
        }
    }
}

fn disarm(window: Identity) {
    hold(&WATCHED).retain(|item| *item != window);
    hold(&SEEN).retain(|item| *item != window);
}

/// Notes which placed windows the person has since moved. Runs a few times a second.
pub fn watch() {
    hear_moves();
    arm_receipts();
    let Ok(mut book) = BOOK.try_lock() else {
        return;
    };
    let mut changed = false;
    let seen = take_seen();
    for r in book.iter_mut().flat_map(|b| b.receipts.iter_mut()) {
        if r.state == State::Moved
            && !r.touched
            && (SEEN_OVERFLOW.load(Ordering::SeqCst)
                || seen_window(&seen, r.window)
                || !still_there(r))
        {
            r.touched = true;
            changed = true;
        }
    }
    if changed {
        if let Some(b) = book.as_mut() {
            save(b);
        }
    }
}

fn hear_moves() {
    HOOK.call_once(|| {
        let _ = std::thread::Builder::new()
            .name("vayu-window-moves".into())
            .spawn(hook_loop);
    });
    // The hook is bound to its own thread. Wait until that thread has installed it.
    for _ in 0..50 {
        if *hold(&HOOK_HANDLE) != 0 {
            break;
        }
        std::thread::sleep(Duration::from_millis(10));
    }
}

fn hook_loop() {
    unsafe {
        let hook = SetWinEventHook(
            EVENT_SYSTEM_MOVESIZEEND,
            EVENT_OBJECT_LOCATIONCHANGE,
            None,
            Some(on_win_event),
            0,
            0,
            WINEVENT_OUTOFCONTEXT | WINEVENT_SKIPOWNPROCESS,
        );
        *hold(&HOOK_HANDLE) = hook.0 as isize;
        if hook.0.is_null() {
            return;
        }
        loop {
            let mut msg = MSG::default();
            let got = GetMessageW(&mut msg, None, 0, 0).0;
            if got <= 0 {
                break;
            }
            let _ = TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
    }
}

/// Out-of-context move events arrive shortly after the window has already moved.
fn settle_moves() {
    hear_moves();
    std::thread::sleep(Duration::from_millis(80));
}

fn take_seen() -> Vec<Identity> {
    let mut seen = hold(&SEEN);
    let out = seen.clone();
    seen.clear();
    out
}

fn seen_window(seen: &[Identity], window: Identity) -> bool {
    seen.iter().any(|item| *item == window)
}

fn take_seen_for(window: Identity) -> bool {
    let mut seen = hold(&SEEN);
    let hit = seen.iter().any(|item| *item == window);
    seen.retain(|item| *item != window);
    hit
}

unsafe extern "system" fn on_win_event(
    _hook: HWINEVENTHOOK,
    event: u32,
    hwnd: HWND,
    id_object: i32,
    id_child: i32,
    _thread: u32,
    time: u32,
) {
    if OUR_MOVE.load(Ordering::SeqCst) || hwnd.0.is_null() {
        return;
    }
    // Out-of-context events can arrive after our own move has finished. Their
    // generation time is still from that move, so a later user edit stays distinct.
    let done = MOVE_DONE.load(Ordering::SeqCst);
    if done != 0 && (time.wrapping_sub(done) as i32) <= 0 {
        return;
    }
    if id_object != OBJID_WINDOW.0 || id_child != 0 {
        return;
    }
    if !matches!(
        event,
        EVENT_OBJECT_LOCATIONCHANGE
            | EVENT_OBJECT_DESTROY
            | EVENT_SYSTEM_MOVESIZEEND
            | EVENT_SYSTEM_MINIMIZESTART
    ) {
        return;
    }
    let root = GetAncestor(hwnd, GA_ROOT);
    let target = if root.0.is_null() { hwnd } else { root };
    let key = target.0 as isize;
    if !hold(&WATCHED).iter().any(|item| item.hwnd == key) {
        return;
    }
    if let Some(id) = Identity::of(target) {
        if !hold(&WATCHED).iter().any(|item| *item == id) {
            return;
        }
        let mut seen = hold(&SEEN);
        if seen.len() >= SEEN_CAP {
            SEEN_OVERFLOW.store(true, Ordering::SeqCst);
        } else if !seen.iter().any(|item| *item == id) {
            seen.push(id);
        }
    }
}

fn with_own_move<T>(work: impl FnOnce() -> T) -> T {
    hear_moves();
    OUR_MOVE.store(true, Ordering::SeqCst);
    let result = work();
    // Keep our own SetWindowPos events from counting as a later user edit.
    std::thread::sleep(Duration::from_millis(120));
    MOVE_DONE.store(
        unsafe { windows::Win32::System::SystemInformation::GetTickCount() },
        Ordering::SeqCst,
    );
    OUR_MOVE.store(false, Ordering::SeqCst);
    result
}

fn close_to(a: RECT, b: RECT) -> bool {
    [
        a.left - b.left,
        a.top - b.top,
        a.right - b.right,
        a.bottom - b.bottom,
    ]
    .iter()
    .all(|d| d.abs() <= SLACK)
}

fn plain(hwnd: HWND) -> bool {
    unsafe { !IsIconic(hwnd).as_bool() && !IsZoomed(hwnd).as_bool() }
}

fn still_there(r: &Receipt) -> bool {
    let hwnd = r.window.window();
    r.window.alive() && plain(hwnd) && close_to(visible_frame(hwnd), rect(r.after))
}

fn place_name(hwnd: HWND, screen: &Screen) -> &'static str {
    unsafe {
        if IsIconic(hwnd).as_bool() {
            return "minimized";
        }
        if IsZoomed(hwnd).as_bool() {
            return "maximized";
        }
    }
    let frame = visible_frame(hwnd);
    match () {
        _ if close_to(frame, half(screen.work, Side::Left)) => "left",
        _ if close_to(frame, half(screen.work, Side::Right)) => "right",
        _ => "middle",
    }
}

/// The allowed apps a spoken target can mean, and one that would fit but isn't allowed.
fn apps_for<'a>(apps: &'a [App], target: &str) -> Step<(Vec<&'a App>, Vec<&'a App>)> {
    let fits: Vec<&App> = match target {
        "browser" => apps
            .iter()
            .filter(|a| {
                a.program
                    .as_deref()
                    .is_some_and(|p| BROWSERS.contains(&program_stem(p).as_str()))
            })
            .collect(),
        "notes" => apps
            .iter()
            .filter(|a| NOTES.contains(&a.name.to_lowercase().as_str()))
            .collect(),
        name => vec![find_app(apps, name)?],
    };
    Ok(fits.into_iter().partition(|a| a.allowed))
}

pub fn look(targets: &[String], allowed: &[String], stop: &Stop) -> Step<Report> {
    if !on_user_desktop() {
        return fail("The PC is locked or showing a Windows security prompt. Nothing ran.");
    }
    if targets.is_empty() || targets.len() > 2 {
        return fail("Name one or two windows.");
    }
    let apps = installed_apps(allowed);
    let all = top_level_windows();
    let Some(screen) = all
        .iter()
        .copied()
        .find(|&h| !own_window(h) && !unsafe { IsIconic(h) }.as_bool())
        .or(all.first().copied())
        .and_then(Screen::of)
    else {
        return fail("No window is open on this PC.");
    };
    let front = unsafe { GetForegroundWindow() };
    let (mut offers, mut windows): (Vec<Offer>, Vec<SeenWindow>) = Default::default();
    for (target, name) in targets.iter().enumerate() {
        let (usable, unusable) = apps_for(&apps, name)?;
        let (found, protected) = app_windows_of(&usable, &all);
        if found.is_empty() {
            if let Some(app) = protected {
                return fail(format!(
                    "{app} runs as administrator, so Vayu can’t control it."
                ));
            }
            if let Some((_, app)) = app_windows_of(&unusable, &all).0.first() {
                return fail(format!(
                    "{app} isn’t allowed yet. Allow it under PC control on the PC."
                ));
            }
        }
        for (window, app) in found.into_iter().take(12) {
            let Some(id) = Identity::of(window.hwnd) else {
                continue;
            };
            let known = offers.iter().find(|o: &&Offer| o.window == id);
            let token = match known {
                Some(offer) => offer.token.clone(),
                None => {
                    let Ok(guid) = GUID::new() else {
                        return fail("Windows couldn’t prepare the list of windows.");
                    };
                    let token = format!("{:032x}", guid.to_u128());
                    offers.push(Offer {
                        token: token.clone(),
                        app: app.clone(),
                        window: id,
                        screen: screen.clone(),
                    });
                    token
                }
            };
            let own = Screen::of(window.hwnd);
            windows.push(SeenWindow {
                window: token,
                target: target as u8,
                app: app.chars().take(60).collect(),
                r#where: place_name(window.hwnd, own.as_ref().unwrap_or(&screen)),
                front: window.hwnd == front,
            });
        }
    }
    stop.check("Stopped before anything happened.")?;
    if !on_user_desktop() {
        forget_offers();
        return fail("The PC is locked or showing a Windows security prompt. Nothing ran.");
    }
    let screens = unsafe { GetSystemMetrics(SM_CMONITORS) }.clamp(1, 16) as u8;
    let seen = Seen {
        screen: screen.number(),
        screens,
        windows,
    };
    *hold(&NAMED) = offers
        .iter()
        .map(|offer| (offer.token.clone(), offer.window))
        .collect();
    *hold(&OFFERS) = offers;
    let mut report = Report::new(Outcome::Done, "Looked at the open windows. Nothing moved.");
    report.seen = Some(seen);
    Ok(report)
}

/// Keep typing where it is: behind the window in use, or on top when that is Vayu.
fn layer(hwnd: HWND) -> Option<HWND> {
    unsafe {
        let front = GetForegroundWindow();
        if front == hwnd {
            return None;
        }
        let floating = GetWindowLongW(front, GWL_EXSTYLE) as u32 & WS_EX_TOPMOST.0 != 0;
        Some(if front.is_invalid() || floating || own_window(front) {
            HWND_TOP
        } else {
            front
        })
    }
}

fn remember(hwnd: HWND) -> Option<Before> {
    let mut placement = WINDOWPLACEMENT {
        length: size_of::<WINDOWPLACEMENT>() as u32,
        ..Default::default()
    };
    let mut outer = RECT::default();
    unsafe {
        GetWindowPlacement(hwnd, &mut placement).ok()?;
        GetWindowRect(hwnd, &mut outer).ok()?;
        let above = GetWindow(hwnd, GW_HWNDPREV).map_or(0, |h| h.0 as isize);
        Some(Before {
            flags: placement.flags.0,
            show: placement.showCmd,
            min: [placement.ptMinPosition.x, placement.ptMinPosition.y],
            max: [placement.ptMaxPosition.x, placement.ptMaxPosition.y],
            normal: frame(placement.rcNormalPosition),
            outer: frame(outer),
            above,
        })
    }
}

fn still_offered(token: &str) -> bool {
    hold(&NAMED)
        .iter()
        .any(|(name, window)| name == token && window.alive())
}

pub fn place(
    app: &str,
    token: &str,
    side: Side,
    keep: &[String],
    allowed: &[String],
    ticket: &Ticket,
    stop: &Stop,
) -> Step<Report> {
    let step = ticket.step.as_str();
    // Without its saved record, the move could not be undone after Vayu closes.
    if !with_book(|b| saved(b)) {
        return fail("Vayu couldn’t open its record of moves. Nothing moved.");
    }
    // A layout is one approval. A window that closed after the review cancels the whole move.
    if keep.iter().any(|other| !still_offered(other)) {
        return fail("The windows may have changed since you reviewed them. Ask again.");
    }
    let repeated =
        with_book(|b| b.closed.contains(step) || b.receipts.iter().any(|r| r.step == step));
    if repeated {
        return fail("This action already ran once and won’t repeat.");
    }
    let (window, screen) = {
        let mut offers = hold(&OFFERS);
        let Some(at) = offers.iter().position(|o| o.token == token && o.app == app) else {
            return fail("The windows may have changed since you reviewed them. Ask again.");
        };
        let offer = offers.swap_remove(at);
        (offer.window, offer.screen)
    };
    let hwnd = window.window();
    let result = ready(app, window, &screen, allowed).and_then(|()| {
        // Checked last, straight before the first change.
        if !on_user_desktop() {
            return fail("The PC is locked or showing a Windows security prompt. Nothing ran.");
        }
        stop.check("Stopped before anything happened.")?;
        remember(hwnd).map_or_else(
            || fail(format!("Windows didn’t report where {app} is.")),
            Ok,
        )
    });
    let before = match result {
        Ok(before) => before,
        Err(report) => {
            with_book(|b| {
                b.closed.insert(step.into());
                save(b);
            });
            return Err(report);
        }
    };
    let goal = half(screen.work, side);
    write(Receipt {
        step: step.into(),
        window,
        before: before.clone(),
        after: frame(goal),
        state: State::Unsure,
        touched: false,
    });
    // The receipt has to be on disk before the window moves, or a restart could move it again.
    if !with_book(|b| saved(b)) {
        return fail("Vayu couldn’t save what it is about to do. Nothing moved.");
    }
    cut_if("I");
    hear_moves();
    let front = unsafe { GetForegroundWindow() };
    let layer = layer(hwnd);
    let placed = with_own_move(|| {
        if !plain(hwnd) {
            // A window minimized while maximized comes back maximized first.
            for _ in 0..2 {
                let _ = unsafe { ShowWindowAsync(hwnd, SW_SHOWNOACTIVATE) };
                if wait_until(Duration::from_millis(800), || plain(hwnd)) {
                    break;
                }
            }
        }
        let going = || stop.check("").is_ok();
        // The second try is for a window that resizes itself when it reaches another screen.
        let fits = || plain(hwnd) && close_to(visible_frame(hwnd), goal);
        (0..2).any(|_| {
            going() && {
                set_frame(hwnd, goal, layer);
                wait_until(LIMIT / 2, fits)
            }
        })
    });
    focus_back(front);
    let side = side.name();
    if placed {
        cut_if("W");
        update(step, State::Moved, goal);
        cut_if("R");
        arm(window);
        return Ok(Report::new(
            Outcome::Done,
            format!("Moved {app} to the {side} half."),
        ));
    }
    // After Stop nothing moves again, not even back.
    if window.alive() && stop.check("").is_ok() && with_own_move(|| put_back(hwnd, &before)) {
        focus_back(front);
        update(step, State::NotRun, goal);
        return fail(format!(
            "{app} doesn’t fit the {side} half, so Vayu put it back."
        ));
    }
    Ok(Report::new(
        Outcome::Unverified,
        format!("{app} may have moved. Check it on the PC."),
    ))
}

/// Everything that must still be true from the review, checked again.
fn ready(app: &str, window: Identity, screen: &Screen, allowed: &[String]) -> Step<()> {
    let hwnd = window.window();
    if !window.alive() {
        return fail(format!("That {app} window is closed. Ask again."));
    }
    let apps = installed_apps(allowed);
    let listed = find_app(&apps, app)?;
    let (found, _) = app_windows_of(&[listed], &[hwnd]);
    if found.is_empty() || process_info(hwnd).is_none_or(|(_, elevated, _)| elevated) {
        return fail(format!("Vayu can’t control that {app} window."));
    }
    if !screen.unchanged() {
        return fail("The screen changed since you reviewed this. Ask again.");
    }
    unsafe {
        if !IsWindowEnabled(hwnd).as_bool() {
            return fail(format!("{app} is waiting for an answer in a dialog."));
        }
        if GetWindowLongW(hwnd, GWL_STYLE) as u32 & WS_THICKFRAME.0 == 0 {
            return fail(format!("{app} has a fixed size."));
        }
    }
    Ok(())
}

fn put_back(hwnd: HWND, before: &Before) -> bool {
    let shown = before.show;
    let minimized = shown == windows::Win32::UI::WindowsAndMessaging::SW_SHOWMINIMIZED.0 as u32;
    let maximized = shown == SW_SHOWMAXIMIZED.0 as u32;
    unsafe {
        if minimized || maximized {
            let mut placement = before.placement();
            placement.flags = (placement.flags & WPF_RESTORETOMAXIMIZED) | WPF_ASYNCWINDOWPLACEMENT;
            // Windows has no way to maximize without activating. Focus is returned after.
            placement.showCmd = if minimized {
                SW_SHOWMINNOACTIVE.0 as u32
            } else {
                SW_SHOWMAXIMIZED.0 as u32
            };
            let _ = SetWindowPlacement(hwnd, &placement);
            return wait_until(LIMIT, || {
                if minimized {
                    IsIconic(hwnd).as_bool()
                } else {
                    IsZoomed(hwnd).as_bool()
                }
            });
        }
        let r = rect(before.outer);
        let _ = SetWindowPos(
            hwnd,
            None,
            r.left,
            r.top,
            r.right - r.left,
            r.bottom - r.top,
            SWP_NOACTIVATE
                | SWP_ASYNCWINDOWPOS
                | windows::Win32::UI::WindowsAndMessaging::SWP_NOZORDER,
        );
        let back = wait_until(LIMIT, || {
            let mut now = RECT::default();
            plain(hwnd) && GetWindowRect(hwnd, &mut now).is_ok() && close_to(now, r)
        });
        // The layer is a courtesy: the window it was under may be gone.
        let above = HWND(before.above as *mut _);
        if back
            && IsWindow(Some(above)).as_bool()
            && GetWindowLongW(above, GWL_EXSTYLE) as u32 & WS_EX_TOPMOST.0 == 0
        {
            let _ = SetWindowPos(
                hwnd,
                Some(above),
                0,
                0,
                0,
                0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_ASYNCWINDOWPOS,
            );
        }
        back
    }
}

fn coded(code: &'static str, detail: String) -> Report {
    let mut report = Report::new(Outcome::Done, detail);
    report.code = Some(code);
    report
}

fn left_alone(app: &str) -> Report {
    coded(
        "kept",
        format!("You moved {app} after Vayu did. It stays as it is."),
    )
}

/// Undo obeys the owner's app list and open dialogs just as the move did.
fn may_put_back(app: &str, window: Identity, allowed: &[String]) -> Step<Option<Report>> {
    let hwnd = window.window();
    let listed = find_app(&installed_apps(allowed), app).is_ok_and(|a| a.allowed);
    if !listed || process_info(hwnd).is_none_or(|(_, elevated, _)| elevated) {
        return Ok(Some(Report::new(
            Outcome::Done,
            format!("Vayu may no longer control {app}. It stays as it is."),
        )));
    }
    if !unsafe { IsWindowEnabled(hwnd) }.as_bool() {
        return fail(format!("{app} is waiting for an answer in a dialog."));
    }
    Ok(None)
}

pub fn unplace(
    app: &str,
    step: &str,
    allowed: &[String],
    ticket: &Ticket,
    stop: &Stop,
) -> Step<Report> {
    arm_receipts();
    settle_moves();
    watch();
    if with_book(|b| b.closed.contains(&ticket.step)) {
        return fail("This action already ran once and won’t repeat.");
    }
    if !with_book(|b| saved(b)) {
        return fail("Vayu couldn’t open its record of moves. Nothing moved.");
    }
    let moved = with_book(|b| {
        b.receipts
            .iter()
            .find(|r| r.step == step && matches!(r.state, State::Moved | State::Unsure))
            .map(|r| r.window)
    });
    if let Some(window) = moved.filter(|w| w.alive()) {
        if let Some(refused) = may_put_back(app, window, allowed)? {
            return Ok(refused);
        }
    }
    let kept = |why: &str| {
        Ok(Report::new(
            Outcome::Done,
            format!("{why} It stays as it is."),
        ))
    };
    enum Next {
        Move(Identity, Before),
        Say(Step<Report>),
    }
    let next = with_book(|book| {
        let Some(r) = book.receipts.iter_mut().find(|r| r.step == step) else {
            return Next::Say(fail(format!("This PC has no record of moving {app}.")));
        };
        match r.state {
            State::Restored => return Next::Say(kept(&format!("{app} is already back."))),
            State::NotRun => return Next::Say(kept(&format!("Vayu didn’t move {app}."))),
            State::Moved | State::Unsure => {}
        }
        if !r.window.alive() {
            return Next::Say(kept(&format!("That {app} window is closed.")));
        }
        if r.touched
            || SEEN_OVERFLOW.load(Ordering::SeqCst)
            || take_seen_for(r.window)
            || !still_there(r)
        {
            r.touched = true;
            let window = r.window;
            let _ = r;
            save(book);
            disarm(window);
            return Next::Say(Ok(left_alone(app)));
        }
        let screen = unsafe { MonitorFromRect(&rect(r.before.outer), MONITOR_DEFAULTTONULL) };
        if plain_before(&r.before) && screen.is_invalid() {
            return Next::Say(kept(&format!("{app} was on a screen that is gone.")));
        }
        if let Err(report) = stop.check("Stopped before anything happened.") {
            return Next::Say(Err(report));
        }
        if !on_user_desktop() {
            return Next::Say(fail(
                "The PC is locked or showing a Windows security prompt. Nothing ran.",
            ));
        }
        // Until the result is seen, neither "moved" nor "restored" is certain.
        let was = r.state;
        let window = r.window;
        let before = r.before.clone();
        r.state = State::Unsure;
        let _ = r;
        save(book);
        if !saved(book) {
            if let Some(r) = book.receipts.iter_mut().find(|r| r.step == step) {
                r.state = was;
            }
            return Next::Say(fail(
                "Vayu couldn’t save what it is about to do. Nothing moved.",
            ));
        }
        Next::Move(window, before)
    });
    let (window, before) = match next {
        Next::Say(report) => return report,
        Next::Move(window, before) => (window, before),
    };
    let front = unsafe { GetForegroundWindow() };
    let back = with_own_move(|| put_back(window.window(), &before));
    focus_back(front);
    if back {
        update(step, State::Restored, rect(before.outer));
        disarm(window);
        return Ok(coded("put_back", format!("Put {app} back where it was.")));
    }
    Ok(Report::new(
        Outcome::Unverified,
        format!("{app} may not be back. Check it on the PC."),
    ))
}

fn plain_before(before: &Before) -> bool {
    before.show == windows::Win32::UI::WindowsAndMessaging::SW_SHOWNORMAL.0 as u32
}

/// Answers from the receipt. Never moves anything.
pub fn check(app: &str, step: &str, back: bool, ticket: &Ticket) -> Report {
    let not_run = |book: &mut Book| {
        book.closed.insert(ticket.step.clone());
        save(book);
        let mut report = Report::new(Outcome::Failed, format!("{app} was not moved."));
        report.code = Some("not_run");
        report
    };
    with_book(|book| {
        let found = book
            .receipts
            .iter()
            .find(|r| r.step == step)
            .map(|r| (r.state, r.touched));
        match found {
            Some((State::Restored, _)) if back => {
                coded("put_back", format!("{app} is back where it was."))
            }
            Some((State::Moved, true)) if back => left_alone(app),
            Some((State::Moved, false)) if back => {
                // The window is no longer where the move left it. Undo may already have run.
                let gone = book
                    .receipts
                    .iter()
                    .find(|r| r.step == step)
                    .is_some_and(|r| !still_there(r));
                if gone {
                    Report::new(
                        Outcome::Unverified,
                        format!("{app} may not be back. Check it on the PC."),
                    )
                } else {
                    not_run(book)
                }
            }
            Some((State::Moved | State::Restored, _)) => {
                Report::new(Outcome::Done, format!("{app} was moved."))
            }
            Some((State::NotRun, _)) => not_run(book),
            // The window is already where this unfinished move meant to leave it.
            // Record that once. Do not move it again, and do not guess from any other place.
            Some((State::Unsure, _))
                if !back
                    && book
                        .receipts
                        .iter()
                        .find(|r| r.step == step)
                        .is_some_and(still_there) =>
            {
                if let Some(r) = book.receipts.iter_mut().find(|r| r.step == step) {
                    r.state = State::Moved;
                }
                save(book);
                if saved(book) {
                    Report::new(Outcome::Done, format!("{app} was moved."))
                } else {
                    if let Some(r) = book.receipts.iter_mut().find(|r| r.step == step) {
                        r.state = State::Unsure;
                    }
                    Report::new(
                        Outcome::Unverified,
                        format!(
                            "This PC couldn’t confirm where {app} ended up. Check it on the PC."
                        ),
                    )
                }
            }
            Some((State::Unsure, _)) => Report::new(
                Outcome::Unverified,
                format!("This PC couldn’t confirm where {app} ended up. Check it on the PC."),
            ),
            // This run already recorded that the step never ran.
            None if book.closed.contains(&ticket.step) => not_run(book),
            // The book covers the whole time since the approval, so "missing" means "never ran".
            // When the file couldn't be read, or couldn't be written, that isn't certain.
            None if saved(book) && book.whole && ticket.authorised() > book.since => not_run(book),
            None => Report::new(
                Outcome::Unverified,
                format!("This PC has no record of moving {app}. Check it on the PC."),
            ),
        }
    })
}

#[cfg(test)]
mod kept_tests {
    use super::*;
    use std::sync::Mutex;

    static LOCK: Mutex<()> = Mutex::new(());

    fn scratch(name: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("vayu-moves-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn receipt(step: &str) -> Receipt {
        Receipt {
            step: step.into(),
            window: Identity {
                hwnd: 1,
                pid: 2,
                started: 3,
            },
            before: Before {
                flags: 0,
                show: 1,
                min: [0, 0],
                max: [0, 0],
                normal: [10, 10, 210, 160],
                outer: [10, 10, 210, 160],
                above: 0,
            },
            after: [10, 10, 110, 160],
            state: State::Moved,
            touched: false,
        }
    }

    fn ask(step: &str, age_ms: u64) -> Report {
        std::thread::sleep(Duration::from_millis(5));
        check("Notepad", step, false, &Ticket::new(step, age_ms))
    }

    #[test]
    fn a_saved_move_is_still_there_after_the_record_is_opened_again() {
        let _guard = LOCK.lock().unwrap_or_else(|e| e.into_inner());
        reset_book();
        let dir = scratch("again");
        keep_in(dir.clone());
        let run = kept_run().unwrap();
        write(receipt("s1"));
        reset_book();
        keep_in(dir);
        assert_eq!(kept_run().as_deref(), Some(run.as_str()));
        assert_eq!(ask("s1", 0).outcome, Outcome::Done);
        // Approved before this run: absence is not proof, even with a complete file.
        assert_eq!(ask("missing", u64::MAX).outcome, Outcome::Unverified);
        reset_book();
    }

    #[test]
    fn one_damaged_receipt_is_dropped_and_the_other_still_answers() {
        let _guard = LOCK.lock().unwrap_or_else(|e| e.into_inner());
        reset_book();
        let dir = scratch("partial");
        keep_in(dir.clone());
        write(receipt("good"));
        write(receipt("bad"));
        let path = dir.join("moves.json");
        let mut kept: serde_json::Value =
            serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
        kept["receipts"][1]["window"]["hwnd"] = serde_json::json!(0);
        std::fs::write(&path, serde_json::to_vec(&kept).unwrap()).unwrap();
        reset_book();
        keep_in(dir.clone());
        assert_eq!(ask("good", 0).outcome, Outcome::Done);
        let bad = ask("bad", 0);
        assert_eq!(bad.outcome, Outcome::Unverified);
        assert_ne!(bad.code, Some("not_run"));
        // Opening again must not treat the cleaned file as complete.
        reset_book();
        keep_in(dir.clone());
        let again = ask("bad", 0);
        assert_eq!(again.outcome, Outcome::Unverified);
        assert_ne!(again.code, Some("not_run"));
        assert_eq!(ask("good", 0).outcome, Outcome::Done);
        reset_book();
    }

    #[test]
    fn a_leftover_write_keeps_a_missing_move_unknown() {
        let _guard = LOCK.lock().unwrap_or_else(|e| e.into_inner());
        reset_book();
        let dir = scratch("tmp");
        keep_in(dir.clone());
        write(receipt("s1"));
        std::fs::write(dir.join("moves.tmp"), b"{}").unwrap();
        reset_book();
        keep_in(dir);
        assert_eq!(ask("s1", 0).outcome, Outcome::Done);
        let missing = ask("s2", 0);
        assert_eq!(missing.outcome, Outcome::Unverified);
        assert_ne!(missing.code, Some("not_run"));
        reset_book();
    }

    #[test]
    fn an_unreadable_record_is_set_aside_and_does_not_call_a_move_undone() {
        let _guard = LOCK.lock().unwrap_or_else(|e| e.into_inner());
        reset_book();
        let dir = scratch("corrupt");
        std::fs::write(dir.join("moves.json"), b"{not json").unwrap();
        keep_in(dir.clone());
        assert!(dir.join("moves.unreadable.json").exists());
        let report = ask("s1", 0);
        assert_eq!(report.outcome, Outcome::Unverified);
        assert_ne!(report.code, Some("not_run"));
        // A second, separate record is unaffected.
        reset_book();
        let other = scratch("other");
        keep_in(other);
        write(receipt("kept"));
        assert_eq!(ask("kept", 0).outcome, Outcome::Done);
        reset_book();
    }

    #[test]
    fn an_unfinished_move_stays_unknown_when_the_window_is_gone() {
        let _guard = LOCK.lock().unwrap_or_else(|e| e.into_inner());
        reset_book();
        let dir = scratch("unsure");
        keep_in(dir.clone());
        let mut lost = receipt("s1");
        lost.state = State::Unsure;
        write(lost);
        reset_book();
        keep_in(dir);
        let report = ask("s1", 0);
        assert_eq!(report.outcome, Outcome::Unverified);
        assert_ne!(report.code, Some("not_run"));
        reset_book();
    }
}
