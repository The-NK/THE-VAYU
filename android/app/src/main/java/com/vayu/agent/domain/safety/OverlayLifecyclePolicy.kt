package com.vayu.agent.domain.safety

/**
 * Overlay lifecycle that can be decided without a device: stay only while
 * the user granted Display over other apps, hide while a protected package
 * is in the foreground, and distinguish a user Hide from a full Stop.
 */
object OverlayLifecyclePolicy {
    enum class Presence { STOPPED, SHOWING, HIDDEN_PROTECTED, HIDDEN_USER }

    fun presence(
        canDrawOverlays: Boolean,
        foregroundPackage: String?,
        userRequestedStop: Boolean = false,
        userRequestedHide: Boolean = false
    ): Presence = when {
        userRequestedStop || !OverlayPermissionPolicy.overlayMayStay(canDrawOverlays) -> Presence.STOPPED
        userRequestedHide -> Presence.HIDDEN_USER
        !OverlayProtectionPolicy.overlayMayCover(foregroundPackage) -> Presence.HIDDEN_PROTECTED
        else -> Presence.SHOWING
    }

    fun overlayMayStay(canDrawOverlays: Boolean, foregroundPackage: String?): Boolean =
        presence(canDrawOverlays, foregroundPackage) == Presence.SHOWING

    fun keepsService(presence: Presence): Boolean = presence != Presence.STOPPED

    fun showsWindow(presence: Presence): Boolean = presence == Presence.SHOWING
}
