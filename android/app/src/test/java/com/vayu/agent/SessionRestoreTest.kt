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
import okhttp3.mockwebserver.SocketPolicy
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
    fun aFailedRePairKeepsThePreviouslyStoredToken() = runBlocking {
        val vault = MemorySessionVault()
        var pairing = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> {
                    pairing += 1
                    if (pairing == 1) MockResponse().setBody("""{"token":"live-token"}""")
                    else MockResponse().setResponseCode(401)
                }
                else -> MockResponse().setBody("[]")
            }
        }
        serve()
        val model = CommandViewModel(
            repository = VayuRepository().apply { use(endpoint()) },
            saveSessionToken = vault::saveSessionToken,
            saveSessionId = vault::saveSessionId
        )
        model.pair("one-time-code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired || vault.getSessionToken() == null) delay(20) }
        val session = model.uiState.value.activeSessionId
        model.pair("wrong-code", "owner")
        withTimeout(10_000) { while (model.uiState.value.isThinking) delay(20) }
        assertTrue(model.uiState.value.paired)
        assertEquals("live-token", vault.getSessionToken())
        assertEquals(session, vault.getSessionId())
        assertEquals(session, model.uiState.value.activeSessionId)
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

    @Test
    fun whitespaceStoredTokenDoesNotReuseTheSavedConversationId() {
        val model = CommandViewModel(
            repository = VayuRepository(),
            savedSessionToken = "live token",
            savedSessionId = "reconnectsession"
        )
        assertFalse(model.uiState.value.paired)
        assertTrue(model.uiState.value.activeSessionId.isNotBlank())
        assertTrue(model.uiState.value.activeSessionId != "reconnectsession")
    }

    @Test
    fun overlongStoredTokenDoesNotReuseTheSavedConversationId() {
        val model = CommandViewModel(
            repository = VayuRepository(),
            savedSessionToken = "a".repeat(257),
            savedSessionId = "reconnectsession"
        )
        assertFalse(model.uiState.value.paired)
        assertTrue(model.uiState.value.activeSessionId.isNotBlank())
        assertTrue(model.uiState.value.activeSessionId != "reconnectsession")
    }

    @Test
    fun leadingSpaceStoredTokenDoesNotReuseTheSavedConversationId() {
        var storedToken: String? = " live-token"
        var storedId: String? = "reconnectsession"
        val model = CommandViewModel(
            repository = VayuRepository(),
            savedSessionToken = " live-token",
            savedSessionId = "reconnectsession",
            saveSessionToken = { storedToken = it },
            saveSessionId = { storedId = it }
        )
        assertFalse(model.uiState.value.paired)
        assertTrue(model.uiState.value.activeSessionId.isNotBlank())
        assertTrue(model.uiState.value.activeSessionId != "reconnectsession")
        assertNull(storedToken)
        assertNull(storedId)
    }

    @Test
    fun trailingSpaceStoredTokenDoesNotReuseTheSavedConversationId() {
        var stored: String? = "live-token "
        val model = CommandViewModel(
            repository = VayuRepository(),
            savedSessionToken = "live-token ",
            savedSessionId = "reconnectsession",
            saveSessionToken = { stored = it },
            saveSessionId = { storedId -> assertNull(storedId) }
        )
        assertFalse(model.uiState.value.paired)
        assertTrue(model.uiState.value.activeSessionId.isNotBlank())
        assertTrue(model.uiState.value.activeSessionId != "reconnectsession")
        assertNull(stored)
    }

    @Test
    fun blankStoredTokenKeepsAFreshConversationIdAndUnpairedSession() {
        var storedToken: String? = "   "
        var storedId: String? = "reconnectsession"
        val model = CommandViewModel(
            repository = VayuRepository(),
            savedSessionToken = "   ",
            savedSessionId = "reconnectsession",
            saveSessionToken = { storedToken = it },
            saveSessionId = { storedId = it }
        )
        assertFalse(model.uiState.value.paired)
        assertTrue(model.uiState.value.activeSessionId.isNotBlank())
        assertTrue(model.uiState.value.activeSessionId != "reconnectsession")
        assertNull(storedToken)
        assertNull(storedId)
    }

    @Test
    fun failedPermissionReadDoesNotTurnSafetyOff() = runBlocking {
        var permissionReads = 0
        val micGranted =
            """[{"permission_id":"voice.microphone","title":"Microphone","description":"Dictate","scope":"device","granted":true}]"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/permissions" -> {
                        permissionReads += 1
                        if (permissionReads == 1) MockResponse().setBody(micGranted)
                        else MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.permissions.none { it.permissionId == "voice.microphone" && it.granted }) delay(20)
        }
        model.refreshDashboard()
        delay(
            com.vayu.agent.domain.recovery.ClientRecovery.TASK_LIST_RETRY_DELAY_MS *
                com.vayu.agent.domain.recovery.ClientRecovery.TASK_LIST_RETRY_LIMIT + 400
        )
        assertTrue(model.uiState.value.paired)
        assertTrue(model.uiState.value.permissions.any { it.permissionId == "voice.microphone" && it.granted })
        assertTrue(permissionReads > 1)
    }

    @Test
    fun failedPermissionRetryRestoresSafetyGrantWithoutInventingOne() = runBlocking {
        var permissionReads = 0
        val micGranted =
            """[{"permission_id":"voice.microphone","title":"Microphone","description":"Dictate","scope":"device","granted":true}]"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/permissions" -> {
                        permissionReads += 1
                        if (permissionReads == 1) {
                            MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                        } else {
                            MockResponse().setBody(micGranted)
                        }
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(
            repository = VayuRepository().apply { use(endpoint()) },
            savedSessionToken = "live-token",
            savedSessionId = "reconnectsession"
        )
        delay(80)
        assertTrue(model.uiState.value.permissions.none { it.permissionId == "voice.microphone" && it.granted })
        withTimeout(10_000) {
            while (model.uiState.value.permissions.none { it.permissionId == "voice.microphone" && it.granted }) delay(20)
        }
        assertTrue(model.uiState.value.paired)
        assertTrue(permissionReads >= 2)
    }

    @Test
    fun revokedSessionDuringFollowSignsOutWithoutInventingCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1" -> MockResponse().setResponseCode(401)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.EXECUTING) delay(20)
        }
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertEquals("Session expired. Pair again.", model.uiState.value.statusBanner)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
        assertFalse(model.uiState.value.paired)
    }

    @Test
    fun failedRoutinesAndMemoryReadsKeepThePreviouslyLoadedLists() = runBlocking {
        var routineReads = 0
        var memoryReads = 0
        val routine =
            """[{"routine_id":"r1","name":"Morning plan","trigger":"manual","command_template":"plan the day"}]"""
        val memory =
            """{"preferences":[{"pref_id":"p1","key":"tone","value":"calm"}]}"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/routines" -> {
                        routineReads += 1
                        if (routineReads == 1) MockResponse().setBody(routine)
                        else MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
                    path == "/memory" -> {
                        memoryReads += 1
                        if (memoryReads == 1) MockResponse().setBody(memory)
                        else MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.routines.none { it.routineId == "r1" } ||
                model.uiState.value.memoryItems.none { it.id == "p1" }
            ) delay(20)
        }
        model.refreshDashboard()
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("r1", model.uiState.value.routines.single().routineId)
        assertEquals("Morning plan", model.uiState.value.routines.single().name)
        assertEquals("p1", model.uiState.value.memoryItems.single().id)
        assertEquals("tone", model.uiState.value.memoryItems.single().title)
        assertTrue(routineReads > 1)
        assertTrue(memoryReads > 1)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun failedAuditAndSecurityReadsKeepThePreviouslyShownState() = runBlocking {
        var auditReads = 0
        var securityReads = 0
        val audit =
            """[{"entry_id":"a1","timestamp":"now","device":"android","action_type":"open","summary":"Opened Notepad.","verdict":"allow","risk_level":"low","outcome":"completed","reason":"ok"}]"""
        val security =
            """{"sandbox_active":true,"memory_encrypted_at_rest":true,"hard_blocks_enforced":["bank"],"blocked_attempts_logged":2}"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path.startsWith("/audit") -> {
                        auditReads += 1
                        if (auditReads == 1) MockResponse().setBody(audit)
                        else MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
                    path == "/security/status" -> {
                        securityReads += 1
                        if (securityReads == 1) MockResponse().setBody(security)
                        else MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.auditEntries.none { it.entryId == "a1" } ||
                !model.uiState.value.securityStatus.sandboxActive
            ) delay(20)
        }
        model.refreshDashboard()
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("a1", model.uiState.value.auditEntries.single().entryId)
        assertEquals("Opened Notepad.", model.uiState.value.auditEntries.single().summary)
        assertTrue(model.uiState.value.securityStatus.sandboxActive)
        assertTrue(model.uiState.value.securityStatus.memoryEncrypted)
        assertEquals(1, model.uiState.value.securityStatus.hardBlocksActive)
        assertEquals(2, model.uiState.value.securityStatus.blockedAttemptsLogged)
        assertTrue(auditReads > 1)
        assertTrue(securityReads > 1)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun successfulEmptyAuditReadMayClearThePreviouslyShownEntries() = runBlocking {
        var auditReads = 0
        val audit =
            """[{"entry_id":"a1","timestamp":"now","device":"android","action_type":"open","summary":"Opened Notepad.","verdict":"allow","risk_level":"low","outcome":"completed","reason":"ok"}]"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path.startsWith("/audit") -> {
                        auditReads += 1
                        if (auditReads == 1) MockResponse().setBody(audit)
                        else MockResponse().setBody("[]")
                    }
                    path == "/security/status" -> MockResponse().setBody(
                        """{"sandbox_active":true,"memory_encrypted_at_rest":true,"hard_blocks_enforced":[],"blocked_attempts_logged":0}"""
                    )
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.auditEntries.none { it.entryId == "a1" }) delay(20)
        }
        model.refreshDashboard()
        withTimeout(10_000) { while (model.uiState.value.auditEntries.isNotEmpty()) delay(20) }
        assertTrue(model.uiState.value.paired)
        assertTrue(model.uiState.value.auditEntries.isEmpty())
        assertTrue(auditReads > 1)
    }

    @Test
    fun revokedSessionDuringSafetyToggleSignsOutWithoutInventingCompletion() = runBlocking {
        val micGranted =
            """[{"permission_id":"voice.microphone","title":"Microphone","description":"Dictate","scope":"device","granted":true}]"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/permissions" -> MockResponse().setBody(micGranted)
                    path.startsWith("/permissions/") -> MockResponse().setResponseCode(401)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.permissions.none { it.permissionId == "voice.microphone" && it.granted }) delay(20)
        }
        model.togglePermission("voice.microphone", false)
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertEquals("Session expired. Pair again.", model.uiState.value.statusBanner)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
        assertFalse(model.uiState.value.paired)
    }

    @Test
    fun revokedSessionDuringTaskCheckSignsOutWithoutInventingCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"uncertain","summary":"Check activity.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/verify" -> MockResponse().setResponseCode(401)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.UNCERTAIN) delay(20)
        }
        model.checkTask("t1")
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertEquals("Session expired. Pair again.", model.uiState.value.statusBanner)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
        assertFalse(model.uiState.value.paired)
    }

    private fun assertSignedOutWithoutCompletion(model: CommandViewModel) {
        assertEquals("Session expired. Pair again.", model.uiState.value.statusBanner)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
        assertFalse(model.uiState.value.paired)
    }

    @Test
    fun revokedSessionDuringConfirmationSignsOutWithoutInventingCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"awaiting_confirmation","summary":"Open Notepad?","normalized_input":"open notepad","confirmation_prompt":"Open Notepad?"}"""
                    )
                    path == "/tasks/t1/confirm" -> MockResponse().setResponseCode(401)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.AWAITING_CONFIRMATION) delay(20)
        }
        model.resolveConfirmation("t1", true)
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertSignedOutWithoutCompletion(model)
    }

    @Test
    fun revokedSessionDuringUndoSignsOutWithoutInventingCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"completed","summary":"Opened Notepad.","normalized_input":"open notepad","undoable":true}"""
                    )
                    path == "/tasks/t1/undo" -> MockResponse().setResponseCode(401)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.COMPLETED) delay(20)
        }
        model.undoTask("t1")
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertEquals("Session expired. Pair again.", model.uiState.value.statusBanner)
        assertFalse(model.uiState.value.paired)
    }

    @Test
    fun revokedSessionDuringWindowChoiceSignsOutWithoutInventingCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"awaiting_confirmation","summary":"Choose a window.","normalized_input":"open notepad","layout":{"targets":[{"choices":[{"window":"w1","label":"Notes"},{"window":"w2","label":"Other"}]}]}}"""
                    )
                    path == "/tasks/t1/plan" -> MockResponse().setResponseCode(401)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.choices.isNullOrEmpty()) delay(20)
        }
        model.chooseWindow("t1", "w2")
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertSignedOutWithoutCompletion(model)
    }

    @Test
    fun revokedSessionDuringCancelSignsOutWithoutInventingCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/cancel" -> MockResponse().setResponseCode(401)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.EXECUTING) delay(20)
        }
        model.cancelTask("t1")
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertSignedOutWithoutCompletion(model)
    }

    @Test
    fun revokedSessionDuringPlanExecuteSignsOutWithoutInventingCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"planned","summary":"Plan ready.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/execute" -> MockResponse().setResponseCode(401)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.PLANNED) delay(20)
        }
        model.executePlan("t1")
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertSignedOutWithoutCompletion(model)
    }

    @Test
    fun revokedSessionAfterRestoreSignsOutOnTheNextTaskAction() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/tasks" -> MockResponse().setBody(
                        """[{"task_id":"t1","status":"awaiting_confirmation","summary":"Open Notepad?","normalized_input":"open notepad","confirmation_prompt":"Open Notepad?"}]"""
                    )
                    path == "/tasks/t1/confirm" -> MockResponse().setResponseCode(401)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(
            repository = VayuRepository().apply { use(endpoint()) },
            savedSessionToken = "live-token",
            savedSessionId = "reconnectsession"
        )
        assertTrue(model.uiState.value.paired)
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.none { it.taskId == "t1" }) delay(20)
        }
        model.resolveConfirmation("t1", true)
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertSignedOutWithoutCompletion(model)
    }

    @Test
    fun failedAuditReadAfterRestoreKeepsThePreviouslyShownEntries() = runBlocking {
        var auditReads = 0
        val audit =
            """[{"entry_id":"a1","timestamp":"now","device":"android","action_type":"open","summary":"Opened Notepad.","verdict":"allow","risk_level":"low","outcome":"completed","reason":"ok"}]"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path.startsWith("/audit") -> {
                        auditReads += 1
                        if (auditReads == 1) MockResponse().setBody(audit)
                        else MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
                    path == "/security/status" -> MockResponse().setBody(
                        """{"sandbox_active":true,"memory_encrypted_at_rest":true,"hard_blocks_enforced":[],"blocked_attempts_logged":0}"""
                    )
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(
            repository = VayuRepository().apply { use(endpoint()) },
            savedSessionToken = "live-token",
            savedSessionId = "reconnectsession"
        )
        withTimeout(10_000) {
            while (model.uiState.value.auditEntries.none { it.entryId == "a1" }) delay(20)
        }
        model.refreshDashboard()
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("a1", model.uiState.value.auditEntries.single().entryId)
        assertEquals("Opened Notepad.", model.uiState.value.auditEntries.single().summary)
        assertTrue(auditReads > 1)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun failedConfirmationKeepsThePreviouslyShownAwaitingTask() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"awaiting_confirmation","summary":"Open Notepad?","normalized_input":"open notepad","confirmation_prompt":"Open Notepad?"}"""
                    )
                    path == "/tasks/t1/confirm" -> MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.AWAITING_CONFIRMATION) delay(20)
        }
        model.resolveConfirmation("t1", true)
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals(
            com.vayu.agent.domain.model.TaskStage.UNCERTAIN,
            model.uiState.value.recentTasks.single().status
        )
        assertEquals("Open Notepad?", model.uiState.value.recentTasks.single().summary)
        assertEquals("open notepad", model.uiState.value.recentTasks.single().userInput)
        assertEquals("Open Notepad?", model.uiState.value.recentTasks.single().confirmationPrompt)
        assertEquals("Confirmation unverified. Check activity.", model.uiState.value.statusBanner)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun failedPlanExecuteKeepsThePreviouslyShownPlan() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"planned","summary":"Plan ready.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/execute" -> MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.PLANNED) delay(20)
        }
        model.executePlan("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals(
            com.vayu.agent.domain.model.TaskStage.UNCERTAIN,
            model.uiState.value.recentTasks.single().status
        )
        assertEquals("Plan ready.", model.uiState.value.recentTasks.single().summary)
        assertEquals("open notepad", model.uiState.value.recentTasks.single().userInput)
        assertEquals("Plan execution unverified. Check activity.", model.uiState.value.statusBanner)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun unreadableConfirmationKeepsThePreviouslyShownAwaitingTask() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"awaiting_confirmation","summary":"Open Notepad?","normalized_input":"open notepad","confirmation_prompt":"Open Notepad?"}"""
                    )
                    path == "/tasks/t1/confirm" -> MockResponse().setBody("{}")
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.AWAITING_CONFIRMATION) delay(20)
        }
        model.resolveConfirmation("t1", true)
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals("Open Notepad?", model.uiState.value.recentTasks.single().summary)
        assertEquals("open notepad", model.uiState.value.recentTasks.single().userInput)
        assertEquals("Open Notepad?", model.uiState.value.recentTasks.single().confirmationPrompt)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.FAILED })
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun unreadablePlanExecuteKeepsThePreviouslyShownPlan() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"planned","summary":"Plan ready.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/execute" -> MockResponse().setBody("{}")
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.PLANNED) delay(20)
        }
        model.executePlan("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals("Plan ready.", model.uiState.value.recentTasks.single().summary)
        assertEquals("open notepad", model.uiState.value.recentTasks.single().userInput)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.FAILED })
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun completedConfirmationBodyWithoutTaskIdDoesNotInventCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"awaiting_confirmation","summary":"Open Notepad?","normalized_input":"open notepad","confirmation_prompt":"Open Notepad?"}"""
                    )
                    path == "/tasks/t1/confirm" -> MockResponse().setBody(
                        """{"status":"completed","summary":"Opened Notepad."}"""
                    )
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.AWAITING_CONFIRMATION) delay(20)
        }
        model.resolveConfirmation("t1", true)
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals("Open Notepad?", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun revokedSessionDuringMemoryWipeAndAuditReverseSignsOut() = runBlocking {
        val memory = """{"preferences":[{"pref_id":"p1","key":"tone","value":"calm"}]}"""
        val audit =
            """[{"entry_id":"a1","timestamp":"now","device":"android","action_type":"open","summary":"Opened Notepad.","verdict":"allow","risk_level":"low","outcome":"completed","reason":"ok"}]"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/memory" && request.method == "DELETE" -> MockResponse().setResponseCode(401)
                    path == "/memory" -> MockResponse().setBody(memory)
                    path.startsWith("/audit/") -> MockResponse().setResponseCode(401)
                    path.startsWith("/audit") -> MockResponse().setBody(audit)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.memoryItems.none { it.id == "p1" } ||
                model.uiState.value.auditEntries.none { it.entryId == "a1" }
            ) delay(20)
        }
        model.wipeAllMemory()
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertEquals("Session expired. Pair again.", model.uiState.value.statusBanner)
        assertFalse(model.uiState.value.paired)
    }

    @Test
    fun unreadableMemoryBodyKeepsThePreviouslyShownMemory() = runBlocking {
        var memoryReads = 0
        val memory = """{"preferences":[{"pref_id":"p1","key":"tone","value":"calm"}]}"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/memory" -> {
                        memoryReads += 1
                        if (memoryReads == 1) MockResponse().setBody(memory)
                        else MockResponse().setBody("{}")
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.memoryItems.none { it.id == "p1" }) delay(20)
        }
        model.refreshDashboard()
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("p1", model.uiState.value.memoryItems.single().id)
        assertEquals("tone", model.uiState.value.memoryItems.single().title)
        assertEquals("calm", model.uiState.value.memoryItems.single().detail)
        assertTrue(memoryReads > 1)
    }

    @Test
    fun successfulEmptyMemoryArraysMayClearThePreviouslyShownMemory() = runBlocking {
        var memoryReads = 0
        val memory = """{"preferences":[{"pref_id":"p1","key":"tone","value":"calm"}]}"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/memory" -> {
                        memoryReads += 1
                        if (memoryReads == 1) MockResponse().setBody(memory)
                        else MockResponse().setBody("""{"preferences":[],"contacts":[],"projects":[]}""")
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.memoryItems.none { it.id == "p1" }) delay(20)
        }
        model.refreshDashboard()
        withTimeout(10_000) {
            while (model.uiState.value.memoryItems.isNotEmpty() || memoryReads < 2) delay(20)
        }
        assertTrue(model.uiState.value.paired)
        assertTrue(model.uiState.value.memoryItems.isEmpty())
        assertTrue(memoryReads > 1)
    }

    @Test
    fun unreadableSecurityStatusKeepsThePreviouslyShownDashboard() = runBlocking {
        var securityReads = 0
        val security =
            """{"sandbox_active":true,"memory_encrypted_at_rest":true,"hard_blocks_enforced":["bank"],"blocked_attempts_logged":2}"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/security/status" -> {
                        securityReads += 1
                        if (securityReads == 1) MockResponse().setBody(security)
                        else MockResponse().setBody("{}")
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (!model.uiState.value.securityStatus.sandboxActive) delay(20)
        }
        model.refreshDashboard()
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertTrue(model.uiState.value.securityStatus.sandboxActive)
        assertTrue(model.uiState.value.securityStatus.memoryEncrypted)
        assertEquals(1, model.uiState.value.securityStatus.hardBlocksActive)
        assertEquals(2, model.uiState.value.securityStatus.blockedAttemptsLogged)
        assertTrue(securityReads > 1)
    }

    @Test
    fun unauthorizedMemoryAndSecurityReadsStillSignOut() = runBlocking {
        var memoryReads = 0
        val memory = """{"preferences":[{"pref_id":"p1","key":"tone","value":"calm"}]}"""
        val security =
            """{"sandbox_active":true,"memory_encrypted_at_rest":true,"hard_blocks_enforced":["bank"],"blocked_attempts_logged":2}"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/memory" -> {
                        memoryReads += 1
                        if (memoryReads == 1) MockResponse().setBody(memory)
                        else MockResponse().setResponseCode(401).setBody("{}")
                    }
                    path == "/security/status" -> MockResponse().setBody(security)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.memoryItems.none { it.id == "p1" }) delay(20)
        }
        model.refreshDashboard()
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertEquals("Session expired. Pair again.", model.uiState.value.statusBanner)
        assertFalse(model.uiState.value.paired)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun failedCancelKeepsThePreviouslyShownExecutingCard() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/cancel" -> MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.EXECUTING) delay(20)
        }
        model.cancelTask("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(com.vayu.agent.domain.model.TaskStage.EXECUTING, model.uiState.value.recentTasks.single().status)
        assertEquals("Sent to your PC.", model.uiState.value.recentTasks.single().summary)
        assertEquals("open notepad", model.uiState.value.recentTasks.single().userInput)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun unreadableCancelReplyDoesNotWipeTheShownExecutingCard() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/cancel" -> MockResponse().setBody("{}")
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.EXECUTING) delay(20)
        }
        model.cancelTask("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(com.vayu.agent.domain.model.TaskStage.EXECUTING, model.uiState.value.recentTasks.single().status)
        assertEquals("Sent to your PC.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun failedUndoKeepsThePreviouslyShownCompletedCard() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"completed","summary":"Opened Notepad.","normalized_input":"open notepad","undoable":true}"""
                    )
                    path == "/tasks/t1/undo" -> MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.COMPLETED) delay(20)
        }
        model.undoTask("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(com.vayu.agent.domain.model.TaskStage.COMPLETED, model.uiState.value.recentTasks.single().status)
        assertEquals("Opened Notepad.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.single().undoable)
    }

    @Test
    fun unreadableUndoReplyDoesNotInventOrWipeShownWork() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"completed","summary":"Opened Notepad.","normalized_input":"open notepad","undoable":true}"""
                    )
                    path == "/tasks/t1/undo" -> MockResponse().setBody("{}")
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.COMPLETED) delay(20)
        }
        model.undoTask("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals(1, model.uiState.value.recentTasks.size)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals("Opened Notepad.", model.uiState.value.recentTasks.single().summary)
        assertEquals(com.vayu.agent.domain.model.TaskStage.COMPLETED, model.uiState.value.recentTasks.single().status)
    }

    @Test
    fun failedWindowChoiceKeepsThePreviouslyShownChoices() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"awaiting_confirmation","summary":"Choose a window.","normalized_input":"open notepad","layout":{"targets":[{"choices":[{"window":"w1","label":"Notes"},{"window":"w2","label":"Other"}]}]}}"""
                    )
                    path == "/tasks/t1/plan" -> MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.choices.isNullOrEmpty()) delay(20)
        }
        model.chooseWindow("t1", "w2")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(2, model.uiState.value.recentTasks.single().choices.size)
        assertEquals("Choose a window.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun unreadableWindowChoiceDoesNotInventOrWipeShownWork() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"awaiting_confirmation","summary":"Choose a window.","normalized_input":"open notepad","layout":{"targets":[{"choices":[{"window":"w1","label":"Notes"},{"window":"w2","label":"Other"}]}]}}"""
                    )
                    path == "/tasks/t1/plan" -> MockResponse().setBody("{}")
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.choices.isNullOrEmpty()) delay(20)
        }
        model.chooseWindow("t1", "w2")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals(1, model.uiState.value.recentTasks.size)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(2, model.uiState.value.recentTasks.single().choices.size)
        assertEquals("Choose a window.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun completedVerifyBodyWithoutTaskIdDoesNotInventCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"uncertain","summary":"Check activity.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/verify" -> MockResponse().setBody("""{"status":"completed","summary":"Opened Notepad."}""")
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.UNCERTAIN) delay(20)
        }
        model.checkTask("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals(1, model.uiState.value.recentTasks.size)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(com.vayu.agent.domain.model.TaskStage.UNCERTAIN, model.uiState.value.recentTasks.single().status)
        assertEquals("Check activity.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun failedTaskCheckKeepsThePreviouslyShownUncertainCard() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"uncertain","summary":"Check activity.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/verify" -> MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.UNCERTAIN) delay(20)
        }
        model.checkTask("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(com.vayu.agent.domain.model.TaskStage.UNCERTAIN, model.uiState.value.recentTasks.single().status)
        assertEquals("Check activity.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun unreadableVerifyReplyDoesNotInventCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"uncertain","summary":"Check activity.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/verify" -> MockResponse().setBody("{}")
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.UNCERTAIN) delay(20)
        }
        model.checkTask("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals(1, model.uiState.value.recentTasks.size)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals("Check activity.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun failedAuditReverseKeepsThePreviouslyShownEntries() = runBlocking {
        val audit =
            """[{"entry_id":"a1","timestamp":"now","device":"android","action_type":"open","summary":"Opened Notepad.","verdict":"allow","risk_level":"low","outcome":"completed","reason":"ok","reversible":true}]"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path.startsWith("/audit/") -> MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    path.startsWith("/audit") -> MockResponse().setBody(audit)
                    path == "/security/status" -> MockResponse().setBody(
                        """{"sandbox_active":true,"memory_encrypted_at_rest":true,"hard_blocks_enforced":[],"blocked_attempts_logged":0}"""
                    )
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.auditEntries.none { it.entryId == "a1" }) delay(20)
        }
        model.reverseAuditAction("a1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("a1", model.uiState.value.auditEntries.single().entryId)
        assertEquals("Opened Notepad.", model.uiState.value.auditEntries.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun errorCancelBodyDoesNotReplaceTheShownExecutingCard() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/cancel" -> MockResponse().setResponseCode(500).setBody(
                        """{"task_id":"t1","status":"failed","summary":"Engine error.","normalized_input":"open notepad"}"""
                    )
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.EXECUTING) delay(20)
        }
        model.cancelTask("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(com.vayu.agent.domain.model.TaskStage.EXECUTING, model.uiState.value.recentTasks.single().status)
        assertEquals("Sent to your PC.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.FAILED })
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun errorVerifyBodyDoesNotInventCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"uncertain","summary":"Check activity.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/verify" -> MockResponse().setResponseCode(500).setBody(
                        """{"task_id":"t1","status":"completed","summary":"Opened Notepad.","normalized_input":"open notepad"}"""
                    )
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.UNCERTAIN) delay(20)
        }
        model.checkTask("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(com.vayu.agent.domain.model.TaskStage.UNCERTAIN, model.uiState.value.recentTasks.single().status)
        assertEquals("Check activity.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun errorUndoBodyDoesNotWipeTheShownCompletedCard() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"completed","summary":"Opened Notepad.","normalized_input":"open notepad","undoable":true}"""
                    )
                    path == "/tasks/t1/undo" -> MockResponse().setResponseCode(500).setBody("{}")
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.COMPLETED) delay(20)
        }
        model.undoTask("t1")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals(1, model.uiState.value.recentTasks.size)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(com.vayu.agent.domain.model.TaskStage.COMPLETED, model.uiState.value.recentTasks.single().status)
        assertEquals("Opened Notepad.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.single().undoable)
    }

    @Test
    fun errorWindowChoiceBodyDoesNotClearTheShownChoices() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"awaiting_confirmation","summary":"Choose a window.","normalized_input":"open notepad","layout":{"targets":[{"choices":[{"window":"w1","label":"Notes"},{"window":"w2","label":"Other"}]}]}}"""
                    )
                    path == "/tasks/t1/plan" -> MockResponse().setResponseCode(500).setBody("{}")
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.choices.isNullOrEmpty()) delay(20)
        }
        model.chooseWindow("t1", "w2")
        delay(400)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(2, model.uiState.value.recentTasks.single().choices.size)
        assertEquals("Choose a window.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.FAILED })
        assertTrue(model.uiState.value.recentTasks.none { it.status == com.vayu.agent.domain.model.TaskStage.COMPLETED })
    }

    @Test
    fun unauthorizedCancelBodyStillSignsOutWithoutInventingCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC.","normalized_input":"open notepad"}"""
                    )
                    path == "/tasks/t1/cancel" -> MockResponse().setResponseCode(401).setBody(
                        """{"task_id":"t1","status":"cancelled","summary":"Stopped.","normalized_input":"open notepad"}"""
                    )
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.EXECUTING) delay(20)
        }
        model.cancelTask("t1")
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertSignedOutWithoutCompletion(model)
    }

    @Test
    fun failedSecurityStatusFetchDoesNotInventAnEmptyDashboard() = runBlocking {
        var securityReads = 0
        val security =
            """{"sandbox_active":true,"memory_encrypted_at_rest":true,"hard_blocks_enforced":["bank"],"blocked_attempts_logged":2}"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/security/status" -> {
                        securityReads += 1
                        if (securityReads == 1) MockResponse().setBody(security)
                        else MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val repository = VayuRepository().apply { use(endpoint()) }
        assertEquals(com.vayu.agent.data.VayuRepository.PairResult.PAIRED, repository.pair("code", "owner"))
        val shown = repository.fetchSecurityStatus()
        assertTrue(shown?.sandboxActive == true)
        assertEquals(1, shown?.hardBlocksActive)
        assertEquals(2, shown?.blockedAttemptsLogged)
        assertNull(repository.fetchSecurityStatus())
        assertTrue(securityReads > 1)
    }

    @Test
    fun failedMemoryWipeKeepsStoredMemoryAndSaysItDidNotFinish() = runBlocking {
        val memory = """{"preferences":[{"pref_id":"p1","key":"tone","value":"calm"}]}"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/memory" && request.method == "DELETE" -> MockResponse().setResponseCode(500)
                    path == "/memory" -> MockResponse().setBody(memory)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.memoryItems.none { it.id == "p1" }) delay(20)
        }
        model.wipeAllMemory()
        withTimeout(10_000) {
            while (model.uiState.value.statusBanner != "Memory wipe did not finish. Stored memory is unchanged.") delay(20)
        }
        assertTrue(model.uiState.value.paired)
        assertEquals("p1", model.uiState.value.memoryItems.single().id)
    }

    @Test
    fun failedPermissionToggleKeepsThePreviousGrant() = runBlocking {
        val micGranted =
            """[{"permission_id":"voice.microphone","title":"Microphone","description":"Dictate","scope":"device","granted":true}]"""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/permissions" -> MockResponse().setBody(micGranted)
                    path.startsWith("/permissions/") -> MockResponse().setResponseCode(500)
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) {
            while (model.uiState.value.permissions.none { it.permissionId == "voice.microphone" && it.granted }) delay(20)
        }
        model.togglePermission("voice.microphone", false)
        withTimeout(10_000) {
            while (model.uiState.value.statusBanner != "The permission change did not finish. Check Safety.") delay(20)
        }
        assertTrue(model.uiState.value.paired)
        assertTrue(model.uiState.value.permissions.single { it.permissionId == "voice.microphone" }.granted)
    }

    @Test
    fun confirmationStepsKeepTargetPayloadAndConsequenceWithoutSecrets() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"awaiting_confirmation","summary":"Send the note","normalized_input":"send the note","steps":[{"step_id":"s1","status":"pending","proposal":{"action_type":"send_message","summary":"Send the note","target_app":"Mail","recipient":"Sam","parameters":{"body":"Meet at 3","api_key":"hidden-secret"}},"decision":{"verdict":"require_confirmation","risk_level":"high","reason":"This leaves the device."}}]}"""
                    )
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("send the note")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.steps.isNullOrEmpty()) delay(20)
        }
        val step = model.uiState.value.recentTasks.single().steps.single()
        assertEquals("Mail", step.targetApp)
        assertEquals("Sam", step.recipient)
        assertEquals("body=Meet at 3", step.payload)
        assertEquals("This leaves the device.", step.reason)
        assertFalse(step.payload.contains("hidden-secret"))
    }

    @Test
    fun failedAskCanRetryAndFailedAgentCannot() = runBlocking {
        var commands = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> {
                        commands += 1
                        val mode = if (commands == 1) "ask" else "ask"
                        MockResponse().setBody(
                            """{"task_id":"t$commands","status":"failed","summary":"Ask failed.","normalized_input":"what time is it","mode":"$mode"}"""
                        )
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.setMode(com.vayu.agent.domain.model.AgentMode.ASK)
        model.dispatchCommand("what time is it")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != com.vayu.agent.domain.model.TaskStage.FAILED) delay(20)
        }
        model.editTaskDraft("what time is it")
        assertEquals("what time is it", model.uiState.value.commandInput)
        model.retryReadOnlyTask("t1")
        withTimeout(10_000) { while (commands < 2) delay(20) }
        assertEquals(2, commands)

        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/commands" -> {
                        commands += 1
                        MockResponse().setBody(
                            """{"task_id":"agent-1","status":"failed","summary":"Action failed.","normalized_input":"open notes","mode":"agent"}"""
                        )
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        model.setMode(com.vayu.agent.domain.model.AgentMode.AGENT)
        model.dispatchCommand("open notes")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.taskId != "agent-1") delay(20)
        }
        val before = commands
        model.retryReadOnlyTask("agent-1")
        delay(200)
        assertEquals(before, commands)
        assertEquals("Send again only after you review this action.", model.uiState.value.statusBanner)
    }
}
