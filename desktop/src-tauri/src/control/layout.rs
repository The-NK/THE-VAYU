//! Two windows side by side: look, place, put back, and say what happened.
//!
//! A look hands out one-use names bound to a window and its process. A place accepts
//! only those names, never takes focus, and writes a receipt that a check or an undo
//! reads later. Receipts and names live in memory only.

use super::win::{
    app_windows_of, focus_back, half, installed_apps, on_user_desktop, own_window, process_info,
    set_frame, top_level_windows, visible_frame, wait_until,
};
use super::{
    fail, find_app, program_stem, App, Outcome, Report, Seen, SeenWindow, Side, Step, Stop, Ticket,
};
use std::collections::{HashSet, VecDeque};
use std::mem::size_of;
use std::sync::{Mutex, MutexGuard};
use std::time::Duration;
use windows::core::GUID;
use windows::Win32::Foundation::{CloseHandle, FILETIME, HWND, RECT};
use windows::Win32::Graphics::Gdi::{
    GetMonitorInfoW, MonitorFromRect, MonitorFromWindow, HMONITOR, MONITORINFO, MONITORINFOEXW,
    MONITOR_DEFAULTTONEAREST, MONITOR_DEFAULTTONULL,
};
use windows::Win32::System::Threading::{
    GetProcessTimes, OpenProcess, PROCESS_QUERY_LIMITED_INFORMATION,
};
use windows::Win32::UI::Input::KeyboardAndMouse::IsWindowEnabled;
use windows::Win32::UI::WindowsAndMessaging::{
    GetForegroundWindow, GetSystemMetrics, GetWindow, GetWindowLongW, GetWindowPlacement,
    GetWindowRect, GetWindowThreadProcessId, IsIconic, IsWindow, IsZoomed, SetWindowPlacement,
    SetWindowPos, ShowWindowAsync, GWL_EXSTYLE, GWL_STYLE, GW_HWNDPREV, HWND_TOP, SM_CMONITORS,
    SWP_ASYNCWINDOWPOS, SWP_NOACTIVATE, SWP_NOMOVE, SWP_NOSIZE, SW_SHOWMAXIMIZED,
    SW_SHOWMINNOACTIVE, SW_SHOWNOACTIVATE, WINDOWPLACEMENT, WPF_ASYNCWINDOWPLACEMENT,
    WPF_RESTORETOMAXIMIZED, WS_EX_TOPMOST, WS_THICKFRAME,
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
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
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

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum State {
    /// Refused before anything moved.
    NotRun,
    Moved,
    Restored,
    /// Something was sent and its effect was not observed.
    Unsure,
}

#[derive(Clone)]
struct Before {
    placement: WINDOWPLACEMENT,
    outer: RECT,
    above: isize,
}

struct Receipt {
    step: String,
    window: Identity,
    before: Before,
    after: RECT,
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
}

static OFFERS: Mutex<Vec<Offer>> = Mutex::new(Vec::new());
static BOOK: Mutex<Option<Book>> = Mutex::new(None);

fn hold<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|e| e.into_inner())
}

fn with_book<T>(read: impl FnOnce(&mut Book) -> T) -> T {
    read(hold(&BOOK).get_or_insert_with(|| Book {
        receipts: VecDeque::new(),
        closed: HashSet::new(),
        // The process started at 0, and an empty book is complete from then on.
        since: 0,
    }))
}

fn write(receipt: Receipt) {
    with_book(|book| {
        book.receipts.push_back(receipt);
        if book.receipts.len() > KEEP {
            book.receipts.pop_front();
            book.since = super::clock();
        }
    });
}

fn update(step: &str, state: State, after: RECT) {
    with_book(|book| {
        if let Some(r) = book.receipts.iter_mut().find(|r| r.step == step) {
            r.state = state;
            r.after = after;
        }
    });
}

/// Names handed out for a review stop working. Called when the PC locks, shows a
/// security prompt, or has PC control turned off.
pub fn forget_offers() {
    hold(&OFFERS).clear();
}

