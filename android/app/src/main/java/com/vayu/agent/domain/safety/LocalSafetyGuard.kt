package com.vayu.agent.domain.safety

/**
 * On-device deterministic safety pre-flight guard.
 *
 * CRITICAL SAFETY DECISION:
 * Even before a command reaches the orchestration backend or touches Android's
 * AccessibilityService / Intent launcher, this guard enforces hard blocks on
 * financial apps, password managers, authenticator apps, and system security
 * tampering. Accessibility window events from blocked packages are dropped
 * immediately without reading any node text.
 */
object LocalSafetyGuard {

    sealed interface GuardResult {
        data object Allowed : GuardResult
        data class RequiresConfirmation(val reason: String) : GuardResult
        data class HardBlocked(val category: String, val reason: String) : GuardResult
    }

    val BLOCKED_FINANCIAL_PACKAGES: Set<String> = setOf(
        "com.google.android.apps.nbu.paisa.user",
        "com.phonepe.app",
        "net.one97.paytm",
        "com.paypal.android.p2pmobile",
        "com.venmo",
        "com.squareup.cash",
        "com.chase.sig.android",
        "com.infonow.bofa",
        "com.wf.wellsfargomobile",
        "com.revolut.revolut",
        "com.coinbase.android",
        "io.metamask",
        "app.phantom",
        "com.binance.dev",
        "com.robinhood.android"
    )

    val BLOCKED_PASSWORD_PACKAGES: Set<String> = setOf(
        "com.agilebits.onepassword",
        "com.x8bit.bitwarden",
        "com.lastpass.lpandroid",
        "com.dashlane",
        "keepass2android.keepass2android",
        "proton.android.pass",
        "io.enpass.app"
    )

    val BLOCKED_AUTHENTICATOR_PACKAGES: Set<String> = setOf(
        "com.google.android.apps.authenticator2",
        "com.authy.authy",
        "com.azure.authenticator",
        "com.duosecurity.duomobile",
        "com.beemdevelopment.aegis",
        "org.fedorahosted.freeotp"
    )

    private val financialKeywords = listOf(
        "bank", "payment", "pay ", "send money", "transfer funds", "upi",
        "venmo", "paypal", "gpay", "google pay", "phonepe", "paytm",
        "wallet", "crypto", "coinbase", "metamask", "binance", "bitcoin"
    )

    private val passwordKeywords = listOf(
        "1password", "bitwarden", "lastpass", "dashlane", "keepass",
        "password manager", "credential vault"
    )

    private val authenticatorKeywords = listOf(
        "authenticator", "authy", "duo mobile", "totp", "2fa code", "otp code"
    )

    fun isPackageHardBlocked(packageName: String?): Boolean {
        val pkg = packageName?.trim()?.lowercase() ?: return false
        return pkg in BLOCKED_FINANCIAL_PACKAGES ||
            pkg in BLOCKED_PASSWORD_PACKAGES ||
            pkg in BLOCKED_AUTHENTICATOR_PACKAGES
    }

    fun evaluateCommand(
        utterance: String,
        targetPackage: String? = null
    ): GuardResult {
        val pkg = targetPackage?.trim()?.lowercase()
        val text = " ${utterance.lowercase()} "

        if (pkg in BLOCKED_FINANCIAL_PACKAGES || financialKeywords.any { text.contains(it) }) {
            return GuardResult.HardBlocked(
                category = "Financial & Payment",
                reason = "Vayu strictly blocks all banking, payment, wallet, and crypto apps."
            )
        }

        if (pkg in BLOCKED_PASSWORD_PACKAGES || passwordKeywords.any { text.contains(it) }) {
            return GuardResult.HardBlocked(
                category = "Password Manager",
                reason = "Vayu cannot open or read password managers or credential vaults."
            )
        }

        if (pkg in BLOCKED_AUTHENTICATOR_PACKAGES || authenticatorKeywords.any { text.contains(it) }) {
            return GuardResult.HardBlocked(
                category = "Authenticator / 2FA",
                reason = "Vayu cannot access two-factor authentication apps."
            )
        }

        if (text.contains("send message") || text.contains("message ") || text.contains("delete ")) {
            return GuardResult.RequiresConfirmation(
                reason = "Outbound communication and data deletion require your explicit confirmation."
            )
        }

        return GuardResult.Allowed
    }
}
