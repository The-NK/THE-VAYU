package com.vayu.agent.data

import com.vayu.agent.BuildConfig
import com.vayu.agent.domain.model.AuditRecord
import com.vayu.agent.domain.model.MemoryItemUi
import com.vayu.agent.domain.model.PermissionItemUi
import com.vayu.agent.domain.model.RoutineUi
import com.vayu.agent.domain.model.SecurityDashboardUi
import com.vayu.agent.domain.model.TaskFeedItem
import com.vayu.agent.domain.model.TaskStage
import com.vayu.agent.domain.model.TaskStepUi
import com.vayu.agent.domain.model.WindowChoiceUi
import com.vayu.agent.domain.safety.LocalSafetyGuard
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonObjectBuilder
import kotlinx.serialization.json.booleanOrNull
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonObject
import okhttp3.ConnectionPool
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.UUID
import java.util.concurrent.TimeUnit
import javax.net.ssl.SSLContext
import javax.net.ssl.SSLException

/**
 * Unified repository mediating commands, confirmations, audit logs, memory,
 * routines, and permissions between the Compose UI and the Vayu Agent Engine.
 *
 * Includes graceful offline degradation when the local/remote engine is unreachable,
 * while still enforcing LocalSafetyGuard invariants on-device.
 */
class VayuRepository(private val builtInUrl: String = BuildConfig.VAYU_ENGINE_BASE_URL) {
    enum class PairResult { PAIRED, UPGRADE, REJECTED, CONSUMED, EXPIRED, WRONG_ACCOUNT, UNTRUSTED, UNREACHABLE }

    private class RejectedException(val code: Int) : java.io.IOException("Engine rejected request")

    private class Connection(val epoch: Long, val url: String, val client: OkHttpClient)

    /** True when this build already names an HTTPS engine, so no pairing link is needed. */
    val hasBuiltInEngine = builtInUrl.startsWith("https://")
    @Volatile private var epoch = 0L
    @Volatile private var sessionToken: String? = null
    @Volatile private var endpoint: EngineEndpoint? = null
    @Volatile private var connection = Connection(0L, builtInUrl, clientFor(0L))

    private val json = Json { ignoreUnknownKeys = true }
    private val mediaJson = "application/json; charset=utf-8".toMediaType()

    fun paired() = !sessionToken.isNullOrBlank()

    /** Token kept only for encrypted reconnect storage. Never a pairing code. */
    internal fun sessionForStore(): String? = sessionToken

    /**
     * Restores a previously paired session after process death. The pairing
     * key is not involved. A later 401 still drops the token.
     */
    fun restoreSession(token: String?) {
        sessionToken = usableSessionToken(token)
    }

    /** True when [restoreSession] would keep this token as a live session. */
    fun canRestoreSession(token: String?) = usableSessionToken(token) != null

    /** Desktop rejects empty, overlong, or whitespace-bearing session tokens. */
    private fun usableSessionToken(raw: String?): String? {
        val token = raw ?: return null
        if (token.isEmpty() || token.length > 256 || token.any { it.isWhitespace() }) return null
        return token
    }

    private fun current(started: Long) = started == epoch

    private fun clientFor(
        started: Long,
        customize: (OkHttpClient.Builder) -> OkHttpClient.Builder = { it }
    ): OkHttpClient = customize(
        OkHttpClient.Builder()
            .retryOnConnectionFailure(false)
            .followRedirects(false)
            .addInterceptor { chain ->
                if (!current(started)) throw java.io.IOException("Session changed")
                val request = chain.request().newBuilder()
                    .header("X-Vayu-Client-Version", BuildConfig.VERSION_NAME).build()
                if (!request.url.isHttps) throw java.io.IOException("HTTPS required")
                val pairing = request.url.encodedPath in setOf("/pair", "/pairing/redeem")
                val authorized = if (pairing) request else {
                    val token = sessionToken ?: throw java.io.IOException("Pair first")
                    request.newBuilder().header("Authorization", "Bearer $token").build()
                }
                val response = chain.proceed(authorized)
                if (!response.isSuccessful) {
                    if (!pairing && (response.code == 401 || response.code == 426) && current(started)) {
                        sessionToken = null
                    }
                    response.close()
                    throw RejectedException(response.code)
                }
                response
            }
            .connectTimeout(4, TimeUnit.SECONDS)
            .readTimeout(10, TimeUnit.SECONDS)
    ).build()

