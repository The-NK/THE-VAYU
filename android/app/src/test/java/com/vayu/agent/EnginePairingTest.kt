package com.vayu.agent

import com.vayu.agent.data.EngineEndpoint
import com.vayu.agent.data.VayuRepository
import com.vayu.agent.data.VayuRepository.PairResult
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
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import java.net.InetAddress
import java.security.MessageDigest
import java.util.Base64
import java.util.concurrent.TimeUnit

@OptIn(ExperimentalCoroutinesApi::class)
class EnginePairingTest {
    private val ca = HeldCertificate.Builder().commonName("Paired").certificateAuthority(0).build()
    private val server = MockWebServer()
    private val pin = Base64.getUrlEncoder().withoutPadding().encodeToString(ByteArray(32) { 7 })

    @Before
    fun setUp() = Dispatchers.setMain(Dispatchers.Default)

    @After
    fun tearDown() {
        server.shutdown()
        Dispatchers.resetMain()
    }

    private fun sha256(held: HeldCertificate) =
        MessageDigest.getInstance("SHA-256").digest(held.certificate.encoded)

    private fun leaf(signer: HeldCertificate = ca, address: String = "127.0.0.1") =
        HeldCertificate.Builder().signedBy(signer).addSubjectAlternativeName(address)

    private fun serve(leaf: HeldCertificate, signer: HeldCertificate = ca) {
        val tls = HandshakeCertificates.Builder().heldCertificate(leaf, signer.certificate).build()
        server.useHttps(tls.sslSocketFactory(), false)
        server.start(InetAddress.getByName("127.0.0.1"), 0)
    }

    private fun endpoint() = EngineEndpoint("127.0.0.1", server.port, "owner", "", sha256(ca))

    private fun pair() = runBlocking {
        VayuRepository().apply { use(endpoint()) }.pair("code", "owner")
    }

    @Test
    fun readsTheLinkThePcShows() {
        val link = "vayu://pair?engine=192.168.1.20%3A8443&ca=$pin&account=owner"
        val endpoint = EngineEndpoint.parse("  $link\n")
        assertNotNull(endpoint)
        assertEquals("https://192.168.1.20:8443", endpoint!!.url)
        assertEquals("owner", endpoint.accountId)
    }

    @Test
    fun refusesLinksThatAreNotForAPrivateEngine() {
        listOf(
            "vayu://pair?engine=8.8.8.8:8443&ca=$pin&account=owner",
            "vayu://pair?engine=127.0.0.1:8443&ca=$pin&account=owner",
            "vayu://pair?engine=192.168.1.20:0&ca=$pin&account=owner",
            "vayu://pair?engine=192.168.1.20&ca=$pin&account=owner",
            "vayu://pair?engine=evil.example:8443&ca=$pin&account=owner",
            "vayu://pair?engine=192.168.1.020:8443&ca=$pin&account=owner",
            "vayu://pair?engine=192.168.1.20:8443&ca=AAAA&account=owner",
            "vayu://pair?engine=192.168.1.20:8443&account=owner",
            "vayu://pair?engine=192.168.1.20:8443&ca=$pin&account=",
            "vayu://pair?engine=192.168.1.20:8443&engine=10.0.0.1:1&ca=$pin&account=owner",
            "https://pair?engine=192.168.1.20:8443&ca=$pin&account=owner",
            "not a link"
        ).forEach { assertNull(it, EngineEndpoint.parse(it)) }
    }

    @Test
    fun pairsWithTheEngineFromTheLink() {
        serve(leaf().build())
        server.enqueue(MockResponse().setBody("""{"token":"t"}"""))
        assertEquals(PairResult.PAIRED, pair())
        assertEquals("/pairing/redeem", server.takeRequest().path)
    }

    @Test
    fun saysWhenTheCodeIsRefused() {
        serve(leaf().build())
        server.enqueue(MockResponse().setResponseCode(401))
        assertEquals(PairResult.REJECTED, pair())
    }

    @Test
    fun mapsConsumedExpiredAndWrongAccountChallenges() {
        serve(leaf().build())
        server.enqueue(MockResponse().setResponseCode(409))
        assertEquals(PairResult.CONSUMED, pair())
        server.enqueue(MockResponse().setResponseCode(410))
        assertEquals(PairResult.EXPIRED, pair())
        server.enqueue(MockResponse().setResponseCode(403))
        assertEquals(PairResult.WRONG_ACCOUNT, pair())
    }

