//! Tests against real windows. Run them with `live/live.ps1`.

use super::layout::forget_offers;
use super::win::{focus_back, half, visible_frame};
use super::{installed_apps, run, Action, Outcome, Report, Side, StopLine, Ticket};
use std::process::{Child, Command};
use std::time::{Duration, Instant};
use windows::core::{w, BOOL};
use windows::Win32::Foundation::{HWND, LPARAM, RECT, WPARAM};
use windows::Win32::System::StationsAndDesktops::{
    CloseDesktop, CreateDesktopW, OpenDesktopW, SwitchDesktop, DESKTOP_CONTROL_FLAGS,
    DESKTOP_CREATEWINDOW, DESKTOP_SWITCHDESKTOP,
};
use windows::Win32::UI::WindowsAndMessaging::{
    EnumWindows, FindWindowExW, GetForegroundWindow, GetWindowRect, GetWindowThreadProcessId,
    IsIconic, IsWindowVisible, IsZoomed, SendMessageW, SetWindowPos, ShowWindow,
    SystemParametersInfoW, SPI_GETWORKAREA, SPI_SETWORKAREA, SWP_NOACTIVATE, SWP_NOZORDER,
    SW_MAXIMIZE, SW_MINIMIZE, SYSTEM_PARAMETERS_INFO_UPDATE_FLAGS, WM_GETTEXTLENGTH,
};

fn go(json: &str) -> Report {
    go_with(json, &StopLine::new())
}

fn go_with(json: &str, stop: &StopLine) -> Report {
    static STEP: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
    let step = STEP.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
    go_as(json, &format!("step_{step}"), 0, stop)
}

fn go_as(json: &str, step: &str, age_ms: u64, stop: &StopLine) -> Report {
    super::clock();
    std::thread::sleep(Duration::from_millis(5));
    // Stamp the approval before listing apps, so a slow Start-menu read cannot
    // make a stopped request look newer than Stop.
    let ticket = Ticket::new(step, age_ms);
    let allowed: Vec<String> = installed_apps(&[])
        .into_iter()
        .filter(|a| a.name == "Vayu Fixture")
        .map(|a| a.id)
        .collect();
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
