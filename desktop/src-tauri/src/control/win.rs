//! Windows side: app list, windows, focus and synthetic input.

use super::{
    app_listed, fail, find_app, input_blocked, is_built_in, program_blocked, program_stem, Action,
    App, Outcome, Report, Side, Step, Stop, StopLine, Ticket, WindowOp,
};
use super::{layout, uia};
use std::collections::HashMap;
use std::mem::size_of;
use std::sync::Mutex;
use std::time::{Duration, Instant};
use windows::core::{Interface, BOOL, HSTRING, PCWSTR, PWSTR};
use windows::Win32::Foundation::{
    CloseHandle, ERROR_SUCCESS, HANDLE, HWND, LPARAM, POINT, RECT, WPARAM,
};
use windows::Win32::Graphics::Dwm::{
    DwmGetWindowAttribute, DWMWA_CLOAKED, DWMWA_EXTENDED_FRAME_BOUNDS,
};
use windows::Win32::Graphics::Gdi::{
    GetMonitorInfoW, MonitorFromWindow, MONITORINFO, MONITOR_DEFAULTTONEAREST,
};
use windows::Win32::Security::{GetTokenInformation, TokenElevation, TOKEN_ELEVATION, TOKEN_QUERY};
use windows::Win32::Storage::EnhancedStorage::{PKEY_AppUserModel_ID, PKEY_Link_TargetParsingPath};
use windows::Win32::Storage::Packaging::Appx::GetApplicationUserModelId;
use windows::Win32::System::Com::{
    CoInitializeEx, CoTaskMemFree, CoUninitialize, COINIT_APARTMENTTHREADED, COINIT_MULTITHREADED,
};
use windows::Win32::System::StationsAndDesktops::{
    CloseDesktop, GetUserObjectInformationW, OpenInputDesktop, DESKTOP_CONTROL_FLAGS,
    DESKTOP_READOBJECTS, UOI_NAME,
};
use windows::Win32::System::Threading::{
    AttachThreadInput, GetCurrentProcessId, GetCurrentThreadId, OpenProcess, OpenProcessToken,
    QueryFullProcessImageNameW, PROCESS_NAME_WIN32, PROCESS_QUERY_LIMITED_INFORMATION,
};
use windows::Win32::UI::Input::KeyboardAndMouse::{
    GetAsyncKeyState, IsWindowEnabled, SendInput, INPUT, INPUT_0, INPUT_KEYBOARD, INPUT_MOUSE,
    KEYBDINPUT, KEYEVENTF_KEYUP, KEYEVENTF_UNICODE, MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP,
    MOUSEINPUT, MOUSE_EVENT_FLAGS, VIRTUAL_KEY, VK_CONTROL, VK_LWIN, VK_MENU, VK_RWIN,
};
use windows::Win32::UI::Shell::PropertiesSystem::{IPropertyStore, SHGetPropertyStoreForWindow};
use windows::Win32::UI::Shell::{
    BHID_EnumItems, FOLDERID_AppsFolder, IEnumShellItems, IShellItem, IShellItem2,
    SHGetKnownFolderItem, SHQueryUserNotificationState, ShellExecuteW, KF_FLAG_DEFAULT,
    QUNS_PRESENTATION_MODE, SIGDN_NORMALDISPLAY, SIGDN_PARENTRELATIVEPARSING,
};
use windows::Win32::UI::WindowsAndMessaging::{
    BringWindowToTop, EnumWindows, GetClassNameW, GetCursorPos, GetForegroundWindow,
    GetLastActivePopup, GetWindow, GetWindowLongW, GetWindowRect, GetWindowThreadProcessId,
    IsIconic, IsWindow, IsWindowVisible, IsZoomed, PostMessageW, SetCursorPos, SetForegroundWindow,
    SetWindowPos, ShowWindowAsync, GWL_EXSTYLE, GWL_STYLE, GW_OWNER, SWP_ASYNCWINDOWPOS,
    SWP_NOACTIVATE, SWP_NOZORDER, SW_MAXIMIZE, SW_MINIMIZE, SW_RESTORE, SW_SHOWNORMAL, WM_CLOSE,
    WS_EX_TOOLWINDOW, WS_MAXIMIZEBOX, WS_MINIMIZEBOX, WS_THICKFRAME,
};

