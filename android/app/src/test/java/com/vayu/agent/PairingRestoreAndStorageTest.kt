package com.vayu.agent

import com.vayu.agent.data.MemorySessionVault
import com.vayu.agent.data.SecureStoragePolicy
import com.vayu.agent.domain.recovery.PairingRestorePolicy
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PairingRestoreAndStorageTest {
    @Test
    fun unpairedLaunchLinkIsOfferedAgainAfterProcessDeath() {
        assertTrue(
            PairingRestorePolicy.shouldOfferLaunchLink(
                paired = false,
                viewAction = true,
                data = "vayu://pair?engine=192.168.1.20:8443"
            )
        )
        assertFalse(
            PairingRestorePolicy.shouldOfferLaunchLink(
                paired = true,
                viewAction = true,
                data = "vayu://pair?engine=192.168.1.20:8443"
            )
        )
        assertFalse(PairingRestorePolicy.shouldOfferLaunchLink(false, false, "vayu://pair"))
    }

    @Test
    fun vaultPersistsReconnectStateAndNeverAPairingCode() {
        val vault = MemorySessionVault()
        vault.saveEngineLink("vayu://pair?engine=10.0.0.5:8443&ca=pin&account=owner")
        vault.saveSessionToken("session-token")
        vault.saveSessionId("abc123")
        assertEquals("session-token", vault.getSessionToken())
        assertEquals("abc123", vault.getSessionId())
        vault.clearSession()
        assertNull(vault.getSessionToken())
        assertNull(vault.getSessionId())
        assertEquals("vayu://pair?engine=10.0.0.5:8443&ca=pin&account=owner", vault.getEngineLink())
        vault.saveSessionToken("session-token")
        vault.saveSessionId("abc123")
        vault.saveSessionToken("live token")
        assertNull(vault.getSessionToken())
        assertNull(vault.getSessionId())
        vault.saveSessionToken("session-token")
        vault.saveSessionId("abc123")
        vault.saveSessionToken(" live-token")
        assertNull(vault.getSessionToken())
        assertNull(vault.getSessionId())
        vault.saveSessionToken("session-token")
        vault.saveSessionId("abc123")
        vault.saveSessionToken("a".repeat(257))
        assertNull(vault.getSessionToken())
        assertNull(vault.getSessionId())
        vault.saveSessionToken("session-token")
        assertEquals("session-token", vault.getSessionToken())
    }

    @Test
    fun storagePolicyAllowsOnlyReconnectKeys() {
        assertTrue(SecureStoragePolicy.mayPersist(SecureStoragePolicy.ENGINE_LINK))
        assertTrue(SecureStoragePolicy.mayPersist(SecureStoragePolicy.SESSION_TOKEN))
        assertTrue(SecureStoragePolicy.mayPersist(SecureStoragePolicy.SESSION_ID))
        assertFalse(SecureStoragePolicy.mayPersist("pairing_key"))
        assertTrue(SecureStoragePolicy.isForbiddenSecret("pairing_key"))
        assertTrue(SecureStoragePolicy.isForbiddenSecret("pairing_code"))
        assertFalse(SecureStoragePolicy.isForbiddenSecret(SecureStoragePolicy.SESSION_TOKEN))
    }
}
