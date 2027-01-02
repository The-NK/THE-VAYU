package com.vayu.agent

import com.vayu.agent.data.EngineEndpoint
import com.vayu.agent.data.VayuRepository
import com.vayu.agent.data.VayuRepository.PairResult
import com.vayu.agent.domain.model.TaskStage
import com.vayu.agent.ui.command.CommandViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.async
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
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import java.net.InetAddress
import java.security.MessageDigest
import java.util.Base64
import java.util.concurrent.CountDownLatch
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

    private fun startTls(target: MockWebServer, address: String = "127.0.0.1") {
        val hostCert = leaf(address = address).build()
        val tls = HandshakeCertificates.Builder().heldCertificate(hostCert, ca.certificate).build()
        target.useHttps(tls.sslSocketFactory(), false)
        target.start(InetAddress.getByName(address), 0)
    }

    private fun lanLink(target: MockWebServer, address: String = "172.30.0.2"): String {
        val pin = Base64.getUrlEncoder().withoutPadding().encodeToString(sha256(ca))
        return "vayu://pair?engine=$address:${target.port}&ca=$pin&account=owner"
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
            "vayu://pair?engine=192.168.1.20:8443&ca=$pin&account=owner&code=one-time-secret",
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
    fun asksForAnUpdateWhenTheEngineRequiresOne() {
        serve(leaf().build())
        server.enqueue(MockResponse().setResponseCode(426))
        assertEquals(PairResult.UPGRADE, pair())
    }

    @Test
    fun pairsAgainAfterThePcWasUnreachable() {
        val first = MockWebServer()
        val second = MockWebServer()
        try {
            startTls(first)
            val gone = EngineEndpoint("127.0.0.1", first.port, "owner", "", sha256(ca))
            first.shutdown()
            val repository = VayuRepository().apply { use(gone) }
            assertEquals(PairResult.UNREACHABLE, runBlocking { repository.pair("code", "owner") })
            startTls(second)
            second.enqueue(MockResponse().setBody("""{"token":"recovered"}"""))
            repository.use(EngineEndpoint("127.0.0.1", second.port, "owner", "", sha256(ca)))
            assertEquals(PairResult.PAIRED, runBlocking { repository.pair("code", "owner") })
            assertTrue(repository.paired())
        } finally {
            first.shutdown()
            second.shutdown()
        }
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
    fun refusesACleartextEngine() {
        val result = runBlocking { VayuRepository("http://10.0.2.2:8420").pair("key") }
        assertEquals(PairResult.UNREACHABLE, result)
    }

    @Test
    fun aLateUnauthorizedReplyDoesNotEndTheNextSession() = runBlocking {
        val first = MockWebServer()
        val second = MockWebServer()
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        try {
            first.dispatcher = object : Dispatcher() {
                override fun dispatch(request: RecordedRequest) = when (request.path) {
                    "/pairing/redeem" -> MockResponse().setBody("""{"token":"old"}""")
                    "/permissions" -> {
                        entered.countDown()
                        release.await(10, TimeUnit.SECONDS)
                        MockResponse().setResponseCode(401)
                    }
                    else -> MockResponse().setBody("[]")
                }
            }
            second.dispatcher = object : Dispatcher() {
                override fun dispatch(request: RecordedRequest) = when (request.path) {
                    "/pairing/redeem" -> MockResponse().setBody("""{"token":"new"}""")
                    "/permissions" -> MockResponse().setBody("[]")
                    else -> MockResponse().setBody("[]")
                }
            }
            startTls(first)
            startTls(second)
            val repository = VayuRepository().apply { use(endpointOn(first)) }
            assertEquals(PairResult.PAIRED, repository.pair("code", "owner"))
            val stale = async(Dispatchers.IO) { repository.fetchPermissions() }
            assertTrue(entered.await(5, TimeUnit.SECONDS))
            repository.use(endpointOn(second))
            assertEquals(PairResult.PAIRED, repository.pair("code", "owner"))
            release.countDown()
            stale.await()
            assertTrue(repository.paired())
            assertEquals(emptyList<Any>(), repository.fetchPermissions())
            val redeem = second.takeRequest()
            assertEquals("/pairing/redeem", redeem.path)
            val authed = second.takeRequest()
            assertEquals("/permissions", authed.path)
            assertEquals("Bearer new", authed.getHeader("Authorization"))
        } finally {
            release.countDown()
            first.shutdown()
            second.shutdown()
        }
    }

    @Test
    fun aLatePairingReplyDoesNotReplaceTheNextSession() = runBlocking {
        val first = MockWebServer()
        val second = MockWebServer()
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        try {
            first.dispatcher = object : Dispatcher() {
                override fun dispatch(request: RecordedRequest): MockResponse {
                    entered.countDown()
                    release.await(10, TimeUnit.SECONDS)
                    return MockResponse().setBody("""{"token":"old"}""")
                }
            }
            second.dispatcher = object : Dispatcher() {
                override fun dispatch(request: RecordedRequest) = when (request.path) {
                    "/pairing/redeem" -> MockResponse().setBody("""{"token":"new"}""")
                    "/permissions" -> MockResponse().setBody("[]")
                    else -> MockResponse().setBody("[]")
                }
            }
            startTls(first)
            startTls(second)
            val repository = VayuRepository().apply { use(endpointOn(first)) }
            val stale = async(Dispatchers.IO) { repository.pair("code", "owner") }
            assertTrue(entered.await(5, TimeUnit.SECONDS))
            repository.use(endpointOn(second))
            assertEquals(PairResult.PAIRED, repository.pair("code", "owner"))
            release.countDown()
            stale.await()
            repository.fetchPermissions()
            val redeem = second.takeRequest()
            assertEquals("/pairing/redeem", redeem.path)
            val authed = second.takeRequest()
            assertEquals("/permissions", authed.path)
            assertEquals("Bearer new", authed.getHeader("Authorization"))
            assertTrue(repository.paired())
        } finally {
            release.countDown()
            first.shutdown()
            second.shutdown()
        }
    }

    @Test
    fun aLateUnauthorizedReplyAfterPairingAgainDoesNotEndTheNewSession() = runBlocking {
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        var tokens = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> MockResponse().setBody("""{"token":"t${++tokens}"}""")
                "/permissions" -> {
                    entered.countDown()
                    release.await(10, TimeUnit.SECONDS)
                    MockResponse().setResponseCode(401)
                }
                else -> MockResponse().setBody("[]")
            }
        }
        serve(leaf().build())
        val repository = VayuRepository().apply { use(endpoint()) }
        assertEquals(PairResult.PAIRED, repository.pair("code", "owner"))
        val stale = async(Dispatchers.IO) { repository.fetchPermissions() }
        assertTrue(entered.await(5, TimeUnit.SECONDS))
        assertEquals(PairResult.PAIRED, repository.pair("code", "owner"))
        release.countDown()
        stale.await()
        assertTrue(repository.paired())
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/permissions" -> MockResponse().setBody("[]")
                else -> MockResponse().setBody("[]")
            }
        }
        assertEquals(emptyList<Any>(), repository.fetchPermissions())
        val first = server.takeRequest()
        assertEquals("/pairing/redeem", first.path)
        val staleCall = server.takeRequest()
        assertEquals("/permissions", staleCall.path)
        val second = server.takeRequest()
        assertEquals("/pairing/redeem", second.path)
        val fresh = server.takeRequest()
        assertEquals("/permissions", fresh.path)
        assertEquals("Bearer t2", fresh.getHeader("Authorization"))
    }

    @Test
    fun aRefusedPairingLeavesThePreviousSession() = runBlocking {
        var accept = true
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> if (accept) MockResponse().setBody("""{"token":"old"}""")
                else MockResponse().setResponseCode(401)
                "/permissions" -> MockResponse().setBody("[]")
                else -> MockResponse().setBody("[]")
            }
        }
        serve(leaf().build())
        val repository = VayuRepository().apply { use(endpoint()) }
        assertEquals(PairResult.PAIRED, repository.pair("code", "owner"))
        accept = false
        assertEquals(PairResult.REJECTED, repository.pair("wrong", "owner"))
        assertTrue(repository.paired())
        assertEquals("old", repository.sessionForStore())
        assertEquals(emptyList<Any>(), repository.fetchPermissions())
        server.takeRequest()
        server.takeRequest()
        val authed = server.takeRequest()
        assertEquals("/permissions", authed.path)
        assertEquals("Bearer old", authed.getHeader("Authorization"))
    }

    @Test
    fun sendsNothingWhenTheCertificateIsNotYetValid() {
        val now = System.currentTimeMillis()
        serve(leaf().validityInterval(now + TimeUnit.DAYS.toMillis(1), now + TimeUnit.DAYS.toMillis(9)).build())
        assertEquals(PairResult.UNTRUSTED, pair())
        assertEquals(0, server.requestCount)
    }

    @Test
    fun doesNotFollowARedirectToAnotherEngine() {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) =
                MockResponse().setResponseCode(302).setHeader("Location", "https://192.168.1.99:8443/pairing/redeem")
        }
        serve(leaf().build())
        assertEquals(PairResult.REJECTED, pair())
        assertEquals(1, server.requestCount)
        assertEquals("/pairing/redeem", server.takeRequest().path)
    }

    @Test
    fun aNewPairingStartsANewConversation() = runBlocking {
        val sessions = mutableListOf<String>()
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse {
                val path = request.path.orEmpty()
                if (path == "/commands") {
                    val body = request.body.readUtf8()
                    sessions += Regex(""""session_id"\s*:\s*"([^"]+)"""").find(body)!!.groupValues[1]
                    return MockResponse().setBody("""{"task_id":"t${sessions.size}","status":"completed","summary":"ok"}""")
                }
                if (path == "/pairing/redeem") return MockResponse().setBody("""{"token":"t${sessions.size}"}""")
                return MockResponse().setBody("[]")
            }
        }
        serve(leaf().build())
        val repository = VayuRepository().apply { use(endpoint()) }
        val model = CommandViewModel(repository)
        model.pair("code", "owner")
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("list events")
        withTimeout(10_000) { while (sessions.size < 1 || model.uiState.value.isThinking) delay(20) }
        model.pair("code", "owner")
        withTimeout(10_000) { while (model.uiState.value.isThinking) delay(20) }
        withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
        model.dispatchCommand("list events")
        withTimeout(10_000) { while (sessions.size < 2 || model.uiState.value.isThinking) delay(20) }
        assertEquals(2, sessions.size)
        assertNotEquals(sessions[0], sessions[1])
        assertNotEquals("primary_session", sessions[1])
    }

    @Test
    fun aLateCommandFromThePreviousSessionDoesNotAppearAfterPairingAgain() = runBlocking {
        val lan = "172.30.0.2"
        val first = MockWebServer()
        val second = MockWebServer()
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        try {
            first.dispatcher = object : Dispatcher() {
                override fun dispatch(request: RecordedRequest): MockResponse {
                    val path = request.path.orEmpty()
                    if (path == "/pairing/redeem") return MockResponse().setBody("""{"token":"old"}""")
                    if (path == "/commands") {
                        entered.countDown()
                        release.await(10, TimeUnit.SECONDS)
                        return MockResponse().setBody(
                            """{"task_id":"old-task","status":"completed","summary":"alpha-secret"}"""
                        )
                    }
                    return MockResponse().setBody("[]")
                }
            }
            second.dispatcher = object : Dispatcher() {
                override fun dispatch(request: RecordedRequest) = when (request.path) {
                    "/pairing/redeem" -> MockResponse().setBody("""{"token":"new"}""")
                    "/commands" -> MockResponse().setBody(
                        """{"task_id":"new-task","status":"completed","summary":"beta-ok"}"""
                    )
                    else -> MockResponse().setBody("[]")
                }
            }
            startTls(first, lan)
            startTls(second, lan)
            val model = CommandViewModel(VayuRepository())
            model.offerEngine(lanLink(first, lan))
            model.acceptEngine()
            model.pair("code", "owner")
            withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
            model.dispatchCommand("list events")
            assertTrue(entered.await(5, TimeUnit.SECONDS))
            model.forgetEngine()
            model.offerEngine(lanLink(second, lan))
            model.acceptEngine()
            model.pair("code", "owner")
            withTimeout(10_000) { while (!model.uiState.value.paired) delay(20) }
            model.dispatchCommand("open calendar")
            withTimeout(10_000) {
                while (model.uiState.value.recentTasks.none { it.summary == "beta-ok" }) delay(20)
            }
            release.countDown()
            delay(300)
            val text = model.uiState.value.recentTasks.joinToString { it.summary + it.taskId }
            assertFalse(text, text.contains("alpha-secret") || text.contains("old-task"))
            assertTrue(model.uiState.value.paired)
        } finally {
            release.countDown()
            first.shutdown()
            second.shutdown()
        }
    }

    private fun endpointOn(target: MockWebServer) =
        EngineEndpoint("127.0.0.1", target.port, "owner", "", sha256(ca))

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

    @Test
    fun blankPairingTokenDoesNotClaimALiveSession() {
        serve(leaf().build())
        server.enqueue(MockResponse().setBody("""{"token":""}"""))
        val repository = VayuRepository().apply { use(endpoint()) }
        val result = runBlocking { repository.pair("code", "owner") }
        assertNotEquals(PairResult.PAIRED, result)
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun whitespacePairingTokenDoesNotClaimALiveSession() {
        serve(leaf().build())
        server.enqueue(MockResponse().setBody("""{"token":"   "}"""))
        val repository = VayuRepository().apply { use(endpoint()) }
        val result = runBlocking { repository.pair("code", "owner") }
        assertNotEquals(PairResult.PAIRED, result)
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun missingPairingTokenDoesNotClaimALiveSession() {
        serve(leaf().build())
        server.enqueue(MockResponse().setBody("{}"))
        val repository = VayuRepository().apply { use(endpoint()) }
        val result = runBlocking { repository.pair("code", "owner") }
        assertNotEquals(PairResult.PAIRED, result)
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun rejectedPairingStaysUnpaired() {
        serve(leaf().build())
        server.enqueue(MockResponse().setResponseCode(401).setBody("""{"token":"should-not-store"}"""))
        val repository = VayuRepository().apply { use(endpoint()) }
        assertEquals(PairResult.REJECTED, runBlocking { repository.pair("code", "owner") })
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun validNonEmptyTokenStillPairs() {
        serve(leaf().build())
        server.enqueue(MockResponse().setBody("""{"token":"live-token"}"""))
        val repository = VayuRepository().apply { use(endpoint()) }
        assertEquals(PairResult.PAIRED, runBlocking { repository.pair("code", "owner") })
        assertTrue(repository.paired())
        assertEquals("live-token", repository.sessionForStore())
    }

    @Test
    fun blankPairingTokenLeavesTheUiUnpaired() = runBlocking {
        serve(leaf().build())
        server.enqueue(MockResponse().setBody("""{"token":""}"""))
        val model = CommandViewModel(VayuRepository().apply { use(endpoint()) })
        model.pair("code", "owner")
        withTimeout(10_000) { while (model.uiState.value.isThinking) delay(20) }
        assertFalse(model.uiState.value.paired)
        assertTrue(model.uiState.value.recentTasks.none { it.status == TaskStage.COMPLETED })
    }

    @Test
    fun internalSpacePairingTokenDoesNotClaimALiveSession() {
        serve(leaf().build())
        server.enqueue(MockResponse().setBody("""{"token":"live token"}"""))
        val repository = VayuRepository().apply { use(endpoint()) }
        val result = runBlocking { repository.pair("code", "owner") }
        assertNotEquals(PairResult.PAIRED, result)
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun overlongPairingTokenDoesNotClaimALiveSession() {
        serve(leaf().build())
        val token = "a".repeat(257)
        server.enqueue(MockResponse().setBody("""{"token":"$token"}"""))
        val repository = VayuRepository().apply { use(endpoint()) }
        val result = runBlocking { repository.pair("code", "owner") }
        assertNotEquals(PairResult.PAIRED, result)
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun restoredInternalSpaceTokenDoesNotClaimALiveSession() {
        val repository = VayuRepository()
        repository.restoreSession("live token")
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun restoredOverlongTokenDoesNotClaimALiveSession() {
        val repository = VayuRepository()
        repository.restoreSession("a".repeat(257))
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun restoredValidTokenStillClaimsALiveSession() {
        val repository = VayuRepository()
        repository.restoreSession("restored-token")
        assertTrue(repository.paired())
        assertEquals("restored-token", repository.sessionForStore())
    }

    @Test
    fun maxLengthPairingTokenStillPairs() {
        serve(leaf().build())
        val token = "a".repeat(256)
        server.enqueue(MockResponse().setBody("""{"token":"$token"}"""))
        val repository = VayuRepository().apply { use(endpoint()) }
        assertEquals(PairResult.PAIRED, runBlocking { repository.pair("code", "owner") })
        assertTrue(repository.paired())
        assertEquals(token, repository.sessionForStore())
    }

    @Test
    fun leadingSpacePairingTokenDoesNotClaimALiveSession() {
        serve(leaf().build())
        server.enqueue(MockResponse().setBody("""{"token":" live-token"}"""))
        val repository = VayuRepository().apply { use(endpoint()) }
        val result = runBlocking { repository.pair("code", "owner") }
        assertNotEquals(PairResult.PAIRED, result)
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun trailingSpacePairingTokenDoesNotClaimALiveSession() {
        serve(leaf().build())
        server.enqueue(MockResponse().setBody("""{"token":"live-token "}"""))
        val repository = VayuRepository().apply { use(endpoint()) }
        val result = runBlocking { repository.pair("code", "owner") }
        assertNotEquals(PairResult.PAIRED, result)
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun restoredLeadingSpaceTokenDoesNotClaimALiveSession() {
        val repository = VayuRepository()
        repository.restoreSession(" live-token")
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun restoredTrailingSpaceTokenDoesNotClaimALiveSession() {
        val repository = VayuRepository()
        repository.restoreSession("live-token ")
        assertFalse(repository.paired())
        assertNull(repository.sessionForStore())
    }

    @Test
    fun aFailedRePairLeavesThePreviousSessionTokenAndConnection() = runBlocking {
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> if (request.body.readUtf8().contains("wrong")) {
                    MockResponse().setResponseCode(401)
                } else {
                    MockResponse().setBody("""{"token":"old"}""")
                }
                "/permissions" -> MockResponse().setBody("[]")
                else -> MockResponse().setBody("[]")
            }
        }
        serve(leaf().build())
        val repository = VayuRepository().apply { use(endpoint()) }
        assertEquals(PairResult.PAIRED, repository.pair("code", "owner"))
        assertEquals(PairResult.REJECTED, repository.pair("wrong", "owner"))
        assertTrue(repository.paired())
        assertEquals("old", repository.sessionForStore())
        assertEquals(emptyList<Any>(), repository.fetchPermissions())
        val paired = server.takeRequest()
        assertEquals("/pairing/redeem", paired.path)
        val refused = server.takeRequest()
        assertEquals("/pairing/redeem", refused.path)
        val authed = server.takeRequest()
        assertEquals("/permissions", authed.path)
        assertEquals("Bearer old", authed.getHeader("Authorization"))
    }

    @Test
    fun aRejectedReturnedTokenLeavesThePreviousSessionTokenAndConnection() = runBlocking {
        var tokens = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> {
                    tokens += 1
                    if (tokens == 1) MockResponse().setBody("""{"token":"old"}""")
                    else MockResponse().setBody("""{"token":" live-token"}""")
                }
                "/permissions" -> MockResponse().setBody("[]")
                else -> MockResponse().setBody("[]")
            }
        }
        serve(leaf().build())
        val repository = VayuRepository().apply { use(endpoint()) }
        assertEquals(PairResult.PAIRED, repository.pair("code", "owner"))
        assertNotEquals(PairResult.PAIRED, repository.pair("code", "owner"))
        assertTrue(repository.paired())
        assertEquals("old", repository.sessionForStore())
        assertEquals(emptyList<Any>(), repository.fetchPermissions())
        server.takeRequest()
        server.takeRequest()
        val authed = server.takeRequest()
        assertEquals("/permissions", authed.path)
        assertEquals("Bearer old", authed.getHeader("Authorization"))
    }

    @Test
    fun anInFlightLiveRequestSurvivesAFailedRePair() = runBlocking {
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        var pairing = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> {
                    pairing += 1
                    if (pairing == 1) MockResponse().setBody("""{"token":"old"}""")
                    else MockResponse().setResponseCode(401)
                }
                "/permissions" -> {
                    entered.countDown()
                    release.await(10, TimeUnit.SECONDS)
                    MockResponse().setBody("[]")
                }
                else -> MockResponse().setBody("[]")
            }
        }
        serve(leaf().build())
        val repository = VayuRepository().apply { use(endpoint()) }
        assertEquals(PairResult.PAIRED, repository.pair("code", "owner"))
        val live = async(Dispatchers.IO) { repository.readPermissions() }
        assertTrue(entered.await(5, TimeUnit.SECONDS))
        assertEquals(PairResult.REJECTED, repository.pair("wrong", "owner"))
        release.countDown()
        assertEquals(emptyList<Any>(), live.await())
        assertTrue(repository.paired())
        assertEquals("old", repository.sessionForStore())
    }

    @Test
    fun aSuccessfulRePairStillReplacesTheSession() = runBlocking {
        var tokens = 0
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = when (request.path) {
                "/pairing/redeem" -> MockResponse().setBody("""{"token":"t${++tokens}"}""")
                "/permissions" -> MockResponse().setBody("[]")
                else -> MockResponse().setBody("[]")
            }
        }
        serve(leaf().build())
        val repository = VayuRepository().apply { use(endpoint()) }
        assertEquals(PairResult.PAIRED, repository.pair("code", "owner"))
        assertEquals(PairResult.PAIRED, repository.pair("code", "owner"))
        assertTrue(repository.paired())
        assertEquals("t2", repository.sessionForStore())
        assertEquals(emptyList<Any>(), repository.fetchPermissions())
        server.takeRequest()
        server.takeRequest()
        val authed = server.takeRequest()
        assertEquals("Bearer t2", authed.getHeader("Authorization"))
    }
}