/// Notes which placed windows the person has since moved. Runs a few times a second.
pub fn watch() {
    let Ok(mut book) = BOOK.try_lock() else {
        return;
    };
    for r in book.iter_mut().flat_map(|b| b.receipts.iter_mut()) {
        if r.state == State::Moved && !r.touched && !still_there(r) {
            r.touched = true;
        }
    }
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
    r.window.alive() && plain(hwnd) && close_to(visible_frame(hwnd), r.after)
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
    let screens = unsafe { GetSystemMetrics(SM_CMONITORS) }.clamp(1, 16) as u8;
    let seen = Seen {
        screen: screen.number(),
        screens,
        windows,
    };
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
            placement,
            outer,
            above,
        })
    }
}

pub fn place(
    app: &str,
    token: &str,
    side: Side,
    allowed: &[String],
    ticket: &Ticket,
    stop: &Stop,
) -> Step<Report> {
    let step = ticket.step.as_str();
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
            with_book(|b| b.closed.insert(step.into()));
            return Err(report);
        }
    };
    let goal = half(screen.work, side);
    write(Receipt {
        step: step.into(),
        window,
        before: before.clone(),
        after: goal,
        state: State::Unsure,
        touched: false,
    });
    let front = unsafe { GetForegroundWindow() };
    let layer = layer(hwnd);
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
    let placed = (0..2).any(|_| {
        going() && {
            set_frame(hwnd, goal, layer);
            wait_until(LIMIT / 2, fits)
        }
    });
    focus_back(front);
    let side = side.name();
    if placed {
        update(step, State::Moved, goal);
        return Ok(Report::new(
            Outcome::Done,
            format!("Moved {app} to the {side} half."),
        ));
    }
    // After Stop nothing moves again, not even back.
    if window.alive() && going() && put_back(hwnd, &before) {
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
    let shown = before.placement.showCmd;
    let minimized = shown == windows::Win32::UI::WindowsAndMessaging::SW_SHOWMINIMIZED.0 as u32;
    let maximized = shown == SW_SHOWMAXIMIZED.0 as u32;
    unsafe {
        if minimized || maximized {
            let mut placement = before.placement;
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
        let r = before.outer;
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
    if with_book(|b| b.closed.contains(&ticket.step)) {
        return fail("This action already ran once and won’t repeat.");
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
        if r.touched || !still_there(r) {
            r.touched = true;
            return Next::Say(Ok(left_alone(app)));
        }
        let screen = unsafe { MonitorFromRect(&r.before.outer, MONITOR_DEFAULTTONULL) };
        if plain_before(&r.before) && screen.is_invalid() {
            return Next::Say(kept(&format!("{app} was on a screen that is gone.")));
        }
        if let Err(report) = stop.check("Stopped before anything happened.") {
            return Next::Say(Err(report));
        }
        // Until the result is seen, neither "moved" nor "restored" is certain.
        r.state = State::Unsure;
        Next::Move(r.window, r.before.clone())
    });
    let (window, before) = match next {
        Next::Say(report) => return report,
        Next::Move(window, before) => (window, before),
    };
    let front = unsafe { GetForegroundWindow() };
    let back = put_back(window.window(), &before);
    focus_back(front);
    if back {
        update(step, State::Restored, before.outer);
        return Ok(coded("put_back", format!("Put {app} back where it was.")));
    }
    Ok(Report::new(
        Outcome::Unverified,
        format!("{app} may not be back. Check it on the PC."),
    ))
}

fn plain_before(before: &Before) -> bool {
    before.placement.showCmd == windows::Win32::UI::WindowsAndMessaging::SW_SHOWNORMAL.0 as u32
}

/// Answers from the receipt. Never moves anything.
pub fn check(app: &str, step: &str, back: bool, ticket: &Ticket) -> Report {
    let not_run = |book: &mut Book| {
        book.closed.insert(ticket.step.clone());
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
            Some((State::Moved, false)) if back => not_run(book),
            Some((State::Moved | State::Restored, _)) => {
                Report::new(Outcome::Done, format!("{app} was moved."))
            }
            Some((State::NotRun, _)) => not_run(book),
            Some((State::Unsure, _)) => Report::new(
                Outcome::Unverified,
                format!("This PC couldn’t confirm where {app} ended up. Check it on the PC."),
            ),
            // The book covers the whole time since the approval, so "missing" means "never ran".
            None if ticket.authorised() > book.since => not_run(book),
            None => Report::new(
                Outcome::Unverified,
                format!("This PC has no record of moving {app}. Check it on the PC."),
            ),
        }
    })
}
