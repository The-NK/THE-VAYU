package com.vayu.agent.domain.safety

import com.vayu.agent.domain.model.PermissionItemUi

/**
 * Client-side permission decisions. Denial never invents a transcript and
 * never expands access. Typed input stays available in every denied case.
 */
object ClientPermissionPolicy {
    const val MICROPHONE = "voice.microphone"

    data class MicrophoneDecision(
        val startCapture: Boolean,
        val message: String?,
        val typedInputAvailable: Boolean = true,
        val transcript: String? = null
    )

    data class OverlayDecision(
        val allowOverlay: Boolean,
        val message: String,
        val typedInputAvailable: Boolean = true
    )

    fun safetyMicrophoneGranted(permissions: List<PermissionItemUi>): Boolean =
        permissions.any { it.permissionId == MICROPHONE && it.granted }

    fun microphoneDecision(safetyGranted: Boolean, osGranted: Boolean): MicrophoneDecision = when {
        !safetyGranted -> MicrophoneDecision(
            startCapture = false,
            message = "Enable microphone access in Safety to dictate. You can still type a command."
        )
        !osGranted -> MicrophoneDecision(
            startCapture = false,
            message = "Microphone access was denied. Type your command instead."
        )
        else -> MicrophoneDecision(startCapture = true, message = null)
    }

    fun overlayDecision(osGranted: Boolean): OverlayDecision = if (osGranted) {
        OverlayDecision(
            allowOverlay = true,
            message = "Floating overlay permission granted. You can start or stop the orb anytime."
        )
    } else {
        OverlayDecision(
            allowOverlay = false,
            message = "Floating overlay permission not granted. Vayu stays usable inside this app without overlays."
        )
    }

    fun captureLostMessage(): String =
        "Microphone capture stopped. Type your command instead."
}
