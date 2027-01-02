//! Runs one approved action at a time on this PC.
//!
//! The engine decides whether an action may be asked for. This module decides
//! again, locally, whether it may happen: PC control must be switched on here,
//! the app must be allowed here, and the target must still be what was named.

use crate::safety::{evaluate_desktop_target, DesktopSafetyVerdict};
use serde::{Deserialize, Serialize};
use std::collections::hash_map::RandomState;
use std::hash::{BuildHasher, Hasher};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::OnceLock;
use std::time::Instant;

#[cfg(windows)]
mod layout;
#[cfg(all(test, windows))]
mod live;
#[cfg(windows)]
mod uia;
#[cfg(windows)]
mod win;

/// Shells, administration tools and secret stores. Matched on the executable,
/// because a shortcut can be renamed to anything.
const BLOCKED_PROGRAMS: &[&str] = &[
    "1password",
    "authy desktop",
    "bash",
    "bitwarden",
    "cmd",
    "conhost",
    "consent",
    "control",
    "credentialuibroker",
    "cscript",
    "dashlane",
    "enpass",
    "git-bash",
    "git-cmd",
    "keepass",
    "keepassxc",
    "lastpass",
    "logonui",
    "mintty",
    "mmc",
    "mshta",
    "msconfig",
    "msiexec",
    "openconsole",
    "powershell",
    "powershell_ise",
    "protonpass",
    "pwsh",
    "reg",
    "regedit",
    "regedt32",
    "rundll32",
    "securityhealthsystray",
    "securityhealthui",
    "taskmgr",
    "useraccountcontrolsettings",
    "vayu-desktop",
    "windowsterminal",
    "wscript",
    "wsl",
    "wslhost",
    "wt",
];
/// Windows can be arranged and scrolled, but a click here can run a program or
/// change system settings.
const NO_INPUT_PROGRAMS: &[&str] = &["explorer", "systemsettings"];

const BLOCKED_CONTROLS: &[&str] = &[
    "pay",
    "pay now",
    "buy",
    "buy now",
    "place order",
    "place your order",
    "purchase",
    "checkout",
    "transfer",
    "send money",
    "confirm payment",
];

