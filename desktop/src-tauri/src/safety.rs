//! Rust-side pre-flight safety guard for Vayu Desktop.
//!
//! Enforces minimal-privilege boundaries inside the native host process
//! before any desktop command or URL launch can execute.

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

    DesktopSafetyVerdict::Allowed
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
    }

    #[test]
    fn allows_safe_productivity_targets() {
        assert_eq!(
            evaluate_desktop_target("https://docs.python.org/3/"),
            DesktopSafetyVerdict::Allowed
        );
    }
}
