//! Rust-side pre-flight safety guard for Vayu Desktop.
//!
//! Enforces minimal-privilege boundaries inside the native host process
//! before any desktop command, path access, or URL launch can execute.

use std::path::{Component, Path, PathBuf};

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum DesktopSafetyVerdict {
    Allowed,
    HardBlocked { category: &'static str, reason: &'static str },
}

const BLOCKED_FINANCIAL_TOKENS: &[&str] = &[
    "paypal.com",
    "venmo.com",
    "chase.com",
    "bankofamerica.com",
    "coinbase.com",
    "binance.com",
    "metamask",
    "phantom",
    "stripe.com",
    "transfer funds",
    "send money",
    "google pay",
    "phonepe",
    "paytm",
];

const BLOCKED_CREDENTIAL_TOKENS: &[&str] = &[
    "1password",
    "bitwarden",
    "lastpass",
    "dashlane",
    "keepass",
    "keychain",
    "authenticator",
    "authy",
    "duo mobile",
    "proton pass",
];

const BLOCKED_SECURITY_TOKENS: &[&str] = &[
    "disable firewall",
    "disable defender",
    "modify sudoers",
    "enable usb debugging",
    "chmod 777",
    "install apk",
];

const ALLOWED_APP_IDS: &[&str] = &[
    "calendar",
    "notes",
    "calculator",
    "maps",
];

pub fn evaluate_desktop_target(target: &str) -> DesktopSafetyVerdict {
    let lower = target.to_lowercase();

    if BLOCKED_FINANCIAL_TOKENS.iter().any(|tok| lower.contains(tok)) {
        return DesktopSafetyVerdict::HardBlocked {
            category: "financial_payment",
            reason: "Vayu Desktop strictly blocks banking, payment, and crypto targets.",
        };
    }

    if BLOCKED_CREDENTIAL_TOKENS.iter().any(|tok| lower.contains(tok)) {
        return DesktopSafetyVerdict::HardBlocked {
            category: "credential_vault",
            reason: "Vayu Desktop strictly blocks password managers and authenticator apps.",
        };
    }

    if BLOCKED_SECURITY_TOKENS.iter().any(|tok| lower.contains(tok)) {
        return DesktopSafetyVerdict::HardBlocked {
            category: "system_security",
            reason: "Vayu Desktop strictly blocks system security tampering and unapproved installs.",
        };
    }

    DesktopSafetyVerdict::Allowed
}

/// Validates a relative path stays strictly inside `jail_root` (rejects traversal & absolute paths).
pub fn validate_sandbox_path(jail_root: &Path, requested: &str) -> Result<PathBuf, &'static str> {
    let trimmed = requested.trim();
    if trimmed.is_empty() {
        return Err("empty_path");
    }
    let rel = Path::new(trimmed);
    // Windows treats a drive-less rooted path as non-absolute. Reject both
    // separator styles and drive prefixes regardless of the host platform.
    if rel.has_root() || trimmed.starts_with('\\') || trimmed.as_bytes().get(1) == Some(&b':') {
        return Err("absolute_path_denied");
    }
    if trimmed.split(['/', '\\']).any(|part| part == "..") {
        return Err("path_traversal_denied");
    }
    for comp in rel.components() {
        match comp {
            Component::ParentDir | Component::RootDir | Component::Prefix(_) => {
                return Err("path_traversal_denied");
            }
            _ => {}
        }
    }
    let joined = jail_root.join(rel);
    let canon_root = jail_root.canonicalize().map_err(|_| "jail_unavailable")?;
    let mut probe = joined.clone();
    while !probe.exists() {
        if !probe.pop() {
            return Err("path_traversal_denied");
        }
    }
    let canon = probe.canonicalize().map_err(|_| "path_unresolved")?;
    if !canon.starts_with(&canon_root) {
        return Err("symlink_escape_denied");
    }
    if joined.exists() {
        return Ok(canon);
    }
    Ok(joined)
}

/// Display locales the tray command may store.
pub fn allowed_tray_locale(locale: &str) -> bool {
    matches!(locale, "en" | "en-XA" | "ar-XA" | "te")
}

/// Rejects empty, oversized, or control-character command text.
pub fn bounded_command_text(value: &str, max_bytes: usize) -> bool {
    !value.is_empty()
        && value.len() <= max_bytes
        && value.bytes().all(|b| b >= 0x20 && b != 0x7f)
}

/// Work-area sizes accepted by the clamp command.
pub fn work_area_size_allowed(width: i32, height: i32) -> bool {
    (1..=32_768).contains(&width) && (1..=32_768).contains(&height)
}

/// Pointer grip inside the floating control, in physical pixels.
pub fn orb_drag_grip_allowed(x: i32, y: i32) -> bool {
    (0..=4096).contains(&x) && (0..=4096).contains(&y)
}

/// Keyboard nudge steps used by the floating control.
pub fn orb_nudge_step_allowed(dx: i32, dy: i32) -> bool {
    let axis = |step: i32| matches!(step, -32 | -16 | 0 | 16 | 32);
    axis(dx) && axis(dy) && (dx == 0) != (dy == 0)
}

/// Native webviews may stay on the app origin. Any other page is refused.
pub fn navigation_allowed(raw: &str) -> bool {
    if raw == "about:blank" {
        return true;
    }
    let Some((scheme, rest)) = raw.split_once("://") else {
        return false;
    };
    let authority = rest.split(['/', '?', '#']).next().unwrap_or("");
    let hostport = authority.rsplit('@').next().unwrap_or("");
    let host = hostport.split(':').next().unwrap_or("");
    if scheme == "tauri" {
        return host == "localhost";
    }
    if scheme != "http" && scheme != "https" {
        return false;
    }
    matches!(
        host,
        "tauri.localhost" | "localhost" | "127.0.0.1" | "asset.localhost" | "ipc.localhost"
    )
}

