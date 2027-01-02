package com.vayu.agent.domain.safety

/**
 * Overlay display is optional. An active overlay must stop as soon as the
 * user withdraws Display over other apps.
 */
object OverlayPermissionPolicy {
    fun overlayMayStay(canDrawOverlays: Boolean): Boolean = canDrawOverlays
}
