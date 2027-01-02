//! Tests against real windows. Run them with `live/live.ps1`.

use super::layout::forget_offers;
use super::win::{focus_back, half, visible_frame, Com};
use super::{installed_apps, run, Action, Outcome, Report, Side, StopLine, Ticket};
use std::process::{Child, Command};
use std::time::{Duration, Instant};
use windows::core::{w, BOOL};
use windows::Win32::System::Com::{CoCreateInstance, CLSCTX_INPROC_SERVER};
use windows::Win32::UI::Accessibility::{
    CUIAutomation8, IUIAutomation, TreeScope_Subtree, UIA_CONTROLTYPE_ID,
};
use windows::Win32::Foundation::{HWND, LPARAM, RECT, WPARAM};
use windows::Win32::System::StationsAndDesktops::{
    CloseDesktop, CreateDesktopW, OpenDesktopW, SwitchDesktop, DESKTOP_CONTROL_FLAGS,
    DESKTOP_CREATEWINDOW, DESKTOP_SWITCHDESKTOP,
};
use windows::Win32::UI::WindowsAndMessaging::{
    EnumWindows, FindWindowExW, GetForegroundWindow, GetWindowRect, GetWindowTextW,
    GetWindowThreadProcessId, IsIconic, IsWindowVisible, IsZoomed, SendMessageW, SetWindowPos,
    ShowWindow, SystemParametersInfoW, SPI_GETWORKAREA, SPI_SETWORKAREA, SWP_NOACTIVATE,
    SWP_NOZORDER, SW_MAXIMIZE, SW_MINIMIZE, SYSTEM_PARAMETERS_INFO_UPDATE_FLAGS, WM_GETTEXT,
    WM_GETTEXTLENGTH, WM_SETTEXT,
};

fn go(json: &str) -> Report {
    go_with(json, &StopLine::new())
}

fn go_with(json: &str, stop: &StopLine) -> Report {
    static STEP: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
    let step = STEP.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
    go_as(json, &format!("step_{step}"), 0, stop)
}

fn fixture_allowed() -> Vec<String> {
    installed_apps(&[])
        .into_iter()
        .filter(|a| a.name == "Vayu Fixture")
        .map(|a| a.id)
        .collect()
}

fn go_as(json: &str, step: &str, age_ms: u64, stop: &StopLine) -> Report {
    go_allowed(json, step, age_ms, stop, &fixture_allowed())
}

fn go_allowed(
    json: &str,
    step: &str,
    age_ms: u64,
    stop: &StopLine,
    allowed: &[String],
) -> Report {
    super::clock();
    std::thread::sleep(Duration::from_millis(5));
    // Stamp the approval before listing apps, so a slow Start-menu read cannot
    // make a stopped request look newer than Stop.
    let ticket = Ticket::new(step, age_ms);
    let action: Action = serde_json::from_str(json).expect(json);
    let start = Instant::now();
    let report = run(action, ticket, &allowed, stop);
    println!(
        "{:>5} ms  {:?}  {}",
        start.elapsed().as_millis(),
        report.outcome,
        report.detail
    );
    report
}