/// Allowlist gate for local app launch requests.
pub fn validate_app_target(app_id: &str) -> Result<&'static str, &'static str> {
    let lower = app_id.trim().to_lowercase();
    if !matches!(evaluate_desktop_target(&lower), DesktopSafetyVerdict::Allowed) {
        return Err("hard_blocked_app");
    }
    ALLOWED_APP_IDS
        .iter()
        .copied()
        .find(|allowed| *allowed == lower)
        .ok_or("unsupported_app")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn blocks_financial_and_credential_targets() {
        assert!(matches!(
            evaluate_desktop_target("https://www.paypal.com/checkout"),
            DesktopSafetyVerdict::HardBlocked { category: "financial_payment", .. }
        ));
        assert!(matches!(
            evaluate_desktop_target("1Password.app"),
            DesktopSafetyVerdict::HardBlocked { category: "credential_vault", .. }
        ));
        assert!(matches!(
            evaluate_desktop_target("disable firewall"),
            DesktopSafetyVerdict::HardBlocked { category: "system_security", .. }
        ));
    }

    #[test]
    fn allows_safe_productivity_targets() {
        assert_eq!(
            evaluate_desktop_target("https://docs.python.org/3/"),
            DesktopSafetyVerdict::Allowed
        );
    }

    #[test]
    fn rejects_path_traversal_and_absolute_paths() {
        let root = std::env::temp_dir();
        assert_eq!(validate_sandbox_path(&root, "../etc/passwd"), Err("path_traversal_denied"));
        assert_eq!(validate_sandbox_path(&root, "/etc/passwd"), Err("absolute_path_denied"));
        for path in [r"\Windows", r"C:\Windows", r"C:relative", r"\\host\share"] {
            assert_eq!(validate_sandbox_path(&root, path), Err("absolute_path_denied"));
        }
        assert_eq!(validate_sandbox_path(&root, r"notes\..\x"), Err("path_traversal_denied"));
        assert_eq!(validate_sandbox_path(&root, "   "), Err("empty_path"));
        assert!(validate_sandbox_path(&root, "notes/todo.md").is_ok());
    }

    #[test]
    fn rejects_symlink_escape_for_missing_child() {
        let dir = std::env::temp_dir().join(format!("vayu-jail-{}", std::process::id()));
        let outside = std::env::temp_dir().join(format!("vayu-out-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        let _ = std::fs::remove_dir_all(&outside);
        std::fs::create_dir_all(&dir).unwrap();
        std::fs::create_dir_all(&outside).unwrap();
        let link = dir.join("escape");
        #[cfg(windows)]
        std::os::windows::fs::symlink_dir(&outside, &link).expect("symlink");
        #[cfg(not(windows))]
        std::os::unix::fs::symlink(&outside, &link).expect("symlink");
        assert_eq!(
            validate_sandbox_path(&dir, "escape/stolen.txt"),
            Err("symlink_escape_denied")
        );
        let _ = std::fs::remove_dir_all(&dir);
        let _ = std::fs::remove_dir_all(&outside);
    }

    #[test]
    fn allowlists_supported_apps_only() {
        assert_eq!(validate_app_target("calendar"), Ok("calendar"));
        assert_eq!(validate_app_target("1password"), Err("hard_blocked_app"));
        assert_eq!(validate_app_target("powershell.exe"), Err("unsupported_app"));
    }

    #[test]
    fn rejects_unconstrained_command_parameters() {
        assert!(allowed_tray_locale("en"));
        assert!(allowed_tray_locale("en-XA"));
        assert!(allowed_tray_locale("ar-XA"));
        assert!(allowed_tray_locale("te"));
        assert!(!allowed_tray_locale("fr"));
        assert!(!allowed_tray_locale("en "));
        assert!(bounded_command_text("notepad", 80));
        assert!(!bounded_command_text("", 80));
        assert!(!bounded_command_text("bad\nid", 80));
        assert!(!bounded_command_text(&"a".repeat(81), 80));
        assert!(work_area_size_allowed(1024, 768));
        assert!(!work_area_size_allowed(0, 768));
        assert!(!work_area_size_allowed(1024, -1));
        assert!(!work_area_size_allowed(40_000, 768));
        assert!(orb_drag_grip_allowed(0, 144));
        assert!(!orb_drag_grip_allowed(-1, 10));
        assert!(!orb_drag_grip_allowed(5000, 10));
        assert!(orb_nudge_step_allowed(16, 0));
        assert!(orb_nudge_step_allowed(0, -32));
        assert!(!orb_nudge_step_allowed(8, 0));
        assert!(!orb_nudge_step_allowed(16, 16));
        assert!(!orb_nudge_step_allowed(0, 0));
    }

    #[test]
    fn native_navigation_stays_on_the_app_origin() {
        assert!(navigation_allowed("http://tauri.localhost/"));
        assert!(navigation_allowed("https://tauri.localhost/index.html"));
        assert!(navigation_allowed("http://localhost:1420/"));
        assert!(navigation_allowed("http://127.0.0.1:1420/orb.html"));
        assert!(navigation_allowed("tauri://localhost"));
        assert!(navigation_allowed("http://asset.localhost/icons/32x32.png"));
        assert!(!navigation_allowed("https://example.com/"));
        assert!(!navigation_allowed("http://example.com/"));
        assert!(!navigation_allowed("http://localhost.example.com/"));
        assert!(!navigation_allowed("javascript:alert(1)"));
        assert!(!navigation_allowed("file:///C:/Windows/notepad.exe"));
    }
}