    /** Switches engines and drops the old session, which would mean nothing to the new one. */
    fun use(next: EngineEndpoint?) {
        endpoint = next
        restart()
    }

    /** Drops the current token and in-flight replies so a new pairing cannot inherit them. */
    private fun restart() {
        val previous = connection
        epoch += 1
        sessionToken = null
        previous.client.dispatcher.cancelAll()
        previous.client.connectionPool.evictAll()
        val next = endpoint
        connection = if (next == null) {
            Connection(epoch, builtInUrl, clientFor(epoch))
        } else {
            val trust = PairedCaTrustManager(next.caSha256)
            val tls = SSLContext.getInstance("TLS").apply { init(null, arrayOf(trust), null) }
            Connection(
                epoch,
                next.url,
                clientFor(epoch) {
                    it.connectionPool(ConnectionPool()).sslSocketFactory(tls.socketFactory, trust)
                }
            )
        }
    }

    suspend fun pair(secret: String, challengeAccount: String? = null): PairResult = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        try {
            val request = if (challengeAccount != null) {
                val body = buildJsonObject {
                    put("code", secret)
                    put("account_id", challengeAccount)
                    put("platform", "android")
                    put("device_name", "Vayu Android")
                }
                Request.Builder().url("${active.url}/pairing/redeem")
                    .post(body.toString().toRequestBody(mediaJson)).build()
            } else {
                Request.Builder().url("${active.url}/pair")
                    .header("Authorization", "Bearer $secret")
                    .post("".toRequestBody(mediaJson)).build()
            }
            active.client.newCall(request).execute().use { response ->
                val obj = json.parseToJsonElement(response.body?.string().orEmpty()).jsonObject
                if (!current(started)) return@withContext PairResult.UNREACHABLE
                val token = usableSessionToken(obj["token"]?.jsonPrimitive?.content)
                if (token == null) {
                    return@withContext PairResult.REJECTED
                }
                if (!current(started)) return@withContext PairResult.UNREACHABLE
                restart()
                sessionToken = token
                PairResult.PAIRED
            }
        } catch (e: RejectedException) {
            if (!current(started)) PairResult.UNREACHABLE
            else when (e.code) {
                426 -> PairResult.UPGRADE
                409 -> PairResult.CONSUMED
                410 -> PairResult.EXPIRED
                403 -> PairResult.WRONG_ACCOUNT
                else -> PairResult.REJECTED
            }
        } catch (_: SSLException) {
            PairResult.UNTRUSTED
        } catch (_: Exception) {
            PairResult.UNREACHABLE
        }
    }

    private fun live(started: Long, active: Connection) = current(started) && active.epoch == epoch

    /**
     * Account tasks as the engine sees them now, or null when the list can't
     * be read. Null is not an empty task list and must not invent completion.
     */
    suspend fun fetchTasks(): List<TaskFeedItem>? = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        runCatching {
            active.client.newCall(Request.Builder().url("${active.url}/tasks").get().build()).execute().use { resp ->
                if (!resp.isSuccessful) throw RejectedException(resp.code)
                json.parseToJsonElement(resp.body?.string().orEmpty()).jsonArray.map { item ->
                    parseReadableTask(item.jsonObject)
                }
            }
        }.getOrNull()?.takeIf { live(started, active) }
    }

    /** The task as the engine sees it now, or null when that can't be read. */
    suspend fun fetchTask(taskId: String): TaskFeedItem? = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        runCatching {
            active.client.newCall(Request.Builder().url("${active.url}/tasks/$taskId").get().build()).execute().use {
                parseActionTask(it)
            }
        }.getOrNull()?.takeIf { live(started, active) }
    }

    suspend fun submitCommand(
        text: String,
        sessionId: String,
        isVoice: Boolean,
        mode: com.vayu.agent.domain.model.AgentMode = com.vayu.agent.domain.model.AgentMode.AGENT,
        idempotencyKey: String = UUID.randomUUID().toString()
    ): TaskFeedItem = withContext(Dispatchers.IO) {
        // Defense-in-depth: evaluate on-device BEFORE making any network call
        val localVerdict = LocalSafetyGuard.evaluateCommand(text)
        if (localVerdict is LocalSafetyGuard.GuardResult.HardBlocked) {
            return@withContext TaskFeedItem(
                taskId = "local_blk_${UUID.randomUUID().toString().take(8)}",
                userInput = text,
                status = TaskStage.BLOCKED,
                summary = localVerdict.reason,
                mode = mode,
                blockReason = localVerdict.category
            )
        }

        val payload = buildJsonObject {
            if (isVoice) {
                put("voice_transcript_hint", text)
            } else {
                put("text", text)
            }
            put("session_id", sessionId)
            put("device", "android")
            put("mode", mode.wire)
        }

        val started = epoch
        val active = connection
        runCatching {
            val req = Request.Builder()
                .url("${active.url}/commands")
                .header("Idempotency-Key", idempotencyKey)
                .post(payload.toString().toRequestBody(mediaJson))
                .build()
            active.client.newCall(req).execute().use { parseActionTask(it) }
        }.getOrElse {
            TaskFeedItem(
                taskId = "offline_${UUID.randomUUID()}",
                userInput = text,
                status = TaskStage.UNCERTAIN,
                summary = "Command unverified. Check activity before retrying.",
                mode = mode
            )
        }.let { if (live(started, active)) it else it.copy(status = TaskStage.FAILED, summary = "Session changed. Check activity.") }
    }

    suspend fun resolveConfirmation(
        taskId: String,
        approved: Boolean,
        approvalId: String? = null,
        planVersion: Int? = null,
        approvalDigest: String? = null
    ): TaskFeedItem? =
        withContext(Dispatchers.IO) {
            val payload = buildJsonObject {
                put("approved", approved)
                put("device", "android")
                approvalId?.let { put("approval_id", it) }
                planVersion?.let { put("plan_version", it) }
                approvalDigest?.let { put("approval_digest", it) }
            }
            val started = epoch
            val active = connection
            runCatching {
                val req = Request.Builder()
                    .url("${active.url}/tasks/$taskId/confirm")
                    .post(payload.toString().toRequestBody(mediaJson))
                    .build()
                active.client.newCall(req).execute().use { parseActionTask(it) }
            }.getOrNull()?.takeIf { live(started, active) }
        }

    /** The executed plan, or null when the reply can't be read. Null must not replace a shown plan. */
    suspend fun executePlan(taskId: String): TaskFeedItem? = withContext(Dispatchers.IO) {
        val payload = buildJsonObject { put("device", "android") }
        val started = epoch
        val active = connection
        runCatching {
            val req = Request.Builder()
                .url("${active.url}/tasks/$taskId/execute")
                .post(payload.toString().toRequestBody(mediaJson))
                .build()
            active.client.newCall(req).execute().use { parseActionTask(it) }
        }.getOrNull()?.takeIf { live(started, active) }
    }

    suspend fun cancelTask(taskId: String): TaskFeedItem? = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        runCatching {
            val req = Request.Builder()
                .url("${active.url}/tasks/$taskId/cancel")
                .post("{}".toRequestBody(mediaJson))
                .build()
            active.client.newCall(req).execute().use { parseActionTask(it) }
        }.getOrNull()?.takeIf { live(started, active) }
    }

    suspend fun chooseWindow(taskId: String, window: String): TaskFeedItem? =
        send("tasks/$taskId/plan", patch = true) {
            put("device", "android")
            putJsonObject("parameters") { put("window", window) }
        }

    /** Asks the PC what happened. Never repeats the action. */
    suspend fun checkTask(taskId: String): TaskFeedItem? = send("tasks/$taskId/verify")

    suspend fun undoTask(taskId: String): TaskFeedItem? =
        send("tasks/$taskId/undo") { put("device", "android") }

    private suspend fun send(
        path: String,
        patch: Boolean = false,
        fields: JsonObjectBuilder.() -> Unit = {}
    ): TaskFeedItem? = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        runCatching {
            val body = buildJsonObject(fields).toString().toRequestBody(mediaJson)
            val req = Request.Builder().url("${active.url}/$path").method(if (patch) "PATCH" else "POST", body).build()
            active.client.newCall(req).execute().use { parseActionTask(it) }
        }.getOrNull()?.takeIf { live(started, active) }
    }

    /**
     * A command, confirmation, plan, task read, cancel, undo, window choice,
     * or verify reply is usable only when the engine accepted it and named a
     * task. An error body or `{}` must not become a failed card. A lost
     * command still falls through to the offline unverified stub. A 401 still
     * drops the token in the interceptor.
     */
    private fun parseActionTask(resp: okhttp3.Response): TaskFeedItem {
        if (!resp.isSuccessful) throw RejectedException(resp.code)
        return parseReadableTask(json.parseToJsonElement(resp.body?.string().orEmpty()).jsonObject)
    }

    private fun parseReadableTask(obj: JsonObject): TaskFeedItem {
        val taskId = obj["task_id"]?.jsonPrimitive?.content?.trim().orEmpty()
        val status = obj["status"]?.jsonPrimitive?.content?.trim().orEmpty()
        if (taskId.isEmpty() || status.isEmpty()) throw java.io.IOException("Unreadable task reply")
        return parseTaskSession(obj)
    }

    /**
     * Audit entries as the engine sees them now, or null when the list can't
     * be read. Null is not an empty audit list and must not clear shown entries.
     * A successful empty read still returns an empty list.
     */
    suspend fun readAuditLog(): List<AuditRecord>? = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        runCatching {
            val req = Request.Builder().url("${active.url}/audit?limit=50").get().build()
            active.client.newCall(req).execute().use { resp ->
                json.decodeFromString<List<AuditRecord>>(resp.body?.string().orEmpty())
            }
        }.getOrNull()?.takeIf { live(started, active) }
    }

    suspend fun fetchAuditLog(): List<AuditRecord> = readAuditLog().orEmpty()

    suspend fun reverseAuditEntry(entryId: String): Boolean = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        runCatching {
            val req = Request.Builder()
                .url("${active.url}/audit/$entryId/reverse")
                .post("{}".toRequestBody(mediaJson))
                .build()
            active.client.newCall(req).execute().use { it.isSuccessful }
        }.getOrDefault(false) && live(started, active)
    }

    /**
     * Routines as the engine sees them now, or null when the list can't be
     * read. Null is not an empty routine list and must not clear a loaded list.
     */
    suspend fun readRoutines(): List<RoutineUi>? = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        runCatching {
            val req = Request.Builder().url("${active.url}/routines").get().build()
            active.client.newCall(req).execute().use { resp ->
                json.decodeFromString<List<RoutineUi>>(resp.body?.string().orEmpty())
            }
        }.getOrNull()?.takeIf { live(started, active) }
    }

    suspend fun fetchRoutines(): List<RoutineUi> = readRoutines().orEmpty()

    /**
     * Safety grants as the engine sees them now, or null when the list can't
     * be read. Null is not an empty grant list and must not turn Safety off.
     */
    suspend fun readPermissions(): List<PermissionItemUi>? = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        runCatching {
            val req = Request.Builder().url("${active.url}/permissions").get().build()
            active.client.newCall(req).execute().use { resp ->
                json.decodeFromString<List<PermissionItemUi>>(resp.body?.string().orEmpty())
            }
        }.getOrNull()?.takeIf { live(started, active) }
    }

    suspend fun fetchPermissions(): List<PermissionItemUi> = readPermissions().orEmpty()

    suspend fun togglePermission(permissionId: String, granted: Boolean): Boolean =
        withContext(Dispatchers.IO) {
            val started = epoch
            val active = connection
            runCatching {
                val payload = buildJsonObject { put("granted", granted) }
                val req = Request.Builder()
                    .url("${active.url}/permissions/$permissionId")
                    .patch(payload.toString().toRequestBody(mediaJson))
                    .build()
                active.client.newCall(req).execute().use { it.isSuccessful }
            }.getOrDefault(false) && live(started, active)
        }

    /**
     * Memory summary as the engine sees it now, or null when it can't be read.
     * Null is not an empty memory list and must not clear a loaded list.
     */
    suspend fun readMemorySummary(): List<MemoryItemUi>? = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        runCatching {
            val req = Request.Builder().url("${active.url}/memory").get().build()
            active.client.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) throw RejectedException(resp.code)
                val root = json.parseToJsonElement(resp.body?.string().orEmpty()).jsonObject
                val named = listOf("preferences", "contacts", "projects").any { root[it] is JsonArray }
                if (!named) throw java.io.IOException("Unreadable memory reply")
                buildList {
                    root["preferences"]?.jsonArray?.forEach {
                        val obj = it.jsonObject
                        add(
                            MemoryItemUi(
                                id = obj["pref_id"]?.jsonPrimitive?.content ?: "",
                                category = "Preference",
                                title = obj["key"]?.jsonPrimitive?.content ?: "",
                                detail = obj["value"]?.jsonPrimitive?.content ?: ""
                            )
                        )
                    }
                    root["contacts"]?.jsonArray?.forEach {
                        val obj = it.jsonObject
                        add(
                            MemoryItemUi(
                                id = obj["contact_id"]?.jsonPrimitive?.content ?: "",
                                category = "Contact",
                                title = obj["name"]?.jsonPrimitive?.content ?: "",
                                detail = "Preferred: ${obj["preferred_channel"]?.jsonPrimitive?.content ?: "whatsapp"}"
                            )
                        )
                    }
                    root["projects"]?.jsonArray?.forEach {
                        val obj = it.jsonObject
                        add(
                            MemoryItemUi(
                                id = obj["project_id"]?.jsonPrimitive?.content ?: "",
                                category = "Project",
                                title = obj["name"]?.jsonPrimitive?.content ?: "",
                                detail = obj["summary"]?.jsonPrimitive?.content ?: ""
                            )
                        )
                    }
                }
            }
        }.getOrNull()?.takeIf { live(started, active) }
    }

    suspend fun fetchMemorySummary(): List<MemoryItemUi> = readMemorySummary().orEmpty()

    suspend fun wipeAllMemory(): Boolean = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        runCatching {
            val req = Request.Builder().url("${active.url}/memory").delete().build()
            active.client.newCall(req).execute().use { it.isSuccessful }
        }.getOrDefault(false) && live(started, active)
    }

    /**
     * Security status as the engine sees it now, or null when it can't be read.
     * Null is not a default dashboard and must not clear a shown status.
     */
    suspend fun readSecurityStatus(): SecurityDashboardUi? = withContext(Dispatchers.IO) {
        val started = epoch
        val active = connection
        runCatching {
            val req = Request.Builder().url("${active.url}/security/status").get().build()
            active.client.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) throw RejectedException(resp.code)
                val obj = json.parseToJsonElement(resp.body?.string().orEmpty()).jsonObject
                val sandbox = obj["sandbox_active"]?.jsonPrimitive?.booleanOrNull
                val encrypted = obj["memory_encrypted_at_rest"]?.jsonPrimitive?.booleanOrNull
                val blocks = obj["hard_blocks_enforced"] as? JsonArray
                val blocked = obj["blocked_attempts_logged"]?.jsonPrimitive?.content?.toIntOrNull()
                if (sandbox == null || encrypted == null || blocks == null || blocked == null) {
                    throw java.io.IOException("Unreadable security status")
                }
                SecurityDashboardUi(
                    sandboxActive = sandbox,
                    memoryEncrypted = encrypted,
                    hardBlocksActive = blocks.size,
                    blockedAttemptsLogged = blocked
                )
            }
        }.getOrNull()?.takeIf { live(started, active) }
    }

    /** Null when the dashboard can't be read. Null is not an empty default dashboard. */
    suspend fun fetchSecurityStatus(): SecurityDashboardUi? = readSecurityStatus()

    private fun parseTaskSession(obj: JsonObject): TaskFeedItem {
        val rawStatus = obj["status"]?.jsonPrimitive?.content ?: "failed"
        val stage = when (rawStatus) {
            "planned" -> TaskStage.PLANNED
            "awaiting_confirmation" -> TaskStage.AWAITING_CONFIRMATION
            "blocked" -> TaskStage.BLOCKED
            "executing" -> TaskStage.EXECUTING
            "failed" -> TaskStage.FAILED
            "completed" -> TaskStage.COMPLETED
            "cancelled" -> TaskStage.CANCELLED
            "uncertain" -> TaskStage.UNCERTAIN
            else -> TaskStage.FAILED
        }
        val mode = when (obj["mode"]?.jsonPrimitive?.content) {
            "ask" -> com.vayu.agent.domain.model.AgentMode.ASK
            "plan" -> com.vayu.agent.domain.model.AgentMode.PLAN
            "research" -> com.vayu.agent.domain.model.AgentMode.RESEARCH
            else -> com.vayu.agent.domain.model.AgentMode.AGENT
        }
        val steps = obj["steps"]?.jsonArray?.map { el ->
            val stepObj = el.jsonObject
            val prop = stepObj["proposal"]?.jsonObject
            val dec = stepObj["decision"]?.jsonObject
            TaskStepUi(
                stepId = stepObj["step_id"]?.jsonPrimitive?.content ?: "",
                actionType = prop?.get("action_type")?.jsonPrimitive?.content ?: "action",
                summary = prop?.get("summary")?.jsonPrimitive?.content ?: "",
                status = stepObj["status"]?.jsonPrimitive?.content ?: "pending",
                verdict = dec?.get("verdict")?.jsonPrimitive?.content ?: "allow",
                riskLevel = dec?.get("risk_level")?.jsonPrimitive?.content ?: "low",
                targetApp = prop?.get("target_app")?.jsonPrimitive?.contentOrNull.orEmpty(),
                targetPath = prop?.get("target_path")?.jsonPrimitive?.contentOrNull.orEmpty(),
                recipient = prop?.get("recipient")?.jsonPrimitive?.contentOrNull.orEmpty(),
                payload = safeStepPayload(prop?.get("parameters") as? JsonObject),
                reason = dec?.get("reason")?.jsonPrimitive?.contentOrNull.orEmpty(),
                resultSummary = stepObj["result_summary"]?.jsonPrimitive?.contentOrNull.orEmpty()
            )
        }.orEmpty()

        val revIds = obj["reversible_entry_ids"]?.jsonArray
        val firstRev = revIds?.firstOrNull()?.jsonPrimitive?.content
        val openTarget = (obj["layout"] as? JsonObject)?.get("targets")?.jsonArray
            ?.firstOrNull { it.jsonObject["chosen"] !is JsonObject }
        val choices = openTarget?.jsonObject?.get("choices")?.jsonArray?.map {
            WindowChoiceUi(
                window = it.jsonObject.getValue("window").jsonPrimitive.content,
                label = it.jsonObject.getValue("label").jsonPrimitive.content
            )
        }.orEmpty()

        return TaskFeedItem(
            taskId = obj["task_id"]?.jsonPrimitive?.content ?: "",
            userInput = obj["normalized_input"]?.jsonPrimitive?.content ?: "",
            status = stage,
            summary = obj["summary"]?.jsonPrimitive?.content ?: "",
            mode = mode,
            planVersion = obj["plan_version"]?.jsonPrimitive?.content?.toIntOrNull() ?: 1,
            approvalId = obj["approval_id"]?.jsonPrimitive?.contentOrNull,
            approvalDigest = obj["approval_digest"]?.jsonPrimitive?.content,
            approvalExpiresAt = obj["approval_expires_at"]?.jsonPrimitive?.content,
            confirmationPrompt = obj["confirmation_prompt"]?.jsonPrimitive?.content,
            blockReason = obj["block_category"]?.jsonPrimitive?.content?.takeIf { it != "none" },
            reversibleEntryId = firstRev,
            originDevice = obj["origin_device"]?.jsonPrimitive?.content ?: "android",
            steps = steps,
            choices = choices.takeIf { stage == TaskStage.AWAITING_CONFIRMATION }.orEmpty(),
            note = obj["note"]?.jsonPrimitive?.contentOrNull,
            undoable = obj["undoable"]?.jsonPrimitive?.booleanOrNull ?: false,
            checking = obj["checking"]?.jsonPrimitive?.booleanOrNull ?: false
        )
    }

    private fun safeStepPayload(parameters: JsonObject?): String {
        if (parameters == null) return ""
        return parameters.entries
            .filterNot { (key, _) -> key.contains(Regex("password|secret|token|credential|api[_-]?key", RegexOption.IGNORE_CASE)) }
            .joinToString(", ") { (key, value) ->
                val text = (value as? kotlinx.serialization.json.JsonPrimitive)?.contentOrNull ?: value.toString()
                "$key=$text"
            }
    }
}
