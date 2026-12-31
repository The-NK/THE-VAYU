package com.vayu.agent.domain.safety

/**
 * Process-local foreground package used only to hide the optional overlay.
 * It stores a package name, never window text or credentials.
 */
object OverlayForegroundTracker {
    @Volatile
    var packageName: String? = null
        private set

    fun note(packageName: String?) {
        this.packageName = packageName?.trim()?.takeIf { it.isNotEmpty() }
    }

    fun clear() {
        packageName = null
    }
}
