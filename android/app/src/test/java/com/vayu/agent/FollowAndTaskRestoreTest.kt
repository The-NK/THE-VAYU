package com.vayu.agent

import com.vayu.agent.data.EngineEndpoint
import com.vayu.agent.data.VayuRepository
import com.vayu.agent.domain.model.TaskStage
import com.vayu.agent.domain.recovery.ClientRecovery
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
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.net.InetAddress
import java.security.MessageDigest

@OptIn(ExperimentalCoroutinesApi::class)
class FollowAndTaskRestoreTest {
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

    private fun taskBody(status: String, summary: String) =
        """{"task_id":"t1","status":"$status","summary":"$summary","normalized_input":"open notepad"}"""

    @Test
    fun prolongedFollowDisconnectIsLabeledAndLaterUsesTheEngineResult() = runBlocking {
        var reads = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(taskBody("executing", "Sent to your PC."))
                    path == "/tasks/t1" -> {
                        reads += 1
                        if (reads <= ClientRecovery.FOLLOW_MISS_LIMIT) {
                            MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                        } else if (reads == ClientRecovery.FOLLOW_MISS_LIMIT + 1) {
                            MockResponse().setBody(taskBody("executing", "Still working."))
                        } else {
                            MockResponse().setBody(taskBody("completed", "Opened Notepad."))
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
        model.dispatchCommand("open notepad")
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.EXECUTING) delay(20)
        }
        withTimeout(15_000) {
            while (!ClientRecovery.isFollowDisconnect(model.uiState.value.statusBanner)) delay(20)
        }
        assertEquals(TaskStage.EXECUTING, model.uiState.value.recentTasks.single().status)
        assertNotEquals(TaskStage.COMPLETED, model.uiState.value.recentTasks.single().status)
        withTimeout(15_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.COMPLETED) delay(20)
        }
        assertEquals("Opened Notepad.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.statusBanner != ClientRecovery.followDisconnectMessage())
    }