/// The window Vayu last opened or raised for each app, so that "open Notepad
/// then type hello" uses that window when several are open.
static RECENT: Mutex<Option<HashMap<String, isize>>> = Mutex::new(None);

pub struct Com;

impl Com {
    pub fn new(apartment: bool) -> Self {
        let mode = if apartment {
            COINIT_APARTMENTTHREADED
        } else {
            COINIT_MULTITHREADED
        };
        unsafe { CoInitializeEx(None, mode) }
            .ok()
            .expect("COM is available on every Windows thread");
        Self
    }
}

impl Drop for Com {
    fn drop(&mut self) {
        unsafe { CoUninitialize() };
    }
}

fn take_string(raw: windows::core::Result<PWSTR>) -> Option<String> {
    let raw = raw.ok()?;
    let text = unsafe { raw.to_string() }.ok();
    unsafe { CoTaskMemFree(Some(raw.0 as *const _)) };
    text.filter(|t| !t.is_empty())
}

pub fn installed_apps(allowed: &[String]) -> Vec<App> {
    // The Shell's app folder expects a single-threaded apartment.
    let list = std::thread::spawn(|| {
        let _com = Com::new(true);
        read_apps_folder().unwrap_or_default()
    })
    .join()
    .unwrap_or_default();
    let mut apps: Vec<App> = list
        .into_iter()
        .filter(|(_, name, program)| app_listed(name, program.as_deref()))
        .map(|(id, name, program)| App {
            allowed: is_built_in(&name) || allowed.contains(&id),
            id,
            name,
            program,
        })
        .collect();
    apps.sort_by_key(|a| a.name.to_lowercase());
    apps
}

type Entry = (String, String, Option<String>);

fn read_apps_folder() -> windows::core::Result<Vec<Entry>> {
    let mut out = Vec::new();
    unsafe {
        let folder: IShellItem = SHGetKnownFolderItem(&FOLDERID_AppsFolder, KF_FLAG_DEFAULT, None)?;
        let items: IEnumShellItems = folder.BindToHandler(None, &BHID_EnumItems)?;
        loop {
            let mut next = [None];
            let mut count = 0;
            if items.Next(&mut next, Some(&mut count)).is_err() || count == 0 {
                break;
            }
            let Some(item) = next[0].take() else { break };
            let (Some(name), Some(id)) = (
                take_string(item.GetDisplayName(SIGDN_NORMALDISPLAY)),
                take_string(item.GetDisplayName(SIGDN_PARENTRELATIVEPARSING)),
            ) else {
                continue;
            };
            let program = item
                .cast::<IShellItem2>()
                .ok()
                .and_then(|i| take_string(i.GetString(&PKEY_Link_TargetParsingPath)))
                .map(|p| p.to_lowercase());
            out.push((id, name, program));
        }
    }
    Ok(out)
}

#[derive(Debug, Clone)]
pub struct Window {
    pub hwnd: HWND,
    pub program: String,
}

