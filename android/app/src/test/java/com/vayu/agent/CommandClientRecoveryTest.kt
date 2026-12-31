package com.vayu.agent

import com.vayu.agent.data.EngineEndpoint
import com.vayu.agent.data.VayuRepository
import com.vayu.agent.domain.model.TaskStage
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
class CommandClientRecoveryTest {
    private val ca = HeldCertificate.Builder().commonName("Paired").certificateAuthority(0).build()
    private val server = MockWebServer()
    private val pin = java.util.Base64.getUrlEncoder().withoutPadding().encodeToString(ByteArray(32) { 7 })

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
    fun invalidPairingLinkLeavesTheEngineUnchanged() {
        val model = CommandViewModel(VayuRepository())
        model.offerEngine("vayu://pair?engine=8.8.8.8:8443&ca=$pin&account=owner")
        assertNull(model.uiState.value.engine)
        assertNull(model.uiState.value.offeredEngine)
        assertEquals(
            "That isn’t a Vayu pairing link for a private network.",
            model.uiState.value.statusBanner
        )
    }

    @Test
    fun cancelledCaptureCannotFillALaterDraft() {
        val model = CommandViewModel(VayuRepository())
        val first = model.beginVoiceDraft()
        model.stopVoice()
        model.updateCommandInput("typed after stop")
        model.applyRecognizedText(first, "late cancelled speech")
        assertEquals("typed after stop", model.uiState.value.commandInput)
        val second = model.beginVoiceDraft()
        model.applyRecognizedText(first, "old speech")
        assertEquals("typed after stop", model.uiState.value.commandInput)
        model.applyRecognizedText(second, "fresh speech")
        assertEquals("fresh speech", model.uiState.value.commandInput)
    }

