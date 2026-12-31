package com.vayu.agent

import com.vayu.agent.domain.safety.OverlayForegroundTracker
import com.vayu.agent.domain.safety.OverlayLifecyclePolicy
import com.vayu.agent.domain.safety.OverlayProtectionPolicy
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class OverlayProtectionPolicyTest {
    @After
    fun tearDown() {
        OverlayForegroundTracker.clear()
    }

    @Test
    fun overlayMayCoverOrdinaryAppsAndUnknownForeground() {
        assertTrue(OverlayProtectionPolicy.overlayMayCover(null))
        assertTrue(OverlayProtectionPolicy.overlayMayCover("com.vayu.agent"))
        assertTrue(OverlayProtectionPolicy.overlayMayCover("com.google.android.calendar"))
    }

    @Test
    fun overlayMustHideOnBankingPasswordAndAuthenticatorPackages() {
        assertFalse(OverlayProtectionPolicy.overlayMayCover("com.google.android.apps.nbu.paisa.user"))
        assertFalse(OverlayProtectionPolicy.overlayMayCover("com.x8bit.bitwarden"))
        assertFalse(OverlayProtectionPolicy.overlayMayCover("com.google.android.apps.authenticator2"))
    }

    @Test
    fun overlayMustHideOnPermissionAndCredentialPrompts() {
        assertFalse(OverlayProtectionPolicy.overlayMayCover("com.android.permissioncontroller"))
        assertFalse(OverlayProtectionPolicy.overlayMayCover("com.google.android.permissioncontroller"))
        assertFalse(OverlayProtectionPolicy.overlayMayCover("com.android.packageinstaller"))
        assertFalse(OverlayProtectionPolicy.overlayMayCover("com.android.credentialmanager"))
    }

    @Test
    fun revokedPermissionStopsEvenIfTheForegroundAppIsSafe() {
        assertEquals(
            OverlayLifecyclePolicy.Presence.STOPPED,
            OverlayLifecyclePolicy.presence(canDrawOverlays = false, foregroundPackage = "com.vayu.agent")
        )
        assertFalse(OverlayLifecyclePolicy.overlayMayStay(false, "com.vayu.agent"))
    }

    @Test
    fun protectedForegroundHidesWithoutTreatingTheGrantAsRevoked() {
        assertEquals(
            OverlayLifecyclePolicy.Presence.HIDDEN_PROTECTED,
            OverlayLifecyclePolicy.presence(true, "com.coinbase.android")
        )
        assertEquals(
            OverlayLifecyclePolicy.Presence.SHOWING,
            OverlayLifecyclePolicy.presence(true, "com.vayu.agent")
        )
        assertEquals(
            OverlayLifecyclePolicy.Presence.STOPPED,
            OverlayLifecyclePolicy.presence(true, "com.vayu.agent", userRequestedStop = true)
        )
    }

    @Test
    fun trackerKeepsOnlyTheForegroundPackageName() {
        OverlayForegroundTracker.note("  com.android.permissioncontroller  ")
        assertEquals("com.android.permissioncontroller", OverlayForegroundTracker.packageName)
        OverlayForegroundTracker.note(" ")
        assertEquals(null, OverlayForegroundTracker.packageName)
    }
}