pub fn process_info(hwnd: HWND) -> Option<(String, bool, Option<String>)> {
    unsafe {
        let mut pid = 0;
        GetWindowThreadProcessId(hwnd, Some(&mut pid));
        let process = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid).ok()?;
        let mut buffer = [0u16; 1024];
        let mut len = buffer.len() as u32;
        let path = QueryFullProcessImageNameW(
            process,
            PROCESS_NAME_WIN32,
            PWSTR(buffer.as_mut_ptr()),
            &mut len,
        )
        .ok()
        .map(|_| String::from_utf16_lossy(&buffer[..len as usize]).to_lowercase());
        let elevated = is_elevated(process);
        let mut id = [0u16; 256];
        let mut id_len = id.len() as u32;
        let app_id =
            (GetApplicationUserModelId(process, &mut id_len, Some(PWSTR(id.as_mut_ptr())))
                == ERROR_SUCCESS)
                .then(|| String::from_utf16_lossy(&id[..id_len.saturating_sub(1) as usize]));
        let _ = CloseHandle(process);
        Some((path?, elevated, app_id))
    }
}

/// Unknown counts as elevated, so an unreadable process is refused.
fn is_elevated(process: HANDLE) -> bool {
    unsafe {
        let mut token = HANDLE::default();
        if OpenProcessToken(process, TOKEN_QUERY, &mut token).is_err() {
            return true;
        }
        let mut value = TOKEN_ELEVATION::default();
        let mut size = 0;
        let read = GetTokenInformation(
            token,
            TokenElevation,
            Some(&mut value as *mut _ as *mut _),
            size_of::<TOKEN_ELEVATION>() as u32,
            &mut size,
        );
        let _ = CloseHandle(token);
        read.is_err() || value.TokenIsElevated != 0
    }
}

fn window_app_id(hwnd: HWND) -> Option<String> {
    unsafe {
        let store: IPropertyStore = SHGetPropertyStoreForWindow(hwnd).ok()?;
        let value = store.GetValue(&PKEY_AppUserModel_ID).ok()?;
        let text = value.to_string();
        (!text.is_empty()).then_some(text)
    }
}

fn class_name(hwnd: HWND) -> String {
    let mut buffer = [0u16; 128];
    let len = unsafe { GetClassNameW(hwnd, &mut buffer) };
    String::from_utf16_lossy(&buffer[..len.max(0) as usize])
}

pub fn top_level_windows() -> Vec<HWND> {
    unsafe extern "system" fn collect(hwnd: HWND, out: LPARAM) -> BOOL {
        (*(out.0 as *mut Vec<HWND>)).push(hwnd);
        true.into()
    }
    let mut all: Vec<HWND> = Vec::new();
    unsafe {
        let _ = EnumWindows(Some(collect), LPARAM(&mut all as *mut _ as isize));
        all.retain(|&hwnd| {
            let mut cloaked = 0u32;
            let _ = DwmGetWindowAttribute(
                hwnd,
                DWMWA_CLOAKED,
                &mut cloaked as *mut _ as *mut _,
                size_of::<u32>() as u32,
            );
            IsWindowVisible(hwnd).as_bool()
                && cloaked == 0
                && GetWindow(hwnd, GW_OWNER).is_err()
                && GetWindowLongW(hwnd, GWL_EXSTYLE) as u32 & WS_EX_TOOLWINDOW.0 == 0
        });
    }
    all
}