    @Test
    fun deniedOsMicrophoneShowsTypingAndDoesNotInventText() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                "/permissions" -> MockResponse().setBody(
                    """[{"permission_id":"voice.microphone","title":"Microphone","description":"Dictate","scope":"device","granted":true}]"""
                )
                else -> MockResponse().setBody("[]")
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (model.uiState.value.permissions.none { it.permissionId == "voice.microphone" && it.granted }) delay(20) }
        model.updateCommandInput("keep typing")
        model.onOsMicrophonePermission(false)
        assertEquals("keep typing", model.uiState.value.commandInput)
        assertEquals(
            "Microphone access was denied. Type your command instead.",
            model.uiState.value.statusBanner
        )
        model.recordOverlayAccess(false)
        assertEquals(false, model.uiState.value.overlayGranted)
        assertTrue(model.uiState.value.statusBanner!!.contains("without overlays"))
    }

    @Test
    fun safetyOffKeepsTypingWhenTheOrbIsPressed() {
        val model = CommandViewModel(VayuRepository())
        model.updateCommandInput("keep typing")
        assertFalse(model.requestVoiceCapture())
        assertEquals("keep typing", model.uiState.value.commandInput)
        assertEquals(
            "Enable microphone access in Safety to dictate. You can still type a command.",
            model.uiState.value.statusBanner
        )
    }

    @Test
    fun consumedExpiredAndWrongAccountCodesStayUnpaired() = runBlocking {
        serve()
        val repository = VayuRepository().apply { use(endpoint()) }
        val model = CommandViewModel(repository)
        suspend fun pairAndWait() {
            model.pair("code", "owner")
            withTimeout(10_000) { while (model.uiState.value.isThinking) delay(20) }
        }
        server.enqueue(MockResponse().setResponseCode(409))
        pairAndWait()
        assertFalse(model.uiState.value.paired)
        assertEquals("That code was already used. Create a new one on your PC.", model.uiState.value.statusBanner)
        server.enqueue(MockResponse().setResponseCode(410))
        pairAndWait()
        assertEquals("That code expired. Create a new one on your PC.", model.uiState.value.statusBanner)
        server.enqueue(MockResponse().setResponseCode(403))
        pairAndWait()
        assertEquals(
            "That code is for a different account. Scan a new QR code on your PC.",
            model.uiState.value.statusBanner
        )
    }

    @Test
    fun lostCommandReplyKeepsTheDraftAndDoesNotResend() = runBlocking {
        var commands = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                return when (request.path) {
                    "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    "/commands" -> {
                        commands += 1
                        MockResponse().setSocketPolicy(okhttp3.mockwebserver.SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.updateCommandInput("open notepad")
        model.submitTextCommand()
        withTimeout(10_000) {
            while (model.uiState.value.isThinking || model.uiState.value.recentTasks.isEmpty()) delay(20)
        }
        assertEquals("open notepad", model.uiState.value.commandInput)
        assertEquals(TaskStage.UNCERTAIN, model.uiState.value.recentTasks.single().status)
        assertTrue(model.uiState.value.statusBanner!!.contains("Check activity before retrying"))
        delay(200)
        assertEquals(1, commands)
    }

    @Test
    fun retryingALostReplyReusesTheSameCommandKey() = runBlocking {
        val keys = mutableListOf<String>()
        var commands = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                return when (request.path) {
                    "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    "/commands" -> {
                        commands += 1
                        keys += request.getHeader("Idempotency-Key").orEmpty()
                        if (commands == 1) {
                            MockResponse().setSocketPolicy(okhttp3.mockwebserver.SocketPolicy.DISCONNECT_AFTER_REQUEST)
                        } else {
                            MockResponse().setBody("""{"task_id":"t1","status":"completed","summary":"Opened Notepad."}""")
                        }
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.updateCommandInput("open notepad")
        model.submitTextCommand()
        withTimeout(10_000) {
            while (model.uiState.value.isThinking || model.uiState.value.recentTasks.isEmpty()) delay(20)
        }
        model.submitTextCommand()
        withTimeout(10_000) {
            while (model.uiState.value.isThinking || commands < 2) delay(20)
        }
        assertEquals(2, commands)
        assertEquals(2, keys.size)
        assertTrue(keys[0].isNotBlank())
        assertEquals(keys[0], keys[1])
    }

    @Test
    fun aDifferentCommandAfterALostReplyUsesANewKey() = runBlocking {
        val keys = mutableListOf<String>()
        var commands = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                return when (request.path) {
                    "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    "/commands" -> {
                        commands += 1
                        keys += request.getHeader("Idempotency-Key").orEmpty()
                        if (commands == 1) {
                            MockResponse().setSocketPolicy(okhttp3.mockwebserver.SocketPolicy.DISCONNECT_AFTER_REQUEST)
                        } else {
                            MockResponse().setBody("""{"task_id":"t2","status":"completed","summary":"Listed events."}""")
                        }
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.updateCommandInput("open notepad")
        model.submitTextCommand()
        withTimeout(10_000) {
            while (model.uiState.value.isThinking || model.uiState.value.recentTasks.isEmpty()) delay(20)
        }
        model.updateCommandInput("list events")
        model.submitTextCommand()
        withTimeout(10_000) {
            while (model.uiState.value.isThinking || commands < 2) delay(20)
        }
        assertEquals(2, keys.size)
        assertTrue(keys[0].isNotBlank())
        assertTrue(keys[0] != keys[1])
    }

    @Test
    fun aLostConfirmationReplyStaysUncertainAndIsNotRetried() = runBlocking {
        var confirms = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"awaiting_confirmation","summary":"Move?","approval_id":"a1","plan_version":1}"""
                    )
                    path == "/tasks/t1/confirm" -> {
                        confirms += 1
                        MockResponse().setSocketPolicy(okhttp3.mockwebserver.SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("set up my study space")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.AWAITING_CONFIRMATION) delay(20)
        }
        model.resolveConfirmation("t1", true)
        withTimeout(10_000) {
            while (model.uiState.value.isThinking ||
                model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.UNCERTAIN
            ) delay(20)
        }
        delay(200)
        assertEquals(1, confirms)
        assertEquals(TaskStage.UNCERTAIN, model.uiState.value.recentTasks.single().status)
        assertTrue(model.uiState.value.recentTasks.single().summary.contains("unverified", ignoreCase = true))
    }

    @Test
    fun aLostCancelReplyDoesNotInventAStop() = runBlocking {
        var cancels = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC."}"""
                    )
                    path == "/tasks/t1/cancel" -> {
                        cancels += 1
                        MockResponse().setSocketPolicy(okhttp3.mockwebserver.SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
                    path == "/tasks/t1" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC."}"""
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
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.EXECUTING) delay(20)
        }
        model.cancelTask("t1")
        withTimeout(10_000) {
            while (model.uiState.value.statusBanner != "Couldn’t confirm the stop. Check your PC.") delay(20)
        }
        delay(200)
        assertEquals(1, cancels)
        assertEquals(TaskStage.EXECUTING, model.uiState.value.recentTasks.single().status)
        assertTrue(model.uiState.value.paired)
    }

    @Test
    fun aRevokedCancelStillBlocksALaterCommand() = runBlocking {
        var commands = 0
        var cancels = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> {
                        commands += 1
                        MockResponse().setBody(
                            """{"task_id":"t1","status":"executing","summary":"Sent to your PC."}"""
                        )
                    }
                    path == "/tasks/t1/cancel" -> {
                        cancels += 1
                        MockResponse().setResponseCode(401)
                    }
                    path == "/tasks/t1" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"executing","summary":"Sent to your PC."}"""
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
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.EXECUTING) delay(20)
        }
        model.cancelTask("t1")
        withTimeout(10_000) {
            while (cancels < 1 || (model.uiState.value.paired && model.uiState.value.statusBanner == null)) delay(20)
        }
        delay(200)
        val pairedAfterRevokedCancel = model.uiState.value.paired
        model.updateCommandInput("list events")
        model.submitTextCommand()
        delay(300)
        assertEquals(1, cancels)
        assertEquals(1, commands)
        assertFalse(pairedAfterRevokedCancel)
        assertFalse(model.uiState.value.paired)
    }

    @Test
    fun aRevokedConfirmationStillBlocksALaterCommand() = runBlocking {
        var commands = 0
        var confirms = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> {
                        commands += 1
                        MockResponse().setBody(
                            """{"task_id":"t1","status":"awaiting_confirmation","summary":"Move?","approval_id":"a1","plan_version":1}"""
                        )
                    }
                    path == "/tasks/t1/confirm" -> {
                        confirms += 1
                        MockResponse().setResponseCode(401)
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("set up my study space")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.AWAITING_CONFIRMATION) delay(20)
        }
        model.resolveConfirmation("t1", true)
        withTimeout(10_000) {
            while (confirms < 1 || model.uiState.value.paired) delay(20)
        }
        delay(200)
        model.updateCommandInput("list events")
        model.submitTextCommand()
        delay(300)
        assertEquals(1, confirms)
        assertEquals(1, commands)
        assertFalse(model.uiState.value.paired)
    }

    @Test
    fun aLostPlanExecuteReplyStaysUnverifiedAndIsNotRetried() = runBlocking {
        var executes = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"planned","summary":"Ready to run."}"""
                    )
                    path == "/tasks/t1/execute" -> {
                        executes += 1
                        MockResponse().setSocketPolicy(okhttp3.mockwebserver.SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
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
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.PLANNED) delay(20)
        }
        model.executePlan("t1")
        withTimeout(10_000) {
            while (model.uiState.value.isThinking ||
                model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.UNCERTAIN
            ) delay(20)
        }
        delay(200)
        assertEquals(1, executes)
        assertEquals(TaskStage.UNCERTAIN, model.uiState.value.recentTasks.single().status)
        assertTrue(model.uiState.value.recentTasks.single().summary.contains("unverified", ignoreCase = true))
    }

    @Test
    fun aLostVerifyReplyDoesNotInventAResult() = runBlocking {
        var verifies = 0
        var commands = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> {
                        commands += 1
                        MockResponse().setBody(
                            """{"task_id":"t1","status":"uncertain","summary":"Lost on the PC."}"""
                        )
                    }
                    path == "/tasks/t1/verify" -> {
                        verifies += 1
                        MockResponse().setSocketPolicy(okhttp3.mockwebserver.SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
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
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.UNCERTAIN) delay(20)
        }
        model.checkTask("t1")
        withTimeout(10_000) {
            while (model.uiState.value.statusBanner != "Couldn’t ask your PC. Try again.") delay(20)
        }
        delay(200)
        assertEquals(1, verifies)
        assertEquals(1, commands)
        assertEquals(TaskStage.UNCERTAIN, model.uiState.value.recentTasks.single().status)
        assertEquals("Lost on the PC.", model.uiState.value.recentTasks.single().summary)
    }

    @Test
    fun aLostUndoReplyDoesNotInventARestore() = runBlocking {
        var undos = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(
                        """{"task_id":"t1","status":"completed","summary":"Moved.","undoable":true}"""
                    )
                    path == "/tasks/t1/undo" -> {
                        undos += 1
                        MockResponse().setSocketPolicy(okhttp3.mockwebserver.SocketPolicy.DISCONNECT_AFTER_REQUEST)
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("set up my study space")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.undoable != true) delay(20)
        }
        model.undoTask("t1")
        withTimeout(10_000) {
            while (model.uiState.value.statusBanner != "Couldn’t put the windows back. Check your PC.") delay(20)
        }
        delay(200)
        assertEquals(1, undos)
        assertEquals(TaskStage.COMPLETED, model.uiState.value.recentTasks.single().status)
        assertEquals("Moved.", model.uiState.value.recentTasks.single().summary)
    }

    @Test
    fun anUnverifiedLocalCardDoesNotAskThePc() = runBlocking {
        var verifies = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setSocketPolicy(
                        okhttp3.mockwebserver.SocketPolicy.DISCONNECT_AFTER_REQUEST
                    )
                    path?.endsWith("/verify") == true -> {
                        verifies += 1
                        MockResponse().setBody("""{"task_id":"t1","status":"completed","summary":"Opened."}""")
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.updateCommandInput("open notepad")
        model.submitTextCommand()
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.taskId?.startsWith("offline_") != true) delay(20)
        }
        val localId = model.uiState.value.recentTasks.single().taskId
        model.checkTask(localId)
        delay(200)
        assertEquals(0, verifies)
        assertEquals(TaskStage.UNCERTAIN, model.uiState.value.recentTasks.single().status)
    }

    @Test
    fun lostMicrophoneAccessKeepsTheDraftAndIgnoresALateTranscript() {
        val model = CommandViewModel(VayuRepository())
        model.updateCommandInput("keep typing")
        val token = model.beginVoiceDraft()
        model.onMicrophoneAccessLost()
        model.applyRecognizedText(token, "late speech")
        assertEquals("keep typing", model.uiState.value.commandInput)
        assertEquals(
            "Microphone capture stopped. Type your command instead.",
            model.uiState.value.statusBanner
        )
    }

    @Test
    fun aLostPairingReplyStaysUnpaired() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> MockResponse().setSocketPolicy(
                    okhttp3.mockwebserver.SocketPolicy.DISCONNECT_AFTER_REQUEST
                )
                else -> MockResponse().setBody("[]")
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (model.uiState.value.isThinking) delay(20) }
        assertFalse(model.uiState.value.paired)
        assertEquals(
            "Can’t reach your PC. Use the same network and check that Vayu is running there.",
            model.uiState.value.statusBanner
        )
    }

    @Test
    fun aRevokedSessionDoesNotSendALaterCommand() = runBlocking {
        var commands = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                "/commands" -> {
                    commands += 1
                    MockResponse().setResponseCode(401)
                }
                else -> MockResponse().setBody("[]")
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.updateCommandInput("open notepad")
        model.submitTextCommand()
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        model.updateCommandInput("list events")
        model.submitTextCommand()
        delay(200)
        assertEquals(1, commands)
        assertFalse(model.uiState.value.paired)
    }

    @Test
    fun revokedSessionRestoresTheDraftAndAsksToPairAgain() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                "/commands" -> MockResponse().setResponseCode(401)
                else -> MockResponse().setBody("[]")
            }
        }
        serve()
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.updateCommandInput("open notepad")
        model.submitTextCommand()
        withTimeout(10_000) { while (model.uiState.value.paired) delay(20) }
        assertEquals("open notepad", model.uiState.value.commandInput)
        assertEquals("Session expired. Pair again.", model.uiState.value.statusBanner)
        assertFalse(model.uiState.value.paired)
    }
}