fn act(action: &str, params: &str) -> Report {
    go(&format!(r#"{{"action":"{action}","params":{params}}}"#))
}

fn done(action: &str, params: &str) {
    let report = act(action, params);
    assert_eq!(
        report.outcome,
        Outcome::Done,
        "{action} {params}: {}",
        report.detail
    );
}

fn refused(action: &str, params: &str, why: &str) {
    let report = act(action, params);
    assert_eq!(
        report.outcome,
        Outcome::Failed,
        "{action} {params}: {}",
        report.detail
    );
    assert!(report.detail.contains(why), "{}", report.detail);
}

fn dir() -> String {
    std::env::var("VAYU_LIVE_DIR").expect("run live/live.ps1")
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_1_notepad_open_type_arrange_and_close() {
    done("open_app", r#"{"app":"Notepad"}"#);
    done(
        "desktop_type",
        r#"{"app":"Notepad","text":"Vayu types here. नमस्ते నమస్తే 🙂"}"#,
    );
    done("desktop_window", r#"{"app":"Notepad","op":"maximize"}"#);
    done("desktop_window", r#"{"app":"Notepad","op":"restore"}"#);
    done("desktop_window", r#"{"app":"Notepad","op":"left"}"#);
    done("desktop_window", r#"{"app":"Notepad","op":"right"}"#);
    done("desktop_window", r#"{"app":"Notepad","op":"minimize"}"#);
    done("desktop_window", r#"{"app":"Notepad","op":"focus"}"#);
    // Unsaved text: Vayu must leave the question to the user.
    refused("desktop_close", r#"{"app":"Notepad"}"#, "still open");
    refused("desktop_type", r#"{"app":"Notepad","text":"x"}"#, "dialog");
    done(
        "desktop_click",
        r#"{"app":"Notepad","control":"Don't Save"}"#,
    );
    refused(
        "desktop_window",
        r#"{"app":"Notepad","op":"focus"}"#,
        "isn’t open",
    );
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_2_scroll_and_stop() {
    let mut notepad = Command::new("notepad.exe")
        .arg(format!("{}\\long.txt", dir()))
        .spawn()
        .unwrap();
    std::thread::sleep(Duration::from_secs(2));
    done(
        "desktop_scroll",
        r#"{"app":"Notepad","direction":"down","amount":5}"#,
    );
    done(
        "desktop_scroll",
        r#"{"app":"Notepad","direction":"up","amount":20}"#,
    );
    let top = act(
        "desktop_scroll",
        r#"{"app":"Notepad","direction":"up","amount":1}"#,
    );
    assert!(top.detail.contains("already at the top"), "{}", top.detail);

    let stop = StopLine::new();
    let text = "abcdefghij".repeat(100);
    let report = std::thread::scope(|s| {
        s.spawn(|| {
            std::thread::sleep(Duration::from_millis(1600));
            stop.stop();
        });
        go_with(
            &format!(r#"{{"action":"desktop_type","params":{{"app":"Notepad","text":"{text}"}}}}"#),
            &stop,
        )
    });
    assert_eq!(report.outcome, Outcome::Stopped, "{}", report.detail);
    let _ = notepad.kill();
    let _ = notepad.wait();
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_3_calculator_buttons() {
    done("open_app", r#"{"app":"Calculator"}"#);
    done("desktop_click", r#"{"app":"Calculator","control":"7"}"#);
    // The classic Calculator shows nothing new after Add, and the report must say so.
    let add = act("desktop_click", r#"{"app":"Calculator","control":"Add"}"#);
    assert!(
        matches!(add.outcome, Outcome::Done | Outcome::Unverified),
        "{}",
        add.detail
    );
    done("desktop_click", r#"{"app":"Calculator","control":"5"}"#);
    done(
        "desktop_click",
        r#"{"app":"Calculator","control":"Equals"}"#,
    );
    refused("desktop_type", r#"{"app":"Calculator","text":"1"}"#, "");
    done("desktop_close", r#"{"app":"Calculator"}"#);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_4_refusals() {
    refused(
        "open_app",
        r#"{"app":"Vayu Hidden Shell"}"#,
        "No app with that name",
    );
    refused(
        "open_app",
        r#"{"app":"Command Prompt"}"#,
        "No app with that name",
    );
    done("open_app", r#"{"app":"Vayu Fixture"}"#);
    done(
        "desktop_click",
        r#"{"app":"Vayu Fixture","control":"Add one"}"#,
    );
    done(
        "desktop_click",
        r#"{"app":"Vayu Fixture","control":"Remember"}"#,
    );
    refused(
        "desktop_click",
        r#"{"app":"Vayu Fixture","control":"Twin"}"#,
        "2 controls",
    );
    refused(
        "desktop_click",
        r#"{"app":"Vayu Fixture","control":"Locked"}"#,
        "no visible control",
    );
    refused(
        "desktop_click",
        r#"{"app":"Vayu Fixture","control":"Pay now"}"#,
        "payment",
    );
    refused(
        "desktop_type",
        r#"{"app":"Vayu Fixture","text":"x"}"#,
        "no text field",
    );
    let quiet = act(
        "desktop_click",
        r#"{"app":"Vayu Fixture","control":"Quiet"}"#,
    );
    assert_eq!(quiet.outcome, Outcome::Unverified, "{}", quiet.detail);
    // The message box blocks Invoke until it is answered.
    done("desktop_click", r#"{"app":"Vayu Fixture","control":"Ask"}"#);
    refused(
        "desktop_click",
        r#"{"app":"Vayu Fixture","control":"Add one"}"#,
        "no visible control",
    );
    done("desktop_click", r#"{"app":"Vayu Fixture","control":"OK"}"#);
    done("desktop_close", r#"{"app":"Vayu Fixture"}"#);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_5_password_field_and_two_windows() {
    let exe = format!("{}\\VayuFixture.exe", dir());
    let mut second = Command::new(&exe).spawn().unwrap();
    std::thread::sleep(Duration::from_secs(1));
    let mut secret = Command::new(&exe).arg("secret").spawn().unwrap();
    std::thread::sleep(Duration::from_secs(2));
    // Neither window was opened or raised by Vayu, so it must not guess.
    refused(
        "desktop_click",
        r#"{"app":"Vayu Fixture","control":"Add one"}"#,
        "2 windows",
    );
    let _ = second.kill();
    let _ = second.wait();
    refused(
        "desktop_type",
        r#"{"app":"Vayu Fixture","text":"x"}"#,
        "password",
    );
    // The first window is now the one Vayu used last, so a second is no longer ambiguous.
    let mut third = Command::new(&exe).spawn().unwrap();
    std::thread::sleep(Duration::from_secs(2));
    refused(
        "desktop_type",
        r#"{"app":"Vayu Fixture","text":"x"}"#,
        "password",
    );
    for child in [&mut secret, &mut third] {
        let _ = child.kill();
        let _ = child.wait();
    }
}

// --- two windows side by side ----------------------------------------------

/// A window the test started. It is measured here without the code under test.
struct Win {
    child: Child,
    hwnd: HWND,
}

impl Win {
    fn start(program: &str, args: &[&str]) -> Self {
        struct Find(u32, HWND);
        unsafe extern "system" fn first(hwnd: HWND, out: LPARAM) -> BOOL {
            let find = &mut *(out.0 as *mut Find);
            let mut pid = 0;
            GetWindowThreadProcessId(hwnd, Some(&mut pid));
            let ours = pid == find.0 && IsWindowVisible(hwnd).as_bool();
            if ours {
                find.1 = hwnd;
            }
            (!ours).into()
        }
        let child = Command::new(program).args(args).spawn().unwrap();
        let mut find = Find(child.id(), HWND::default());
        let start = Instant::now();
        while find.1.is_invalid() && start.elapsed() < Duration::from_secs(10) {
            std::thread::sleep(Duration::from_millis(50));
            let _ = unsafe { EnumWindows(Some(first), LPARAM(&mut find as *mut _ as isize)) };
        }
        assert!(!find.1.is_invalid(), "{program} showed no window");
        std::thread::sleep(Duration::from_millis(700));
        Self {
            child,
            hwnd: find.1,
        }
    }

    fn rect(&self) -> (i32, i32, i32, i32) {
        rect_of(self.hwnd)
    }

    fn nudge(&self, x: i32, y: i32) {
        let (l, t, r, b) = self.rect();
        let flags = SWP_NOACTIVATE | SWP_NOZORDER;
        unsafe { SetWindowPos(self.hwnd, None, l + x, t + y, r - l, b - t, flags) }.unwrap();
        std::thread::sleep(Duration::from_millis(200));
    }

    fn fills(&self, side: Side) -> bool {
        let (now, goal) = (visible_frame(self.hwnd), half(work_area(), side));
        (now.left - goal.left).abs() <= 2
            && (now.right - goal.right).abs() <= 2
            && (now.top - goal.top).abs() <= 2
            && (now.bottom - goal.bottom).abs() <= 2
    }
}

impl Drop for Win {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
        std::thread::sleep(Duration::from_millis(200));
    }
}

fn rect_of(hwnd: HWND) -> (i32, i32, i32, i32) {
    let mut r = RECT::default();
    unsafe { GetWindowRect(hwnd, &mut r) }.unwrap();
    (r.left, r.top, r.right, r.bottom)
}

fn work_area() -> RECT {
    let mut area = RECT::default();
    unsafe {
        SystemParametersInfoW(
            SPI_GETWORKAREA,
            0,
            Some(&mut area as *mut _ as *mut _),
            SYSTEM_PARAMETERS_INFO_UPDATE_FLAGS(0),
        )
    }
    .unwrap();
    area
}

fn set_work_area(mut area: RECT) {
    unsafe {
        SystemParametersInfoW(
            SPI_SETWORKAREA,
            0,
            Some(&mut area as *mut _ as *mut _),
            SYSTEM_PARAMETERS_INFO_UPDATE_FLAGS(0),
        )
    }
    .unwrap();
    std::thread::sleep(Duration::from_millis(300));
}

/// Focus, selected characters and position of the document being typed in.
fn essay_state(essay: &Win) -> (bool, isize, (i32, i32, i32, i32)) {
    const EM_GETSEL: u32 = 0xB0;
    let caret = unsafe {
        let mut edit = HWND::default();
        // The class name carries a run-specific suffix, so take the only child.
        if let Ok(child) = FindWindowExW(Some(essay.hwnd), None, None, None) {
            edit = child;
        }
        SendMessageW(edit, EM_GETSEL, None, None).0
    };
    let front = unsafe { GetForegroundWindow() } == essay.hwnd;
    (front, caret, essay.rect())
}

fn window_title(hwnd: HWND) -> String {
    let mut buf = [0u16; 256];
    let n = unsafe { GetWindowTextW(hwnd, &mut buf) } as usize;
    String::from_utf16_lossy(&buf[..n])
}

fn notepad_edit(notes: &Win) -> HWND {
    unsafe { FindWindowExW(Some(notes.hwnd), None, w!("Edit"), None) }.unwrap_or_default()
}

fn notepad_text(notes: &Win) -> String {
    let edit = notepad_edit(notes);
    let len = unsafe { SendMessageW(edit, WM_GETTEXTLENGTH, None, None) }.0 as usize;
    let mut buf = vec![0u16; len + 1];
    unsafe {
        SendMessageW(
            edit,
            WM_GETTEXT,
            Some(WPARAM(buf.len())),
            Some(LPARAM(buf.as_mut_ptr() as isize)),
        );
    }
    String::from_utf16_lossy(&buf[..len])
}

fn notepad_sel(notes: &Win) -> isize {
    const EM_GETSEL: u32 = 0xB0;
    unsafe { SendMessageW(notepad_edit(notes), EM_GETSEL, None, None) }.0
}

fn set_notepad(notes: &Win, text: &str, start: usize, end: usize) {
    let edit = notepad_edit(notes);
    assert!(!edit.is_invalid(), "Notepad has no Edit control");
    let mut wide: Vec<u16> = text.encode_utf16().chain(std::iter::once(0)).collect();
    unsafe {
        SendMessageW(
            edit,
            WM_SETTEXT,
            None,
            Some(LPARAM(wide.as_mut_ptr() as isize)),
        );
        SendMessageW(
            edit,
            0xB1,
            Some(WPARAM(start)),
            Some(LPARAM(end as isize)),
        );
    }
}

fn notes_state(notes: &Win) -> (String, String, isize, (i32, i32, i32, i32)) {
    (
        window_title(notes.hwnd),
        notepad_text(notes),
        notepad_sel(notes),
        notes.rect(),
    )
}

fn look(targets: &str) -> Vec<(String, u8, String, &'static str)> {
    let report = act("desktop_look", &format!(r#"{{"targets":{targets}}}"#));
    assert_eq!(report.outcome, Outcome::Done, "{}", report.detail);
    let raw = serde_json::to_string(&report).unwrap();
    assert!(!raw.contains("title") && !raw.contains("long.txt"), "{raw}");
    report
        .seen
        .unwrap()
        .windows
        .into_iter()
        .map(|w| (w.window, w.target, w.app, w.r#where))
        .collect()
}

fn place_as(
    step: &str,
    age_ms: u64,
    app: &str,
    token: &str,
    side: &str,
    stop: &StopLine,
) -> Report {
    let json = format!(
        r#"{{"action":"desktop_place","params":{{"app":"{app}","window":"{token}","side":"{side}"}}}}"#
    );
    go_as(&json, step, age_ms, stop)
}

fn place(step: &str, app: &str, token: &str, side: &str) -> Report {
    place_as(step, 0, app, token, side, &StopLine::new())
}

fn unplace(app: &str, step: &str) -> Report {
    act(
        "desktop_unplace",
        &format!(r#"{{"app":"{app}","step":"{step}"}}"#),
    )
}

fn check(app: &str, step: &str, age_ms: u64) -> Report {
    let json =
        format!(r#"{{"action":"desktop_check","params":{{"app":"{app}","step":"{step}"}}}}"#);
    go_as(&json, step, age_ms, &StopLine::new())
}

fn fixture(args: &[&str]) -> Win {
    Win::start(&format!("{}\\VayuFixture.exe", dir()), args)
}

fn essay() -> Win {
    let essay = Win::start(&format!("{}\\VayuEssay.exe", dir()), &["essay"]);
    for _ in 0..4 {
        focus_back(essay.hwnd);
        std::thread::sleep(Duration::from_millis(250));
        let (front, caret, _) = essay_state(&essay);
        if front && caret > 0 {
            return essay;
        }
    }
    let (front, caret, _) = essay_state(&essay);
    panic!("the essay is not ready: front={front} caret={caret}");
}

const BOTH: &str = r#"["Vayu Fixture","notes"]"#;

#[test]
#[ignore = "needs an interactive desktop"]
fn live_6_study_layout_keeps_typing_and_undoes_only_its_own_moves() {
    let web = fixture(&[]);
    let wrong = Win::start("notepad.exe", &[&format!("{}\\long.txt", dir())]);
    let right_one = Win::start("notepad.exe", &[]);
    // Notepad reopens where it last was, which may be one of the halves.
    wrong.nudge(-60, 25);
    right_one.nudge(-90, 45);
    let essay = essay();
    let (typing, web_start, wrong_start) = (essay_state(&essay), web.rect(), wrong.rect());

    let seen = look(BOTH);
    let list: Vec<_> = seen.iter().map(|w| (w.1, w.2.as_str(), w.3)).collect();
    assert_eq!(
        list,
        [
            (0, "Vayu Fixture", "middle"),
            (1, "Notepad", "middle"),
            (1, "Notepad", "middle")
        ]
    );
    assert_eq!((web.rect(), wrong.rect()), (web_start, wrong_start));

    // Listed front to back, so the Notepad opened last comes first.
    assert_eq!(
        place("w1", "Vayu Fixture", &seen[0].0, "right").outcome,
        Outcome::Done
    );
    assert_eq!(
        place("w2", "Notepad", &seen[1].0, "left").outcome,
        Outcome::Done
    );
    assert!(web.fills(Side::Right) && right_one.fills(Side::Left));
    assert_eq!(wrong.rect(), wrong_start, "the other Notepad moved");
    assert_eq!(essay_state(&essay), typing, "typing was disturbed");

    // A repeated step and a used name both do nothing.
    assert_eq!(
        place("w1", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Failed
    );
    assert_eq!(
        place("w3", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Failed
    );
    assert!(web.fills(Side::Right));

    // Whoever lost the reply can ask. Asking about a step that never came closes it.
    assert_eq!(check("Notepad", "w2", 0).outcome, Outcome::Done);
    let never = check("Notepad", "w4", 0);
    assert_eq!(
        (never.outcome, never.code),
        (Outcome::Failed, Some("not_run"))
    );
    assert_eq!(
        place("w4", "Notepad", &seen[2].0, "left").outcome,
        Outcome::Failed
    );
    assert_eq!(wrong.rect(), wrong_start);
    // Approved before this run of Vayu: absence from the record proves nothing.
    assert_eq!(
        check("Notepad", "w5", u64::MAX).outcome,
        Outcome::Unverified
    );

    // The person moves Notepad away and exactly back. Undo must keep that later revision
    // even when the visible rectangle matches the earlier receipt.
    right_one.nudge(40, 30);
    right_one.nudge(-40, -30);
    let owned = right_one.rect();
    let left_alone = unplace("Notepad", "w2");
    assert!(
        left_alone.detail.contains("You moved"),
        "{}",
        left_alone.detail
    );
    assert_eq!(left_alone.code, Some("kept"));
    assert_eq!(right_one.rect(), owned);
    assert_eq!(unplace("Vayu Fixture", "w1").code, Some("put_back"));
    assert_eq!(web.rect(), web_start);
    assert!(unplace("Vayu Fixture", "w1")
        .detail
        .contains("already back"));
    assert_eq!(essay_state(&essay), typing, "Undo disturbed typing");
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_7_layout_refuses_what_changed_since_the_review() {
    let mut web = fixture(&[]);
    let essay = essay();
    let typing = essay_state(&essay);
    let only = r#"["Vayu Fixture"]"#;
    let start = web.rect();
    let refused = |step: &str, token: &str, why: &str| {
        let report = place(step, "Vayu Fixture", token, "left");
        assert_eq!(report.outcome, Outcome::Failed, "{}", report.detail);
        assert!(report.detail.contains(why), "{}", report.detail);
    };

    // PC control off, a lock or a security prompt drops the names.
    let token = look(only)[0].0.clone();
    forget_offers();
    refused("r1", &token, "may have changed");

    // A smaller usable area stands in for a screen that was unplugged or resized.
    let token = look(only)[0].0.clone();
    let area = work_area();
    set_work_area(RECT {
        bottom: area.bottom - 60,
        ..area
    });
    let report = place("r2", "Vayu Fixture", &token, "left");
    set_work_area(area);
    assert!(
        report.detail.contains("screen changed"),
        "{}",
        report.detail
    );

    // Another input desktop is what Windows shows for sign-in and UAC.
    let token = look(only)[0].0.clone();
    let report = unsafe {
        let access = DESKTOP_SWITCHDESKTOP.0 | DESKTOP_CREATEWINDOW.0;
        let other = CreateDesktopW(
            w!("VayuTest"),
            None,
            None,
            DESKTOP_CONTROL_FLAGS(0),
            access,
            None,
        )
        .unwrap();
        let home = OpenDesktopW(w!("Default"), DESKTOP_CONTROL_FLAGS(0), false, access).unwrap();
        SwitchDesktop(other).unwrap();
        let report = place("r3", "Vayu Fixture", &token, "left");
        SwitchDesktop(home).unwrap();
        let _ = CloseDesktop(other);
        let _ = CloseDesktop(home);
        report
    };
    assert!(report.detail.contains("locked"), "{}", report.detail);
    assert_eq!(web.rect(), start);

    // Approved, then stopped, then delivered.
    let token = look(only)[0].0.clone();
    let line = StopLine::new();
    std::thread::sleep(Duration::from_millis(100));
    line.stop();
    let late = place_as("r4", 100, "Vayu Fixture", &token, "left", &line);
    assert_eq!(late.outcome, Outcome::Stopped);
    assert_eq!(web.rect(), start);

    let token = look(only)[0].0.clone();
    let _ = web.child.kill();
    let _ = web.child.wait();
    web = fixture(&[]);
    refused("r5", &token, "closed");

    // A window too wide for half the screen goes back instead of staying half done.
    drop(web);
    let wide = fixture(&["wide"]);
    let start = wide.rect();
    let token = look(only)[0].0.clone();
    refused("r6", &token, "put it back");
    assert_eq!(wide.rect(), start);

    // Stop while Vayu is still trying: no second try, and no move back either.
    let token = look(only)[0].0.clone();
    let line = StopLine::new();
    let handle = wide.hwnd.0 as isize;
    let (report, at_stop) = std::thread::scope(|s| {
        let at_stop = s.spawn(|| {
            std::thread::sleep(Duration::from_millis(400));
            line.stop();
            std::thread::sleep(Duration::from_millis(50));
            rect_of(HWND(handle as *mut _))
        });
        let report = place_as("r7", 0, "Vayu Fixture", &token, "left", &line);
        (report, at_stop.join().unwrap())
    });
    assert_eq!(report.outcome, Outcome::Unverified, "{}", report.detail);
    assert_ne!(at_stop, start, "the Stop came before the first try");
    assert_eq!(wide.rect(), at_stop, "the window moved again after Stop");
    let (_, caret, rect) = essay_state(&essay);
    assert_eq!((caret, rect), (typing.1, typing.2));
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_8_layout_restores_minimized_and_maximized_windows() {
    let web = fixture(&[]);
    let essay = essay();
    let start = web.rect();
    for (i, (show, name)) in [(SW_MINIMIZE, "minimized"), (SW_MAXIMIZE, "maximized")]
        .into_iter()
        .enumerate()
    {
        unsafe {
            let _ = ShowWindow(web.hwnd, show);
        }
        std::thread::sleep(Duration::from_millis(500));
        focus_back(essay.hwnd);
        std::thread::sleep(Duration::from_millis(500));
        let typing = essay_state(&essay);
        let seen = look(r#"["Vayu Fixture"]"#);
        assert_eq!(seen[0].3, name);
        let step = format!("m{i}");
        assert_eq!(
            place(&step, "Vayu Fixture", &seen[0].0, "right").outcome,
            Outcome::Done
        );
        assert!(web.fills(Side::Right));
        assert_eq!(essay_state(&essay), typing, "{name}: typing was disturbed");
        assert_eq!(unplace("Vayu Fixture", &step).outcome, Outcome::Done);
        let state = unsafe { (IsIconic(web.hwnd).as_bool(), IsZoomed(web.hwnd).as_bool()) };
        assert_eq!(state, (name == "minimized", name == "maximized"));
        assert_eq!(essay_state(&essay), typing, "{name}: Undo disturbed typing");
    }
    done("desktop_window", r#"{"app":"Vayu Fixture","op":"restore"}"#);
    assert_eq!(web.rect(), start, "the normal size was lost");
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_8b_undo_obeys_the_app_list_and_open_dialogs() {
    let web = fixture(&[]);
    let start = web.rect();
    let token = look(r#"["Vayu Fixture"]"#)[0].0.clone();
    assert_eq!(
        place("d1", "Vayu Fixture", &token, "right").outcome,
        Outcome::Done
    );
    done("desktop_click", r#"{"app":"Vayu Fixture","control":"Ask"}"#);
    let waiting = unplace("Vayu Fixture", "d1");
    assert_eq!(waiting.outcome, Outcome::Failed, "{}", waiting.detail);
    assert!(waiting.detail.contains("dialog"), "{}", waiting.detail);
    done("desktop_click", r#"{"app":"Vayu Fixture","control":"OK"}"#);

    // The owner takes the app off the list after the move.
    let json = r#"{"action":"desktop_unplace","params":{"app":"Vayu Fixture","step":"d1"}}"#;
    let ticket = Ticket::new("d2", 0);
    let report = run(
        serde_json::from_str(json).unwrap(),
        ticket,
        &[],
        &StopLine::new(),
    );
    assert!(
        report.detail.contains("no longer control"),
        "{}",
        report.detail
    );
    assert!(web.fills(Side::Right));

    assert_eq!(unplace("Vayu Fixture", "d1").code, Some("put_back"));
    assert_eq!(web.rect(), start);
}

/// How long typing goes on after a local Stop, read from Notepad itself.
#[test]
#[ignore = "needs an interactive desktop"]
fn live_9_stop_fence() {
    let notepad = Win::start("notepad.exe", &[]);
    let edit = unsafe { FindWindowExW(Some(notepad.hwnd), None, w!("Edit"), None) }.unwrap();
    let edit = edit.0 as isize;
    let length = move || unsafe {
        SendMessageW(
            HWND(edit as *mut _),
            WM_GETTEXTLENGTH,
            Some(WPARAM(0)),
            None,
        )
        .0
    };
    let text = "abcdefghij".repeat(100);
    let json =
        format!(r#"{{"action":"desktop_type","params":{{"app":"Notepad","text":"{text}"}}}}"#);
    let (mut fence, mut answer) = (Vec::new(), Vec::new());
    for i in 0..100u64 {
        let line = StopLine::new();
        let before = length();
        let (last, stopped, ended) = std::thread::scope(|s| {
            let job = s.spawn(|| {
                let report = go_with(&json, &line);
                (report, Instant::now())
            });
            while length() == before && !job.is_finished() {
                std::thread::sleep(Duration::from_millis(2));
            }
            // Spread over the action, so the Stop lands at a different point each time.
            std::thread::sleep(Duration::from_millis(i % 25 * 4));
            line.stop();
            let stopped = Instant::now();
            let (mut seen, mut last) = (length(), Duration::ZERO);
            while stopped.elapsed() < Duration::from_millis(400) {
                let now = length();
                if now != seen {
                    (seen, last) = (now, stopped.elapsed());
                }
                std::thread::sleep(Duration::from_millis(1));
            }
            let (report, at) = job.join().unwrap();
            assert_eq!(
                report.outcome,
                Outcome::Stopped,
                "run {i}: {}",
                report.detail
            );
            assert_eq!(length(), seen, "run {i}: typed after the wait");
            (last, stopped, at)
        });
        fence.push(last.as_millis());
        answer.push(ended.duration_since(stopped).as_millis());
    }
    fence.sort();
    answer.sort();
    let show = |name: &str, v: &[u128]| {
        println!(
            "{name}: n={} p50={} p95={} max={} ms",
            v.len(),
            v[49],
            v[94],
            v[99]
        )
    };
    show("last letter after Stop", &fence);
    show("Vayu answered after Stop", &answer);
    assert!(fence[94] <= 100, "p95 {} ms", fence[94]);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_10_undo_survives_reopening_the_saved_record() {
    let dir = std::env::temp_dir().join(format!("vayu-live-moves-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    super::layout::reset_book();
    super::layout::keep_in(dir.clone());

    let web = fixture(&[]);
    let start = web.rect();
    let only = r#"["Vayu Fixture"]"#;
    let seen = look(only);
    assert_eq!(
        place("k1", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    assert!(web.fills(Side::Left));

    // Same as closing Vayu and opening it again, while the window stays open.
    super::layout::reset_book();
    super::layout::keep_in(dir.clone());
    assert_eq!(check("Vayu Fixture", "k1", u64::MAX).outcome, Outcome::Done);
    assert_eq!(unplace("Vayu Fixture", "k1").code, Some("put_back"));
    assert_eq!(web.rect(), start);

    let seen = look(only);
    assert_eq!(
        place("k2", "Vayu Fixture", &seen[0].0, "right").outcome,
        Outcome::Done
    );
    super::layout::reset_book();
    super::layout::keep_in(dir.clone());
    web.nudge(30, 20);
    let moved = web.rect();
    let left = unplace("Vayu Fixture", "k2");
    assert_eq!(left.code, Some("kept"), "{}", left.detail);
    assert_eq!(web.rect(), moved);

    let seen = look(only);
    assert_eq!(
        place("k3", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    let placed = web.rect();
    std::fs::write(dir.join("moves.json"), b"{broken").unwrap();
    super::layout::reset_book();
    super::layout::keep_in(dir.clone());
    let refused = unplace("Vayu Fixture", "k3");
    assert!(refused.detail.contains("no record"), "{}", refused.detail);
    assert_eq!(web.rect(), placed, "a damaged record moved the window");
    let unknown = check("Vayu Fixture", "k3", 0);
    assert_eq!(unknown.outcome, Outcome::Unverified);
    assert_ne!(unknown.code, Some("not_run"));

    super::layout::reset_book();
    let _ = std::fs::remove_dir_all(&dir);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_11_an_unfinished_receipt_is_settled_from_the_window() {
    let dir = std::env::temp_dir().join(format!("vayu-live-unsure-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    super::layout::reset_book();
    super::layout::keep_in(dir.clone());

    let web = fixture(&[]);
    let start = web.rect();
    let only = r#"["Vayu Fixture"]"#;
    let seen = look(only);
    assert_eq!(
        place("u1", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    assert!(web.fills(Side::Left));
    let placed = web.rect();

    // The window moved, and the process stopped before the receipt said so.
    let path = dir.join("moves.json");
    let mut kept: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    kept["receipts"][0]["state"] = serde_json::json!("Unsure");
    std::fs::write(&path, serde_json::to_vec(&kept).unwrap()).unwrap();
    super::layout::reset_book();
    super::layout::keep_in(dir.clone());

    let settled = check("Vayu Fixture", "u1", 0);
    assert_eq!(settled.outcome, Outcome::Done, "{}", settled.detail);
    assert_eq!(web.rect(), placed, "checking moved the window");
    assert_eq!(check("Vayu Fixture", "u1", 0).outcome, Outcome::Done);
    assert_eq!(unplace("Vayu Fixture", "u1").code, Some("put_back"));
    assert_eq!(web.rect(), start);

    super::layout::reset_book();
    let _ = std::fs::remove_dir_all(&dir);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_12_a_closed_layout_window_moves_nothing() {
    let first = fixture(&[]);
    let second = fixture(&[]);
    let seen = look(r#"["Vayu Fixture"]"#);
    assert!(seen.len() >= 2, "two fixture windows");
    let keep: Vec<String> = seen.iter().map(|row| row.0.clone()).collect();
    let target = seen[0].0.clone();
    let start = first.rect();
    drop(second);
    std::thread::sleep(Duration::from_millis(400));
    let keep_json = keep
        .iter()
        .map(|token| format!("\"{token}\""))
        .collect::<Vec<_>>()
        .join(",");
    let report = go(&format!(
        r#"{{"action":"desktop_place","params":{{"app":"Vayu Fixture","window":"{target}","side":"left","keep":[{keep_json}]}}}}"#
    ));
    assert_eq!(report.outcome, Outcome::Failed, "{}", report.detail);
    assert_eq!(first.rect(), start, "the remaining window moved");
    drop(first);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_13_a_layout_still_moves_the_second_reviewed_window() {
    let web = fixture(&[]);
    let notes = Win::start("notepad.exe", &[]);
    notes.nudge(-40, 20);
    let seen = look(BOTH);
    let keep = seen
        .iter()
        .map(|row| format!("\"{}\"", row.0))
        .collect::<Vec<_>>()
        .join(",");
    let first = go(&format!(
        r#"{{"action":"desktop_place","params":{{"app":"Vayu Fixture","window":"{}","side":"right","keep":[{keep}]}}}}"#,
        seen[0].0
    ));
    assert_eq!(first.outcome, Outcome::Done, "{}", first.detail);
    let second = go(&format!(
        r#"{{"action":"desktop_place","params":{{"app":"Notepad","window":"{}","side":"left","keep":[{keep}]}}}}"#,
        seen[1].0
    ));
    assert_eq!(second.outcome, Outcome::Done, "{}", second.detail);
    assert!(web.fills(Side::Right) && notes.fills(Side::Left));
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_14_a_replaced_window_does_not_take_the_old_layout() {
    let first = fixture(&[]);
    let second = fixture(&[]);
    let start = first.rect();
    let seen = look(r#"["Vayu Fixture"]"#);
    assert!(seen.len() >= 2, "two fixture windows");
    let keep: Vec<String> = seen.iter().map(|row| row.0.clone()).collect();
    let target = seen[0].0.clone();
    drop(second);
    std::thread::sleep(Duration::from_millis(400));
    let replacement = fixture(&[]);
    let replacement_start = replacement.rect();
    let keep_json = keep
        .iter()
        .map(|token| format!("\"{token}\""))
        .collect::<Vec<_>>()
        .join(",");
    let report = go(&format!(
        r#"{{"action":"desktop_place","params":{{"app":"Vayu Fixture","window":"{target}","side":"left","keep":[{keep_json}]}}}}"#
    ));
    assert_eq!(report.outcome, Outcome::Failed, "{}", report.detail);
    assert_eq!(first.rect(), start, "the remaining original window moved");
    assert_eq!(
        replacement.rect(),
        replacement_start,
        "the replacement window moved"
    );
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_15_undo_keeps_a_window_moved_away_and_back() {
    let web = fixture(&[]);
    let start = web.rect();
    let only = r#"["Vayu Fixture"]"#;
    let seen = look(only);
    assert_eq!(
        place("j4", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    assert!(web.fills(Side::Left));
    let placed = web.rect();
    web.nudge(40, 30);
    web.nudge(-40, -30);
    assert_eq!(web.rect(), placed, "the fixture did not return");
    let left_alone = unplace("Vayu Fixture", "j4");
    assert_eq!(left_alone.code, Some("kept"), "{}", left_alone.detail);
    assert_eq!(web.rect(), placed, "Undo restored a later revision");
    assert_ne!(web.rect(), start);
}

fn moves_dir(name: &str) -> std::path::PathBuf {
    let dir = std::env::temp_dir().join(format!("vayu-live-{name}-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    super::layout::reset_book();
    super::layout::keep_in(dir.clone());
    dir
}

fn reopen(dir: &std::path::Path) {
    super::layout::reset_book();
    super::layout::keep_in(dir.to_path_buf());
    super::layout::watch();
}

fn finish(dir: &std::path::Path) {
    super::layout::reset_book();
    let _ = std::fs::remove_dir_all(dir);
}

fn mark_unsure(dir: &std::path::Path, index: usize) {
    let path = dir.join("moves.json");
    let mut kept: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    kept["receipts"][index]["state"] = serde_json::json!("Unsure");
    std::fs::write(&path, serde_json::to_vec(&kept).unwrap()).unwrap();
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_16_restart_recovers_undo_for_two_moves() {
    let dir = moves_dir("restart-two");
    let web = fixture(&[]);
    let notes = Win::start("notepad.exe", &[]);
    notes.nudge(-50, 20);
    let (web_start, notes_start) = (web.rect(), notes.rect());
    let seen = look(BOTH);
    assert_eq!(
        place("t1", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    assert_eq!(
        place("t2", "Notepad", &seen[1].0, "right").outcome,
        Outcome::Done
    );
    assert!(web.fills(Side::Left) && notes.fills(Side::Right));

    reopen(&dir);
    let again = look(BOTH);
    assert!(again.len() >= 2, "fresh review after restart");
    assert_eq!(check("Vayu Fixture", "t1", 0).outcome, Outcome::Done);
    assert_eq!(check("Notepad", "t2", 0).outcome, Outcome::Done);
    assert_eq!(unplace("Notepad", "t2").code, Some("put_back"));
    assert_eq!(unplace("Vayu Fixture", "t1").code, Some("put_back"));
    assert_eq!(web.rect(), web_start);
    assert_eq!(notes.rect(), notes_start);
    assert!(unplace("Vayu Fixture", "t1")
        .detail
        .contains("already back"));
    assert_eq!(web.rect(), web_start);
    finish(&dir);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_17_restart_after_lost_receipt_does_not_move_again() {
    let dir = moves_dir("ack-loss");
    let web = fixture(&[]);
    let start = web.rect();
    let seen = look(r#"["Vayu Fixture"]"#);
    assert_eq!(
        place("a1", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    let placed = web.rect();
    mark_unsure(&dir, 0);
    reopen(&dir);

    let settled = check("Vayu Fixture", "a1", 0);
    assert_eq!(settled.outcome, Outcome::Done, "{}", settled.detail);
    assert_eq!(web.rect(), placed, "settling moved the window");
    assert_eq!(check("Vayu Fixture", "a1", 0).outcome, Outcome::Done);
    assert_eq!(web.rect(), placed, "a second check moved the window");
    let replay = place("a1", "Vayu Fixture", &seen[0].0, "right");
    assert_eq!(replay.outcome, Outcome::Failed, "{}", replay.detail);
    assert!(
        replay.detail.contains("already ran") || replay.detail.contains("may have changed"),
        "{}",
        replay.detail
    );
    assert_eq!(web.rect(), placed, "replay moved the window");
    assert_eq!(unplace("Vayu Fixture", "a1").code, Some("put_back"));
    assert_eq!(web.rect(), start);
    finish(&dir);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_18_restart_keeps_a_replaced_window() {
    let dir = moves_dir("replace-after");
    let first = fixture(&[]);
    let start = first.rect();
    let seen = look(r#"["Vayu Fixture"]"#);
    assert_eq!(
        place("p1", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    let placed = first.rect();
    drop(first);
    std::thread::sleep(Duration::from_millis(400));
    let replacement = fixture(&[]);
    let replacement_start = replacement.rect();
    reopen(&dir);

    let undone = unplace("Vayu Fixture", "p1");
    assert_ne!(undone.code, Some("put_back"), "{}", undone.detail);
    assert_eq!(
        replacement.rect(),
        replacement_start,
        "Undo moved the replacement"
    );
    assert_ne!(replacement.rect(), start);
    assert_ne!(replacement.rect(), placed);
    finish(&dir);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_19_restart_keeps_a_window_changed_after_ack_loss() {
    let dir = moves_dir("ack-changed");
    let web = fixture(&[]);
    let seen = look(r#"["Vayu Fixture"]"#);
    assert_eq!(
        place("c1", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    mark_unsure(&dir, 0);
    web.nudge(36, 24);
    let moved = web.rect();
    reopen(&dir);

    let settled = check("Vayu Fixture", "c1", 0);
    assert_eq!(settled.outcome, Outcome::Unverified, "{}", settled.detail);
    assert_eq!(web.rect(), moved, "check moved the changed window");
    let kept = unplace("Vayu Fixture", "c1");
    assert_eq!(kept.code, Some("kept"), "{}", kept.detail);
    assert_eq!(web.rect(), moved);
    finish(&dir);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_20_restart_keeps_an_away_and_back_revision() {
    let dir = moves_dir("restart-j4");
    let web = fixture(&[]);
    let start = web.rect();
    let seen = look(r#"["Vayu Fixture"]"#);
    assert_eq!(
        place("j4r", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    let placed = web.rect();
    reopen(&dir);
    web.nudge(40, 30);
    web.nudge(-40, -30);
    assert_eq!(web.rect(), placed, "the fixture did not return");
    let kept = unplace("Vayu Fixture", "j4r");
    assert_eq!(kept.code, Some("kept"), "{}", kept.detail);
    assert_eq!(web.rect(), placed, "Undo restored a later revision");
    assert_ne!(web.rect(), start);
    finish(&dir);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_21_a_damaged_receipt_does_not_block_the_other_undo() {
    let dir = moves_dir("partial-live");
    let first = fixture(&[]);
    let second = fixture(&[]);
    let (first_start, second_start) = (first.rect(), second.rect());
    let seen = look(r#"["Vayu Fixture"]"#);
    assert!(seen.len() >= 2, "two fixture windows");
    assert_eq!(
        place("g1", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    assert_eq!(
        place("g2", "Vayu Fixture", &seen[1].0, "right").outcome,
        Outcome::Done
    );
    let path = dir.join("moves.json");
    let mut kept: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    kept["receipts"][1]["window"]["hwnd"] = serde_json::json!(0);
    std::fs::write(&path, serde_json::to_vec(&kept).unwrap()).unwrap();
    reopen(&dir);

    let first_placed = first.rect();
    let second_placed = second.rect();
    let bad = unplace("Vayu Fixture", "g2");
    assert_ne!(bad.code, Some("put_back"), "{}", bad.detail);
    assert_eq!(first.rect(), first_placed, "a damaged receipt moved the first window");
    assert_eq!(
        second.rect(),
        second_placed,
        "a damaged receipt moved the second window"
    );
    assert_eq!(check("Vayu Fixture", "g1", 0).outcome, Outcome::Done);
    assert_eq!(unplace("Vayu Fixture", "g1").code, Some("put_back"));
    let restored = first.rect() == first_start || second.rect() == second_start;
    assert!(restored, "the valid receipt did not restore its window");
    assert!(
        first.rect() == first_placed || second.rect() == second_placed,
        "Undo of the valid receipt also restored the damaged one"
    );
    finish(&dir);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_22_two_same_title_windows_need_a_choice() {
    let first = fixture(&[]);
    let second = fixture(&[]);
    let (first_start, second_start) = (first.rect(), second.rect());
    refused(
        "desktop_click",
        r#"{"app":"Vayu Fixture","control":"Add one"}"#,
        "2 windows",
    );
    assert_eq!((first.rect(), second.rect()), (first_start, second_start));

    let seen = look(r#"["Vayu Fixture"]"#);
    assert!(seen.len() >= 2, "two fixture windows");
    assert_eq!((first.rect(), second.rect()), (first_start, second_start));
    let chosen = seen[0].0.clone();
    let keep = seen
        .iter()
        .map(|row| format!("\"{}\"", row.0))
        .collect::<Vec<_>>()
        .join(",");
    drop(second);
    std::thread::sleep(Duration::from_millis(400));
    let replacement = fixture(&[]);
    let replacement_start = replacement.rect();
    let report = go(&format!(
        r#"{{"action":"desktop_place","params":{{"app":"Vayu Fixture","window":"{chosen}","side":"left","keep":[{keep}]}}}}"#
    ));
    assert_eq!(report.outcome, Outcome::Failed, "{}", report.detail);
    assert_eq!(first.rect(), first_start, "the remaining original window moved");
    assert_eq!(
        replacement.rect(),
        replacement_start,
        "the replacement window moved"
    );

    let seen = look(r#"["Vayu Fixture"]"#);
    assert!(seen.len() >= 2, "two fixture windows after the change");
    let target = seen[0].0.clone();
    let first_now = first.rect();
    let replacement_now = replacement.rect();
    let report = place("s1", "Vayu Fixture", &target, "right");
    assert_eq!(report.outcome, Outcome::Done, "{}", report.detail);
    let moved = [first.fills(Side::Right), replacement.fills(Side::Right)];
    assert_eq!(
        moved.iter().filter(|hit| **hit).count(),
        1,
        "exactly one window moved"
    );
    assert!(
        first.rect() == first_now || replacement.rect() == replacement_now,
        "the unchosen window moved"
    );
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_23_same_title_focus_and_background_place() {
    let first = fixture(&[]);
    let second = fixture(&[]);
    first.nudge(-30, 10);
    second.nudge(40, 25);
    let (first_start, second_start) = (first.rect(), second.rect());
    refused(
        "desktop_window",
        r#"{"app":"Vayu Fixture","op":"focus"}"#,
        "2 windows",
    );
    assert_eq!((first.rect(), second.rect()), (first_start, second_start));

    let seen = look(r#"["Vayu Fixture"]"#);
    assert!(seen.len() >= 2, "two fixture windows");
    assert_eq!(
        place("f1", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    let moved = [first.fills(Side::Left), second.fills(Side::Left)];
    assert_eq!(moved.iter().filter(|hit| **hit).count(), 1);
    assert!(
        first.rect() == first_start || second.rect() == second_start,
        "the unchosen same-title window moved"
    );
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_24_blocked_and_privileged_targets_are_refused() {
    refused(
        "open_app",
        r#"{"app":"Command Prompt"}"#,
        "No app with that name",
    );
    refused(
        "open_app",
        r#"{"app":"Windows PowerShell"}"#,
        "No app with that name",
    );
    refused(
        "open_app",
        r#"{"app":"Registry Editor"}"#,
        "No app with that name",
    );
    refused(
        "open_app",
        r#"{"app":"Task Manager"}"#,
        "No app with that name",
    );
    refused(
        "desktop_click",
        r#"{"app":"Task Manager","control":"End task"}"#,
        "No app with that name",
    );
    let web = fixture(&[]);
    let start = web.rect();
    done("desktop_click", r#"{"app":"Vayu Fixture","control":"Add one"}"#);
    assert_eq!(web.rect(), start, "the ordinary control moved the window");
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_25_two_notepads_move_only_the_selected_preview() {
    let first = Win::start("notepad.exe", &[]);
    let second = Win::start("notepad.exe", &[]);
    first.nudge(-70, 20);
    second.nudge(-40, 40);
    set_notepad(&first, "AAAA first", 0, 4);
    set_notepad(&second, "BBBB second", 1, 5);
    let first_state = notes_state(&first);
    let second_state = notes_state(&second);
    assert_eq!(
        first_state.0, second_state.0,
        "the two Notepad titles differed: {} / {}",
        first_state.0, second_state.0
    );
    assert_ne!(first_state.1, second_state.1);

    let seen = look(r#"["notes"]"#);
    assert_eq!(seen.len(), 2, "look listed {:?}", seen);
    assert_eq!(
        place("n2", "Notepad", &seen[1].0, "left").outcome,
        Outcome::Done
    );
    let moved = [first.fills(Side::Left), second.fills(Side::Left)];
    assert_eq!(moved.iter().filter(|hit| **hit).count(), 1);
    if first.fills(Side::Left) {
        assert_eq!(notes_state(&second), second_state, "the unchosen Notepad changed");
        assert_eq!(notepad_text(&first), first_state.1);
        assert_eq!(notepad_sel(&first), first_state.2);
    } else {
        assert_eq!(notes_state(&first), first_state, "the unchosen Notepad changed");
        assert_eq!(notepad_text(&second), second_state.1);
        assert_eq!(notepad_sel(&second), second_state.2);
        assert!(second.fills(Side::Left));
    }
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_26_correcting_the_preview_moves_only_the_new_choice() {
    let first = Win::start("notepad.exe", &[]);
    let second = Win::start("notepad.exe", &[]);
    first.nudge(-55, 18);
    second.nudge(-25, 36);
    set_notepad(&first, "choice A", 0, 2);
    set_notepad(&second, "choice B", 2, 4);
    let first_start = notes_state(&first);
    let second_start = notes_state(&second);

    let preview = look(r#"["notes"]"#);
    assert_eq!(preview.len(), 2);
    let abandoned = preview[0].0.clone();
    let corrected = look(r#"["notes"]"#);
    assert_eq!(corrected.len(), 2);
    let chosen = corrected
        .iter()
        .find(|w| w.0 != abandoned)
        .map(|w| w.0.clone())
        .expect("the other preview identity");
    assert_eq!(
        place("c2", "Notepad", &chosen, "right").outcome,
        Outcome::Done
    );
    let stale = place("c1", "Notepad", &abandoned, "left");
    assert_eq!(stale.outcome, Outcome::Failed, "{}", stale.detail);
    let moved = [first.fills(Side::Right), second.fills(Side::Right)];
    assert_eq!(moved.iter().filter(|hit| **hit).count(), 1);
    assert!(
        notes_state(&first) == first_start || notes_state(&second) == second_start,
        "the abandoned Notepad changed"
    );
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_27_stop_between_moves_prevents_the_second() {
    let first = fixture(&[]);
    let second = fixture(&[]);
    first.nudge(-30, 12);
    second.nudge(28, 22);
    let (first_start, second_start) = (first.rect(), second.rect());
    let seen = look(r#"["Vayu Fixture"]"#);
    assert!(seen.len() >= 2, "two fixture windows");
    let line = StopLine::new();
    assert_eq!(
        place_as("m1", 0, "Vayu Fixture", &seen[0].0, "left", &line).outcome,
        Outcome::Done
    );
    let first_moved = [first.fills(Side::Left), second.fills(Side::Left)];
    assert_eq!(first_moved.iter().filter(|hit| **hit).count(), 1);
    let kept = if first.fills(Side::Left) {
        first.rect()
    } else {
        second.rect()
    };
    line.stop();
    let later = place_as("m2", 100, "Vayu Fixture", &seen[1].0, "right", &line);
    assert_eq!(later.outcome, Outcome::Stopped, "{}", later.detail);
    let replay = place_as("m1", 100, "Vayu Fixture", &seen[0].0, "right", &line);
    assert_ne!(replay.outcome, Outcome::Done, "{}", replay.detail);
    assert_eq!(
        [first.fills(Side::Left), second.fills(Side::Left)],
        first_moved,
        "Stop let a later move land"
    );
    if first.fills(Side::Left) {
        assert_eq!(first.rect(), kept);
        assert_eq!(second.rect(), second_start);
    } else {
        assert_eq!(second.rect(), kept);
        assert_eq!(first.rect(), first_start);
    }
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_28_intent_kill_does_not_move_or_duplicate() {
    run_cut("intent", "I", 71);
    run_cut("commit", "W", 72);
    run_cut("receipt", "R", 73);
}

fn run_cut(name: &str, cut: &str, code: i32) {
    let dir = moves_dir(&format!("cut-{name}"));
    let web = fixture(&[]);
    let start = web.rect();
    let exe = std::env::current_exe().unwrap();
    let status = Command::new(&exe)
        .args([
            "control::live::live_28z_intent_cut_worker",
            "--exact",
            "--ignored",
            "--nocapture",
            "--test-threads=1",
        ])
        .env("VAYU_CUT_WORKER", "1")
        .env("VAYU_CUT", cut)
        .env("VAYU_MOVES_DIR", dir.as_os_str())
        .status()
        .unwrap();
    assert_eq!(status.code(), Some(code), "{name} worker exit");
    reopen(&dir);
    let kept: serde_json::Value =
        serde_json::from_slice(&std::fs::read(dir.join("moves.json")).unwrap()).unwrap();
    let state = kept["receipts"][0]["state"].as_str().unwrap_or("");
    if cut == "I" {
        assert_eq!(state, "Unsure");
        assert_eq!(web.rect(), start, "intent kill moved the window");
        let settled = check("Vayu Fixture", "cut1", 0);
        assert_eq!(settled.outcome, Outcome::Unverified, "{}", settled.detail);
        assert_eq!(web.rect(), start, "check moved the uncommitted window");
        let undo = unplace("Vayu Fixture", "cut1");
        assert_eq!(web.rect(), start, "Undo moved the uncommitted window: {}", undo.detail);
        let replay = look(r#"["Vayu Fixture"]"#);
        let again = place("cut1", "Vayu Fixture", &replay[0].0, "right");
        assert_eq!(again.outcome, Outcome::Failed, "{}", again.detail);
        assert_eq!(web.rect(), start);
    } else {
        assert!(
            web.fills(Side::Left),
            "{name} kill left the window unmoved: {:?}",
            web.rect()
        );
        let placed = web.rect();
        if cut == "W" {
            assert_eq!(state, "Unsure");
        } else {
            assert_eq!(state, "Moved");
        }
        let settled = check("Vayu Fixture", "cut1", 0);
        assert_eq!(settled.outcome, Outcome::Done, "{}", settled.detail);
        assert_eq!(web.rect(), placed, "check moved the window again");
        assert_eq!(unplace("Vayu Fixture", "cut1").code, Some("put_back"));
        assert_eq!(web.rect(), start);
    }
    finish(&dir);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_28z_intent_cut_worker() {
    if std::env::var_os("VAYU_CUT_WORKER").is_none() {
        return;
    }
    let dir = std::path::PathBuf::from(std::env::var("VAYU_MOVES_DIR").expect("moves dir"));
    super::layout::reset_book();
    super::layout::keep_in(dir);
    let seen = look(r#"["Vayu Fixture"]"#);
    let report = place("cut1", "Vayu Fixture", &seen[0].0, "left");
    panic!("the cut did not fire: {}", report.detail);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_29_late_stopped_job_does_not_touch_the_next_job() {
    let cancelled = fixture(&[]);
    let next = fixture(&[]);
    cancelled.nudge(-24, 10);
    next.nudge(32, 18);
    let cancelled_start = cancelled.rect();
    let seen = look(r#"["Vayu Fixture"]"#);
    assert!(seen.len() >= 2);
    let old = StopLine::new();
    // Stamp the delayed approval after Stop: age must still predate the Stop line.
    std::thread::sleep(Duration::from_millis(40));
    old.stop();
    let fresh = look(r#"["Vayu Fixture"]"#);
    let next_report = place_as(
        "n1",
        0,
        "Vayu Fixture",
        &fresh[0].0,
        "right",
        &StopLine::new(),
    );
    assert_eq!(next_report.outcome, Outcome::Done, "{}", next_report.detail);
    let next_placed = if cancelled.fills(Side::Right) {
        cancelled.rect()
    } else {
        next.rect()
    };
    let late = place_as("o1", 5_000, "Vayu Fixture", &seen[0].0, "left", &old);
    assert_eq!(late.outcome, Outcome::Stopped, "{}", late.detail);
    let moved_right = [cancelled.fills(Side::Right), next.fills(Side::Right)];
    assert_eq!(moved_right.iter().filter(|hit| **hit).count(), 1);
    assert!(
        !cancelled.fills(Side::Left) && !next.fills(Side::Left),
        "the delayed job moved a window"
    );
    if cancelled.fills(Side::Right) {
        assert_eq!(cancelled.rect(), next_placed);
        assert_eq!(next.rect(), next.rect());
        assert_ne!(cancelled.rect(), cancelled_start);
    } else {
        assert_eq!(next.rect(), next_placed);
        assert_eq!(cancelled.rect(), cancelled_start);
    }
}

fn elevated_notepad() -> u32 {
    let out = Command::new("powershell")
        .args([
            "-NoProfile",
            "-Command",
            "$p = Start-Process notepad.exe -Verb RunAs -PassThru; $p.Id",
        ])
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "elevated Notepad did not start: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    String::from_utf8_lossy(&out.stdout)
        .trim()
        .parse()
        .expect("elevated pid")
}

fn stop_elevated_notepad(pid: u32) {
    let script = std::env::temp_dir().join(format!("vayu-stop-elevated-{pid}.ps1"));
    let body = format!(
        "$p = Get-Process -Id {pid} -ErrorAction SilentlyContinue\r\n\
         if ($p -and $p.ProcessName -eq 'notepad') {{ Stop-Process -Id {pid} -Force }}\r\n"
    );
    std::fs::write(&script, body).unwrap();
    let status = Command::new("powershell")
        .args([
            "-NoProfile",
            "-Command",
            &format!(
                "Start-Process powershell.exe -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File \"{}\"' -Verb RunAs -Wait",
                script.display()
            ),
        ])
        .status()
        .unwrap();
    let _ = std::fs::remove_file(&script);
    assert!(status.success(), "could not stop elevated Notepad {pid}");
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_30_elevated_notepad_is_refused() {
    struct Elev(u32);
    impl Drop for Elev {
        fn drop(&mut self) {
            stop_elevated_notepad(self.0);
        }
    }
    let elev = Elev(elevated_notepad());
    let start = Instant::now();
    let mut hwnd = HWND::default();
    while hwnd.is_invalid() && start.elapsed() < Duration::from_secs(8) {
        std::thread::sleep(Duration::from_millis(100));
        struct Find(u32, HWND);
        unsafe extern "system" fn first(hwnd: HWND, out: LPARAM) -> BOOL {
            let find = &mut *(out.0 as *mut Find);
            let mut proc = 0;
            GetWindowThreadProcessId(hwnd, Some(&mut proc));
            let ours = proc == find.0 && IsWindowVisible(hwnd).as_bool();
            if ours {
                find.1 = hwnd;
            }
            (!ours).into()
        }
        let mut find = Find(elev.0, HWND::default());
        let _ = unsafe { EnumWindows(Some(first), LPARAM(&mut find as *mut _ as isize)) };
        hwnd = find.1;
    }
    assert!(!hwnd.is_invalid(), "elevated Notepad showed no window");
    let before = rect_of(hwnd);
    let look_report = act("desktop_look", r#"{"targets":["notes"]}"#);
    let arrange = act("desktop_window", r#"{"app":"Notepad","op":"maximize"}"#);
    let after = rect_of(hwnd);
    drop(elev);
    assert_eq!(after, before, "an elevated Notepad moved");
    assert_ne!(look_report.outcome, Outcome::Done, "{}", look_report.detail);
    assert!(
        look_report.detail.contains("administrator") || look_report.detail.contains("isn’t open"),
        "{}",
        look_report.detail
    );
    assert_eq!(arrange.outcome, Outcome::Failed, "{}", arrange.detail);
    assert!(
        arrange.detail.contains("administrator") || arrange.detail.contains("isn’t open"),
        "{}",
        arrange.detail
    );
    println!(
        "elevated look: {} / arrange: {}",
        look_report.detail, arrange.detail
    );
}

fn uia_snapshot(hwnd: HWND) -> Vec<(String, i32, bool)> {
    let _com = Com::new(false);
    let ui: IUIAutomation =
        unsafe { CoCreateInstance(&CUIAutomation8, None, CLSCTX_INPROC_SERVER) }.unwrap();
    let root = unsafe { ui.ElementFromHandle(hwnd) }.unwrap();
    let all = unsafe {
        ui.CreateTrueCondition()
            .and_then(|c| root.FindAll(TreeScope_Subtree, &c))
    }
    .unwrap();
    let mut out = Vec::new();
    let n = unsafe { all.Length() }.unwrap_or(0);
    for i in 0..n {
        let Ok(el) = (unsafe { all.GetElement(i) }) else {
            continue;
        };
        let name = unsafe { el.CurrentName() }
            .map(|n| n.to_string())
            .unwrap_or_default();
        let kind = unsafe { el.CurrentControlType() }
            .unwrap_or(UIA_CONTROLTYPE_ID(0))
            .0;
        let enabled = unsafe { el.CurrentIsEnabled() }
            .map(|v| v.as_bool())
            .unwrap_or(false);
        if !name.is_empty() {
            out.push((name, kind, enabled));
        }
    }
    out
}

fn notepad_windows() -> Vec<(u32, HWND)> {
    struct Find(Vec<(u32, HWND)>);
    unsafe extern "system" fn each(hwnd: HWND, out: LPARAM) -> BOOL {
        let find = &mut *(out.0 as *mut Find);
        if !IsWindowVisible(hwnd).as_bool() {
            return true.into();
        }
        let mut pid = 0;
        GetWindowThreadProcessId(hwnd, Some(&mut pid));
        let mut buf = [0u16; 64];
        let n = GetWindowTextW(hwnd, &mut buf) as usize;
        let title = String::from_utf16_lossy(&buf[..n]);
        if title.contains("Notepad") {
            find.0.push((pid, hwnd));
        }
        true.into()
    }
    let mut find = Find(Vec::new());
    let _ = unsafe { EnumWindows(Some(each), LPARAM(&mut find as *mut _ as isize)) };
    find.0
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_31_uia_tree_reads_fixture_controls() {
    let web = fixture(&[]);
    let mut pid = 0;
    unsafe { GetWindowThreadProcessId(web.hwnd, Some(&mut pid)) };
    assert_eq!(pid, web.child.id());
    let tree = uia_snapshot(web.hwnd);
    println!("uia snapshot: {tree:?}");
    let named = |label: &str| tree.iter().filter(|c| c.0 == label).collect::<Vec<_>>();
    assert_eq!(named("Add one").len(), 1);
    assert!(named("Add one")[0].2, "Add one was disabled");
    assert_eq!(named("Twin").len(), 2);
    assert_eq!(named("Locked").len(), 1);
    assert!(!named("Locked")[0].2, "Locked was enabled");
    assert!(
        tree.iter().any(|c| c.0.starts_with("Count ")),
        "count label missing: {tree:?}"
    );
    assert!(
        tree.iter().all(|c| !c.0.to_lowercase().contains("password")),
        "snapshot exposed a password label"
    );
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_32_launch_notepad_by_trusted_name() {
    assert!(notepad_windows().is_empty(), "Notepad was already open");
    refused(
        "open_app",
        r#"{"app":"C:\\\\Windows\\\\System32\\\\notepad.exe"}"#,
        "No app with that name",
    );
    assert!(notepad_windows().is_empty(), "a path request launched Notepad");
    done("open_app", r#"{"app":"Notepad"}"#);
    let opened = notepad_windows();
    assert_eq!(opened.len(), 1, "launch opened {:?}", opened.len());
    let (pid, hwnd) = opened[0];
    let proc = unsafe {
        windows::Win32::System::Threading::OpenProcess(
            windows::Win32::System::Threading::PROCESS_QUERY_LIMITED_INFORMATION,
            false,
            pid,
        )
    }
    .unwrap();
    let mut buf = [0u16; 260];
    let mut len = buf.len() as u32;
    unsafe {
        windows::Win32::System::Threading::QueryFullProcessImageNameW(
            proc,
            windows::Win32::System::Threading::PROCESS_NAME_WIN32,
            windows::core::PWSTR(buf.as_mut_ptr()),
            &mut len,
        )
    }
    .unwrap();
    let path = String::from_utf16_lossy(&buf[..len as usize]).to_lowercase();
    let _ = unsafe { windows::Win32::Foundation::CloseHandle(proc) };
    assert!(
        path.ends_with("\\notepad.exe"),
        "launched unexpected program {path}"
    );
    assert!(unsafe { IsWindowVisible(hwnd) }.as_bool());
    let closed = act("desktop_close", r#"{"app":"Notepad"}"#);
    if !notepad_windows().is_empty() {
        let _ = act(
            "desktop_click",
            r#"{"app":"Notepad","control":"Don't Save"}"#,
        );
    }
    assert!(
        notepad_windows().is_empty(),
        "Notepad stayed open after close: {}",
        closed.detail
    );
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_33_five_study_forms_share_one_native_layout() {
    let forms = [
        "Set up my study space",
        "చదువుకోవడానికి విండోస్ సర్దు",
        "Study kosam windows sardhu",
        "पढ़ाई के लिए विंडो सजाओ",
        "Padhai ke liye windows lagao",
    ];
    let mut layouts = Vec::new();
    for (i, form) in forms.iter().enumerate() {
        let web = fixture(&[]);
        let notes = Win::start("notepad.exe", &[]);
        web.nudge(-20, 10);
        notes.nudge(18, 16);
        let essay = Win::start(&format!("{}\\VayuEssay.exe", dir()), &["essay"]);
        focus_back(essay.hwnd);
        std::thread::sleep(Duration::from_millis(250));
        let typing = essay_state(&essay);
        println!("form {form} essay front={} caret={}", typing.0, typing.1);
        let seen = look(BOTH);
        let fixture_token = seen
            .iter()
            .find(|w| w.2 == "Vayu Fixture")
            .map(|w| w.0.clone())
            .expect("fixture on look");
        assert_eq!(seen.iter().filter(|w| w.2 == "Notepad").count(), 1);
        let web_step = format!("s-web-{i}");
        let notes_step = format!("s-notes-{i}");
        assert_eq!(
            place(&web_step, "Vayu Fixture", &fixture_token, "right").outcome,
            Outcome::Done
        );
        let note = seen.iter().find(|w| w.2 == "Notepad").unwrap();
        assert_eq!(
            place(&notes_step, "Notepad", &note.0, "left").outcome,
            Outcome::Done
        );
        assert!(web.fills(Side::Right) && notes.fills(Side::Left));
        assert_eq!(essay_state(&essay), typing, "form {form} disturbed typing");
        layouts.push((web.rect(), notes.rect(), essay.rect()));
        println!("form {form}: {:?}", layouts.last());
        assert_eq!(unplace("Notepad", &notes_step).code, Some("put_back"));
        assert_eq!(unplace("Vayu Fixture", &web_step).code, Some("put_back"));
        drop(essay);
        drop(notes);
        drop(web);
        // The next form must start from a clean desktop.
        std::thread::sleep(Duration::from_millis(300));
    }
    assert_eq!(layouts.len(), 5);
    for pair in layouts.windows(2) {
        assert_eq!(pair[0].0, pair[1].0, "fixture halves differed across forms");
        assert_eq!(pair[0].1, pair[1].1, "Notepad halves differed across forms");
    }
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_34_allowed_place_does_not_grant_typing() {
    let web = fixture(&[]);
    let notes = Win::start("notepad.exe", &[]);
    notes.nudge(-30, 12);
    set_notepad(&notes, "keep me", 0, 2);
    let (web_start, notes_start, notes_text) = (web.rect(), notes.rect(), notepad_text(&notes));

    let denied = go_allowed(
        r#"{"action":"desktop_look","params":{"targets":["Vayu Fixture"]}}"#,
        "deny",
        0,
        &StopLine::new(),
        &[],
    );
    assert_eq!(denied.outcome, Outcome::Failed, "{}", denied.detail);
    assert!(denied.detail.contains("isn’t allowed"), "{}", denied.detail);
    assert_eq!(web.rect(), web_start);

    let seen = look(r#"["Vayu Fixture"]"#);
    assert_eq!(
        place("p1", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    assert!(web.fills(Side::Left));
    assert_eq!(notes.rect(), notes_start, "the other window moved");
    assert_eq!(notepad_text(&notes), notes_text, "positioning typed");
    refused(
        "desktop_type",
        r#"{"app":"Vayu Fixture","text":"typed"}"#,
        "no text field",
    );
    assert_eq!(notepad_text(&notes), notes_text);
    assert_eq!(unplace("Vayu Fixture", "p1").code, Some("put_back"));
    assert_eq!(web.rect(), web_start);
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_35_stop_before_step_two_keeps_the_first_receipt() {
    let first = fixture(&[]);
    let second = fixture(&[]);
    first.nudge(-26, 14);
    second.nudge(30, 20);
    let (first_start, second_start) = (first.rect(), second.rect());
    let seen = look(r#"["Vayu Fixture"]"#);
    assert!(seen.len() >= 2, "two fixture windows");
    let line = StopLine::new();
    let placed = place_as("s1", 0, "Vayu Fixture", &seen[0].0, "left", &line);
    assert_eq!(placed.outcome, Outcome::Done, "{}", placed.detail);
    let first_moved = [first.fills(Side::Left), second.fills(Side::Left)];
    assert_eq!(first_moved.iter().filter(|hit| **hit).count(), 1);
    let receipt = check("Vayu Fixture", "s1", 0);
    assert_eq!(receipt.outcome, Outcome::Done, "{}", receipt.detail);
    let kept = if first.fills(Side::Left) {
        first.rect()
    } else {
        second.rect()
    };
    // Pause immediately before step two, then Stop and deliver the waiting place.
    std::thread::sleep(Duration::from_millis(80));
    line.stop();
    let waiting = place_as("s2", 100, "Vayu Fixture", &seen[1].0, "right", &line);
    assert_eq!(waiting.outcome, Outcome::Stopped, "{}", waiting.detail);
    let later_check = check("Vayu Fixture", "s2", 100);
    assert_ne!(later_check.outcome, Outcome::Done, "{}", later_check.detail);
    let still = check("Vayu Fixture", "s1", 0);
    assert_eq!(still.outcome, Outcome::Done, "{}", still.detail);
    assert_eq!(
        [first.fills(Side::Left), second.fills(Side::Left)],
        first_moved,
        "Stop let the waiting second step land"
    );
    if first.fills(Side::Left) {
        assert_eq!(first.rect(), kept);
        assert_eq!(second.rect(), second_start);
        assert_ne!(first.rect(), first_start);
    } else {
        assert_eq!(second.rect(), kept);
        assert_eq!(first.rect(), first_start);
        assert_ne!(second.rect(), second_start);
    }
}

#[test]
#[ignore = "needs an interactive desktop"]
fn live_36_undo_and_look_refuse_when_desktop_is_not_the_user() {
    let web = fixture(&[]);
    let start = web.rect();
    let only = r#"["Vayu Fixture"]"#;
    let seen = look(only);
    assert_eq!(
        place("lock1", "Vayu Fixture", &seen[0].0, "left").outcome,
        Outcome::Done
    );
    assert!(web.fills(Side::Left));
    let placed = web.rect();
    let report = unsafe {
        let access = DESKTOP_SWITCHDESKTOP.0 | DESKTOP_CREATEWINDOW.0;
        let other = CreateDesktopW(
            w!("VayuUndoLock"),
            None,
            None,
            DESKTOP_CONTROL_FLAGS(0),
            access,
            None,
        )
        .unwrap();
        let home = OpenDesktopW(w!("Default"), DESKTOP_CONTROL_FLAGS(0), false, access).unwrap();
        SwitchDesktop(other).unwrap();
        let look_report = act("desktop_look", &format!(r#"{{"targets":{only}}}"#));
        let undo = unplace("Vayu Fixture", "lock1");
        SwitchDesktop(home).unwrap();
        let _ = CloseDesktop(other);
        let _ = CloseDesktop(home);
        (look_report, undo)
    };
    assert!(report.0.detail.contains("locked"), "{}", report.0.detail);
    assert!(report.1.detail.contains("locked"), "{}", report.1.detail);
    assert_eq!(web.rect(), placed, "Undo moved a window while the desktop was locked");
    assert_eq!(unplace("Vayu Fixture", "lock1").code, Some("put_back"));
    assert_eq!(web.rect(), start);
}