fn belongs(app: &App, hwnd: HWND, program: &str, process_id: Option<&str>) -> bool {
    if app.name.eq_ignore_ascii_case("file explorer") {
        return program_stem(program) == "explorer" && class_name(hwnd) == "CabinetWClass";
    }
    if let Some(target) = &app.program {
        let target_stem = program_stem(target);
        // calc.exe is a launcher. The window belongs to another program.
        return target == program
            || (target_stem == "calc" && program_stem(program) == "win32calc")
            || (target_stem == program_stem(program) && target.contains(r"\windows\system32\"));
    }
    process_id == Some(app.id.as_str()) || window_app_id(hwnd).as_deref() == Some(app.id.as_str())
}

/// Windows of this app, front to back. Elevated windows are reported separately.
fn app_windows(app: &App) -> (Vec<Window>, bool) {
    let mut found = Vec::new();
    let mut protected = false;
    for hwnd in top_level_windows() {
        let Some((program, elevated, process_id)) = process_info(hwnd) else {
            continue;
        };
        if !belongs(app, hwnd, &program, process_id.as_deref()) || program_blocked(&program) {
            continue;
        }
        if elevated {
            protected = true;
        } else {
            found.push(Window { hwnd, program });
        }
    }
    (found, protected)
}

/// Windows of any of these apps among `windows`, in the same order, with the app's name.
/// Elevated ones are left out, and one of their names is returned instead.
pub fn app_windows_of(apps: &[&App], windows: &[HWND]) -> (Vec<(Window, String)>, Option<String>) {
    let mut found = Vec::new();
    let mut protected = None;
    for &hwnd in windows {
        let Some((program, elevated, process_id)) = process_info(hwnd) else {
            continue;
        };
        let app = apps
            .iter()
            .find(|a| belongs(a, hwnd, &program, process_id.as_deref()));
        match app {
            Some(app) if elevated => protected = Some(app.name.clone()),
            Some(app) if !program_blocked(&program) => {
                found.push((Window { hwnd, program }, app.name.clone()))
            }
            _ => {}
        }
    }
    (found, protected)
}

pub fn own_window(hwnd: HWND) -> bool {
    let mut pid = 0;
    unsafe {
        GetWindowThreadProcessId(hwnd, Some(&mut pid));
        pid == GetCurrentProcessId()
    }
}

/// Return focus if arranging windows took it from the one in use.
pub fn focus_back(front: HWND) {
    unsafe {
        let taken = GetForegroundWindow();
        if front.is_invalid() || taken == front || !IsWindow(Some(front)).as_bool() {
            return;
        }
        let other = GetWindowThreadProcessId(taken, None);
        let mine = GetCurrentThreadId();
        let joined = other != 0 && other != mine && AttachThreadInput(mine, other, true).as_bool();
        let _ = SetForegroundWindow(front);
        if joined {
            let _ = AttachThreadInput(mine, other, false);
        }
        wait_until(Duration::from_millis(500), || {
            GetForegroundWindow() == front
        });
    }
}

/// Half of the usable screen. The right half takes the odd pixel, so no gap is left.
pub fn half(area: RECT, side: Side) -> RECT {
    let middle = area.left + (area.right - area.left) / 2;
    match side {
        Side::Left => RECT {
            right: middle,
            ..area
        },
        Side::Right => RECT {
            left: middle,
            ..area
        },
    }
}

/// Moves the visible frame to `goal` without taking focus. `after` sets the layer.
pub fn set_frame(hwnd: HWND, goal: RECT, after: Option<HWND>) {
    // Resizable windows have an invisible border outside the visible frame.
    let (mut outer, inner) = (RECT::default(), visible_frame(hwnd));
    unsafe {
        let _ = GetWindowRect(hwnd, &mut outer);
        let (l, t) = (inner.left - outer.left, inner.top - outer.top);
        let (r, b) = (outer.right - inner.right, outer.bottom - inner.bottom);
        let mut flags = SWP_NOACTIVATE | SWP_ASYNCWINDOWPOS;
        if after.is_none() {
            flags |= SWP_NOZORDER;
        }
        let _ = SetWindowPos(
            hwnd,
            after,
            goal.left - l,
            goal.top - t,
            goal.right - goal.left + l + r,
            goal.bottom - goal.top + t + b,
            flags,
        );
    }
}

fn remember(app: &App, hwnd: HWND) {
    let mut recent = RECENT.lock().unwrap_or_else(|e| e.into_inner());
    recent
        .get_or_insert_with(HashMap::new)
        .insert(app.id.clone(), hwnd.0 as isize);
}

fn the_window(app: &App) -> Step<Window> {
    let (windows, protected) = app_windows(app);
    match windows.as_slice() {
        [] if protected => fail(format!(
            "{} runs as administrator, so Vayu can’t control it.",
            app.name
        )),
        [] => fail(format!("{} isn’t open.", app.name)),
        [only] => Ok(only.clone()),
        many => {
            let recent = RECENT.lock().unwrap_or_else(|e| e.into_inner());
            let last = recent.as_ref().and_then(|r| r.get(&app.id)).copied();
            many.iter()
                .find(|w| Some(w.hwnd.0 as isize) == last)
                .cloned()
                .map_or_else(
                    || {
                        fail(format!(
                        "{} has {} windows open. Close the others or open a new one through Vayu.",
                        app.name,
                        many.len()
                    ))
                    },
                    Ok,
                )
        }
    }
}

pub fn wait_until(limit: Duration, mut ready: impl FnMut() -> bool) -> bool {
    let start = Instant::now();
    while start.elapsed() < limit {
        if ready() {
            return true;
        }
        std::thread::sleep(Duration::from_millis(40));
    }
    ready()
}

/// True only while Windows reports presentation mode.
pub fn presentation_mode() -> bool {
    unsafe {
        matches!(
            SHQueryUserNotificationState(),
            Ok(state) if state == QUNS_PRESENTATION_MODE
        )
    }
}

/// False on the lock screen, sign-in screen and UAC prompt.
pub fn on_user_desktop() -> bool {
    unsafe {
        let Ok(desktop) = OpenInputDesktop(DESKTOP_CONTROL_FLAGS(0), false, DESKTOP_READOBJECTS)
        else {
            return false;
        };
        let mut name = [0u16; 64];
        let mut used = 0;
        let read = GetUserObjectInformationW(
            HANDLE(desktop.0),
            UOI_NAME,
            Some(name.as_mut_ptr() as *mut _),
            size_of::<[u16; 64]>() as u32,
            Some(&mut used),
        );
        let _ = CloseDesktop(desktop);
        read.is_ok()
            && String::from_utf16_lossy(&name)
                .trim_end_matches('\0')
                .eq_ignore_ascii_case("default")
    }
}

/// The window itself or a dialog it owns is in front.
pub fn in_front(hwnd: HWND) -> bool {
    unsafe {
        let front = GetForegroundWindow();
        front == hwnd || (!front.is_invalid() && GetLastActivePopup(hwnd) == front)
    }
}

fn bring_to_front(app: &App, hwnd: HWND) -> Step<()> {
    unsafe {
        if IsIconic(hwnd).as_bool() {
            let _ = ShowWindowAsync(hwnd, SW_RESTORE);
            wait_until(Duration::from_secs(2), || !IsIconic(hwnd).as_bool());
        }
        for _ in 0..3 {
            if in_front(hwnd) {
                break;
            }
            // Windows only lets the foreground thread hand focus over.
            let front = GetWindowThreadProcessId(GetForegroundWindow(), None);
            let mine = GetCurrentThreadId();
            let joined =
                front != 0 && front != mine && AttachThreadInput(mine, front, true).as_bool();
            let popup = GetLastActivePopup(hwnd);
            let _ = BringWindowToTop(popup);
            let _ = SetForegroundWindow(popup);
            if joined {
                let _ = AttachThreadInput(mine, front, false);
            }
            wait_until(Duration::from_millis(500), || in_front(hwnd));
        }
    }
    if !in_front(hwnd) {
        return fail(format!(
            "Windows didn’t let Vayu bring {} to the front.",
            app.name
        ));
    }
    remember(app, hwnd);
    Ok(())
}

fn open_app(app: &App, stop: &Stop) -> Step<Report> {
    if !on_user_desktop() {
        return fail("The PC is locked or showing a Windows security prompt. Nothing ran.");
    }
    let (before, _) = app_windows(app);
    let before: Vec<HWND> = before.iter().map(|w| w.hwnd).collect();
    let target = HSTRING::from(format!("shell:AppsFolder\\{}", app.id));
    let started = std::thread::spawn(move || {
        let _com = Com::new(true);
        let code = unsafe {
            ShellExecuteW(
                None,
                windows::core::w!("open"),
                &target,
                PCWSTR::null(),
                PCWSTR::null(),
                SW_SHOWNORMAL,
            )
        };
        code.0 as usize > 32
    })
    .join()
    .unwrap_or(false);
    if !started {
        return fail(format!("Windows couldn’t start {}.", app.name));
    }
    let mut opened = None;
    wait_until(Duration::from_secs(20), || {
        let (now, _) = app_windows(app);
        opened = now
            .iter()
            .map(|w| w.hwnd)
            .find(|h| !before.contains(h))
            .or_else(|| {
                // Single-window apps raise the window they already have.
                now.iter()
                    .map(|w| w.hwnd)
                    .find(|h| unsafe { GetForegroundWindow() } == *h)
            });
        opened.is_some() || stop.requested()
    });
    match opened {
        Some(hwnd) => {
            remember(app, hwnd);
            Ok(Report::new(Outcome::Done, format!("Opened {}.", app.name)))
        }
        None if stop.requested() => Ok(Report::new(
            Outcome::Stopped,
            format!(
                "Stopped while {} was starting. It may still open.",
                app.name
            ),
        )),
        None => Ok(Report::new(
            Outcome::Unverified,
            format!(
                "Asked Windows to open {}, but no window appeared.",
                app.name
            ),
        )),
    }
}

pub fn visible_frame(hwnd: HWND) -> RECT {
    let mut rect = RECT::default();
    unsafe {
        if DwmGetWindowAttribute(
            hwnd,
            DWMWA_EXTENDED_FRAME_BOUNDS,
            &mut rect as *mut _ as *mut _,
            size_of::<RECT>() as u32,
        )
        .is_err()
        {
            let _ = GetWindowRect(hwnd, &mut rect);
        }
    }
    rect
}

fn arrange(app: &App, hwnd: HWND, op: WindowOp) -> Step<Report> {
    let report = place(app, hwnd, op)?;
    // Otherwise the window can end up resized behind the one in use. The move
    // itself already happened, so a refused focus change doesn't fail it.
    if op != WindowOp::Minimize && report.outcome == Outcome::Done {
        let _ = bring_to_front(app, hwnd);
    }
    Ok(report)
}

fn place(app: &App, hwnd: HWND, op: WindowOp) -> Step<Report> {
    let done = |text: &str| Ok(Report::new(Outcome::Done, format!("{text} {}.", app.name)));
    let limit = Duration::from_secs(3);
    unsafe {
        let style = GetWindowLongW(hwnd, GWL_STYLE) as u32;
        if !IsWindowEnabled(hwnd).as_bool() && op != WindowOp::Focus {
            return fail(format!(
                "{} is waiting for an answer in a dialog.",
                app.name
            ));
        }
        match op {
            WindowOp::Focus => {
                bring_to_front(app, hwnd)?;
                done("Brought forward")
            }
            WindowOp::Minimize => {
                if style & WS_MINIMIZEBOX.0 == 0 {
                    return fail(format!("{} can’t be minimized.", app.name));
                }
                let _ = ShowWindowAsync(hwnd, SW_MINIMIZE);
                if wait_until(limit, || IsIconic(hwnd).as_bool()) {
                    return done("Minimized");
                }
                fail(format!("{} didn’t minimize.", app.name))
            }
            WindowOp::Maximize => {
                if style & WS_MAXIMIZEBOX.0 == 0 {
                    return fail(format!("{} can’t be maximized.", app.name));
                }
                let _ = ShowWindowAsync(hwnd, SW_MAXIMIZE);
                if wait_until(limit, || IsZoomed(hwnd).as_bool()) {
                    return done("Maximized");
                }
                fail(format!("{} didn’t maximize.", app.name))
            }
            WindowOp::Restore => {
                let _ = ShowWindowAsync(hwnd, SW_RESTORE);
                let normal = || !IsIconic(hwnd).as_bool() && !IsZoomed(hwnd).as_bool();
                // A window minimized while maximized comes back maximized first.
                if !wait_until(Duration::from_millis(800), normal) {
                    let _ = ShowWindowAsync(hwnd, SW_RESTORE);
                }
                if wait_until(limit, normal) {
                    return done("Restored");
                }
                fail(format!("{} didn’t restore.", app.name))
            }
            WindowOp::Left | WindowOp::Right => {
                if style & WS_THICKFRAME.0 == 0 {
                    return fail(format!("{} has a fixed size.", app.name));
                }
                if IsIconic(hwnd).as_bool() || IsZoomed(hwnd).as_bool() {
                    let _ = ShowWindowAsync(hwnd, SW_RESTORE);
                    wait_until(limit, || {
                        !IsIconic(hwnd).as_bool() && !IsZoomed(hwnd).as_bool()
                    });
                }
                let mut info = MONITORINFO {
                    cbSize: size_of::<MONITORINFO>() as u32,
                    ..Default::default()
                };
                let monitor = MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST);
                if !GetMonitorInfoW(monitor, &mut info).as_bool() {
                    return fail("Windows didn’t report the screen size.");
                }
                let side = if op == WindowOp::Left {
                    Side::Left
                } else {
                    Side::Right
                };
                let goal = half(info.rcWork, side);
                set_frame(hwnd, goal, None);
                let placed = wait_until(limit, || {
                    let f = visible_frame(hwnd);
                    (f.left - goal.left).abs() <= 8 && (f.right - goal.right).abs() <= 8
                });
                let side = side.name();
                if placed {
                    return Ok(Report::new(
                        Outcome::Done,
                        format!("Moved {} to the {side} half.", app.name),
                    ));
                }
                fail(format!("{} didn’t fit the {side} half.", app.name))
            }
        }
    }
}

fn close(app: &App, hwnd: HWND) -> Step<Report> {
    unsafe {
        if !IsWindowEnabled(hwnd).as_bool() {
            return fail(format!(
                "{} is waiting for an answer in a dialog.",
                app.name
            ));
        }
        if PostMessageW(Some(hwnd), WM_CLOSE, WPARAM(0), LPARAM(0)).is_err() {
            return fail(format!("{} didn’t accept the request to close.", app.name));
        }
        let gone = || !IsWindow(Some(hwnd)).as_bool() || !IsWindowVisible(hwnd).as_bool();
        wait_until(Duration::from_secs(5), || {
            gone() || !IsWindowEnabled(hwnd).as_bool()
        });
        if gone() {
            return Ok(Report::new(Outcome::Done, format!("Closed {}.", app.name)));
        }
    }
    // Never answer the "save changes?" question for the user.
    fail(format!(
        "{} is still open. It may be asking whether to save.",
        app.name
    ))
}

fn send(inputs: &[INPUT]) -> bool {
    unsafe { SendInput(inputs, size_of::<INPUT>() as i32) == inputs.len() as u32 }
}

pub fn left_click(x: i32, y: i32) -> bool {
    let button = |flags: MOUSE_EVENT_FLAGS| INPUT {
        r#type: INPUT_MOUSE,
        Anonymous: INPUT_0 {
            mi: MOUSEINPUT {
                dwFlags: flags,
                ..Default::default()
            },
        },
    };
    let mut before = POINT::default();
    unsafe {
        let known = GetCursorPos(&mut before).is_ok();
        let sent = SetCursorPos(x, y).is_ok()
            && send(&[button(MOUSEEVENTF_LEFTDOWN), button(MOUSEEVENTF_LEFTUP)]);
        // Let the click land before giving the pointer back.
        std::thread::sleep(Duration::from_millis(60));
        if known {
            let _ = SetCursorPos(before.x, before.y);
        }
        sent
    }
}

pub fn type_units(units: &[u16]) -> bool {
    let key = |unit: u16, up: bool| INPUT {
        r#type: INPUT_KEYBOARD,
        Anonymous: INPUT_0 {
            ki: KEYBDINPUT {
                wVk: VIRTUAL_KEY(0),
                wScan: unit,
                dwFlags: if up {
                    KEYEVENTF_UNICODE | KEYEVENTF_KEYUP
                } else {
                    KEYEVENTF_UNICODE
                },
                ..Default::default()
            },
        },
    };
    let inputs: Vec<INPUT> = units
        .iter()
        .flat_map(|&u| [key(u, false), key(u, true)])
        .collect();
    send(&inputs)
}

/// A held Ctrl, Alt or Windows key would turn typed letters into shortcuts.
pub fn modifier_held() -> bool {
    [VK_CONTROL, VK_MENU, VK_LWIN, VK_RWIN]
        .iter()
        .any(|k| unsafe { GetAsyncKeyState(k.0 as i32) } as u16 & 0x8000 != 0)
}

pub fn run(action: Action, ticket: Ticket, allowed: &[String], line: &StopLine) -> Report {
    let _com = Com::new(false);
    // Reads a record, so an earlier Stop is no reason to withhold it.
    if let Action::DesktopCheck { app, step, back } = &action {
        return layout::check(app, step, *back, &ticket);
    }
    let stop = Stop {
        line,
        authorised: ticket.authorised(),
    };
    execute(action, &ticket, allowed, &stop).unwrap_or_else(|report| report)
}

fn execute(action: Action, ticket: &Ticket, allowed: &[String], stop: &Stop) -> Step<Report> {
    stop.check("Stopped before anything happened.")?;
    if !on_user_desktop() {
        return fail("The PC is locked or showing a Windows security prompt. Nothing ran.");
    }
    match &action {
        Action::DesktopLook { targets } => return layout::look(targets, allowed, stop),
        Action::DesktopPlace {
            app,
            window,
            side,
            keep,
        } => return layout::place(app, window, *side, keep, allowed, ticket, stop),
        Action::DesktopUnplace { app, step } => {
            return layout::unplace(app, step, allowed, ticket, stop)
        }
        _ => {}
    }
    let apps = installed_apps(allowed);
    let name = match &action {
        Action::OpenApp { app }
        | Action::DesktopWindow { app, .. }
        | Action::DesktopClose { app }
        | Action::DesktopScroll { app, .. }
        | Action::DesktopClick { app, .. }
        | Action::DesktopType { app, .. } => app,
        _ => unreachable!("handled above"),
    };
    let app = find_app(&apps, name)?;
    if matches!(action, Action::OpenApp { .. }) {
        return open_app(app, stop);
    }
    let window = the_window(app)?;
    let wants_input = matches!(
        action,
        Action::DesktopClick { .. } | Action::DesktopType { .. }
    );
    if wants_input && input_blocked(&window.program) {
        return fail(format!("Vayu doesn’t click or type in {}.", app.name));
    }
    stop.check("Stopped before anything happened.")?;
    match action {
        Action::DesktopWindow { op, .. } => arrange(app, window.hwnd, op),
        Action::DesktopClose { .. } => close(app, window.hwnd),
        Action::DesktopScroll {
            direction, amount, ..
        } => {
            bring_to_front(app, window.hwnd)?;
            uia::scroll(&app.name, window.hwnd, direction, amount.clamp(1, 20), stop)
        }
        Action::DesktopClick { control, .. } => {
            bring_to_front(app, window.hwnd)?;
            uia::click(&app.name, window.hwnd, &control, stop)
        }
        Action::DesktopType { text, .. } => {
            bring_to_front(app, window.hwnd)?;
            uia::type_text(&app.name, window.hwnd, &text, stop)
        }
        _ => unreachable!("handled above"),
    }
}