    @Test
    fun sendsNothingToAnImpostor() {
        val other = HeldCertificate.Builder().certificateAuthority(0).build()
        serve(leaf(other).build(), other)
        assertEquals(PairResult.UNTRUSTED, pair())
        assertEquals(0, server.requestCount)
    }

    @Test
    fun sendsNothingWhenTheCertificateIsForAnotherAddress() {
        serve(leaf(address = "192.168.1.99").build())
        assertEquals(PairResult.UNTRUSTED, pair())
        assertEquals(0, server.requestCount)
    }

    @Test
    fun sendsNothingWhenTheCertificateHasExpired() {
        val now = System.currentTimeMillis()
        serve(leaf().validityInterval(now - TimeUnit.DAYS.toMillis(9), now - TimeUnit.DAYS.toMillis(1)).build())
        assertEquals(PairResult.UNTRUSTED, pair())
        assertEquals(0, server.requestCount)
    }

    @Test
    fun saysWhenThePcIsUnreachable() {
        serve(leaf().build())
        val gone = endpoint()
        server.shutdown()
        val result = runBlocking { VayuRepository().apply { use(gone) }.pair("code", "owner") }
        assertEquals(PairResult.UNREACHABLE, result)
    }

    @Test
    fun aLinkChangesNothingUntilItIsAccepted() {
        var saved: String? = null
        val model = CommandViewModel(VayuRepository(), savedLink = null, saveLink = { saved = it })
        val link = "vayu://pair?engine=10.0.0.5:8443&ca=$pin&account=owner"
        model.offerEngine(link)
        assertNull(model.uiState.value.engine)
        model.declineEngine()
        assertNull(model.uiState.value.offeredEngine)
        assertNull(saved)
        model.offerEngine(link)
        model.acceptEngine()
        assertEquals("10.0.0.5:8443", model.uiState.value.engine?.address)
        assertEquals(link, saved)
    }

