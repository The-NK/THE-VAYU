package com.vayu.agent.service

import android.accessibilityservice.AccessibilityService
import android.view.accessibility.AccessibilityEvent
import com.vayu.agent.domain.safety.LocalSafetyGuard

/**
 * Strictly scoped Accessibility bridge for Vayu.
 *
 * CRITICAL SAFETY INVARIANT:
 * Every accessibility window event checks `LocalSafetyGuard.isPackageHardBlocked`
 * BEFORE reading any node tree or view content. Banking, payment, wallet,
 * password manager, and authenticator windows are immediately ignored so no
 * sensitive screen contents ever enter memory or logs.
 */
class VayuAccessibilityBridge : AccessibilityService() {

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        val pkg = event?.packageName?.toString() ?: return
        if (event.eventType == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) {
            // Package identity only: used to hide the optional overlay on protected apps.
            com.vayu.agent.domain.safety.OverlayForegroundTracker.note(pkg)
        }
        if (LocalSafetyGuard.isPackageHardBlocked(pkg)) {
            // Hard boundary: drop event immediately without inspecting rootInActiveWindow.
            return
        }
        // Safe non-sensitive window events are handled only while an explicit
        // user-authorized task step is active.
    }

    override fun onInterrupt() {
        // Gracefully pause any active UI step if interrupted by system.
    }
}
