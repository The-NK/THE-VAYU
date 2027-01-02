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
    fun userHideRemovesTheWindowAndKeepsTheService() {
        val hidden = OverlayLifecyclePolicy.presence(
            canDrawOverlays = true,
            foregroundPackage = "com.vayu.agent",
            userRequestedHide = true
        )
        assertEquals(OverlayLifecyclePolicy.Presence.HIDDEN_USER, hidden)
        assertTrue(OverlayLifecyclePolicy.keepsService(hidden))
        assertFalse(OverlayLifecyclePolicy.showsWindow(hidden))
    }

    @Test
    fun stopEndsTheServiceEvenIfTheUserOnlyWantedHide() {
        val stopped = OverlayLifecyclePolicy.presence(
            canDrawOverlays = true,
            foregroundPackage = "com.vayu.agent",
            userRequestedStop = true,
            userRequestedHide = true
        )
        assertEquals(OverlayLifecyclePolicy.Presence.STOPPED, stopped)
        assertFalse(OverlayLifecyclePolicy.keepsService(stopped))
        assertFalse(OverlayLifecyclePolicy.showsWindow(stopped))
    }

    @Test
    fun showAfterHideRestoresTheWindowWhenTheGrantRemains() {
        val shown = OverlayLifecyclePolicy.presence(
            canDrawOverlays = true,
            foregroundPackage = "com.vayu.agent",
            userRequestedHide = false
        )
        assertEquals(OverlayLifecyclePolicy.Presence.SHOWING, shown)
        assertTrue(OverlayLifecyclePolicy.keepsService(shown))
        assertTrue(OverlayLifecyclePolicy.showsWindow(shown))
    }

    @Test
    fun hideDoesNotKeepTheServiceAfterOverlayPermissionIsRevoked() {
        val revoked = OverlayLifecyclePolicy.presence(
            canDrawOverlays = false,
            foregroundPackage = "com.vayu.agent",
            userRequestedHide = true
        )
        assertEquals(OverlayLifecyclePolicy.Presence.STOPPED, revoked)
        assertFalse(OverlayLifecyclePolicy.keepsService(revoked))
    }

    @Test
    fun trackerKeepsOnlyTheForegroundPackageName() {
        OverlayForegroundTracker.note("  com.android.permissioncontroller  ")
        assertEquals("com.android.permissioncontroller", OverlayForegroundTracker.packageName)
        OverlayForegroundTracker.note(" ")
        assertEquals(null, OverlayForegroundTracker.packageName)
    }
}
