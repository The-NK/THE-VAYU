//! Tests against real windows. Run them with `live/live.ps1`.

use super::{installed_apps, run, Action, Outcome, Report};
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::{Duration, Instant};

fn go(json: &str) -> Report {
    go_with(json, &AtomicBool::new(false))
}

fn go_with(json: &str, stop: &AtomicBool) -> Report {
    let allowed: Vec<String> = installed_apps(&[])
        .into_iter()
        .filter(|a| a.name == "Vayu Fixture")
        .map(|a| a.id)
        .collect();
    let action: Action = serde_json::from_str(json).expect(json);
    let start = Instant::now();
    let report = run(action, &allowed, stop);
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

    let stop = AtomicBool::new(false);
    let text = "abcdefghij".repeat(100);
    let report = std::thread::scope(|s| {
        s.spawn(|| {
            std::thread::sleep(Duration::from_millis(1600));
            stop.store(true, Ordering::SeqCst);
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
