package com.vayu.agent

import com.vayu.agent.domain.model.AgentMode
import com.vayu.agent.domain.safety.LocalSafetyGuard
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class VayuModeAndPolicyTest {

    @Test
    fun modeWireValuesMatchBackendContract() {
        assertEquals("ask", AgentMode.ASK.wire)
        assertEquals("plan", AgentMode.PLAN.wire)
        assertEquals("agent", AgentMode.AGENT.wire)
        assertEquals("research", AgentMode.RESEARCH.wire)
    }

    @Test
    fun blocksFinancialPasswordAndAuthenticatorPackages() {
        assertTrue(LocalSafetyGuard.isPackageHardBlocked("com.phonepe.app"))
        assertTrue(LocalSafetyGuard.isPackageHardBlocked("com.agilebits.onepassword"))
        assertTrue(LocalSafetyGuard.isPackageHardBlocked("com.google.android.apps.authenticator2"))
        assertFalse(LocalSafetyGuard.isPackageHardBlocked("com.google.android.calendar"))
    }

    @Test
    fun classifiesSensitiveAndSafeCommands() {
        assertTrue(
            LocalSafetyGuard.evaluateCommand("transfer funds via UPI") is LocalSafetyGuard.GuardResult.HardBlocked
        )
        assertTrue(
            LocalSafetyGuard.evaluateCommand("open bitwarden") is LocalSafetyGuard.GuardResult.HardBlocked
        )
        assertTrue(
            LocalSafetyGuard.evaluateCommand("send message to Maya") is LocalSafetyGuard.GuardResult.RequiresConfirmation
        )
        assertTrue(
            LocalSafetyGuard.evaluateCommand("list events") is LocalSafetyGuard.GuardResult.Allowed
        )
    }
}
