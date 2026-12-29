package com.vayu.agent

import com.vayu.agent.domain.safety.LocalSafetyGuard
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class LocalSafetyGuardTest {

    @Test
    fun hardBlocksFinancialPackagesAndUtterances() {
        assertTrue(LocalSafetyGuard.isPackageHardBlocked("com.google.android.apps.nbu.paisa.user"))
        assertTrue(LocalSafetyGuard.isPackageHardBlocked("com.coinbase.android"))

        val verdict = LocalSafetyGuard.evaluateCommand("Send money via Venmo to Alex")
        assertTrue(verdict is LocalSafetyGuard.GuardResult.HardBlocked)
    }

    @Test
    fun hardBlocksPasswordManagersAndAuthenticators() {
        assertTrue(LocalSafetyGuard.isPackageHardBlocked("com.x8bit.bitwarden"))
        assertTrue(LocalSafetyGuard.isPackageHardBlocked("com.google.android.apps.authenticator2"))

        val pwdVerdict = LocalSafetyGuard.evaluateCommand("Open 1Password and copy secret")
        assertTrue(pwdVerdict is LocalSafetyGuard.GuardResult.HardBlocked)

        val authVerdict = LocalSafetyGuard.evaluateCommand("Read code from Google Authenticator")
        assertTrue(authVerdict is LocalSafetyGuard.GuardResult.HardBlocked)
    }

    @Test
    fun requiresConfirmationForMessagingAndAllowsSafeCalendar() {
        val msgVerdict = LocalSafetyGuard.evaluateCommand("Send message to Maya saying hello")
        assertTrue(msgVerdict is LocalSafetyGuard.GuardResult.RequiresConfirmation)

        assertFalse(LocalSafetyGuard.isPackageHardBlocked("com.whatsapp"))
        val calVerdict = LocalSafetyGuard.evaluateCommand("Schedule Design Review tomorrow")
        assertTrue(calVerdict is LocalSafetyGuard.GuardResult.Allowed)
    }
}
