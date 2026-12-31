package com.vayu.agent

import com.vayu.agent.domain.model.PermissionItemUi
import com.vayu.agent.domain.safety.ClientPermissionPolicy
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ClientPermissionPolicyTest {
    @Test
    fun deniedMicrophoneKeepsTypingAndInventsNoTranscript() {
        val safetyOff = ClientPermissionPolicy.microphoneDecision(safetyGranted = false, osGranted = true)
        assertFalse(safetyOff.startCapture)
        assertTrue(safetyOff.typedInputAvailable)
        assertNull(safetyOff.transcript)
        assertTrue(safetyOff.message!!.contains("type", ignoreCase = true))

        val osDenied = ClientPermissionPolicy.microphoneDecision(safetyGranted = true, osGranted = false)
        assertFalse(osDenied.startCapture)
        assertTrue(osDenied.typedInputAvailable)
        assertNull(osDenied.transcript)
        assertTrue(osDenied.message!!.contains("denied", ignoreCase = true))
        assertTrue(osDenied.message!!.contains("Type", ignoreCase = true))
    }

    @Test
    fun grantedMicrophoneMayStartCapture() {
        val allowed = ClientPermissionPolicy.microphoneDecision(safetyGranted = true, osGranted = true)
        assertTrue(allowed.startCapture)
        assertNull(allowed.message)
        assertNull(allowed.transcript)
    }

    @Test
    fun deniedOverlayLeavesTheTypedRouteAvailable() {
        val denied = ClientPermissionPolicy.overlayDecision(osGranted = false)
        assertFalse(denied.allowOverlay)
        assertTrue(denied.typedInputAvailable)
        assertTrue(denied.message.contains("without overlays"))
    }

    @Test
    fun overlayGrantExplainsPurposeAndFallbackBeforeSettings() {
        val prompt = ClientPermissionPolicy.overlayGrantPrompt()
        assertTrue(prompt.title.contains("overlay", ignoreCase = true) || prompt.title.contains("display over", ignoreCase = true))
        assertTrue(prompt.body.contains("optional", ignoreCase = true))
        assertTrue(prompt.body.contains("permission", ignoreCase = true))
        assertTrue(prompt.body.contains("typing", ignoreCase = true) || prompt.body.contains("inside this app", ignoreCase = true))
        assertTrue(prompt.typedInputAvailable)
        assertEquals("Open overlay settings", prompt.confirmLabel)
        assertEquals("Keep using the app", prompt.dismissLabel)
        assertFalse(ClientPermissionPolicy.shouldOpenOverlaySettings(confirmed = false, currentlyGranted = false))
        assertFalse(ClientPermissionPolicy.shouldOpenOverlaySettings(confirmed = true, currentlyGranted = true))
        assertTrue(ClientPermissionPolicy.shouldOpenOverlaySettings(confirmed = true, currentlyGranted = false))
    }

    @Test
    fun safetyToggleReadsTheMicrophoneGrantOnly() {
        val permissions = listOf(
            PermissionItemUi("calendar.events", "Calendar", "Events", "device", true),
            PermissionItemUi("voice.microphone", "Microphone", "Dictate", "device", false)
        )
        assertFalse(ClientPermissionPolicy.safetyMicrophoneGranted(permissions))
        assertTrue(
            ClientPermissionPolicy.safetyMicrophoneGranted(
                permissions.map { if (it.permissionId == "voice.microphone") it.copy(granted = true) else it }
            )
        )
        assertEquals(
            "Microphone capture stopped. Type your command instead.",
            ClientPermissionPolicy.captureLostMessage()
        )
    }
}