    @Test
    fun restoreDoesNotStartASecondFollowForATaskAlreadyBeingFollowed() = runBlocking {
        val commandArrived = java.util.concurrent.CountDownLatch(1)
        var taskReads = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> {
                        commandArrived.countDown()
                        MockResponse().setBody(taskBody("executing", "Sent to your PC."))
                    }
                    path == "/tasks" -> {
                        commandArrived.await(5, java.util.concurrent.TimeUnit.SECONDS)
                        MockResponse().setBody("[]")
                    }
                    path == "/tasks/t1" -> {
                        taskReads += 1
                        MockResponse().setBody(taskBody("executing", "Sent to your PC."))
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
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.EXECUTING) delay(20)
        }
        delay(4_200)
        assertTrue(taskReads in 1..3)
        assertEquals(TaskStage.EXECUTING, model.uiState.value.recentTasks.single().status)
        assertNotEquals(TaskStage.COMPLETED, model.uiState.value.recentTasks.single().status)
    }

    @Test
    fun restoredSessionReloadsInFlightWorkFromTheEngine() = runBlocking {
        var reads = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/tasks" -> MockResponse().setBody("[${taskBody("executing", "Sent to your PC.")}]")
                    path == "/tasks/t1" -> {
                        reads += 1
                        if (reads < 2) MockResponse().setBody(taskBody("executing", "Sent to your PC."))
                        else MockResponse().setBody(taskBody("completed", "Opened Notepad."))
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
        assertTrue(model.uiState.value.paired)
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.none { it.taskId == "t1" }) delay(20)
        }
        assertEquals(TaskStage.EXECUTING, model.uiState.value.recentTasks.single().status)
        assertNotEquals("Opened Notepad.", model.uiState.value.recentTasks.single().summary)
        withTimeout(15_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.COMPLETED) delay(20)
        }
        assertEquals("Opened Notepad.", model.uiState.value.recentTasks.single().summary)
    }

    @Test
    fun unreachableTaskListDoesNotInventRestoredCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return if (path == "/tasks") {
                    MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                } else {
                    MockResponse().setBody("[]")
                }
            }
        }
        serve()
        val model = CommandViewModel(
            repository = VayuRepository().apply { use(endpoint()) },
            savedSessionToken = "live-token",
            savedSessionId = "reconnectsession"
        )
        delay(ClientRecovery.TASK_LIST_RETRY_DELAY_MS * ClientRecovery.TASK_LIST_RETRY_LIMIT + 400)
        assertTrue(model.uiState.value.recentTasks.isEmpty())
        assertTrue(model.uiState.value.recentTasks.none { it.status == TaskStage.COMPLETED })
    }

    @Test
    fun failedTaskListRetryRestoresTheInFlightTaskWithoutInventingCompletion() = runBlocking {
        var listReads = 0
        var taskReads = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/tasks" -> {
                        listReads += 1
                        if (listReads == 1) {
                            MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                        } else {
                            MockResponse().setBody("[${taskBody("executing", "Sent to your PC.")}]")
                        }
                    }
                    path == "/tasks/t1" -> {
                        taskReads += 1
                        if (taskReads < 2) MockResponse().setBody(taskBody("executing", "Sent to your PC."))
                        else MockResponse().setBody(taskBody("completed", "Opened Notepad."))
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
        assertTrue(model.uiState.value.recentTasks.isEmpty())
        assertTrue(model.uiState.value.recentTasks.none { it.status == TaskStage.COMPLETED })
        withTimeout(10_000) {
            while (model.uiState.value.recentTasks.none { it.taskId == "t1" }) delay(20)
        }
        assertEquals(TaskStage.EXECUTING, model.uiState.value.recentTasks.single().status)
        assertNotEquals("Opened Notepad.", model.uiState.value.recentTasks.single().summary)
        withTimeout(15_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.COMPLETED) delay(20)
        }
        assertEquals("Opened Notepad.", model.uiState.value.recentTasks.single().summary)
        assertTrue(listReads >= 2)
    }

    @Test
    fun staleTaskListRetryAfterSignOutDoesNotApply() = runBlocking {
        val firstList = java.util.concurrent.CountDownLatch(1)
        var listReads = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/tasks" -> {
                        listReads += 1
                        if (listReads == 1) {
                            firstList.countDown()
                            MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST)
                        } else {
                            MockResponse().setBody("[${taskBody("completed", "Opened Notepad.")}]")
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
        assertTrue(firstList.await(5, java.util.concurrent.TimeUnit.SECONDS))
        model.forgetEngine()
        delay(ClientRecovery.TASK_LIST_RETRY_DELAY_MS * ClientRecovery.TASK_LIST_RETRY_LIMIT + 400)
        assertTrue(model.uiState.value.recentTasks.none { it.taskId == "t1" })
        assertTrue(model.uiState.value.recentTasks.none { it.status == TaskStage.COMPLETED })
        assertTrue(!model.uiState.value.paired)
    }

    @Test
    fun unreadableFollowReadDoesNotReplaceTheShownExecutingCard() = runBlocking {
        var reads = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(taskBody("executing", "Sent to your PC."))
                    path == "/tasks/t1" -> {
                        reads += 1
                        MockResponse().setBody("{}")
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
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.EXECUTING) delay(20)
        }
        withTimeout(10_000) { while (reads < 1) delay(20) }
        delay(200)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(TaskStage.EXECUTING, model.uiState.value.recentTasks.single().status)
        assertEquals("Sent to your PC.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == TaskStage.FAILED })
        assertTrue(model.uiState.value.recentTasks.none { it.status == TaskStage.COMPLETED })
    }

    @Test
    fun followReadWithoutStatusDoesNotReplaceTheShownExecutingCard() = runBlocking {
        var reads = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    path == "/commands" -> MockResponse().setBody(taskBody("executing", "Sent to your PC."))
                    path == "/tasks/t1" -> {
                        reads += 1
                        MockResponse().setBody("""{"task_id":"t1"}""")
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
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.EXECUTING) delay(20)
        }
        withTimeout(10_000) { while (reads < 1) delay(20) }
        delay(200)
        assertTrue(model.uiState.value.paired)
        assertEquals("t1", model.uiState.value.recentTasks.single().taskId)
        assertEquals(TaskStage.EXECUTING, model.uiState.value.recentTasks.single().status)
        assertEquals("Sent to your PC.", model.uiState.value.recentTasks.single().summary)
        assertTrue(model.uiState.value.recentTasks.none { it.status == TaskStage.FAILED })
        assertTrue(model.uiState.value.recentTasks.none { it.status == TaskStage.COMPLETED })
    }

    @Test
    fun unreadableTaskListDoesNotInventARestoredCard() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/tasks" -> MockResponse().setBody("""[{}]""")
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
        delay(ClientRecovery.TASK_LIST_RETRY_DELAY_MS * ClientRecovery.TASK_LIST_RETRY_LIMIT + 400)
        assertTrue(model.uiState.value.recentTasks.none { it.taskId.isBlank() })
        assertTrue(model.uiState.value.recentTasks.none { it.status == TaskStage.FAILED })
        assertTrue(model.uiState.value.recentTasks.none { it.status == TaskStage.COMPLETED })
        assertTrue(model.uiState.value.recentTasks.isEmpty())
    }

    @Test
    fun completedTaskListItemWithoutIdDoesNotInventRestoredCompletion() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                return when {
                    path == "/tasks" -> MockResponse().setBody(
                        """[{"status":"completed","summary":"Opened Notepad."}]"""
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
        delay(ClientRecovery.TASK_LIST_RETRY_DELAY_MS * ClientRecovery.TASK_LIST_RETRY_LIMIT + 400)
        assertTrue(model.uiState.value.recentTasks.none { it.status == TaskStage.COMPLETED })
        assertTrue(model.uiState.value.recentTasks.none { it.summary == "Opened Notepad." })
        assertTrue(model.uiState.value.recentTasks.isEmpty())
    }
}
