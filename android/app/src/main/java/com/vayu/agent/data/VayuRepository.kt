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
import com.vayu.agent.domain.safety.LocalSafetyGuard
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.booleanOrNull
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.UUID
import java.util.concurrent.TimeUnit

/**
 * Unified repository mediating commands, confirmations, audit logs, memory,
 * routines, and permissions between the Compose UI and the Vayu Agent Engine.
 *
 * Includes graceful offline degradation when the local/remote engine is unreachable,
 * while still enforcing LocalSafetyGuard invariants on-device.
 */
class VayuRepository(
    private val baseUrl: String = BuildConfig.VAYU_ENGINE_BASE_URL
) {
    private val client = OkHttpClient.Builder()
        .connectTimeout(4, TimeUnit.SECONDS)
        .readTimeout(10, TimeUnit.SECONDS)
        .build()

    private val json = Json { ignoreUnknownKeys = true }
    private val mediaJson = "application/json; charset=utf-8".toMediaType()

    suspend fun submitCommand(
        text: String,
        sessionId: String,
        isVoice: Boolean
    ): TaskFeedItem = withContext(Dispatchers.IO) {
        // Defense-in-depth: evaluate on-device BEFORE making any network call
        val localVerdict = LocalSafetyGuard.evaluateCommand(text)
        if (localVerdict is LocalSafetyGuard.GuardResult.HardBlocked) {
            return@withContext TaskFeedItem(
                taskId = "local_blk_${UUID.randomUUID().toString().take(8)}",
                userInput = text,
                status = TaskStage.BLOCKED,
                summary = localVerdict.reason,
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
        }

        runCatching {
            val req = Request.Builder()
                .url("$baseUrl/commands")
                .post(payload.toString().toRequestBody(mediaJson))
                .build()
            client.newCall(req).execute().use { resp ->
                val body = resp.body?.string().orEmpty()
                parseTaskSession(json.parseToJsonElement(body).jsonObject)
            }
        }.getOrElse {
            // Graceful fallback preview when running standalone without backend
            when (localVerdict) {
                is LocalSafetyGuard.GuardResult.RequiresConfirmation -> TaskFeedItem(
                    taskId = "offline_${UUID.randomUUID().toString().take(8)}",
                    userInput = text,
                    status = TaskStage.AWAITING_CONFIRMATION,
                    summary = localVerdict.reason,
                    confirmationPrompt = "Confirm action: $text"
                )
                else -> TaskFeedItem(
                    taskId = "offline_${UUID.randomUUID().toString().take(8)}",
                    userInput = text,
                    status = TaskStage.FAILED,
                    summary = "Vayu Engine offline at $baseUrl. Start the backend server to execute."
                )
            }
        }
    }

    suspend fun resolveConfirmation(taskId: String, approved: Boolean): TaskFeedItem =
        withContext(Dispatchers.IO) {
            val payload = buildJsonObject {
                put("approved", approved)
                put("device", "android")
            }
            runCatching {
                val req = Request.Builder()
                    .url("$baseUrl/tasks/$taskId/confirm")
                    .post(payload.toString().toRequestBody(mediaJson))
                    .build()
                client.newCall(req).execute().use { resp ->
                    val body = resp.body?.string().orEmpty()
                    parseTaskSession(json.parseToJsonElement(body).jsonObject)
                }
            }.getOrElse {
                TaskFeedItem(
                    taskId = taskId,
                    userInput = "",
                    status = if (approved) TaskStage.FAILED else TaskStage.COMPLETED,
                    summary = if (approved) {
                        "Could not reach Vayu Engine to finalize confirmation."
                    } else {
                        "Cancelled. No action taken."
                    }
                )
            }
        }

    suspend fun fetchAuditLog(): List<AuditRecord> = withContext(Dispatchers.IO) {
        runCatching {
            val req = Request.Builder().url("$baseUrl/audit?limit=50").get().build()
            client.newCall(req).execute().use { resp ->
                val raw = resp.body?.string().orEmpty()
                json.decodeFromString<List<AuditRecord>>(raw)
            }
        }.getOrDefault(emptyList())
    }

    suspend fun reverseAuditEntry(entryId: String): Boolean = withContext(Dispatchers.IO) {
        runCatching {
            val req = Request.Builder()
                .url("$baseUrl/audit/$entryId/reverse")
                .post("{}".toRequestBody(mediaJson))
                .build()
            client.newCall(req).execute().use { it.isSuccessful }
        }.getOrDefault(false)
    }

    suspend fun fetchRoutines(): List<RoutineUi> = withContext(Dispatchers.IO) {
        runCatching {
            val req = Request.Builder().url("$baseUrl/routines").get().build()
            client.newCall(req).execute().use { resp ->
                json.decodeFromString<List<RoutineUi>>(resp.body?.string().orEmpty())
            }
        }.getOrDefault(
            listOf(
                RoutineUi(
                    routineId = "rtn_morning",
                    name = "Morning Brief & Calendar",
                    trigger = "Weekdays 08:15",
                    commandTemplate = "Review today's calendar and top priorities",
                    status = "active"
                ),
                RoutineUi(
                    routineId = "rtn_inbox",
                    name = "Workspace Tidy",
                    trigger = "Fridays 17:30",
                    commandTemplate = "Organize workspace files by project",
                    status = "paused"
                )
            )
        )
    }

    suspend fun fetchPermissions(): List<PermissionItemUi> = withContext(Dispatchers.IO) {
        runCatching {
            val req = Request.Builder().url("$baseUrl/permissions").get().build()
            client.newCall(req).execute().use { resp ->
                json.decodeFromString<List<PermissionItemUi>>(resp.body?.string().orEmpty())
            }
        }.getOrDefault(
            listOf(
                PermissionItemUi(
                    permissionId = "voice.microphone",
                    title = "Microphone & Voice",
                    description = "Active only while listening for voice commands.",
                    scope = "audio.capture",
                    granted = true
                ),
                PermissionItemUi(
                    permissionId = "apps.messaging",
                    title = "Messaging Dispatch",
                    description = "Draft & send messages in WhatsApp/Slack with explicit confirmation.",
                    scope = "messaging.compose",
                    granted = true
                ),
                PermissionItemUi(
                    permissionId = "android.accessibility",
                    title = "Scoped Accessibility Bridge",
                    description = "Strictly blocked from banking, passwords, and 2FA.",
                    scope = "android.accessibility",
                    granted = false
                )
            )
        )
    }

    suspend fun togglePermission(permissionId: String, granted: Boolean): Boolean =
        withContext(Dispatchers.IO) {
            runCatching {
                val payload = buildJsonObject { put("granted", granted) }
                val req = Request.Builder()
                    .url("$baseUrl/permissions/$permissionId")
                    .patch(payload.toString().toRequestBody(mediaJson))
                    .build()
                client.newCall(req).execute().use { it.isSuccessful }
            }.getOrDefault(true)
        }

    suspend fun fetchMemorySummary(): List<MemoryItemUi> = withContext(Dispatchers.IO) {
        runCatching {
            val req = Request.Builder().url("$baseUrl/memory").get().build()
            client.newCall(req).execute().use { resp ->
                val root = json.parseToJsonElement(resp.body?.string().orEmpty()).jsonObject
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
        }.getOrDefault(emptyList())
    }

    suspend fun wipeAllMemory(): Boolean = withContext(Dispatchers.IO) {
        runCatching {
            val req = Request.Builder().url("$baseUrl/memory").delete().build()
            client.newCall(req).execute().use { it.isSuccessful }
        }.getOrDefault(false)
    }

    suspend fun fetchSecurityStatus(): SecurityDashboardUi = withContext(Dispatchers.IO) {
        runCatching {
            val req = Request.Builder().url("$baseUrl/security/status").get().build()
            client.newCall(req).execute().use { resp ->
                val obj = json.parseToJsonElement(resp.body?.string().orEmpty()).jsonObject
                SecurityDashboardUi(
                    sandboxActive = obj["sandbox_active"]?.jsonPrimitive?.booleanOrNull ?: true,
                    memoryEncrypted = obj["memory_encrypted_at_rest"]?.jsonPrimitive?.booleanOrNull ?: true,
                    hardBlocksActive = (obj["hard_blocks_enforced"] as? JsonArray)?.size ?: 5,
                    blockedAttemptsLogged = obj["blocked_attempts_logged"]?.jsonPrimitive?.content?.toIntOrNull() ?: 0
                )
            }
        }.getOrDefault(SecurityDashboardUi())
    }

    private fun parseTaskSession(obj: JsonObject): TaskFeedItem {
        val rawStatus = obj["status"]?.jsonPrimitive?.content ?: "completed"
        val stage = when (rawStatus) {
            "awaiting_confirmation" -> TaskStage.AWAITING_CONFIRMATION
            "blocked" -> TaskStage.BLOCKED
            "executing" -> TaskStage.EXECUTING
            "failed" -> TaskStage.FAILED
            else -> TaskStage.COMPLETED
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
                riskLevel = dec?.get("risk_level")?.jsonPrimitive?.content ?: "low"
            )
        }.orEmpty()

        val revIds = obj["reversible_entry_ids"]?.jsonArray
        val firstRev = revIds?.firstOrNull()?.jsonPrimitive?.content

        return TaskFeedItem(
            taskId = obj["task_id"]?.jsonPrimitive?.content ?: "",
            userInput = obj["normalized_input"]?.jsonPrimitive?.content ?: "",
            status = stage,
            summary = obj["summary"]?.jsonPrimitive?.content ?: "",
            confirmationPrompt = obj["confirmation_prompt"]?.jsonPrimitive?.content,
            blockReason = obj["block_category"]?.jsonPrimitive?.content?.takeIf { it != "none" },
            reversibleEntryId = firstRev,
            originDevice = obj["origin_device"]?.jsonPrimitive?.content ?: "android",
            steps = steps
        )
    }
}
