package com.vayu.agent.domain.safety

/**
 * Overlay lifecycle that can be decided without a device: stay only while
 * the user granted Display over other apps, and hide while a protected
 * package or permission prompt is in the foreground.
 */
object OverlayLifecyclePolicy {
    enum class Presence { STOPPED, SHOWING, HIDDEN_PROTECTED }

    fun presence(
        canDrawOverlays: Boolean,
        foregroundPackage: String?,
        userRequestedStop: Boolean = false
    ): Presence = when {
        userRequestedStop || !OverlayPermissionPolicy.overlayMayStay(canDrawOverlays) -> Presence.STOPPED
        !OverlayProtectionPolicy.overlayMayCover(foregroundPackage) -> Presence.HIDDEN_PROTECTED
        else -> Presence.SHOWING
    }

    fun overlayMayStay(canDrawOverlays: Boolean, foregroundPackage: String?): Boolean =
        presence(canDrawOverlays, foregroundPackage) == Presence.SHOWING
}
