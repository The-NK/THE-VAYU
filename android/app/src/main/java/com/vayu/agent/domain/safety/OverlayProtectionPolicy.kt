package com.vayu.agent.domain.safety

/**
 * Overlay drawing is optional and must not cover protected apps or
 * permission / credential prompts. Package identity is enough; window
 * content is never required for this decision.
 */
object OverlayProtectionPolicy {
    private val promptPackages = setOf(
        "com.android.permissioncontroller",
        "com.google.android.permissioncontroller",
        "com.android.packageinstaller",
        "com.google.android.packageinstaller",
        "com.samsung.android.permissioncontroller",
        "com.android.vpndialogs",
        "com.android.credentialmanager",
        "com.google.android.gms.credentialmanager"
    )

    fun overlayMayCover(foregroundPackage: String?): Boolean {
        val pkg = foregroundPackage?.trim()?.lowercase().orEmpty()
        if (pkg.isEmpty()) return true
        if (LocalSafetyGuard.isPackageHardBlocked(pkg)) return false
        return pkg !in promptPackages
    }
}