#[derive(Debug, Clone, Deserialize)]
#[serde(
    tag = "action",
    content = "params",
    rename_all = "snake_case",
    deny_unknown_fields
)]
pub enum Action {
    OpenApp {
        app: String,
    },
    DesktopWindow {
        app: String,
        op: WindowOp,
    },
    DesktopClose {
        app: String,
    },
    DesktopScroll {
        app: String,
        direction: Direction,
        amount: u8,
    },
    DesktopClick {
        app: String,
        control: String,
    },
    DesktopType {
        app: String,
        text: String,
    },
    /// Lists the windows that fit. Changes nothing.
    DesktopLook {
        targets: Vec<String>,
    },
    DesktopPlace {
        app: String,
        window: String,
        side: Side,
        /// Other windows in the same approved layout. If one is gone, nothing moves.
        #[serde(default)]
        keep: Vec<String>,
    },
    /// Puts back the window that `step` moved.
    DesktopUnplace {
        app: String,
        step: String,
    },
    /// Says what became of `step`, or with `back` of putting it back. Changes nothing.
    DesktopCheck {
        app: String,
        step: String,
        #[serde(default)]
        back: bool,
    },
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Side {
    Left,
    Right,
}

impl Side {
    pub fn name(self) -> &'static str {
        match self {
            Side::Left => "left",
            Side::Right => "right",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum WindowOp {
    Focus,
    Minimize,
    Maximize,
    Restore,
    Left,
    Right,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Direction {
    Up,
    Down,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Outcome {
    /// The effect was observed after the action.
    Done,
    /// The action did not take effect.
    Failed,
    Stopped,
    /// The action was sent, but its effect could not be observed.
    Unverified,
}

#[derive(Debug, Clone, Serialize)]
pub struct Report {
    pub outcome: Outcome,
    pub detail: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub seen: Option<Seen>,
    /// `not_run` when this PC is certain that nothing happened. After Undo, `put_back` or `kept`
    /// (the person moved it), so the engine can say it in their language.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub code: Option<&'static str>,
}

/// Open windows that fit a request, front to back. Titles stay on this PC.
#[derive(Debug, Clone, Serialize)]
pub struct Seen {
    pub screen: u8,
    pub screens: u8,
    pub windows: Vec<SeenWindow>,
}

#[derive(Debug, Clone, Serialize)]
pub struct SeenWindow {
    /// A one-use name. It means nothing outside this PC and this review.
    pub window: String,
    pub target: u8,
    pub app: String,
    pub r#where: &'static str,
    pub front: bool,
}

impl Report {
    pub fn new(outcome: Outcome, detail: impl Into<String>) -> Self {
        Self {
            outcome,
            detail: detail.into().chars().take(240).collect(),
            seen: None,
            code: None,
        }
    }
}

/// `Err` ends an action early with the report to send.
pub type Step<T> = Result<T, Report>;

pub fn fail<T>(detail: impl Into<String>) -> Step<T> {
    Err(Report::new(Outcome::Failed, detail))
}

/// Milliseconds since Vayu started on this PC.
pub fn clock() -> u64 {
    static START: OnceLock<Instant> = OnceLock::new();
    START.get_or_init(Instant::now).elapsed().as_millis() as u64
}

/// Names the record of moved windows. The name is kept with that record, so the engine
/// can still ask about a move after Vayu closes and opens again, or the PC signs in again.
pub fn run_id() -> &'static str {
    static ID: OnceLock<String> = OnceLock::new();
    ID.get_or_init(|| {
        // On Windows the record is kept in a file, so its name is kept with it.
        #[cfg(windows)]
        if let Some(kept) = layout::kept_run() {
            return kept;
        }
        fresh_run()
    })
}

pub(super) fn fresh_run() -> String {
    let random = || RandomState::new().build_hasher().finish();
    format!("{:016x}{:016x}", random(), random())
}

/// The step a job belongs to, and when a person last asked for or approved it.
#[derive(Debug, Clone)]
pub struct Ticket {
    pub step: String,
    authorised: u64,
}

impl Ticket {
    pub fn new(step: impl Into<String>, age_ms: u64) -> Self {
        Self {
            step: step.into(),
            authorised: clock().saturating_sub(age_ms),
        }
    }

    pub fn authorised(&self) -> u64 {
        self.authorised
    }
}

/// When Stop was last used on this PC. Work authorised up to then never starts or
/// continues, however late it arrives, and nothing has to be reset afterwards.
pub struct StopLine(AtomicU64);

impl StopLine {
    pub const fn new() -> Self {
        Self(AtomicU64::new(0))
    }

    pub fn stop(&self) {
        self.0.fetch_max(clock(), Ordering::SeqCst);
    }
}

pub struct Stop<'a> {
    pub line: &'a StopLine,
    pub authorised: u64,
}

impl Stop<'_> {
    pub fn requested(&self) -> bool {
        self.line.0.load(Ordering::SeqCst) >= self.authorised
    }

    pub fn check(&self, detail: &str) -> Step<()> {
        if self.requested() {
            return Err(Report::new(Outcome::Stopped, detail));
        }
        Ok(())
    }
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct App {
    pub id: String,
    pub name: String,
    /// Lowercase full path of the program, when Windows records one.
    #[serde(skip)]
    pub program: Option<String>,
    pub allowed: bool,
}

const BUILT_IN: &[&str] = &["notepad", "calculator", "paint", "file explorer"];

pub fn is_built_in(name: &str) -> bool {
    BUILT_IN.contains(&name.to_lowercase().as_str())
}

pub fn program_stem(path: &str) -> String {
    let file = path
        .rsplit(['\\', '/'])
        .next()
        .unwrap_or(path)
        .to_lowercase();
    file.strip_suffix(".exe")
        .map(str::to_string)
        .unwrap_or(file)
}

pub fn program_blocked(path: &str) -> bool {
    let stem = program_stem(path);
    BLOCKED_PROGRAMS.contains(&stem.as_str())
        || !matches!(
            evaluate_desktop_target(&stem),
            DesktopSafetyVerdict::Allowed
        )
}

pub fn input_blocked(path: &str) -> bool {
    program_blocked(path) || NO_INPUT_PROGRAMS.contains(&program_stem(path).as_str())
}

pub fn app_listed(name: &str, program: Option<&str>) -> bool {
    let lower = name.to_lowercase();
    matches!(
        evaluate_desktop_target(&lower),
        DesktopSafetyVerdict::Allowed
    ) && ![
        "uninstall",
        "command prompt",
        "powershell",
        "terminal",
        "registry editor",
        "control panel",
    ]
    .iter()
    .any(|word| lower.contains(word))
        && program.is_none_or(|p| !program_blocked(p) && (p.ends_with(".exe")))
}

/// Exact name first, then a unique app whose name contains every spoken word.
pub fn find_app<'a>(apps: &'a [App], wanted: &str) -> Step<&'a App> {
    let wanted = wanted.trim().to_lowercase();
    let exact: Vec<_> = apps
        .iter()
        .filter(|a| a.name.to_lowercase() == wanted)
        .collect();
    let found = if exact.is_empty() {
        apps.iter()
            .filter(|a| {
                let name = a.name.to_lowercase();
                let words: Vec<_> = name.split_whitespace().collect();
                wanted.split_whitespace().all(|w| words.contains(&w))
            })
            .collect()
    } else {
        exact
    };
    match found.as_slice() {
        [] => fail("No app with that name is available on this PC."),
        [app] if app.allowed => Ok(app),
        [app] => fail(format!(
            "{} isn’t allowed yet. Allow it under PC control on the PC.",
            app.name
        )),
        _ => fail("More than one app matches that name. Use the full name."),
    }
}

/// Menu labels carry access keys and shortcuts that nobody says out loud.
pub fn control_label(raw: &str) -> String {
    raw.split('\t')
        .next()
        .unwrap_or("")
        .replace('&', "")
        .replace('’', "'")
        .trim()
        .trim_end_matches("...")
        .trim_end_matches('…')
        .trim()
        .to_lowercase()
}

pub fn control_blocked(label: &str) -> bool {
    let label = control_label(label);
    BLOCKED_CONTROLS.contains(&label.as_str())
        || !matches!(
            evaluate_desktop_target(&label),
            DesktopSafetyVerdict::Allowed
        )
}

#[cfg(windows)]
pub use layout::{forget_offers, keep_in as keep_moves_in, watch};
#[cfg(windows)]
pub use win::{installed_apps, on_user_desktop, presentation_mode, run};

#[cfg(not(windows))]
pub fn installed_apps(_allowed: &[String]) -> Vec<App> {
    Vec::new()
}

#[cfg(not(windows))]
pub fn run(_action: Action, _ticket: Ticket, _allowed: &[String], _line: &StopLine) -> Report {
    Report::new(Outcome::Failed, "PC control works on Windows only.")
}

#[cfg(not(windows))]
pub fn on_user_desktop() -> bool {
    true
}

#[cfg(not(windows))]
pub fn presentation_mode() -> bool {
    false
}

#[cfg(not(windows))]
pub fn forget_offers() {}

#[cfg(not(windows))]
pub fn watch() {}

#[cfg(test)]
mod tests {
    use super::*;

