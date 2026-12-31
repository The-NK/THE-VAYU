package com.vayu.agent

import com.vayu.agent.domain.safety.OverlayPermissionPolicy
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class OverlayPermissionPolicyTest {
    @Test
    fun grantedOverlayMayStay() {
        assertTrue(OverlayPermissionPolicy.overlayMayStay(true))
    }

    @Test
    fun revokedOverlayMustStop() {
        assertFalse(OverlayPermissionPolicy.overlayMayStay(false))
    }
}
