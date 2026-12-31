package com.vayu.agent

import com.vayu.agent.data.EngineEndpoint
import com.vayu.agent.data.MemorySessionVault
import com.vayu.agent.data.VayuRepository
import com.vayu.agent.ui.command.CommandViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.setMain
import kotlinx.coroutines.withTimeout
import okhttp3.mockwebserver.Dispatcher
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.mockwebserver.RecordedRequest
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.net.InetAddress
import java.security.MessageDigest

@OptIn(ExperimentalCoroutinesApi::class)
class SessionRestoreTest {
    private val ca = HeldCertificate.Builder().commonName("Paired").certificateAuthority(0).build()
    private val server = MockWebServer()

    @Before
    fun setUp() = Dispatchers.setMain(Dispatchers.Default)

    @After
    fun tearDown() {
        server.shutdown()
        Dispatchers.resetMain()
    }

    private fun sha256(held: HeldCertificate) =
        MessageDigest.getInstance("SHA-256").digest(held.certificate.encoded)

    private fun serve() {
        val leaf = HeldCertificate.Builder().signedBy(ca).addSubjectAlternativeName("127.0.0.1").build()
        val tls = HandshakeCertificates.Builder().heldCertificate(leaf, ca.certificate).build()
        server.useHttps(tls.sslSocketFactory(), false)
        server.start(InetAddress.getByName("127.0.0.1"), 0)
    }

    private fun endpoint() = EngineEndpoint("127.0.0.1", server.port, "owner", "", sha256(ca))

    @Test
    fun restoredTokenAuthorizesWithoutPairingAgain() = runBlocking {
        serve()
        server.enqueue(MockResponse().setBody("[]"))
        val repository = VayuRepository().apply {
            use(endpoint())
            restoreSession("restored-token")
        }
        assertTrue(repository.paired())
        assertEquals(emptyList<Any>(), repository.fetchPermissions())
        val request = server.takeRequest()
        assertEquals("/permissions", request.path)
        assertEquals("Bearer restored-token", request.getHeader("Authorization"))
        assertEquals("/permissions", request.path)
    }

    @Test
    fun pairingPersistsTheSessionTokenAndNotTheCode() = runBlocking {
        val vault = MemorySessionVault()
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> MockResponse().setBody("""{"token":"live-token"}""")
                else -> MockResponse().setBody("[]")
            }
        }
        serve()
        val model = CommandViewModel(
            repository = VayuRepository().apply { use(endpoint()) },
            saveLink = vault::saveEngineLink,
            saveSessionToken = vault::saveSessionToken,
            saveSessionId = vault::saveSessionId
        )
        model.pair("one-time-code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        assertEquals("live-token", vault.getSessionToken())
        assertEquals(model.uiState.value.activeSessionId, vault.getSessionId())
        assertFalse(vault.getSessionToken() == "one-time-code")
        assertNull(vault.getEngineLink())
    }

    @Test
    fun processRestartRestoresTheSameSessionAndDropsItWhenRevoked() = runBlocking {
        val vault = MemorySessionVault()
        var authorized = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                if (request.path == "/pairing/redeem") {
                    return MockResponse().setBody("""{"token":"live-token"}""")
                }
                if (request.getHeader("Authorization") == "Bearer live-token") {
                    authorized += 1
                    return MockResponse().setBody("[]")
                }
                return MockResponse().setResponseCode(401)
            }
        }
        serve()
        val first = CommandViewModel(
            repository = VayuRepository().apply { use(endpoint()) },
            saveSessionToken = vault::saveSessionToken,
            saveSessionId = vault::saveSessionId
        )
        first.pair("one-time-code", "owner")
        withTimeout(10_000) { while (!first.uiState.value.paired || vault.getSessionToken() == null) delay(20) }
        val session = first.uiState.value.activeSessionId
        withTimeout(10_000) { while (authorized < 1) delay(20) }

        val restored = CommandViewModel(
            repository = VayuRepository().apply { use(endpoint()) },
            savedSessionToken = vault.getSessionToken(),
            savedSessionId = vault.getSessionId(),
            saveSessionToken = vault::saveSessionToken,
            saveSessionId = vault::saveSessionId
        )
        assertTrue(restored.uiState.value.paired)
        assertEquals(session, restored.uiState.value.activeSessionId)
        withTimeout(10_000) { while (authorized < 2) delay(20) }

        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = MockResponse().setResponseCode(401)
        }
        restored.refreshDashboard()
        withTimeout(10_000) { while (restored.uiState.value.paired) delay(20) }
        assertEquals("Session expired. Pair again.", restored.uiState.value.statusBanner)
        assertNull(vault.getSessionToken())
        assertFalse(restored.uiState.value.paired)
    }

    @Test
    fun restoredSessionKeepsTheConversationIdOnTheNextCommand() = runBlocking {
        val sessions = mutableListOf<String>()
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                if (request.path == "/commands") {
                    val body = request.body.readUtf8()
                    sessions += Regex(""""session_id"\s*:\s*"([^"]+)"""").find(body)!!.groupValues[1]
                    return MockResponse().setBody("""{"task_id":"t1","status":"completed","summary":"ok"}""")
                }
                return MockResponse().setBody("[]")
            }
        }
        serve()
        val model = CommandViewModel(
            repository = VayuRepository().apply { use(endpoint()) },
            savedSessionToken = "live-token",
            savedSessionId = "reconnectsession"
        )
        assertTrue(model.uiState.value.paired)
        assertEquals("reconnectsession", model.uiState.value.activeSessionId)
        model.dispatchCommand("list events")
        withTimeout(10_000) { while (sessions.isEmpty() || model.uiState.value.isThinking) delay(20) }
        assertEquals(listOf("reconnectsession"), sessions)
    }
}