    @Test
    fun followsWorkOnThePcUntilItFinishes() = runBlocking {
        var reads = 0
        server.dispatcher = object : Dispatcher() {
            fun task(status: String, summary: String) =
                MockResponse().setBody("""{"task_id":"t1","status":"$status","summary":"$summary"}""")

            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                "/commands" -> task("executing", "Sent to your PC.")
                "/tasks/t1" -> if (++reads < 2) task("executing", "Sent to your PC.") else task("completed", "Opened Notepad.")
                else -> MockResponse().setBody("[]")
            }
        }
        serve(leaf().build())
        val repository = VayuRepository().apply { use(endpoint()) }
        val model = CommandViewModel(repository)
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("open notepad")
        withTimeout(15_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.status != TaskStage.COMPLETED) delay(20)
        }
        assertEquals("Opened Notepad.", model.uiState.value.recentTasks.single().summary)
    }

    @Test
    fun aLayoutIsChosenCorrectedAndUndoneInOneCard() = runBlocking {
        val sent = mutableListOf<String>()
        fun task(id: String, rest: String) = MockResponse().setBody("""{"task_id":"$id",$rest}""")
        fun target(chosen: String) =
            """{"chosen":$chosen,"choices":[{"window":"w1","app":"Notepad","label":"One"},{"window":"w2","app":"Notepad","label":"Two"}]}"""
        val waiting = """"status":"awaiting_confirmation","summary":"Move?""""
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                if (request.method != "GET") sent += "${request.method} $path ${request.body.readUtf8()}"
                return when (path) {
                    "/pairing/redeem" -> MockResponse().setBody("""{"token":"t"}""")
                    "/commands" -> if (sent.count { "/commands" in it } == 1) {
                        task("t1", """$waiting,"approval_id":null,"layout":{"targets":[${target("null")}]}""")
                    } else {
                        task("t1", """$waiting,"approval_id":"a2","plan_version":2,"note":"Only those.","layout":{"targets":[${target("{}")}]}""")
                    }
                    "/tasks/t1/plan" -> task("t1", """$waiting,"approval_id":"a1","layout":{"targets":[${target("{}")}]}""")
                    "/tasks/t1/confirm" -> task("t1", """"status":"completed","summary":"Moved.","undoable":true""")
                    "/tasks/t1/undo" -> task("t2", """"status":"uncertain","summary":"Lost."""")
                    "/tasks/t2/verify" -> task("t2", """"status":"uncertain","checking":true,"summary":"Asking."""")
                    "/tasks/t2" -> task("t2", """"status":"completed","summary":"Back."""")
                    else -> MockResponse().setBody("[]")
                }
            }
        }
        serve(leaf().build())
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        suspend fun until(ready: (com.vayu.agent.domain.model.TaskFeedItem) -> Boolean) = withTimeout(10_000) {
            while (model.uiState.value.recentTasks.firstOrNull()?.let(ready) != true) delay(20)
            model.uiState.value.recentTasks.first()
        }
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("set up my study space")
        val asked = until { it.choices.size == 2 }
        assertNull(asked.approvalId)
        model.chooseWindow("t1", "w2")
        until { it.approvalId == "a1" && it.choices.isEmpty() }
        assertTrue(sent.last(), sent.any { it.startsWith("PATCH /tasks/t1/plan") && """"parameters":{"window":"w2"}""" in it })
        model.dispatchCommand("will my editor stay where it is")
        assertEquals("Only those.", until { it.approvalId == "a2" }.note)
        assertEquals(1, model.uiState.value.recentTasks.size)
        model.resolveConfirmation("t1", true)
        until { it.undoable }
        assertTrue(sent.any { "confirm" in it && """"approval_id":"a2"""" in it && """"plan_version":2""" in it })
        model.undoTask("t1")
        until { it.taskId == "t2" && it.summary == "Lost." }
        // The PC answers later, so the card has to keep reading.
        model.checkTask("t2")
        until { it.taskId == "t2" && it.summary == "Back." }
        assertEquals(2, model.uiState.value.recentTasks.size)
    }

    /**
     * Runs this app's own networking and view model against a real engine:
     * VAYU_LIVE_LINK, VAYU_LIVE_CODE and VAYU_LIVE_COMMANDS (separated by "|"). Every approval is
     * granted, so use it only with a disposable engine. A command ending in "&" is left waiting,
     * so that the next one can correct it. When windows are offered, the first is chosen.
     */
    @Test
    fun liveEngine() = runBlocking {
        val link = System.getenv("VAYU_LIVE_LINK")
        assumeTrue(link != null)
        val model = CommandViewModel(VayuRepository())
        model.offerEngine(link!!)
        model.acceptEngine()
        model.pair(System.getenv("VAYU_LIVE_CODE")!!, model.uiState.value.engine!!.accountId)
        withTimeout(15_000) { while (model.uiState.value.isThinking) delay(20) }
        assertTrue(model.uiState.value.statusBanner.orEmpty(), model.uiState.value.paired)
        println("PAIRED ${model.uiState.value.engine!!.url}")
        for (command in System.getenv("VAYU_LIVE_COMMANDS")!!.split("|")) {
            val before = model.uiState.value.recentTasks.firstOrNull()
            model.dispatchCommand(command.removeSuffix("&"))
            withTimeout(60_000) {
                while (model.uiState.value.recentTasks.firstOrNull() === before) delay(20)
                while (true) {
                    val task = model.uiState.value.recentTasks.first()
                    if (model.uiState.value.isThinking) delay(20)
                    else if (task.choices.isNotEmpty()) {
                        println("OFFERS ${task.choices.map { it.label }}")
                        model.chooseWindow(task.taskId, task.choices.first().window)
                        while (model.uiState.value.recentTasks.first() === task) delay(20)
                    } else if (task.status == TaskStage.AWAITING_CONFIRMATION && command.endsWith("&")) {
                        println("WAITS v${task.planVersion} ${task.confirmationPrompt} ${task.note.orEmpty()}")
                        break
                    } else if (task.status == TaskStage.AWAITING_CONFIRMATION) {
                        println("ASKS $command -> ${task.confirmationPrompt}")
                        model.resolveConfirmation(task.taskId, true)
                        while (model.uiState.value.recentTasks.first().status == TaskStage.AWAITING_CONFIRMATION) delay(20)
                    } else if (task.status in setOf(TaskStage.EXECUTING, TaskStage.AWAITING_CONFIRMATION)) delay(50)
                    else break
                }
            }
            val done = model.uiState.value.recentTasks.first()
            println("${done.status} $command -> ${done.summary}")
        }
    }
}