    fn app(name: &str, allowed: bool) -> App {
        App {
            id: name.into(),
            name: name.into(),
            program: None,
            allowed,
        }
    }

    #[test]
    fn action_fields_are_fixed() {
        let parse = |s: &str| serde_json::from_str::<Action>(s);
        assert!(parse(r#"{"action":"open_app","params":{"app":"Notepad"}}"#).is_ok());
        for bad in [
            r#"{"action":"open_app","params":{"app":"Notepad","args":"/x"}}"#,
            r#"{"action":"shell","params":{"app":"cmd"}}"#,
            r#"{"action":"desktop_window","params":{"app":"Notepad","op":"destroy"}}"#,
            r#"{"action":"desktop_place","params":{"app":"Notepad","window":"a","side":"top"}}"#,
            r#"{"action":"desktop_place","params":{"app":"Notepad","side":"left"}}"#,
            r#"{"action":"desktop_look","params":{"targets":["notes"],"titles":true}}"#,
        ] {
            assert!(parse(bad).is_err(), "{bad}");
        }
    }

    #[test]
    fn renamed_shells_and_vaults_stay_blocked() {
        for path in [
            r"C:\Windows\System32\cmd.exe",
            r"c:\windows\system32\WindowsPowerShell\v1.0\PowerShell.exe",
            r"C:\Program Files\KeePass Password Safe 2\KeePass.exe",
            r"C:\Windows\regedit.exe",
        ] {
            assert!(program_blocked(path), "{path}");
            assert!(!app_listed("Notes", Some(path)));
        }
        assert!(!program_blocked(r"C:\Windows\System32\notepad.exe"));
        assert!(input_blocked(r"C:\Windows\explorer.exe"));
        assert!(!program_blocked(r"C:\Windows\explorer.exe"));
    }

    #[test]
    fn documents_and_scripts_in_the_start_menu_are_not_apps() {
        assert!(!app_listed("Read me", Some(r"c:\app\readme.txt")));
        assert!(!app_listed("Setup", Some(r"c:\app\setup.bat")));
        assert!(!app_listed("Uninstall App", Some(r"c:\app\unins000.exe")));
        assert!(app_listed("Editor", Some(r"c:\app\editor.exe")));
    }

    #[test]
    fn app_names_must_be_unique_and_allowed() {
        let apps = [
            app("Notepad", true),
            app("Google Chrome", false),
            app("Google Earth", true),
        ];
        assert_eq!(find_app(&apps, "notepad").unwrap().name, "Notepad");
        assert!(find_app(&apps, "chrome")
            .unwrap_err()
            .detail
            .contains("isn’t allowed yet"));
        assert_eq!(find_app(&apps, "earth").unwrap().name, "Google Earth");
        assert!(find_app(&apps, "google")
            .unwrap_err()
            .detail
            .contains("More than one"));
        assert!(find_app(&apps, "note").is_err());
    }

    #[test]
    fn control_labels_ignore_access_keys() {
        assert_eq!(control_label("&Save As...\tCtrl+Shift+S"), "save as");
        assert_eq!(control_label("Don’t Save"), "don't save");
        assert!(control_blocked("Pay now"));
        assert!(!control_blocked("Save"));
    }

    #[test]
    fn a_stop_request_ends_the_step() {
        clock();
        std::thread::sleep(std::time::Duration::from_millis(60));
        let line = StopLine::new();
        let stop = |ticket: &Ticket| {
            Stop {
                line: &line,
                authorised: ticket.authorised(),
            }
            .check("x")
            .map_err(|r| r.outcome)
        };
        let running = Ticket::new("a", 0);
        // Approved before the stop but delivered after it.
        let delayed = Ticket::new("b", 0);
        assert!(stop(&running).is_ok());
        std::thread::sleep(std::time::Duration::from_millis(5));
        line.stop();
        assert_eq!(stop(&running), Err(Outcome::Stopped));
        assert_eq!(stop(&delayed), Err(Outcome::Stopped));
        // Age is whole milliseconds. Wait until a later approval is a new instant.
        let stopped_at = clock();
        while clock() == stopped_at {
            std::thread::sleep(std::time::Duration::from_millis(1));
        }
        assert!(stop(&Ticket::new("c", 0)).is_ok());
        // Older than this run of Vayu, so nothing here can vouch for it.
        assert_eq!(stop(&Ticket::new("d", u64::MAX)), Err(Outcome::Stopped));
    }

    #[test]
    fn presentation_mode_query_returns_without_changing_the_desktop() {
        let presenting = presentation_mode();
        println!("presentation_mode={presenting}");
    }
}
